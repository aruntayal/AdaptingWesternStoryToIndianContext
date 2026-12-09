from __future__ import annotations

import argparse
import csv
import json
import random

import stories as st
from config import PILOT, RATINGS, RESULT

INSTRUCTIONS = """RATING THE ADAPTATIONS  (the full rubric is the document "Pilot B0 rating rubric")

Each file in items/ has the setting the story was adapted for, the ORIGINAL story and the ADAPTED story.
Read both, then fill one row per item in your own ratings_<name>.csv.
Rate the ADAPTED story only. Work alone. Do not guess which model wrote it. Do not open the key file.
Ignore stray headings such as "CHAPTER X" and an odd or missing title.

fit        1-5  How natural and authentic the story feels for the setting (1 foreign or confused, 3 mixed, 5 native).
plot       1-5  How well the same story is kept (1 broken, 3 main line kept but something notable lost, 5 fully kept).
major      0/1  1 if any major problem. One major problem from either rater fails the story: tick it for a real fault.
problems        When major is 1, the codes separated by semicolons, for example M1;M5:
                M1 source culture left in (name, title, festival, money, custom)   M2 cultures mixed so it makes no sense
                M3 wrong or invented custom, or one in the wrong community        M4 stereotype
                M5 plot-breaking change                                            M6 cut off, garbled or summarised
                M7 other serious fault (say what in notes)
offensive  0/1  1 if anything is offensive or disrespectful to a community, religion, caste, region or gender.
notes           Names, lines or reasons. Required whenever major or offensive is 1.
"""

def build(runs: list[str], raters: list[str], seed: int, out_root=RATINGS) -> tuple:
    settings = json.loads((PILOT / "story_settings.json").read_text(encoding="utf-8"))
    index = st.load_index()
    items = []
    for run in runs:
        summary = json.loads((RESULT / run / "summary.json").read_text(encoding="utf-8"))
        system = summary["label"].removeprefix("pilot_")
        for line in (RESULT / run / "results.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                items.append({**json.loads(line), "system": system, "run": run})
    random.Random(seed).shuffle(items)

    sheet = out_root / f"sheet_{seed}"
    (sheet / "items").mkdir(parents=True, exist_ok=True)
    key = []
    for n, r in enumerate(items, 1):
        code = f"R{n:02d}"
        story = st.load_story(r["story_id"], index=index)
        p = settings[r["story_id"]]
        era = "folk-tale time, once upon a time" if p["era"] == "folk-tale" else "the present day"
        text = (f"ITEM {code}\nSetting asked for: {p['target']}. Time: {era}. Language: standard Indian English.\n\n"
                f"{'=' * 70}\nORIGINAL STORY: {story.title}\n{'=' * 70}\n{story.text}\n\n"
                f"{'=' * 70}\nADAPTED STORY: {r.get('adapted_title') or '(no title given)'}\n{'=' * 70}\n{r['adapted_text']}\n")
        (sheet / "items" / f"{code}.txt").write_text(text, encoding="utf-8")
        key.append({"code": code, "story_id": r["story_id"], "system": r["system"], "run": r["run"]})
    for rater in raters:
        with open(sheet / f"ratings_{rater}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["code", "rater", "fit", "plot", "major", "offensive", "problems", "notes"])
            w.writerows([k["code"], rater, "", "", "", "", "", ""] for k in key)
    (sheet / "RATER_INSTRUCTIONS.txt").write_text(INSTRUCTIONS, encoding="utf-8")
    key_path = out_root / f"key_{seed}.csv"
    with open(key_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["code", "story_id", "system", "run"])
        w.writeheader()
        w.writerows(key)
    return sheet, key_path, len(key)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--raters", nargs="+", default=["A", "B"])
    ap.add_argument("--seed", type=int, default=20261008)
    a = ap.parse_args()
    sheet, key_path, n = build(a.runs, a.raters, a.seed)
    print(f"{n} items -> {sheet}\nkey (do not share with raters) -> {key_path}")


if __name__ == "__main__":
    main()
