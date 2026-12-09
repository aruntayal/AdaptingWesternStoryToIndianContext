import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ["grimm", "andersen", "lawson", "o_henry", "saki", "twain", "jacobs", "chekhov", "mansfield", "barrie"]


def source_of(story_id):
    for s in SOURCES:
        if story_id.startswith(s):
            return s
    return story_id.split("_")[0]


def sort_key(item):
    key = item[0]
    return (key[0] != "ALL", key)


def main():
    dirs = []
    for d in sys.argv[1:]:
        dirs.append(Path(d))
    rows = []
    for d in dirs:
        for line in open(d / "judgments.jsonl", encoding="utf-8"):
            r = json.loads(line)
            if not r.get("problem"):
                rows.append(r)
    words = {}
    runs = []
    systems = []
    types = []
    for r in rows:
        if r["run"] not in runs:
            runs.append(r["run"])
        if r["system"] not in systems:
            systems.append(r["system"])
        for e in r["errors"]:
            if e.get("type", "?") not in types:
                types.append(e.get("type", "?"))
    types.sort()
    for run in runs:
        for line in open(ROOT / "Result" / run / "results.jsonl", encoding="utf-8"):
            x = json.loads(line)
            words[(run, x["story_id"])] = len(x["adapted_text"].split())
    columns = types + ["ALL"]

    # 1. errors per 1,000 words by type: a rate per story, then the average of the story rates (every story counts equally)
    rates = {}
    for r in rows:
        n = words[(r["run"], r["story_id"])]
        for t in columns:
            if t == "ALL":
                k = len(r["errors"])
            else:
                k = 0
                for e in r["errors"]:
                    if e.get("type", "?") == t:
                        k += 1
            if (r["system"], t) not in rates:
                rates[(r["system"], t)] = []
            rates[(r["system"], t)].append(1000 * k / n)
    out1 = []
    for s in systems:
        row = {"system": s}
        for t in columns:
            v = rates[(s, t)]
            row[t] = round(sum(v) / len(v), 2)
        out1.append(row)

    # 2. by story source: errors per 1,000 words and fit, all systems together and per system
    by = {}
    for r in rows:
        source = source_of(r["story_id"])
        for key in (("ALL", source), (r["system"], source)):
            if key not in by:
                by[key] = {"errors": 0, "words": 0, "fits": [], "stories": set()}
            b = by[key]
            b["errors"] += len(r["errors"])
            b["words"] += words[(r["run"], r["story_id"])]
            b["fits"].append(r["fit"])
            b["stories"].add(r["story_id"])
    out2 = []
    for k, b in sorted(by.items(), key=sort_key):
        out2.append({"system": k[0], "source": k[1], "stories": len(b["stories"]),
                     "errors_per_1k": round(1000 * b["errors"] / b["words"], 2),
                     "fit": round(sum(b["fits"]) / len(b["fits"]), 2)})

    for name, table in (("errors_by_type.csv", out1), ("errors_by_source.csv", out2)):
        with open(dirs[0] / name, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=list(table[0]))
            wr.writeheader()
            wr.writerows(table)
    print("errors per 1,000 words by type")
    header = "system".ljust(20)
    for t in columns:
        header += t[:12].rjust(13)
    print(header)
    for row in out1:
        line = row["system"].ljust(20)
        for t in columns:
            line += f"{row[t]:13.2f}"
        print(line)
    print("\nby story source (all systems together)")
    for row in out2:
        if row["system"] == "ALL":
            print(f"  {row['source']:10} stories {row['stories']:2}  errors/1k {row['errors_per_1k']:5.2f}  fit {row['fit']:.2f}")
    print("written to", dirs[0])


if __name__ == "__main__":
    main()
