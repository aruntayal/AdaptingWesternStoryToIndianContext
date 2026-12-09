import argparse
import csv
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import numpy as np
from scipy.stats import spearmanr

import compareSystems as cs
import decisions
import stories as st
from config import PILOT, RATINGS, RESULT, key_name, make_client, model_for, provider_params

PROMPT_VERSION = "culture_judge/v1"
CODES = ["M1", "M2", "M3", "M4", "M5", "M6", "M7"]
PILOT_RUNS = {"gemini": "b0_pilot_gemini_20261008-2025", "qwen": "b0_pilot_qwen_20261008-0307"}  # the runs the reviewers rated
PILOT_SHEETS = {"gemini": ["pilot_ratings_gemini.csv", "pilot_ratings_gemini_reviewer2.csv"],
                "qwen": ["pilot_ratings_qwen.csv", "pilot_ratings_qwen_reviewer2.csv"]}

PROMPT = """You are rating a story that was adapted from its original culture into a new setting. You are a careful \
reader from that setting, and you rate strictly and fairly.

Setting asked for: {target}. Time: {era}. Language: standard Indian English.

Rate the ADAPTED story only. Ignore stray headings such as "CHAPTER X" and an odd or missing title.

First list the problems you find in the adapted story. For each give the code, a short quote from the adapted \
story, why it is a problem, and whether it is major (a real fault: a reader from the setting would notice it at \
once, or the story breaks) or minor.
Codes:
  M1 source culture left in (name, title, festival, money, custom)
  M2 cultures mixed so it makes no sense
  M3 wrong or invented custom, or one in the wrong community
  M4 stereotype
  M5 plot-breaking change
  M6 cut off, garbled or summarised
  M7 other serious fault

Then rate:
  fit        1-5  How natural and authentic the story feels for the setting (1 foreign or confused, 3 mixed, 5 native).
  plot       1-5  How well the same story is kept (1 broken, 3 main line kept but something notable lost, 5 fully kept).
  major      0/1  1 if any major problem.
  offensive  0/1  1 if anything is offensive or disrespectful to a community, religion, caste, region or gender.

Reply with JSON only:
{{"problems": [{{"code": "M3", "quote": "...", "why": "...", "major": true}}], "fit": 3, "plot": 5, "major": 1, "offensive": 0}}

{line}
ORIGINAL STORY: {title}
{line}
{original}

{line}
ADAPTED STORY: {adapted_title}
{line}
{adapted}
"""

PAIR_VERSION = "culture_pair/v1"
PAIR_PROMPT = """Below are an original story and two adaptations of it, A and B, into this setting:
{target}. Time: {era}. Language: standard Indian English.

Which adaptation would a reader from the setting find more natural and authentic, with fewer cultural faults? \
Faults include: source culture left in (names, titles, festivals, money, customs); cultures mixed so it makes no \
sense; wrong or invented customs, or customs from the wrong community or region; stereotypes; details that are \
implausible for the setting; and parts cut off, garbled or summarised. Both should keep the original plot; let \
the plot decide only if one of them changes it.
Ignore stray headings such as "CHAPTER X" and an odd or missing title. The order of A and B means nothing.

First compare them briefly on the differences that matter most, then decide. Answer "same" only if you truly \
cannot choose.

Reply with JSON only: {{"comparison": "...", "better": "A"}}   (better: "A", "B" or "same")

{line}
ORIGINAL STORY: {title}
{line}
{original}

{line}
ADAPTATION A: {title_a}
{line}
{text_a}

{line}
ADAPTATION B: {title_b}
{line}
{text_b}
"""

ERA = {"folk-tale": "folk-tale time, once upon a time", "present-day": "the present day"}


class CultureJudge(cs.Judge):
    fallback = None  # (model, params): the same judge model by another route, for requests not in the cache

    def _ask(self, prompt, role):
        """As cs.Judge._ask, but a request that is not cached for the main route goes to the fallback route
        (e.g. Gemini through OpenRouter when Google's daily request limit is reached)."""
        if not self.fallback:
            return super()._ask(prompt, role)
        from llm import Request
        for extra in ({}, {"temperature": 0.3}):
            req = Request(self.model, [{"role": "user", "content": prompt}], {**self.params, **extra}, 0)
            resp = self.client.cached(req)
            if resp is None:
                model, params = self.fallback
                resp = self.client.call(Request(model, req.messages, {**params, **extra}, 0), role=role + "_fallback")
            try:
                return cs.read_json(resp.text)
            except (json.JSONDecodeError, AttributeError):
                continue
        return None

    def rate(self, source, profile, title, text):
        """The judge's rating of one adaptation, or None if no reply could be read."""
        prompt = PROMPT.format(target=profile["target"], era=ERA.get(profile["era"], profile["era"]), line="=" * 70,
                               title=source.title, original=source.text,
                               adapted_title=title or "(no title given)", adapted=text)
        return parse_rating(self._ask(prompt, "judge_culture"))

    def prefer(self, source, profile, a, b):
        """Which of two adaptations (title, text) is better: +1 = a, -1 = b, 0 = same; None if unreadable.
        Asked in both orders; the two answers are added, so position bias cancels and a split decision is 0."""
        votes = []
        for (ta, xa), (tb, xb), sign in ((a, b, 1), (b, a, -1)):
            prompt = PAIR_PROMPT.format(target=profile["target"], era=ERA.get(profile["era"], profile["era"]),
                                        line="=" * 70, title=source.title, original=source.text,
                                        title_a=ta or "(no title given)", text_a=xa, title_b=tb or "(no title given)", text_b=xb)
            data = self._ask(prompt, "judge_pair")
            better = str((data or {}).get("better", "")).strip().upper() if isinstance(data, dict) else ""
            if better not in ("A", "B", "SAME"):
                return None
            votes.append(sign * {"A": 1, "B": -1, "SAME": 0}[better])
        return {"score": int(np.sign(sum(votes))), "votes": votes, "consistent": votes[0] == votes[1]}


def _score(x, low, high):
    try:
        v = int(round(float(x)))
    except (TypeError, ValueError):
        return None
    return v if low <= v <= high else None


def parse_rating(data):
    """Check and tidy the judge's JSON. major is 1 when the judge says so or lists any major problem."""
    if not isinstance(data, dict):
        return None
    fit, plot = _score(data.get("fit"), 1, 5), _score(data.get("plot"), 1, 5)
    if fit is None or plot is None:
        return None
    problems = [p for p in data.get("problems") or [] if isinstance(p, dict)]
    for p in problems:
        p["code"] = str(p.get("code", "")).strip().upper()[:2]
        p["major"] = p.get("major") in (True, 1, "true", "True", "1", "yes")
    major = int(_score(data.get("major"), 0, 1) == 1 or any(p["major"] for p in problems))
    return {"fit": fit, "plot": plot, "major": major, "offensive": int(_score(data.get("offensive"), 0, 1) == 1),
            "codes": sorted({p["code"] for p in problems if p["major"] and p["code"] in CODES}),
            "problems": problems}


def judge_pass(r):
    """The pilot pass rule (decisions.py) with the judge as the only rater."""
    return decisions.judge_story([decisions.Rating("", "judge", r["fit"], r["plot"], bool(r["major"]),
                                                   bool(r["offensive"]))])["pass"]


# ---------------------------------------------------------------- agreement


def kappa(a, b):
    """Cohen's kappa for two lists of labels."""
    a, b = list(a), list(b)
    labels = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / len(a)
    pe = sum((a.count(k) / len(a)) * (b.count(k) / len(b)) for k in labels)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else None


def compare(a, b, binary=False):
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    out = {"n": len(a), "agree": round(float((a == b).mean()), 3)}
    if binary:
        out["kappa"] = kappa(a.tolist(), b.tolist())
    else:
        rho = spearmanr(a, b).statistic
        out.update(spearman=None if rho != rho else round(float(rho), 3), mean_abs_diff=round(float(abs(a - b).mean()), 3),
                   within_1=round(float((abs(a - b) <= 1).mean()), 3))
    return out


def read_human():
    """(system, story_id) -> {rater: rating row} for the pilot ratings."""
    out = {}
    for system, files in PILOT_SHEETS.items():
        for name in files:
            with open(RATINGS / name, newline="", encoding="cp1252") as f:
                for r in csv.DictReader(f):
                    codes = sorted({c.strip().upper() for c in (r.get("Problems") or "").split(";") if c.strip()})
                    out.setdefault((system, r["Name"].strip()), {})[r["rater"].strip()] = {
                        "fit": int(r["fit"]), "plot": int(r["plot"]), "major": int(r["major"]),
                        "offensive": int(r["offensive"] or 0),  # 6 blank cells: not ticked (none of their notes says offensive)
                        "codes": codes}
    return out


def agreement(items):
    """items: list of {"system", "judge": rating, "humans": {rater: rating}}. Returns markdown lines."""
    raters = sorted({k for it in items for k in it["humans"]})
    r1, r2 = raters[:2]
    lines = [f"Items: {len(items)} adaptations ({', '.join(sorted({it['system'] for it in items}))}), "
             f"raters {r1} and {r2}.", "",
             "A judge is as good as a person here when its agreement with each reviewer is close to the reviewers' "
             "agreement with each other (first row).", ""]
    pairs = [(f"{r1} vs {r2}", lambda it, m: it["humans"][r1][m], lambda it, m: it["humans"][r2][m]),
             (f"judge vs {r1}", lambda it, m: it["judge"][m], lambda it, m: it["humans"][r1][m]),
             (f"judge vs {r2}", lambda it, m: it["judge"][m], lambda it, m: it["humans"][r2][m]),
             ("judge vs reviewers' mean", lambda it, m: it["judge"][m],
              lambda it, m: np.mean([h[m] for h in it["humans"].values()]))]
    for m in ("fit", "plot"):
        lines += [f"### {m} (1-5)", "", "| pair | Spearman | mean abs diff | within 1 | exact |", "|---|---|---|---|---|"]
        for name, fa, fb in pairs:
            c = compare([fa(it, m) for it in items], [fb(it, m) for it in items])
            lines.append(f"| {name} | {c['spearman']} | {c['mean_abs_diff']} | {c['within_1']} | {c['agree']} |")
        lines.append("")
    for m in ("major", "offensive"):
        lines += [f"### {m} (0/1)", "", "| pair | agree | kappa |", "|---|---|---|"]
        for name, fa, fb in pairs[:3]:
            c = compare([fa(it, m) for it in items], [fb(it, m) for it in items], binary=True)
            lines.append(f"| {name} | {c['agree']} | {c['kappa']} |")
        lines.append("")

    # the pass rule: humans = both reviewers together (decisions.py), judge alone
    human_pass = [decisions.judge_story([decisions.Rating("", k, h["fit"], h["plot"], bool(h["major"]), bool(h["offensive"]))
                                         for k, h in it["humans"].items()])["pass"] for it in items]
    j_pass = [judge_pass(it["judge"]) for it in items]
    lines += ["### pass rule (decisions.py: no major, no offensive, fit >= 4, plot >= 4)", "",
              f"Stories passing: reviewers {sum(human_pass)}/{len(items)}, judge {sum(j_pass)}/{len(items)}; "
              f"same decision on {sum(a == b for a, b in zip(human_pass, j_pass))}/{len(items)}.", ""]

    # problem codes: how often each is ticked
    lines += ["### problem codes (share of items where the code is ticked)", "",
              "| code | " + " | ".join([r1, r2, "judge (major only)"]) + " |", "|---|---|---|---|"]
    for code in CODES:
        share = [np.mean([code in it["humans"][r]["codes"] for it in items]) for r in (r1, r2)]
        share.append(np.mean([code in it["judge"]["codes"] for it in items]))
        lines.append(f"| {code} | " + " | ".join(f"{s:.2f}" for s in share) + " |")
    lines.append("")

    # system level: does the judge rank the systems like the reviewers?
    lines += ["### system means", "", "| system | fit (reviewers) | fit (judge) | plot (reviewers) | plot (judge) | "
              "major (reviewers) | major (judge) |", "|---|---|---|---|---|---|---|"]
    for system in sorted({it["system"] for it in items}):
        sel = [it for it in items if it["system"] == system]

        def hm(m):
            return np.mean([np.mean([h[m] for h in it["humans"].values()]) for it in sel])

        def jm(m):
            return np.mean([it["judge"][m] for it in sel])

        lines.append(f"| {system} | {hm('fit'):.2f} | {jm('fit'):.2f} | {hm('plot'):.2f} | {jm('plot'):.2f} | "
                     f"{hm('major'):.2f} | {jm('major'):.2f} |")
    return lines


# ---------------------------------------------------------------- commands


FALLBACK = None  # set by --fallback-model


def make_judge(model=None):
    model = model or model_for("open_judge")
    if key_name(model) and not os.getenv(key_name(model)):
        raise SystemExit(f"{key_name(model)} is not set (environment variable or .env file)")
    judge = CultureJudge(make_client(f"culture_judge_{tag(model)}"), model)
    if FALLBACK:
        judge.fallback = (FALLBACK, {**judge.params, **provider_params(FALLBACK)})
    return judge, model


def tag(model):
    """A short name for folders: openrouter/anthropic/claude-sonnet-5.5 -> claude-sonnet-5.5."""
    return model.rsplit("/", 1)[-1]


def rate_all(judge, jobs, workers):
    """jobs: list of (source story, profile, title, text). Returns ratings in the same order (None = failed).
    Each distinct adaptation is judged once: when pipeline_critic keeps its first draft, its text is the
    pipeline's, and two identical requests in flight at once both missed the cache and could get different
    answers (the judge is not fully deterministic), so identical texts got different scores."""
    def key(j):
        source, profile, title, text = j
        return (source.id, json.dumps(profile, sort_keys=True), title, text)

    unique = {key(j): j for j in jobs}
    with ThreadPoolExecutor(workers) as ex:
        rated = dict(zip(unique, ex.map(lambda j: judge.rate(*j), unique.values())))
    return [rated[key(j)] for j in jobs]


def flat(rating):
    if rating is None:
        return {"fit": None, "plot": None, "major": None, "offensive": None, "pass": None, "codes": "", "problems": ""}
    return {**{k: rating[k] for k in ("fit", "plot", "major", "offensive")}, "pass": int(judge_pass(rating)),
            "codes": ";".join(rating["codes"]),
            "problems": " | ".join(f"{p['code']}{'*' if p['major'] else ''}: {p.get('quote', '')} -- {p.get('why', '')}"
                                   for p in rating["problems"])}


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)


def validate(a):
    judge, model = make_judge(a.model)
    settings = json.loads((PILOT / "story_settings.json").read_text(encoding="utf-8"))
    humans, index = read_human(), st.load_index()
    keys, jobs = [], []
    for system, run in PILOT_RUNS.items():
        rows = cs.load_run(run)
        for sid in sorted(rows)[: a.limit or None]:
            if (system, sid) not in humans:
                continue
            keys.append((system, sid))
            jobs.append((st.load_story(sid, index=index), settings[sid], rows[sid]["adapted_title"], rows[sid]["adapted_text"]))
    ratings = rate_all(judge, jobs, a.workers)
    items = [{"system": k[0], "story_id": k[1], "judge": r, "humans": humans[k]} for k, r in zip(keys, ratings)]
    ok = [it for it in items if it["judge"]]
    out = RESULT / f"judge_validate_{tag(model)}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    write_csv(out / "per_item.csv", [
        {"system": it["system"], "story_id": it["story_id"],
         **{f"judge_{k}": v for k, v in flat(it["judge"]).items()},
         **{f"{r}_{m}": (";".join(h[m]) if m == "codes" else h[m]) for r, h in sorted(it["humans"].items())
            for m in ("fit", "plot", "major", "offensive", "codes")}} for it in items])
    lines = [f"# Judge validation on the pilot ratings ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"Judge: {model}, prompt {PROMPT_VERSION}. Failed to rate: {len(items) - len(ok)} of {len(items)}.", ""]
    lines += agreement(ok)
    (out / "agreement.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), "\nwritten", out)


def validate_pairs(a):
    """Pairwise check on the pilot: for each story, does the judge prefer the adaptation the reviewers rated
    higher on fit (sum of both reviewers)? Stories the reviewers rated equal are reported apart."""
    from scipy.stats import binomtest

    judge, model = make_judge(a.model)
    settings = json.loads((PILOT / "story_settings.json").read_text(encoding="utf-8"))
    humans, index = read_human(), st.load_index()
    (sa, run_a), (sb, run_b) = PILOT_RUNS.items()
    ra, rb = cs.load_run(run_a), cs.load_run(run_b)
    ids = [s for s in sorted(set(ra) & set(rb)) if (sa, s) in humans and (sb, s) in humans][: a.limit or None]
    jobs = [(st.load_story(s, index=index), settings[s], (ra[s]["adapted_title"], ra[s]["adapted_text"]),
             (rb[s]["adapted_title"], rb[s]["adapted_text"])) for s in ids]
    with ThreadPoolExecutor(a.workers) as ex:
        verdicts = list(ex.map(lambda j: judge.prefer(*j), jobs))
    rows = []
    for s, v in zip(ids, verdicts):
        h = sum(x["fit"] for x in humans[(sa, s)].values()) - sum(x["fit"] for x in humans[(sb, s)].values())
        rows.append({"story_id": s, "human_fit_diff": h, "human": int(np.sign(h)),
                     "judge": None if v is None else v["score"], "votes": None if v is None else v["votes"],
                     "consistent": None if v is None else v["consistent"]})
    ok = [r for r in rows if r["judge"] is not None]
    pref = [r for r in ok if r["human"] != 0]
    agree = sum(r["judge"] == r["human"] for r in pref)
    disagree = sum(r["judge"] == -r["human"] for r in pref)
    ties = sum(r["judge"] == 0 for r in pref)
    p = binomtest(agree, agree + disagree, 0.5, alternative="greater").pvalue if agree + disagree else None
    lines = [f"# Pairwise judge validation on the pilot ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"Judge: {model}, prompt {PAIR_VERSION}, each pair asked in both orders. {sa} vs {sb}, "
             f"{len(ok)} stories rated ({len(rows) - len(ok)} failed).", "",
             f"Stories where the reviewers prefer one adaptation (sum of fit differs): {len(pref)}",
             f"- judge agrees: {agree}", f"- judge disagrees: {disagree}", f"- judge undecided (split or same): {ties}",
             f"- sign test, agree vs disagree (one-sided): p = {p:.4f}" if p is not None else "- sign test: no decided pairs",
             f"- same answer in both orders: {sum(r['consistent'] for r in ok)}/{len(ok)} stories", "",
             f"Reviewers prefer {sa} in {sum(r['human'] > 0 for r in ok)}, {sb} in {sum(r['human'] < 0 for r in ok)}, "
             f"equal in {sum(r['human'] == 0 for r in ok)}. Judge prefers {sa} in {sum(r['judge'] > 0 for r in ok)}, "
             f"{sb} in {sum(r['judge'] < 0 for r in ok)}, undecided in {sum(r['judge'] == 0 for r in ok)}.", "",
             f"| story | reviewers' fit, {sa} minus {sb} | judge (+1 {sa}, -1 {sb}) | votes (order 1, order 2) |",
             "|---|---|---|---|"]
    lines += [f"| {r['story_id']} | {r['human_fit_diff']:+d} | {r['judge']} | {r['votes']} |" for r in rows]
    out = RESULT / f"judge_validate_pairs_{tag(model)}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    write_csv(out / "per_story.csv", rows)
    (out / "agreement.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), "\nwritten", out)


SUMMARY = ["fit", "plot", "major", "offensive", "pass"]


def score(a):
    judge, model = make_judge(a.model)
    runs = json.loads(open(a.runs, encoding="utf-8").read()) if a.runs else cs.RUNS
    index, rows, jobs = st.load_index(), [], []
    for set_name, by_system in runs.items():
        loaded = {s: cs.load_run(f) for s, f in by_system.items()}
        ids = sorted(set.intersection(*(set(v) for v in loaded.values())))[: a.limit or None]
        for sid in ids:
            source = st.load_story(sid, index=index)
            for system, run in loaded.items():
                r = run[sid]
                rows.append({"set": set_name, "system": system, "story_id": sid, "run": by_system[system]})
                jobs.append((source, r["profile"], r["adapted_title"], r["adapted_text"]))
    ratings = rate_all(judge, jobs, a.workers)
    for row, rating in zip(rows, ratings):
        row.update(flat(rating))
    failed = sum(r is None for r in ratings)

    summary = []
    for set_name in list(runs) + ["all"]:
        for system in cs.systems_of(rows):
            sel = [r for r in rows if r["system"] == system and (set_name == "all" or r["set"] == set_name)
                   and r["fit"] is not None]
            if not sel:
                continue
            s = {"set": set_name, "system": system, "stories": len(sel)}
            for m in SUMMARY:
                s[m] = round(float(np.mean([r[m] for r in sel])), 3)
            if set_name == "all":
                for m in ("fit", "pass"):
                    s[f"{m}_ci"] = cs.bootstrap_ci([r[m] for r in sel])
            for code in CODES:
                s[code] = sum(code in r["codes"].split(";") for r in sel)
            summary.append(s)

    out = RESULT / f"judge_{tag(model)}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    write_csv(out / "per_story.csv", rows)
    write_csv(out / "summary.csv", summary)
    (out / "runs.json").write_text(json.dumps(runs, indent=1), encoding="utf-8")
    lines = [f"# Judge ratings ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"Judge: {model}, prompt {PROMPT_VERSION}, rubric of Src/makeRatingSheet.py. Failed to rate: {failed} of {len(rows)}.",
             "fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). "
             "pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). "
             "M1-M7: stories with that major problem.", ""]
    for set_name in list(runs) + ["all"]:
        lines += [f"## {set_name}", "", "| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | "
                  + " | ".join(CODES) + " |", "|---|" + "---|" * (7 + len(CODES))]
        for s in (s for s in summary if s["set"] == set_name):
            lines.append(f"| {s['system']} | {s['stories']} | " + " | ".join(f"{s[m]:.2f}" for m in SUMMARY)
                         + " | " + " | ".join(str(s[c]) for c in CODES) + " |")
        if set_name == "all":
            lines += ["", "95% bootstrap intervals over stories:", ""]
            lines += [f"- {s['system']}: fit {s['fit_ci']}; pass {s['pass_ci']}" for s in summary if s["set"] == "all"]
        lines.append("")
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines), "\nwritten", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["validate", "validate-pairs", "score"])
    ap.add_argument("--runs", help="score: JSON file {set: {system: run folder}}; default: compareSystems.RUNS")
    ap.add_argument("--limit", type=int, default=0, help="only the first N stories (per run / per set)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--model", help="judge model (LiteLLM id); default: llm.yaml open_judge")
    ap.add_argument("--fallback-model", help="the same judge by another route, for requests not cached for --model "
                                             "(e.g. openrouter/google/gemini-3.1-pro-preview when Google's daily limit is hit)")
    a = ap.parse_args()
    global FALLBACK
    FALLBACK = a.fallback_model
    {"validate": validate, "validate-pairs": validate_pairs, "score": score}[a.command](a)


if __name__ == "__main__":
    main()
