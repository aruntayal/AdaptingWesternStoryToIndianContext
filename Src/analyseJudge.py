
import argparse
import csv
import json
from itertools import combinations
from math import comb
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent


def load(judge_dir):
    rows = []
    for line in open(Path(judge_dir) / "judgments.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if not r.get("problem"):
            rows.append(r)
    return rows


def words_of(rows):
    runs = []
    for r in rows:
        if r["run"] not in runs:
            runs.append(r["run"])
    words = {}
    for run in runs:
        for line in open(ROOT / "Result" / run / "results.jsonl", encoding="utf-8"):
            x = json.loads(line)
            words[(run, x["story_id"])] = len(x["adapted_text"].split())
    return words


def sign_test(wins, losses):
    """Exact two-sided sign test; ties are left out before calling."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    total = 0
    for i in range(k + 1):
        total += comb(n, i)
    return min(1.0, 2 * total / 2 ** n)


def pearson(xs, ys):
    mx = mean(xs)
    my = mean(ys)
    sxy = 0
    sx = 0
    sy = 0
    for x, y in zip(xs, ys):
        sxy += (x - mx) * (y - my)
        sx += (x - mx) ** 2
        sy += (y - my) ** 2
    sx = sx ** 0.5
    sy = sy ** 0.5
    if sx and sy:
        return sxy / (sx * sy)
    return float("nan")


def per_1000(r, words):
    return 1000 * len(r["errors"]) / max(words[(r["run"], r["story_id"])], 1)


def systems_in_order(rows):
    systems = []
    for r in rows:
        if r["system"] not in systems:
            systems.append(r["system"])
    return systems


def table(rows, words):
    lines = ["| system | stories | errors/story | errors/1k words | major share | fit | plot |", "|---|---|---|---|---|---|---|"]
    for system in systems_in_order(rows):
        mine = []
        for r in rows:
            if r["system"] == system:
                mine.append(r)
        errs = []
        counts = []
        rates = []
        fits = []
        plots = []
        for r in mine:
            errs.extend(r["errors"])
            counts.append(len(r["errors"]))
            rates.append(per_1000(r, words))
            fits.append(r["fit"])
            plots.append(r["plot"])
        majors = 0
        for e in errs:
            if e.get("severity") == "major":
                majors += 1
        major = majors / max(len(errs), 1)
        lines.append(f"| {system} | {len(mine)} | {mean(counts):.2f} | {mean(rates):.2f} | {major:.0%} | "
                     f"{mean(fits):.2f} | {mean(plots):.2f} |")
    return lines


def sign_tests(rows, words):
    by = {}
    for r in rows:
        if r["system"] not in by:
            by[r["system"]] = {}
        by[r["system"]][r["story_id"]] = per_1000(r, words)
    lines = ["| A | B | A fewer | B fewer | ties | p (sign test) |", "|---|---|---|---|---|---|"]
    for a, b in combinations(list(by), 2):
        common = 0
        wa = 0
        wb = 0
        for s in by[a]:
            if s in by[b]:
                common += 1
                if by[a][s] < by[b][s]:
                    wa += 1
                if by[b][s] < by[a][s]:
                    wb += 1
        lines.append(f"| {a} | {b} | {wa} | {wb} | {common - wa - wb} | {sign_test(wa, wb):.3f} |")
    return lines


def stability(rows, again, words):
    first = {}
    for r in rows:
        first[(r["run"], r["story_id"])] = r
    pairs = []
    for r in again:
        k = (r["run"], r["story_id"])
        if k in first:
            pairs.append((first[k], r))
    if not pairs:
        return ["No stories in common."]
    n1 = []
    n2 = []
    diffs = []
    same_fit = 0
    near_fit = 0
    same_plot = 0
    for a, b in pairs:
        n1.append(len(a["errors"]))
        n2.append(len(b["errors"]))
        diffs.append(abs(len(a["errors"]) - len(b["errors"])))
        if a["fit"] == b["fit"]:
            same_fit += 1
        if abs(a["fit"] - b["fit"]) <= 1:
            near_fit += 1
        if a["plot"] == b["plot"]:
            same_plot += 1
    lines = [f"Stories judged twice: {len(pairs)}",
             f"- error count: mean {mean(n1):.2f} vs {mean(n2):.2f}; mean absolute difference {mean(diffs):.2f}; correlation {pearson(n1, n2):.2f}",
             f"- fit: same score in {same_fit}/{len(pairs)}, within 1 in {near_fit}/{len(pairs)}",
             f"- plot: same score in {same_plot}/{len(pairs)}",
             "", "| system | stories | errors/1k first | errors/1k again |", "|---|---|---|---|"]
    first_rates = {}
    again_rates = {}
    for a, b in pairs:
        if a["system"] not in first_rates:
            first_rates[a["system"]] = []
            again_rates[a["system"]] = []
        first_rates[a["system"]].append(per_1000(a, words))
        again_rates[a["system"]].append(per_1000(b, words))
    for system in first_rates:
        lines.append(f"| {system} | {len(first_rates[system])} | {mean(first_rates[system]):.2f} | {mean(again_rates[system]):.2f} |")

    def first_mean(system):
        return mean(first_rates[system])

    def again_mean(system):
        return mean(again_rates[system])

    order1 = sorted(first_rates, key=first_mean)
    order2 = sorted(first_rates, key=again_mean)
    lines.append("")
    lines.append(f"Order (fewest errors first), first: {', '.join(order1)}")
    lines.append(f"Order, again: {', '.join(order2)}")
    return lines


def precision(check_file):
    from openpyxl import load_workbook
    ws = load_workbook(check_file)["check"]
    marks = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0]:
            marks[row[0]] = (row[7] or "").strip()
    name = Path(check_file).name.replace("judge_check_", "judge_check_key_").replace(".xlsx", ".csv")
    key_file = Path(check_file).with_name(name)
    key = list(csv.DictReader(open(key_file, encoding="utf-8")))
    lines = ["| system | marked | real | not an error | unsure | precision (real / marked real or not) |", "|---|---|---|---|---|---|"]
    groups = {}
    for k in key:
        if marks.get(k["id"]):
            for g in (k["system"], "ALL"):
                if g not in groups:
                    groups[g] = []
                groups[g].append(marks[k["id"]])
    for system, m in groups.items():
        real = m.count("real")
        wrong = m.count("not an error")
        if real + wrong:
            p = f"{real / (real + wrong):.0%}"
        else:
            p = "-"
        lines.append(f"| {system} | {len(m)} | {real} | {wrong} | {m.count('unsure')} | {p} |")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("judge_dir")
    ap.add_argument("--repeat", help="a second judging of (some of) the same stories, e.g. judge_gemini-seed1_...")
    ap.add_argument("--check", help="the marked precision sheet (Excel)")
    a = ap.parse_args()
    rows = load(a.judge_dir)
    words = words_of(rows)
    out = ["# Judge analysis", f"Judgments: {a.judge_dir} ({len(rows)} stories)", "", "## Per system"]
    out.extend(table(rows, words))
    out.append("")
    out.append("## Paired sign tests (errors per 1,000 words)")
    out.extend(sign_tests(rows, words))
    if a.repeat:
        again = load(a.repeat)
        words.update(words_of(again))
        out.append("")
        out.append(f"## Stability ({a.repeat})")
        out.extend(stability(rows, again, words))
    if a.check:
        out.append("")
        out.append(f"## Precision ({a.check})")
        out.extend(precision(a.check))
    text = "\n".join(out)
    print(text)
    (Path(a.judge_dir) / "analysis.md").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
