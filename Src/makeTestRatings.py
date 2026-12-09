import argparse
import csv
import json
import random

import numpy as np
from scipy.stats import spearmanr

import cultureJudge as cj
import decisions
import stories as st
from config import DATA, RATINGS, RESULT

SEED = 20261112
N_STORIES = 10
RATERS = ["reviewer_1", "reviewer_2"]
RUNS = {"zero_shot": "zero_shot_qwen_test_20261104-1218",
        "few_shot_rules": "few_shot_rules_qwen_test_20261104-1301",
        "hybrid": "hybrid_qwen_test_20261112-0808",
        "pipeline_critic_fix": "pipeline_critic_qwen_w3_test_20261112-0402"}
JUDGE = "judge_claude-sonnet-5.5_20261112-0827"
FIELDS = ["code", "rater", "fit", "plot", "major", "offensive", "problems", "rank", "notes"]

INSTRUCTIONS = """RATING THE ADAPTATIONS (Test round, {n} stories)

Each file in stories/ has the setting the story was adapted for, the ORIGINAL story, and then {k} ADAPTED
versions ({letters}). They come from different methods, in a random order. Nothing tells you which is which:
please do not try to guess, and do not open the key file.

For each story:
  1. Read the original once.
  2. Read each version and rate it ON ITS OWN, as you did in the pilot (fill one row per version in your
     ratings_<name>.csv; the code is the story and the version, e.g. S03-B).
  3. Then rank the versions of that story: 1 = best. Ties are allowed (e.g. 1, 1, 3, 4).
Work alone. Ignore stray headings such as "CHAPTER X" and an odd or missing title.

fit        1-5  How natural and authentic the story feels for the setting (1 foreign or confused, 3 mixed, 5 native).
plot       1-5  How well the same story is kept (1 broken, 3 main line kept but something notable lost, 5 fully kept).
major      0/1  1 if any major problem. One major problem from either rater fails the story: tick it for a real fault.
problems        When major is 1, the codes separated by semicolons, for example M1;M5:
                M1 source culture left in (name, title, festival, money, custom)   M2 cultures mixed so it makes no sense
                M3 wrong or invented custom, or one in the wrong community        M4 stereotype
                M5 plot-breaking change                                            M6 cut off, garbled or summarised
                M7 other serious fault (say what in notes)
offensive  0/1  1 if anything is offensive or disrespectful to a community, religion, caste, region or gender.
rank       1-{k} Rank among the versions of the same story (1 = best).
notes           Names, lines or reasons. Required whenever major or offensive is 1. Short is fine.
"""


def load_run(folder):
    with open(RESULT / folder / "results.jsonl", encoding="utf-8") as f:
        return {r["story_id"]: r for r in map(json.loads, f)}


def pick_stories(seed=SEED, n=N_STORIES):
    """2 Test stories per group, then the rest at random, all with one seed. Returns story ids in a fixed order."""
    test = json.loads((DATA / "Test" / "test_ids_frozen_2026-10-24.json").read_text(encoding="utf-8"))["test"]
    with open(DATA / "Test" / "test_selection.csv", newline="", encoding="utf-8") as f:
        group = {r["story_id"]: r["group"] for r in csv.DictReader(f)}
    rng = random.Random(seed)
    picked = []
    for g in sorted({group[s] for s in test}):
        picked += rng.sample(sorted(s for s in test if group[s] == g), 2)
    rest = sorted(set(test) - set(picked))
    picked += rng.sample(rest, n - len(picked))
    rng.shuffle(picked)
    return picked, {s: group[s] for s in picked}


def make(a):
    runs = {s: load_run(f) for s, f in RUNS.items()}
    ids, groups = pick_stories(a.seed, a.n)
    rng = random.Random(a.seed + 1)
    sheet = RATINGS / f"test_sheet_{a.seed}"
    if sheet.exists():
        raise SystemExit(f"{sheet} exists already: sheets may have been handed out. Delete it or use another --seed.")
    (sheet / "stories").mkdir(parents=True)
    index, key, letters = st.load_index(), [], "ABCDEFGH"
    for n, sid in enumerate(ids, 1):
        story = st.load_story(sid, index=index)
        systems = list(RUNS)
        rng.shuffle(systems)
        profile = runs[systems[0]][sid]["profile"]
        era = "folk-tale time, once upon a time" if profile["era"] == "folk-tale" else "the present day"
        line = "=" * 70
        parts = [f"STORY S{n:02d}\nSetting asked for: {profile['target']}. Time: {era}. "
                 f"Language: standard Indian English.\n\n{line}\nORIGINAL STORY: {story.title}\n{line}\n{story.text}\n"]
        for letter, system in zip(letters, systems):
            r = runs[system][sid]
            code = f"S{n:02d}-{letter}"
            parts.append(f"\n{line}\nVERSION {letter} (code {code}): {r.get('adapted_title') or '(no title given)'}\n"
                         f"{line}\n{r['adapted_text']}\n")
            key.append({"code": code, "story": f"S{n:02d}", "story_id": sid, "group": groups[sid],
                        "system": system, "run": RUNS[system]})
        (sheet / "stories" / f"S{n:02d}.txt").write_text("".join(parts), encoding="utf-8")
    for rater in a.raters:
        with open(sheet / f"ratings_{rater}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(FIELDS)
            w.writerows([k["code"], rater] + [""] * (len(FIELDS) - 2) for k in key)
    (sheet / "RATER_INSTRUCTIONS.txt").write_text(INSTRUCTIONS.format(n=len(ids), k=len(RUNS), letters=", ".join(letters[:len(RUNS)])), encoding="utf-8")
    key_path = RATINGS / f"test_key_{a.seed}.csv"
    with open(key_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(key[0]))
        w.writeheader()
        w.writerows(key)
    words = sum(len(st.load_story(s, index=index).text.split()) for s in ids)
    print(f"{len(ids)} stories x {len(RUNS)} versions = {len(key)} rows per rater -> {sheet}\n"
          f"key (do not share with raters) -> {key_path}\nreading per rater: about {words:,} words of originals "
          f"+ {words * len(RUNS):,} of adaptations")


# ---------------------------------------------------------------- collect


def read_sheet(path):
    """Rows of one filled sheet; stops with a message on an empty or out-of-range value."""
    out, errors = [], []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for n, r in enumerate(csv.DictReader(f), start=2):
            try:
                row = {"code": r["code"].strip(), "rater": r["rater"].strip(),
                       "fit": int(r["fit"]), "plot": int(r["plot"]), "major": int(r["major"] or 0),
                       "offensive": int(r["offensive"] or 0), "rank": int(r["rank"]),
                       "codes": sorted({c.strip().upper() for c in (r.get("problems") or "").split(";") if c.strip()}),
                       "notes": (r.get("notes") or "").strip()}
            except (TypeError, ValueError):
                errors.append(f"{path.name} line {n}: fit, plot and rank must be filled with numbers")
                continue
            if not (1 <= row["fit"] <= 5 and 1 <= row["plot"] <= 5 and row["major"] in (0, 1) and row["offensive"] in (0, 1)):
                errors.append(f"{path.name} line {n}: a value is out of range")
            out.append(row)
    return out, errors


def collect(a):
    sheet = RATINGS / f"test_sheet_{a.seed}"
    with open(RATINGS / f"test_key_{a.seed}.csv", newline="", encoding="utf-8") as f:
        key = {r["code"]: r for r in csv.DictReader(f)}
    rows, errors = [], []
    for p in sorted(sheet.glob("ratings_*.csv")):
        r, e = read_sheet(p)
        rows += r
        errors += e
    if errors:
        raise SystemExit("Fix these first:\n" + "\n".join(errors))
    for r in rows:
        r.update({k: key[r["code"]][k] for k in ("story", "story_id", "group", "system")})
    raters = sorted({r["rater"] for r in rows})
    with open(RATINGS / f"test_ratings_{a.seed}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["code", "story", "story_id", "group", "system", "rater", "fit", "plot",
                                          "major", "offensive", "codes", "rank", "notes"])
        w.writeheader()
        w.writerows({**r, "codes": ";".join(r["codes"])} for r in rows)

    by_item = {}
    for r in rows:
        by_item.setdefault(r["code"], {})[r["rater"]] = r
    lines = [f"# Test ratings ({len(by_item)} versions, raters: {', '.join(raters)})", "",
             "| system | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass (both raters) ↑ | mean rank ↓ |", "|---|---|---|---|---|---|---|"]
    for system in RUNS:
        items = [v for c, v in by_item.items() if key[c]["system"] == system]
        allr = [x for v in items for x in v.values()]
        passed = [decisions.judge_story([decisions.Rating(x["code"], x["rater"], x["fit"], x["plot"], bool(x["major"]),
                                                          bool(x["offensive"])) for x in v.values()])["pass"] for v in items]
        lines.append(f"| {system} | {np.mean([x['fit'] for x in allr]):.2f} | {np.mean([x['plot'] for x in allr]):.2f} | "
                     f"{np.mean([x['major'] for x in allr]):.2f} | {np.mean([x['offensive'] for x in allr]):.2f} | "
                     f"{sum(passed)}/{len(passed)} | {np.mean([x['rank'] for x in allr]):.2f} |")

    if len(raters) >= 2:
        r1, r2 = raters[:2]
        both = [v for v in by_item.values() if r1 in v and r2 in v]
        lines += ["", f"## Agreement between {r1} and {r2} ({len(both)} versions)", ""]
        for m in ("fit", "plot"):
            c = cj.compare([v[r1][m] for v in both], [v[r2][m] for v in both])
            lines.append(f"- {m}: Spearman {c['spearman']}, within 1 point {c['within_1']}")
        for m in ("major", "offensive"):
            c = cj.compare([v[r1][m] for v in both], [v[r2][m] for v in both], binary=True)
            lines.append(f"- {m}: agree {c['agree']}, kappa {c['kappa']}")

    jpath = RESULT / a.judge / "per_story.csv"
    if jpath.exists():
        with open(jpath, newline="", encoding="utf-8") as f:
            judge = {(r["system"], r["story_id"]): r for r in csv.DictReader(f) if r["set"] == "test" and r["fit"]}
        pairs = [(int(judge[(key[c]["system"], key[c]["story_id"])]["fit"]), np.mean([x["fit"] for x in v.values()]),
                  [v[r]["fit"] for r in raters[:2] if r in v], key[c]["system"])
                 for c, v in by_item.items() if (key[c]["system"], key[c]["story_id"]) in judge]
        lines += ["", f"## Judge ({a.judge}) against the raters, same {len(pairs)} versions", ""]
        rho = spearmanr([p[0] for p in pairs], [p[1] for p in pairs]).statistic
        lines.append(f"- fit, judge vs raters' mean: Spearman {rho:.3f}")
        for i, rater in enumerate(raters[:2]):
            xs = [(p[0], p[2][i]) for p in pairs if len(p[2]) > i]
            lines.append(f"- fit, judge vs {rater}: Spearman {spearmanr(*zip(*xs)).statistic:.3f}")
        lines.append("- system means, judge: " + ", ".join(
            f"{s} {np.mean([p[0] for p in pairs if p[3] == s]):.2f}" for s in RUNS if any(p[3] == s for p in pairs)))
    out = RATINGS / f"test_results_{a.seed}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), "\nwritten", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["make", "collect"])
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--n", type=int, default=N_STORIES)
    ap.add_argument("--raters", nargs="+", default=RATERS)
    ap.add_argument("--judge", default=JUDGE, help="collect: judge run folder in Result/ to compare with")
    a = ap.parse_args()
    make(a) if a.command == "make" else collect(a)


if __name__ == "__main__":
    main()
