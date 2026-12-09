import argparse
import csv
import json
import random
import re
import string

from docx import Document
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

import stories as st
from config import RATINGS, RESULT

RUBRIC = [
    ("fit", "1-5", "How natural and authentic the story feels for the setting. 1 = foreign or confused, 3 = mixed, 5 = native."),
    ("plot", "1-5", "How well the same story is kept. 1 = broken, 3 = main line kept but something notable lost, 5 = fully kept."),
    ("major", "0 or 1", "1 if there is any major problem. Tick it only for a real fault."),
    ("problems", "M1-M7", "Only when major is 1, separated by semicolons, e.g. M1;M5. "
                          "M1 source culture left in (name, title, festival, money, custom); M2 cultures mixed so it makes no sense; "
                          "M3 wrong or invented custom, or one in the wrong community; M4 stereotype; M5 plot-breaking change; "
                          "M6 cut off, garbled or summarised; M7 other serious fault (say what in notes)."),
    ("offensive", "0 or 1", "1 if anything is offensive or disrespectful to a community, religion, caste, region or gender."),
    ("notes", "text", "Names, lines or reasons. Required whenever major or offensive is 1."),
]
GUIDE = ("Read the ORIGINAL story once, then each VERSION. Rate each version on its own, not against the others. "
         "The versions are in a different, random order for every story: do not try to guess which system wrote which. "
         "Work alone. Ignore an odd or missing title. Save the Excel file as it is (do not rename columns).")


def load_runs(runs):
    by_story = {}
    for run in runs:
        for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
            r = json.loads(line)
            by_story.setdefault(r["story_id"], []).append({**r, "run": run})
    return by_story


def assign(story_ids, raters, overlap, rng):
    ids = sorted(story_ids)
    rng.shuffle(ids)
    shared, rest = ids[:overlap], ids[overlap:]
    return {r: shared + rest[i::len(raters)] for i, r in enumerate(raters)}


def story_doc(path, code, story, versions, profile):
    era = "folk-tale time, once upon a time" if profile["era"] == "folk-tale" else "the present day"
    doc = Document()
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading(f"Story {code}", level=1)
    doc.add_paragraph(f"Setting asked for: {profile['target']}. Time: {era}. Language: standard Indian English.")
    doc.add_heading(f"ORIGINAL: {story.title}", level=2)
    for para in re.split(r"\n\s*\n", story.text):
        doc.add_paragraph(" ".join(para.split()))
    for letter, v in versions:
        doc.add_page_break()
        doc.add_heading(f"VERSION {letter}: {v.get('adapted_title') or '(no title given)'}", level=2)
        for para in re.split(r"\n\s*\n", v["adapted_text"]):
            if para.strip():
                doc.add_paragraph(para.strip())
    doc.save(path)


def rating_book(path, rater, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = "Ratings"
    head = ["code", "story", "version", "rater"] + [c for c, _, _ in RUBRIC]
    ws.append(head)
    for r in rows:
        ws.append([r["code"], r["story_file"], r["letter"], rater] + [""] * len(RUBRIC))
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDEBF7")
    for col, width in zip("ABCDEFGHIJ", [10, 34, 8, 12, 6, 6, 7, 14, 10, 60]):
        ws.column_dimensions[col].width = width
    n = len(rows) + 1
    for rng_, rule in [("E", "1,2,3,4,5"), ("F", "1,2,3,4,5"), ("G", "0,1"), ("I", "0,1")]:
        dv = DataValidation(type="list", formula1=f'"{rule}"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{rng_}2:{rng_}{n}")
    ws.freeze_panes = "E2"
    info = wb.create_sheet("Instructions")
    info.append(["How to rate"])
    info.append([GUIDE])
    info.append([])
    info.append(["Column", "Values", "What to enter"])
    for row in RUBRIC:
        info.append(list(row))
    info.column_dimensions["A"].width, info.column_dimensions["B"].width, info.column_dimensions["C"].width = 12, 10, 110
    for row in info.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    info["A1"].font = info["A4"].font = info["B4"].font = info["C4"].font = Font(bold=True)
    wb.save(path)


GROUP_OF = {"grimm": "fairy_tale", "andersen": "fairy_tale", "o_henry": "american", "twain": "american",
            "saki": "british_nz", "mansfield": "british_nz", "lawson": "village", "scott": "village"}


def pick_stories(story_ids, n, rng):
    """n stories, at least 2 from every story group (by collection), the rest at random; seeded."""
    group = {s: next((g for k, g in GROUP_OF.items() if s.startswith(k)), "other") for s in story_ids}
    picked = []
    for g in sorted(set(group.values())):
        members = sorted(s for s in story_ids if group[s] == g)
        picked += rng.sample(members, min(2, len(members)))
    rest = sorted(set(story_ids) - set(picked))
    return set(picked + rng.sample(rest, max(0, n - len(picked))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--raters", nargs="+", default=["reviewer_1", "reviewer_2"])
    ap.add_argument("--overlap", type=int, default=4, help="stories every rater gets, for agreement")
    ap.add_argument("--seed", type=int, default=20261112)
    ap.add_argument("--stories", type=int, default=0, help="rate only N stories (at least 2 per group, seeded); 0 = all")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    by_story = load_runs(a.runs)
    missing = {s: len(v) for s, v in by_story.items() if len(v) != len(a.runs)}
    if missing:
        raise SystemExit(f"Some stories are not in every run: {missing}")
    if a.stories:
        keep = pick_stories(sorted(by_story), a.stories, rng)
        by_story = {s: v for s, v in by_story.items() if s in keep}
    plan = assign(by_story, a.raters, a.overlap, rng)
    index = st.load_index()
    out = RATINGS / f"test_{a.seed}"
    key, numbers = [], {s: f"S{i:02d}" for i, s in enumerate(sorted(by_story), 1)}
    letters_of = {}
    for sid, versions in sorted(by_story.items()):
        order = versions[:]
        rng.shuffle(order)
        letters_of[sid] = list(zip(string.ascii_uppercase, order))
        for letter, v in letters_of[sid]:
            key.append({"code": f"{numbers[sid]}-{letter}", "story_id": sid, "system": v["system"], "run": v["run"]})
    for rater, sids in plan.items():
        folder = out / rater
        folder.mkdir(parents=True, exist_ok=True)
        rows = []
        for sid in sorted(sids, key=lambda s: numbers[s]):
            story = st.load_story(sid, index=index)
            name = f"{numbers[sid]}_{re.sub(r'[^A-Za-z0-9]+', '_', story.title).strip('_')[:40]}.docx"
            story_doc(folder / name, numbers[sid], story, letters_of[sid], letters_of[sid][0][1]["profile"])
            rows += [{"code": f"{numbers[sid]}-{l}", "story_file": name, "letter": l} for l, _ in letters_of[sid]]
        rating_book(folder / f"ratings_{rater}.xlsx", rater, rows)
        print(f"{rater}: {len(sids)} stories, {len(rows)} ratings -> {folder}")
    key_path = RATINGS / f"key_test_{a.seed}.csv"
    with open(key_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["code", "story_id", "system", "run"])
        w.writeheader()
        w.writerows(key)
    shared = sorted(set.intersection(*map(set, plan.values())))
    print(f"shared by all raters: {[numbers[s] for s in shared]}\nkey (do not share with raters) -> {key_path}")


if __name__ == "__main__":
    main()
