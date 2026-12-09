from pathlib import Path

import yaml

from schemas import CulturalProfile

# Urban or rural for each label. None = a kingdom or folk-tale setting.
KIND = {"S1": None, "S2": "rural", "S3": "rural", "S4": "urban", "S5": "urban",
        "S6": "urban", "S7": "rural", "S8": "urban", "S9": "rural"}
GROUP = {"S1": "folk_tale", "S2": "folk_tale", "S3": "folk_tale", "S4": "folk_tale",
         "S5": "present_city_town", "S6": "present_city_town", "S7": "present_city_town",
         "S8": "present_elite", "S9": "present_elite"}


def load_map(path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def profile_for(setting_id: str, setting_map: dict) -> CulturalProfile:
    s = setting_map["settings"][setting_id]
    return CulturalProfile(setting=KIND[setting_id], era=s["era"], state="uttar-pradesh",
                           setting_id=setting_id, target=s["target"])


def profiles_for_stories(labels: dict, setting_map: dict) -> dict:
    return {sid: profile_for(v["setting"], setting_map) for sid, v in labels.items()}
