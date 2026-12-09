import csv
import json

import pilot
import stories as st
from config import CONFIGS, PILOT, STORIES, load_yaml


def load_pool():
    pool = []
    for r in st.load_index():
        _, text = st.read_story_file(STORIES / r["file"])
        pool.append({"id": r["story_id"], "title": r["title"], "collection": r["collection"],
                     "words": r["words"], "text": text})
    return pool


def reserved_ids():
    return {i for ids in load_yaml(CONFIGS / "reserved.yaml").values() for i in ids}


def main():
    rows = pilot.trace(load_pool(), reserved_ids())
    picked = sorted(r["id"] for r in rows if r["decision"] == "picked")
    frozen_file = PILOT / "pilot_ids_frozen_2026-10-07.json"
    PILOT.mkdir(parents=True, exist_ok=True)
    with open(PILOT / "pilot_selection.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    with open(PILOT / "pilot_stories.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["story_id"])
        out.writerows([i] for i in picked)
    frozen_file.write_text(json.dumps(picked, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(picked)} pilot stories frozen in {frozen_file.name}")


if __name__ == "__main__":
    main()
