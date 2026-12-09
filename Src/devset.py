import csv
import json
import random

import pilot
import stories as st
from config import CONFIGS, DATA, load_yaml

SEED = 20261011
QUOTA = {"fairy_tale": 9, "american": 9, "british_nz": 6, "village": 6}
O_HENRY = ["o_henry", "o_henry_sixes_sevens", "o_henry_trimmed_lamp", "o_henry_voice_city",
           "o_henry_strictly_business", "o_henry_heart_west"]
GROUPS = {g: cols for g, (cols, _) in pilot.GROUPS.items()} | {"american": O_HENRY}
SWAP_SEED = 20261017
SWAP_IN = {"saki_beasts": ("mansfield_bliss_the_wind_blows", "british_nz"),
           "lawson_billy_boils": ("scott_viger_the_pedler", "village")}
FROZEN = DATA / "Dev" / "dev_ids_frozen_2026-10-11.json"


def load():
    """{"dev_tune": [...], "dev_heldout": [...]}"""
    return json.loads(FROZEN.read_text(encoding="utf-8"))


def pick(index):
    skip = {i for ids in load_yaml(CONFIGS / "reserved.yaml").values() for i in ids}
    skip |= set(json.loads((DATA / "Pilot" / "pilot_ids_frozen_2026-10-07.json").read_text(encoding="utf-8")))
    with open(DATA / "collection_use.csv", newline="", encoding="utf-8") as f:
        sensitive = {r["collection"] for r in csv.DictReader(f) if r["use"] == "review_first"}
    rng = random.Random(SEED)
    rows = []
    for group, cols in GROUPS.items():
        eligible = []
        for r in sorted((r for r in index if r["collection"] in cols), key=lambda r: r["story_id"]):
            story = {"id": r["story_id"], "title": r["title"], "collection": r["collection"], "words": int(r["words"])}
            reason = ("pilot_or_reserved" if r["story_id"] in skip else
                      "review_first" if r["collection"] in sensitive else pilot.skip_reason(story, set()))
            row = {"story_id": r["story_id"], "title": r["title"], "collection": r["collection"],
                   "words": r["words"], "group": group, "decision": reason or "not_sampled"}
            rows.append(row)
            if not reason:
                eligible.append(row)
        for k, row in enumerate(rng.sample(eligible, QUOTA[group])):
            row["decision"] = "tune" if k < round(QUOTA[group] * 2 / 3) else "heldout"
    swap = random.Random(SWAP_SEED)
    by_id = {r["story_id"]: r for r in index}
    for collection, (new_id, group) in SWAP_IN.items():
        out = swap.choice(sorted((r for r in rows if r["collection"] == collection and r["decision"] == "tune"),
                                 key=lambda r: r["story_id"]))
        out["decision"] = "swapped_out"
        new = by_id[new_id]
        rows.append({"story_id": new_id, "title": new["title"], "collection": new["collection"],
                     "words": new["words"], "group": group, "decision": "tune"})
    return rows


def main():
    if (DATA / "CSI" / "gold").exists():
        raise SystemExit("Annotation has started (Data/CSI/gold exists): the Dev set can no longer change.")
    rows = pick(st.load_index())
    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    with open(FROZEN.parent / "dev_selection.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    frozen = {name: sorted(r["story_id"] for r in rows if r["decision"] == d)
              for name, d in (("dev_tune", "tune"), ("dev_heldout", "heldout"))}
    FROZEN.write_text(json.dumps(frozen, indent=1), encoding="utf-8", newline="\n")
    print({k: len(v) for k, v in frozen.items()}, "written to", FROZEN)


if __name__ == "__main__":
    main()
