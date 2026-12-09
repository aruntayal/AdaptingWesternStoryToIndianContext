import argparse
import collections
import csv
import json
import random
import re

import yaml

import devset
import stories as st
from config import CONFIGS, DATA, PILOT
from runCsi import story_ids

FOLK = {  # setting: words that point to it, for fairy tales and fables
    "S1": r"\b(kings?|queens?|princes?|princess|emperor|palace|castle|throne|court)\b",
    "S2": r"\b(count|lord|baron|duke|squire|manor|nobleman)\b",
    "S4": r"\b(town|market|mayor|inn|burgher)\b",
    "S3": r"\b(village|farm|forest|woods|peasant|miller|woodcutter|cottage|field|shepherd|wolf|fox)\b",
}
REAL = {  # for realistic stories
    "S5": r"\b(city|street|avenue|broadway|new york|london|flat|office|restaurant|hotel|subway|clerk)\b",
    "S6": r"\b(town|main street|shop|store|post office|depot|courthouse)\b",
    "S7": r"\b(farm|village|field|ranch|bush|plantation|prairie|creek|cotton|cattle|sheep|shearing)\b",
    "S8": r"\b(drawing-room|duchess|dinner party|club|butler|footman|society|bridge|ball)\b",
    "S9": r"\b(squire|estate|country house|manor|tenants?|landlord)\b",
}


def guess(text, kind):
    rules = FOLK if kind in ("fairy_tale", "fable") else REAL
    counts = {s: len(re.findall(p, text.lower())) for s, p in rules.items()}
    best = max(counts, key=counts.get)
    return best if counts[best] else ("S3" if kind in ("fairy_tale", "fable") else "S6")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--seed", type=int, default=20261112)
    a = ap.parse_args()
    index = st.load_index()
    d = devset.load()
    used = set(d["dev_tune"]) | set(d["dev_heldout"]) | set(story_ids("test"))
    used |= {r["story_id"] for r in csv.DictReader(open(PILOT / "pilot_stories.csv", encoding="utf-8"))}
    used |= set(yaml.safe_load(open(CONFIGS / "reserved.yaml", encoding="utf-8"))["b1_examples"])
    test2 = DATA / "Test" / "test2_ids_frozen_2026-11-12.json"
    if test2.exists():
        used |= set(json.loads(test2.read_text(encoding="utf-8"))["test2"])
    pool = [r for r in index if r["story_id"] not in used and 800 <= r["words"] <= 2000]
    pool = [r for r in pool if st.load_story(r["story_id"], index=index).scenes]
    rng = random.Random(a.seed)
    by_kind = collections.defaultdict(list)
    for r in sorted(pool, key=lambda r: r["story_id"]):
        by_kind[r["kind"]].append(r)
    picked = []
    for kind, rows in by_kind.items():
        rng.shuffle(rows)
        picked += rows[: round(a.n * len(rows) / len(pool))]
    picked = sorted(picked, key=lambda r: r["story_id"])
    labels = {}
    for r in picked:
        story = st.load_story(r["story_id"], index=index)
        labels[r["story_id"]] = {"setting": guess(story.text, r["kind"]), "note": f"auto ({r['kind']})"}
    out = DATA / "Student"
    out.mkdir(exist_ok=True)
    (out / "student_ids.json").write_text(json.dumps([r["story_id"] for r in picked], indent=1), encoding="utf-8")
    with open(CONFIGS / "student_settings.yaml", "w", encoding="utf-8") as f:
        f.write("# Settings for the student model's training stories, guessed by makeStudentSet.py (not checked by hand).\n")
        yaml.safe_dump(labels, f, sort_keys=True, allow_unicode=True, width=200)
    print(f"{len(picked)} of {len(pool)} candidate stories;", dict(collections.Counter(r["kind"] for r in picked)),
          dict(sorted(collections.Counter(v["setting"] for v in labels.values()).items())))


if __name__ == "__main__":
    main()
