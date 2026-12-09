import argparse
import json
import os
from datetime import datetime

import devset
import pipeline
import stories as st
from config import CONFIGS, DATA, PILOT, RESULT, key_name, load_yaml, make_client, provider_params
from runCsi import story_ids
from schemas import CulturalProfile
from settings import load_map, profiles_for_stories


def profiles(set_name, ids):
    if set_name == "pilot":
        data = json.loads((PILOT / "story_settings.json").read_text(encoding="utf-8"))
        result = {}
        for k, v in data.items():
            result[k] = CulturalProfile.model_validate(v)
        return result
    if "," in set_name:  # story ids given directly: their labels are in the Dev or Test file
        file_name = "dev_settings.yaml and test_settings.yaml"
        labels = load_yaml(CONFIGS / "dev_settings.yaml")
        labels.update(load_yaml(CONFIGS / "test_settings.yaml"))
    else:
        if set_name.startswith("dev"):
            file_name = "dev_settings.yaml"
        else:
            file_name = set_name + "_settings.yaml"
        path = CONFIGS / file_name
        if not path.exists():
            raise SystemExit(f"No setting labels for this set: write {path.name} (story_id: {{setting: S1-S9}}).")
        labels = load_yaml(path)
    missing = []
    chosen = {}
    for i in ids:
        if i in labels:
            chosen[i] = labels[i]
        else:
            missing.append(i)
    if missing:
        raise SystemExit(f"{file_name} has no label for: {missing}")
    return profiles_for_stories(chosen, load_map(CONFIGS / "setting_map.yaml"))


def pipeline_version(system):
    if system == "pipeline_onepass":
        return "v3"
    if system.endswith("_v2"):
        return "v2"
    return "v1"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", choices=["pipeline", "pipeline_critic", "pipeline_v2", "pipeline_critic_v2", "pipeline_onepass"], required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--set", required=True, help="dev_tune, dev_heldout, pilot")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--held-out", action="store_true")
    ap.add_argument("--part", default="", help="e.g. 2/3: only every third story, starting with the second (run parts in parallel)")
    ap.add_argument("--max-tokens", type=int, default=8192)
    a = ap.parse_args()

    if not (DATA / "CSI" / "guidelines_frozen.json").exists():
        raise SystemExit("The CSI annotation guidelines are not frozen yet (Data/CSI/guidelines_frozen.json).")
    ids = story_ids(a.set)
    if a.limit:
        ids = ids[:a.limit]
    if a.part:
        k, n = a.part.split("/")
        ids = ids[int(k) - 1::int(n)]
    held_out = devset.load()["dev_heldout"]
    for i in ids:
        if i in held_out and not a.held_out:
            raise SystemExit("This includes held-out Dev stories. Use --held-out only for the final comparison.")
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")

    profs = profiles(a.set, ids)
    client = make_client(f"{a.system}_{a.label}")
    index = st.load_index()
    critic = a.system.startswith("pipeline_critic")
    version = pipeline_version(a.system)
    rows = []
    for sid in ids:
        story = st.load_story(sid, index=index)
        result, trace = pipeline.run(story, profs[sid], client, a.model, a.label, critic=critic, version=version,
                                     max_tokens=a.max_tokens, **provider_params(a.model))
        row = {"setting_id": profs[sid].setting_id}
        row.update(result.model_dump(mode="json"))
        row["trace"] = trace
        rows.append(row)
        m = result.metrics
        print(f"{sid}: {m['csi_items']:.0f} CSIs, length ratio {m['words_adapted'] / m['words_source']:.2f}, "
              f"{m['rounds']:.0f} critic rounds, targets present {trace['audit']['targets_present']}")

    part = ""
    if a.part:
        part = "-part" + a.part.replace("/", "of")
    set_name = a.set
    if "," in a.set:
        set_name = "ids"
    out = RESULT / f"{a.system}_{a.label}_{set_name}{part}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "results.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for r in rows:  # one readable file per story: skeleton, CSIs, plan
        (out / f"{r['story_id']}.txt").write_text(pipeline.readable(r["story_id"], r["trace"]), encoding="utf-8")
    n = len(rows) or 1
    cost = 0
    ratio = 0
    targets = 0
    source_left = 0
    major_left = 0
    for r in rows:
        cost += r["cost"]
        ratio += r["metrics"]["words_adapted"] / r["metrics"]["words_source"]
        targets += r["trace"]["audit"]["targets_present"] or 0
        source_left += len(r["trace"]["audit"]["source_left"])
        if r["trace"]["rounds"]:  # major problems in the kept draft
            majors = []
            for x in r["trace"]["rounds"]:
                majors.append(x["major"])
            major_left += min(majors)
    summary = {"system": a.system, "label": a.label, "model": a.model, "set": a.set, "items": len(rows),
               "cost_usd": round(cost, 4),
               "mean_length_ratio": round(ratio / n, 3),
               "mean_targets_present": round(targets / n, 3),
               "source_left": source_left,
               "major_problems_left": major_left}
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(summary, "\nwritten", out)


if __name__ == "__main__":
    main()
