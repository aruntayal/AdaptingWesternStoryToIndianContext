import csv
import json
import statistics
import sys

import numpy as np

import kb
import planner
from config import DATA, RESULT

CANDLE = DATA / "KB" / "candle_india.csv"
CANDLE_VECS = DATA / "KB" / "candle_india_embeddings.npy"


def candle_norms():
    with open(CANDLE, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def vectors(texts, path):
    if path.exists():
        v = np.load(path)
        if len(v) == len(texts):
            return v
    v = kb.encode(texts)
    np.save(path, v)
    return v


def behaviour_queries(run):
    out = []
    for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
        r = json.loads(line)
        for e in planner.entities(r["trace"]["csi_items"]):
            if e["situation"] or e["category"] in ("social_norms", "gestures_habits", "festivals_rituals"):
                out.append((r["story_id"], f"{e['entity']}: {'; '.join(e['spans'][:2])}"))
    return out


def report(name, queries, texts, vecs):
    q = kb.encode([t for _, t in queries])
    scores = q @ vecs.T
    best = scores.max(axis=1)
    print(f"\n{name}: {len(texts)} norms, {len(queries)} behaviour entities")
    print(f"  median best similarity {statistics.median(best):.3f}, "
          f"at or above {planner.NORM_MIN}: {np.mean(best >= planner.NORM_MIN):.0%}")
    for i in best.argsort()[::-1][:8]:
        print(f"  {best[i]:.2f}  {queries[i][1][:50]!r:52} -> {texts[scores[i].argmax()][:90]}")


if __name__ == "__main__":
    queries = [q for run in sys.argv[1:] for q in behaviour_queries(run)]
    cb = kb.load_norms()
    report("CultureBank", queries, [n["text"] for n in cb], kb.norm_vectors(cb))
    if CANDLE.exists():
        cd = candle_norms()
        report("CANDLE (India)", queries, [n["text"] for n in cd], vectors([n["text"] for n in cd], CANDLE_VECS))
    else:
        print("\nCANDLE: run buildCandle.py first")
