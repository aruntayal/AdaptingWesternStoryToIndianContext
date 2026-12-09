import argparse
import csv
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import numpy as np

import checks
import groundingScore as gs
import kb
import stories as st
from config import DATA, RESULT, key_name, make_client, model_for, provider_params
from csi import read_json
from csiScore import read_sheet
from llm import Request

SYSTEMS = ["zero_shot", "zero_shot_rules", "few_shot", "few_shot_rules", "hybrid", "pipeline", "pipeline_critic", "pipeline_fix", "pipeline_critic_fix"]
RUNS = {  # set -> system -> run folder in Result/. dev_heldout pipelines: the first runs, see PIPELINE_GUIDE.md
    "test": {"zero_shot": "zero_shot_qwen_test_20261104-1218",
             "zero_shot_rules": "zero_shot_rules_qwen_test_20261112-0754",  # ablation: rules, no examples
             "few_shot": "few_shot_qwen_test_20261104-1241",
             "few_shot_rules": "few_shot_rules_qwen_test_20261104-1301",
             "hybrid": "hybrid_qwen_test_20261112-0808",  # few_shot_rules + outline checklist + length
             "pipeline": "pipeline_qwen_test_20261104-1434",
             "pipeline_critic": "pipeline_critic_qwen_test_20261104-1440",
             "pipeline_fix": "pipeline_qwen_w3_test_20261112-0322",  # write/v2b bug fix, see Data/Prompts/CHANGELOG.md
             "pipeline_critic_fix": "pipeline_critic_qwen_w3_test_20261112-0402"},
    "dev_heldout": {"zero_shot": "zero_shot_qwen_dev_heldout_20261111-1602",
                    "zero_shot_rules": "zero_shot_rules_qwen_dev_heldout_20261112-0802",  # ablation: rules, no examples
                    "few_shot": "few_shot_qwen_dev_heldout_20261111-1610",
                    "few_shot_rules": "few_shot_rules_qwen_dev_heldout_20261111-1618",
                    "hybrid": "hybrid_qwen_dev_heldout_20261112-0821",
                    "pipeline": "pipeline_qwen_dev_heldout_20261111-0817",
                    "pipeline_critic": "pipeline_critic_qwen_dev_heldout_20261111-0854",
                    "pipeline_fix": "pipeline_qwen_w3_dev_heldout_20261112-0411",
                    "pipeline_critic_fix": "pipeline_critic_qwen_w3_dev_heldout_20261112-0437"},
}
GOLD = DATA / "CSI" / "gold"
GOLD_MIN_ANNOTATORS = 2
GOLD_MIN_LEVEL = 2
JUDGE_VERSION = "plot_judge/v1"

# ---------------------------------------------------------------- reading runs and reference lists


def load_run(folder):
    """story_id -> result row of one run."""
    with open(RESULT / folder / "results.jsonl", encoding="utf-8") as f:
        return {r["story_id"]: r for r in map(json.loads, f)}


def _norm(span):
    return " ".join(span.replace("’", "'").split()).strip("\"'.,;:!?“”‘’()").lower()


def gold_items(story_id):
    """The story's gold CSIs: distinct word items (span, category, level) that enough annotators marked
    with foreignness >= GOLD_MIN_LEVEL. None when fewer than GOLD_MIN_ANNOTATORS sheets exist."""
    sheets = [p for p in (GOLD / a / f"{story_id}.csv" for a in sorted(os.listdir(GOLD)) if a.startswith("annotator_"))
              if p.exists()]
    if len(sheets) < GOLD_MIN_ANNOTATORS:
        return None
    marks = {}  # span -> list of (level, category, original span), one per annotator
    for p in sheets:
        seen = {}
        for it in read_sheet(p):
            k = _norm(it.span)
            if it.kind == "word" and k:
                old = seen.get(k)
                seen[k] = (max(it.foreignness, old[0]) if old else it.foreignness, it.category, it.span)
        for k, v in seen.items():
            marks.setdefault(k, []).append(v)
    return [{"span": v[0][2], "category": v[0][1], "level": min(x[0] for x in v)}
            for k, v in sorted(marks.items())
            if len(v) >= GOLD_MIN_ANNOTATORS and min(x[0] for x in v) >= GOLD_MIN_LEVEL]


def silver_items(pipeline_row):
    """Distinct word CSIs at foreignness 3 from the pipeline's detector run on the source."""
    out = {}
    for it in pipeline_row["trace"]["csi_items"]:
        if it["foreignness"] == 3 and it.get("kind", "word") == "word" and _norm(it["span"]):
            out.setdefault(_norm(it["span"]), {"span": it["span"], "category": it["category"], "level": 3})
    return list(out.values())


# ---------------------------------------------------------------- does a source item survive?

_EDGE = r"(?<![A-Za-z0-9]){}(?![A-Za-z0-9])"


def is_left(item, text, keep=frozenset(checks.LISTS["keep"])):
    """True when the source item still appears in the adapted text (see the module docstring)."""
    span = " ".join(item["span"].replace("’", "'").split()).strip("\"'.,;:!?“”‘’()")
    text = text.replace("’", "'")
    if not span:
        return False
    if item["category"] == "names":
        tokens = [t for t in re.findall(r"[A-Za-z][A-Za-z'-]*", span)
                  if t[0].isupper() and len(t) >= 3 and t.lower().strip(".") not in keep]
        return any(re.search(_EDGE.format(re.escape(t)), text) for t in tokens)
    return re.search(_EDGE.format(re.escape(span)), text, re.I) is not None


def left_share(items, text):
    if not items:
        return None, []
    left = [it["span"] for it in items if is_left(it, text)]
    return round(len(left) / len(items), 4), left


# ---------------------------------------------------------------- the judge: key events and plot check

EVENTS = """Read the story below and list its key plot events: the events that, if removed, would change \
the story. Give 6 to 15 events, in the order they happen, each as one short plain sentence. Describe what \
happens and who does it in culture-neutral words ("a family feast", not "Thanksgiving dinner"); say who a \
character is by role ("the miller's daughter"), not by name. Include how the story ends.

Reply with JSON only: {{"events": ["...", "..."]}}

STORY TITLE: {title}

{text}"""

CHECK = """Below are the key events of an original story, and an adaptation of it set in another culture. \
In the adaptation, names, objects, places, food, money and customs are expected to differ: that is the \
point of the adaptation. For each event, answer:
- "kept": the same thing happens, with the same role in the story, even if the cultural details differ
- "changed": something happens in its place, but what happens, who does it, or what it leads to is different
- "missing": nothing in the adaptation corresponds to it
Answer for every event.

EVENTS:
{events}

ADAPTATION:
{text}

Reply with JSON only: {{"E1": "kept", "E2": "changed", "E3": "missing"}}"""


class Judge:
    def __init__(self, client, model):
        self.client, self.model = client, model
        self.params = {"temperature": 0.0, "max_tokens": 16384, **provider_params(model)}

    def _ask(self, prompt, role):
        """The JSON reply; one retry at temperature 0.3 (a fresh request, not the cached one) if unreadable."""
        for extra in ({}, {"temperature": 0.3}):
            resp = self.client.call(Request(self.model, [{"role": "user", "content": prompt}],
                                            {**self.params, **extra}, 0), role=role)
            try:
                return read_json(resp.text)
            except (json.JSONDecodeError, AttributeError):
                continue
        return None

    def events(self, story):
        data = self._ask(EVENTS.format(title=story.title, text=story.text), "judge_events")
        events = [str(e).strip() for e in (data or {}).get("events", []) if str(e).strip()]
        return events or None

    def check(self, events, title, text):
        listed = "\n".join(f"E{i}: {e}" for i, e in enumerate(events, 1))
        data = self._ask(CHECK.format(events=listed, text=f"TITLE: {title}\n\n{text}"), "judge_plot")
        if not isinstance(data, dict):
            return None
        verdicts = {}
        for i in range(1, len(events) + 1):
            v = str(data.get(f"E{i}", "")).strip().lower()
            verdicts[f"E{i}"] = next((w for w in ("kept", "changed", "missing") if v.startswith(w)), "no answer")
        return verdicts


# ---------------------------------------------------------------- scoring


def repeat_rate(text, n=8):
    words = re.findall(r"[a-z']+", text.lower().replace("’", "'"))
    grams = [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]
    return round((len(grams) - len(set(grams))) / len(grams), 4) if grams else 0.0


def copy_rate(source, text, n=8):
    """Share of the adaptation's 8-word sequences that appear word for word in the original (copied, not adapted)."""
    def grams(t):
        w = re.findall(r"[a-z']+", t.lower().replace("’", "'"))
        return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}
    a = grams(text)
    return round(len(a & grams(source)) / len(a), 4) if a else 0.0


def no_model_scores(source, row, gold, silver, names):
    text = (row["adapted_title"] + "\n\n" + row["adapted_text"]).strip()
    c = checks.check(source.text, text, era=row["profile"]["era"])
    found = gs.found_in(text, names)
    belt = sum(bool(s & set(kb.HINDI_BELT)) for s in found.values())
    g, g_left = left_share(gold, text) if gold is not None else (None, [])
    s, s_left = left_share(silver, text)
    return {
        "length_ratio": round(len(checks.words_of(row["adapted_text"])) / len(checks.words_of(source.text)), 3),
        "repeat_rate": repeat_rate(row["adapted_text"]),
        "copy_rate": copy_rate(source.text, row["adapted_text"]),
        "names_left": len(c["name_leak"]),
        "western_markers": len(c["western_titles"]) + len(c["currency_units"]),
        "kb_items": len(found), "hindi_belt": round(belt / len(found), 3) if found else None,
        "gold_items": len(gold) if gold is not None else None, "gold_left": g,
        "silver_items": len(silver), "silver_left": s,
        "cost_usd": round(row["cost"], 5) if row.get("cost") else None,
        "_gold_left_spans": g_left, "_silver_left_spans": s_left, "_names": c["name_leak"],
    }


def plot_scores(verdicts):
    if not verdicts:
        return {"plot_kept": None, "plot_changed": None, "plot_missing": None}
    n = len(verdicts)
    return {f"plot_{k}": round(sum(v == k for v in verdicts.values()) / n, 4) for k in ("kept", "changed", "missing")}


MEASURES = ["length_ratio", "repeat_rate", "copy_rate", "plot_kept", "plot_missing", "gold_left", "silver_left", "names_left", "western_markers", "kb_items", "hindi_belt", "cost_usd"]
LOWER_IS_BETTER = {"repeat_rate", "copy_rate", "plot_missing", "gold_left", "silver_left", "names_left", "western_markers", "cost_usd"}


def mean(values):
    v = [x for x in values if x is not None and x == x]
    return round(float(np.mean(v)), 3) if v else None


def bootstrap_ci(values, n=2000, seed=0):
    v = np.array([x for x in values if x is not None and x == x], dtype=float)
    if len(v) < 3:
        return None
    rng = np.random.default_rng(seed)
    means = v[rng.integers(0, len(v), (n, len(v)))].mean(axis=1)
    return round(float(np.percentile(means, 2.5)), 3), round(float(np.percentile(means, 97.5)), 3)


def systems_of(rows):
    """The five systems in their usual order, then any others (e.g. pipeline_fix) in the order they come."""
    return list(dict.fromkeys(SYSTEMS + [r["system"] for r in rows]))


def summarise(rows):
    """One row per (set, system), plus set "all"."""
    out = []
    sets = sorted({r["set"] for r in rows}) + ["all"]
    for set_name in sets:
        for system in systems_of(rows):
            sel = [r for r in rows if r["system"] == system and (set_name == "all" or r["set"] == set_name)]
            if not sel:
                continue
            row = {"set": set_name, "system": system, "stories": len(sel)}
            for m in MEASURES:
                row[m] = mean(r.get(m) for r in sel)
                if set_name == "all" and m in ("plot_kept", "gold_left", "silver_left", "length_ratio"):
                    row[f"{m}_ci"] = bootstrap_ci([r.get(m) for r in sel])
            row["shortened"] = sum((r["length_ratio"] or 1) < 0.8 for r in sel)
            out.append(row)
    return out


def markdown(summary, judged, n_failed):
    def fmt(x):
        return "–" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))

    lines = [f"# System comparison ({datetime.now():%Y-%m-%d %H:%M})", "",
             "Arrows: ↑ higher is better, ↓ lower is better. See the docstring of Src/compareSystems.py for each measure.", ""]
    if not judged:
        lines += ["Judge not run (--no-llm): plot measures are empty.", ""]
    elif n_failed:
        lines += [f"Judge failed on {n_failed} adaptations (left out of plot_kept).", ""]
    cols = ["stories"] + MEASURES + ["shortened"]
    for set_name in dict.fromkeys(r["set"] for r in summary):
        lines += [f"## {set_name}", "",
                  "| system | " + " | ".join(c + (" ↓" if c in LOWER_IS_BETTER else " ↑" if c in MEASURES else "")
                                              for c in cols) + " |",
                  "|---|" + "---|" * len(cols)]
        for r in (r for r in summary if r["set"] == set_name):
            lines.append(f"| {r['system']} | " + " | ".join(fmt(r[c]) for c in cols) + " |")
        if set_name == "all":
            lines += ["", "95% bootstrap intervals over stories:", ""]
            for r in (r for r in summary if r["set"] == "all"):
                cis = [f"{m} {r[m + '_ci']}" for m in ("plot_kept", "gold_left", "silver_left", "length_ratio")
                       if r.get(m + "_ci")]
                lines.append(f"- {r['system']}: " + "; ".join(cis))
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", help="JSON file {set: {system: run folder}}; default: RUNS in this file")
    ap.add_argument("--no-llm", action="store_true", help="skip the judge (plot measures)")
    ap.add_argument("--limit", type=int, default=0, help="only the first N stories of each set")
    ap.add_argument("--workers", type=int, default=6, help="judge calls in parallel")
    a = ap.parse_args()

    runs = json.loads(open(a.runs, encoding="utf-8").read()) if a.runs else RUNS
    judge = None
    if not a.no_llm:
        model = model_for("open_judge")
        if key_name(model) and not os.getenv(key_name(model)):
            raise SystemExit(f"{key_name(model)} is not set (environment variable or .env file)")
        judge = Judge(make_client("compare_judge"), model)

    index, names = st.load_index(), gs.kb_names()
    rows, judge_log, jobs = [], [], []
    for set_name, by_system in runs.items():
        loaded = {s: load_run(f) for s, f in by_system.items()}
        ids = sorted(set.intersection(*(set(v) for v in loaded.values())))
        missing = sorted(set.union(*(set(v) for v in loaded.values())) - set(ids))
        if missing:
            print(f"{set_name}: left out, not in every run: {missing}")
        pipe = loaded.get("pipeline") or loaded.get("pipeline_critic")
        for sid in ids[: a.limit or None]:
            source = st.load_story(sid, index=index)
            gold = gold_items(sid)
            silver = silver_items(pipe[sid]) if pipe else []
            for system, run in loaded.items():
                r = {"set": set_name, "system": system, "story_id": sid, "setting_id": run[sid].get("setting_id"),
                     "run": by_system[system], **no_model_scores(source, run[sid], gold, silver, names)}
                rows.append(r)
                jobs.append((r, source, run[sid]))
        print(f"{set_name}: {len(ids[: a.limit or None])} stories x {len(loaded)} systems")

    n_failed = 0
    if judge:
        stories = {sid: src for _, src, _ in jobs for sid in [src.id]}
        with ThreadPoolExecutor(a.workers) as ex:
            events = dict(zip(stories, ex.map(judge.events, stories.values())))
        print(f"judge: key events for {sum(e is not None for e in events.values())}/{len(events)} stories")

        def key(job):
            _, src, res = job
            return src.id, res["adapted_title"], res["adapted_text"]

        def one(k):
            ev = events.get(k[0])
            return judge.check(ev, k[1], k[2]) if ev else None

        # each distinct text once: identical texts (pipeline_critic keeping its first draft) sent in parallel
        # both missed the cache and could get different verdicts
        unique = list(dict.fromkeys(key(j) for j in jobs))
        with ThreadPoolExecutor(a.workers) as ex:
            checked = dict(zip(unique, ex.map(one, unique)))
        for job in jobs:
            r, src, _ = job
            verdicts = checked[key(job)]
            r.update(plot_scores(verdicts))
            n_failed += verdicts is None
            judge_log.append({"set": r["set"], "system": r["system"], "story_id": r["story_id"],
                              "events": events.get(src.id), "verdicts": verdicts})
        print(f"judge: plot checked for {len(jobs) - n_failed}/{len(jobs)} adaptations")
    else:
        for r in rows:
            r.update(plot_scores(None))

    out = RESULT / f"compare_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    fields = ["set", "system", "story_id", "setting_id", "run"] + MEASURES + ["plot_changed", "gold_items", "silver_items",
                                                                              "_gold_left_spans", "_silver_left_spans", "_names"]
    with open(out / "per_story.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: "; ".join(v) if isinstance(v, list) else v for k, v in r.items()})
    summary = summarise(rows)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in summary for k in r)))
        w.writeheader()
        w.writerows(summary)
    if judge_log:
        with open(out / "judge.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps({"judge": JUDGE_VERSION, **x}, ensure_ascii=False) + "\n" for x in judge_log)
    md = markdown(summary, judge is not None, n_failed)
    (out / "summary.md").write_text(md, encoding="utf-8")
    (out / "runs.json").write_text(json.dumps(runs, indent=1), encoding="utf-8")
    print(md, "\nwritten", out)


if __name__ == "__main__":
    main()
