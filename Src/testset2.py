import csv
import json
import random

import devset
import pilot
import stories as st
import testset
from config import CONFIGS, DATA, load_yaml

SEED = 20261112
NOT_NARRATIVE = {**testset.NOT_NARRATIVE,
                 "saki_beasts_the_feast_of_nemesis": "a conversation about greeting days, no event changes anyone's situation"}
REPLACE_SEED = 20261113
OUT = DATA / "Test" / "test2_ids_frozen_2026-11-12.json"


def main():
    index = st.load_index()
    skip = {i for ids in load_yaml(CONFIGS / "reserved.yaml").values() for i in ids}
    skip |= set(json.loads((DATA / "Pilot" / "pilot_ids_frozen_2026-10-07.json").read_text(encoding="utf-8")))
    skip |= {i for ids in devset.load().values() for i in ids}
    skip |= set(testset.load()["test"])
    with open(DATA / "collection_use.csv", newline="", encoding="utf-8") as f:
        sensitive = {r["collection"] for r in csv.DictReader(f) if r["use"] == "review_first"}
    rng = random.Random(SEED)
    picked = []
    for group, cols in testset.GROUPS.items():
        eligible = []
        for r in sorted((r for r in index if r["collection"] in cols), key=lambda r: r["story_id"]):
            story = {"id": r["story_id"], "title": r["title"], "collection": r["collection"], "words": int(r["words"])}
            if r["story_id"] in skip or r["collection"] in sensitive or pilot.skip_reason(story, set()):
                continue
            eligible.append(r["story_id"])
        author, n = testset.MINORITY[group]
        minor = [s for s in eligible if s.startswith(author)]
        chosen = rng.sample(minor, min(n, len(minor)))
        rest = [s for s in eligible if s not in chosen]
        chosen += rng.sample(rest, min(testset.PER_GROUP - len(chosen), len(rest)))
        spare = [x for x in eligible if x not in chosen and x not in NOT_NARRATIVE]
        random.Random(REPLACE_SEED).shuffle(spare)
        chosen = [x if x not in NOT_NARRATIVE else spare.pop(0) for x in chosen]  # rule 5
        print(f"{group:11} eligible {len(eligible):3}: {chosen}")
        picked += [(group, s) for s in chosen]
    OUT.write_text(json.dumps({"test2": [s for _, s in picked], "groups": dict((s, g) for g, s in picked),
                               "rule": "testset.py rule, seed 20261112, also skipping Test 1"}, indent=1), encoding="utf-8")
    print(f"{len(picked)} stories -> {OUT}")


if __name__ == "__main__":
    main()
