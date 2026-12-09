import argparse
import csv
import json
from pathlib import Path

import stories as st
from csi import CSIItem, align_all, load_scheme

GATE_F1 = 0.7  # week-2 gate: span F1 on the 10 held-out Dev stories


def kind_of(row):
    """"word" or "situation"; also reads old sheets that had an "implicit" 0/1 column."""
    k = (row.get("kind") or row.get("implicit") or "").strip().lower()
    return {"1": "situation", "yes": "situation", "0": "word", "no": "word", "": "word"}.get(k, k)


def read_sheet(path):
    """One annotator's CSV for one story (the file name is the story id)."""
    items = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for n, r in enumerate(csv.DictReader(f), start=2):
            if not (r.get("span") or "").strip():
                continue
            level = (r.get("foreignness") or "").strip()
            items.append(CSIItem(Path(path).stem, (r.get("scene_id") or "").strip(), r["span"],
                                 (r.get("category") or "").strip().lower(), int(level) if level.isdigit() else 0,
                                 kind_of(r), (r.get("entity") or "").strip(),
                                 f"row {n}"))
    return items


def read_sheets(folder):
    return {p.stem: read_sheet(p) for p in sorted(Path(folder).glob("*.csv"))}


def read_run(path):
    with open(path, encoding="utf-8") as f:
        return {rec["story_id"]: [CSIItem(**it) for it in rec["items"]] for rec in map(json.loads, f)}


def check(sheets):
    """Problems to fix before scoring. Also finds every span in its scene (sets start/end)."""
    categories = load_scheme()["categories"]
    index = st.load_index()
    problems = []
    for sid, items in sheets.items():
        story = st.load_story(sid, index=index)
        scenes = {s.scene_id for s in story.scenes}
        align_all(items, story)
        for it in items:
            where = f"{sid} {it.note}"
            if it.scene_id not in scenes:
                problems.append(f"{where}: unknown scene_id {it.scene_id!r}")
            elif it.start is None:
                problems.append(f"{where}: span {it.span!r} not found in the scene")
            if it.category not in categories:
                problems.append(f"{where}: unknown category {it.category!r}")
            if it.foreignness not in (1, 2, 3):
                problems.append(f"{where}: foreignness must be 1, 2 or 3")
            if it.kind not in ("word", "situation"):
                problems.append(f"{where}: kind must be word or situation")
    return problems


def match(gold, pred):
    """Pairs of overlapping items in the same scene, each item used once, biggest overlap first."""
    cands = []
    for g in gold:
        for p in pred:
            if g.scene_id == p.scene_id and g.start is not None and p.start is not None:
                overlap = min(g.end, p.end) - max(g.start, p.start)
                if overlap > 0:
                    cands.append((overlap, g, p))
    pairs, used = [], set()
    for _, g, p in sorted(cands, key=lambda c: -c[0]):
        if id(g) not in used and id(p) not in used:
            used |= {id(g), id(p)}
            pairs.append((g, p))
    return pairs


def f1(tp, n_pred, n_gold):
    p = tp / n_pred if n_pred else 0
    r = tp / n_gold if n_gold else 0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0}


def score(gold, pred, min_level=1):
    """Scores summed over the stories in gold."""
    n_gold = n_pred = tp = same_cat = same_level = 0
    for sid, g in gold.items():
        g = [x for x in g if x.foreignness >= min_level]
        p = [x for x in pred.get(sid, []) if x.foreignness >= min_level]
        pairs = match(g, p)
        n_gold, n_pred, tp = n_gold + len(g), n_pred + len(p), tp + len(pairs)
        same_cat += sum(a.category == b.category for a, b in pairs)
        same_level += sum(a.foreignness == b.foreignness for a, b in pairs)
    return {"stories": len(gold), "gold": n_gold, "pred": n_pred, "matched": tp,
            "span": f1(tp, n_pred, n_gold), "span_and_category": f1(same_cat, n_pred, n_gold),
            "same_foreignness": round(same_level / tp, 3) if tp else None}


def report(gold, pred):
    rep = {"all": score(gold, pred), "levels_2_3": score(gold, pred, min_level=2)}
    for name, s in rep.items():
        print(f"{name}: {s['stories']} stories, gold {s['gold']}, pred {s['pred']}, matched {s['matched']}")
        print(f"   span F1 {s['span']['f1']} (P {s['span']['precision']}, R {s['span']['recall']}), "
              f"span+category F1 {s['span_and_category']['f1']}, same foreignness {s['same_foreignness']}")
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["check", "agree", "score"])
    ap.add_argument("first", help="a gold folder")
    ap.add_argument("second", nargs="?", help="agree: the other annotator's folder; score: a detector items.jsonl")
    ap.add_argument("--set", default="", help="score only dev_tune or dev_heldout stories")
    a = ap.parse_args()

    gold = {k: v for k, v in read_sheets(a.first).items() if v}
    problems = check(gold)
    if a.command == "check" or problems:
        print(f"{len(gold)} sheets, {sum(map(len, gold.values()))} items, {len(problems)} problems")
        print("\n".join(problems))
        return
    if a.command == "agree":
        other = read_sheets(a.second)
        both = [k for k in gold if other.get(k)]
        if check({k: other[k] for k in both}):
            raise SystemExit(f"fix the sheets first: python Src/csiScore.py check {a.second}")
        report({k: gold[k] for k in both}, {k: other[k] for k in both})
        return

    if a.set:
        import devset
        gold = {k: v for k, v in gold.items() if k in devset.load()[a.set]}
    rep = report(gold, read_run(a.second))
    if a.set == "dev_heldout":
        f = rep["all"]["span"]["f1"]
        print(f"Gate (span F1 >= {GATE_F1}): {'PASS' if f >= GATE_F1 else 'FAIL'}")
    out = Path(a.second).with_name(f"score_{a.set or 'all'}.json")
    out.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main()
