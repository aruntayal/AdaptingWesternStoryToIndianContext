import argparse
import csv
import json
import re
from datetime import datetime
from statistics import mean

import numpy as np

import kb
import stories as st
from compareNorms import CANDLE_VECS, candle_norms, vectors
from config import RESULT


def sentences(text):
    result = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        if len(s.split()) >= 4:
            result.append(s.strip())
    return result


def coverage(text, norm_vecs, facets, min_sim):
    sents = sentences(text)
    if not sents:
        return 0, 0
    sims = kb.encode(sents) @ norm_vecs.T          # sentences x norms (vectors are normalised)
    shown = np.where(sims.max(axis=0) >= min_sim)[0]
    shown_facets = set()
    for i in shown:
        shown_facets.add(facets[i])
    return len(shown), len(shown_facets)


def table_row(system, run, per):
    """per: one (norms, facets, words) triple per story."""
    norms = []
    facets = []
    words = 0
    for n, f, w in per:
        norms.append(n)
        facets.append(f)
        words += w
    return {"system": system, "run": run, "stories": len(per),
            "norms_per_story": round(mean(norms), 1),
            "norms_per_1k_words": round(1000 * sum(norms) / words, 2),
            "facets_per_story": round(mean(facets), 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--min", type=float, default=0.6, help="similarity a sentence needs to count as showing a norm")
    a = ap.parse_args()
    norms = candle_norms()
    texts = []
    facets = []
    for n in norms:
        texts.append(n["text"])
        facets.append(n["facet"])
    vecs = vectors(texts, CANDLE_VECS)
    index = st.load_index()
    table = []
    originals = {}
    for run in a.runs:
        rows = []
        for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
            rows.append(json.loads(line))
        per = []
        for r in rows:
            n, f = coverage(r["adapted_text"], vecs, facets, a.min)
            per.append((n, f, len(r["adapted_text"].split())))
            if r["story_id"] not in originals:
                text = st.load_story(r["story_id"], index=index).text
                on, of = coverage(text, vecs, facets, a.min)
                originals[r["story_id"]] = (on, of, len(text.split()))
        table.append(table_row(rows[0]["system"], run, per))
        print(table[-1])
    table.append(table_row("ORIGINAL (control)", "", list(originals.values())))
    print(table[-1])
    out = RESULT / f"candle_coverage_{datetime.now():%Y%m%d-%H%M}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    print("min similarity", a.min, "- written", out)


if __name__ == "__main__":
    main()
