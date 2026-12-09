import argparse
import csv
import json
import random
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent
VERDICTS = ["real", "not an error", "unsure"]


def paragraph_around(text, quote):
    """The paragraph that holds the quote (or its first 40 characters); empty if not found."""
    for para in text.split("\n\n"):
        if quote[:40] in para:
            return para.strip()
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("judge_dir")
    ap.add_argument("--per-system", type=int, default=4)
    ap.add_argument("--seed", type=int, default=20261113)
    a = ap.parse_args()
    judge_dir = Path(a.judge_dir)
    rows = []
    for line in open(judge_dir / "judgments.jsonl", encoding="utf-8"):
        rows.append(json.loads(line))
    rng = random.Random(a.seed)

    runs = []
    systems = []
    for r in rows:
        if r["run"] not in runs:
            runs.append(r["run"])
        if r["system"] not in systems:
            systems.append(r["system"])
    systems.sort()
    texts = {}
    for run in runs:
        for line in open(ROOT / "Result" / run / "results.jsonl", encoding="utf-8"):
            x = json.loads(line)
            texts[(run, x["story_id"])] = x["adapted_text"]

    picked = []
    for system in systems:
        errors = []
        for r in rows:
            if r["system"] == system:
                for e in r["errors"]:
                    errors.append((r, e))
        picked.extend(rng.sample(errors, min(a.per_system, len(errors))))
    rng.shuffle(picked)

    wb = Workbook()
    ws = wb.active
    ws.title = "check"
    head = ["id", "story", "error type", "severity", "quote", "judge's reason", "paragraph in the adaptation", "verdict", "note"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True)
    key = []
    n = 0
    for r, e in picked:
        n += 1
        cid = f"J{n:02d}"
        ws.append([cid, r["story_id"], e.get("type", ""), e.get("severity", ""), e.get("quote", ""), e.get("why", ""),
                   paragraph_around(texts.get((r["run"], r["story_id"]), ""), e.get("quote", "")), "", ""])
        key.append({"id": cid, "run": r["run"], "system": r["system"], "story_id": r["story_id"],
                    "type": e.get("type", ""), "severity": e.get("severity", "")})
    dv = DataValidation(type="list", formula1='"' + ",".join(VERDICTS) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"H2:H{len(picked) + 1}")
    for col, width in zip("ABCDEFGHI", [6, 26, 18, 9, 45, 50, 80, 14, 30]):
        ws.column_dimensions[col].width = width
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    help_ws = wb.create_sheet("how to mark")
    for line in ["Read the quote and the paragraph. Is the judge's reason right?",
                 "real = it is a real mistake for a Hindi-belt Indian story (wrong custom, wrong word, out of place, leftover Western item, plot error).",
                 "not an error = the quote is fine, or the reason is factually wrong.",
                 "unsure = you would need to look it up. Severity does not matter here, only whether it is a mistake.",
                 "Do not look up which system wrote the story."]:
        help_ws.append([line])
    help_ws.column_dimensions["A"].width = 120

    stamp = datetime.now().strftime("%Y%m%d")
    out = ROOT / "Data" / "Ratings" / f"judge_check_{stamp}.xlsx"
    wb.save(out)
    with open(ROOT / "Data" / "Ratings" / f"judge_check_key_{stamp}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(key[0]))
        w.writeheader()
        w.writerows(key)
    print(f"{len(picked)} rows written to {out} (key: judge_check_key_{stamp}.csv)")


if __name__ == "__main__":
    main()
