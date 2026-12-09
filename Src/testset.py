import csv
import json
import random

import devset
import pilot
import stories as st
from config import CONFIGS, DATA, load_yaml

SEED = 20261024
PER_GROUP = 5
GROUPS = {"fairy_tale": ["grimm", "andersen"],
          "american": devset.O_HENRY + ["twain"],
          "british_nz": ["saki_beasts", "mansfield_garden", "mansfield_bliss"],
          "village": ["lawson_billy_boils", "scott_viger"]}
MINORITY = {"fairy_tale": ("andersen", 1), "american": ("twain", 2),
            "british_nz": ("mansfield", 1), "village": ("scott_viger", 1)}
REPLACE_SEED = 20261025
NOT_NARRATIVE = {
    "twain_the_petrified_man": "memoir about a hoax, no present action",
    "mansfield_garden_bank_holiday": "vignette of a crowd, no plot",
    "lawson_billy_boils_in_a_wet_season": "travel sketch from a train",
    "lawson_billy_boils_remailed": "essay on a custom",
    "o_henry_sixes_sevens_the_lady_higher_up": "two statues gossiping, nothing changes",
    "lawson_billy_boils_his_country_after_all": "no named characters",
    "lawson_billy_boils_some_day": "a man recalls a girl, nothing changes",
    "lawson_billy_boils_our_pipes": "recollections of smoking, nothing changes",
    "lawson_billy_boils_in_a_dry_season": "travel sketch from a train",
}
FROZEN = DATA / "Test" / "test_ids_frozen_2026-10-24.json"


def load():
    return json.loads(FROZEN.read_text(encoding="utf-8"))


def pick(index):
    skip = {i for ids in load_yaml(CONFIGS / "reserved.yaml").values() for i in ids}
    skip |= set(json.loads((DATA / "Pilot" / "pilot_ids_frozen_2026-10-07.json").read_text(encoding="utf-8")))
    skip |= {i for ids in devset.load().values() for i in ids}
    with open(DATA / "collection_use.csv", newline="", encoding="utf-8") as f:
        sensitive = {r["collection"] for r in csv.DictReader(f) if r["use"] == "review_first"}
    rng = random.Random(SEED)
    rows, picked = [], []
    for group, cols in GROUPS.items():
        eligible = []
        for r in sorted((r for r in index if r["collection"] in cols), key=lambda r: r["story_id"]):
            story = {"id": r["story_id"], "title": r["title"], "collection": r["collection"], "words": int(r["words"])}
            reason = ("pilot_dev_or_reserved" if r["story_id"] in skip else
                      "review_first" if r["collection"] in sensitive else pilot.skip_reason(story, set()))
            row = {"story_id": r["story_id"], "title": r["title"], "collection": r["collection"],
                   "words": r["words"], "group": group, "decision": reason or "not_sampled"}
            rows.append(row)
            if not reason:
                eligible.append(row)
        author, n = MINORITY[group]
        minor = [r for r in eligible if r["collection"].startswith(author)]
        chosen = rng.sample(minor, min(n, len(minor)))
        rest = [r for r in eligible if r not in chosen]
        chosen += rng.sample(rest, PER_GROUP - len(chosen))
        for r in chosen:
            r["decision"] = "test"
        picked += [r["story_id"] for r in chosen]
    return picked, rows


def replace_non_narrative(ids, rows):
    """Rule 5: swap each picked story in NOT_NARRATIVE for the next passing story of its group."""
    rng = random.Random(REPLACE_SEED)
    replaced = {}
    for group in ("american", "british_nz", "village", "fairy_tale"):
        pool = [r for r in rows if r["group"] == group and r["decision"] == "not_sampled"]
        rng.shuffle(pool)
        pool = [r for r in pool if r["story_id"] not in NOT_NARRATIVE]
        for r in rows:
            if r["group"] == group and r["decision"] == "test" and r["story_id"] in NOT_NARRATIVE:
                new = pool.pop(0)
                r["decision"], new["decision"] = "not_narrative", "test"
                ids[ids.index(r["story_id"])] = new["story_id"]
                replaced[r["story_id"]] = new["story_id"]
    for r in rows:
        if r["story_id"] in NOT_NARRATIVE and r["decision"] == "not_sampled":
            r["decision"] = "not_narrative"
    return ids, replaced


def main():
    if FROZEN.exists() and "replaced" in load():
        raise SystemExit(f"{FROZEN} already exists: the Test set is frozen.")
    ids, rows = pick(st.load_index())
    ids, replaced = replace_non_narrative(ids, rows)
    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    FROZEN.write_text(json.dumps({"test": ids, "replaced": replaced}, indent=1), encoding="utf-8")
    with open(FROZEN.parent / "test_selection.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r["decision"] == "test":
            print(f"{r['group']:11} {r['story_id']}  ({r['words']} words)")
    print(f"{len(ids)} stories written to {FROZEN}")


if __name__ == "__main__":
    main()
