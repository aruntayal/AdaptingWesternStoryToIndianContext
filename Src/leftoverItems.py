import csv
import json
import re
import sys
from datetime import datetime

from config import RESULT


def load(run):
    rows = {}
    for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
        r = json.loads(line)
        rows[r["story_id"]] = r
    return rows


def items_to_check(ref):
    """Per story: the (span, category) pairs of word items with foreignness 3."""
    items = {}
    for sid, r in ref.items():
        items[sid] = set()
        for i in r["trace"]["csi_items"]:
            if i["kind"] == "word" and i["foreignness"] == 3 and len(i["span"]) > 2:
                category = i["category"].replace("festival_rituals", "festivals_rituals")
                items[sid].add((i["span"].strip(), category))
    return items


def main():
    runs = sys.argv[1:]
    ref = load(runs[0])
    items = items_to_check(ref)
    table = []
    for run in runs:
        res = load(run)
        left = {}
        total = {}
        system = list(res.values())[0]["system"]
        for sid, r in res.items():
            text = r["adapted_title"] + "\n" + r["adapted_text"]
            for span, cat in items.get(sid, ()):
                hit = re.search(r"(?<!\w)" + re.escape(span) + r"(?!\w)", text, re.I) is not None
                for key in ("ALL", cat):
                    if key not in total:
                        total[key] = 0
                        left[key] = 0
                    total[key] += 1
                    if hit:
                        left[key] += 1
        row = {"system": system, "run": run}
        for k in sorted(total):
            row[k] = round(left[k] / total[k], 3)
        table.append(row)
    cats = []
    for k in table[0]:
        if k not in ("system", "run"):
            cats.append(k)
    counts = []
    for c in cats:
        if c == "ALL":
            continue
        n = 0
        for s in items.values():
            for _, k in s:
                if k == c:
                    n += 1
        counts.append(f"{c} {n}")
    print(f"{len(cats) - 1} categories; items per category: " + ", ".join(counts))
    header = "system".ljust(20)
    for c in cats:
        header += c[:11].rjust(12)
    print(header)
    for row in table:
        line = row["system"].ljust(20)
        for c in cats:
            line += f"{row.get(c, 0):12.0%}"
        print(line)
    out = RESULT / f"leftover_items_{datetime.now():%Y%m%d-%H%M}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["system", "run"] + cats)
        w.writeheader()
        w.writerows(table)
    print("written", out)


if __name__ == "__main__":
    main()
