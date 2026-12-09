from __future__ import annotations

import csv
import json

from config import CONFIGS, PILOT
from settings import load_map, profiles_for_stories


def main() -> None:
    with open(PILOT / "pilot_stories.csv", newline="", encoding="utf-8") as f:
        ids = {r["story_id"] for r in csv.DictReader(f)}
    labels = load_map(CONFIGS / "pilot_settings.yaml")
    if set(labels) != ids:
        raise SystemExit(f"labels and pilot stories differ: {sorted(set(labels) ^ ids)}")
    profiles = profiles_for_stories(labels, load_map(CONFIGS / "setting_map.yaml"))  # raises on bad label
    (PILOT / "story_settings.json").write_text(
        json.dumps({k: p.model_dump(mode="json") for k, p in sorted(profiles.items())},
                   ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(profiles)} profiles written to {PILOT / 'story_settings.json'}")


if __name__ == "__main__":
    main()
