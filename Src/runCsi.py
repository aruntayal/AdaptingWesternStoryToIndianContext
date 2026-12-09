import argparse
import json
import os
from datetime import datetime

import csi
import devset
import stories as st
from config import DATA, PILOT, RESULT, key_name, make_client, provider_params


def story_ids(name):
    if name in ("dev_tune", "dev_heldout"):
        return devset.load()[name]
    if name == "student":
        return json.loads((DATA / "Student" / "student_ids.json").read_text(encoding="utf-8"))
    if name == "test2":
        return json.loads((DATA / "Test" / "test2_ids_frozen_2026-11-12.json").read_text(encoding="utf-8"))["test2"]
    if name == "test":
        return json.loads((DATA / "Test" / "test_ids_frozen_2026-10-24.json").read_text(encoding="utf-8"))["test"]
    if name == "pilot":
        return json.loads((PILOT / "pilot_ids_frozen_2026-10-07.json").read_text(encoding="utf-8"))
    if name == "train":  # training stories for the small model (Src/labelSettings.py)
        return json.loads((DATA / "Train" / "train_ids.json").read_text(encoding="utf-8"))["train"]
    return name.split(",")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--set", required=True, help="dev_tune, dev_heldout, pilot, test, test2, student, or story ids with commas")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--held-out", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=16384)
    a = ap.parse_args()

    if not (DATA / "CSI" / "guidelines_frozen.json").exists():
        raise SystemExit("The CSI annotation guidelines are not frozen yet (Data/CSI/guidelines_frozen.json).")
    ids = story_ids(a.set)
    if set(ids) & set(devset.load()["dev_heldout"]) and not a.held_out:
        raise SystemExit("This includes held-out Dev stories. Use --held-out only for the gate run.")
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")

    client = make_client(f"csi_{a.label}")
    index = st.load_index()
    records = []
    for sid in ids[: a.limit or None]:
        rec = csi.detect(st.load_story(sid, index=index), client, a.model, a.label,
                         max_tokens=a.max_tokens, **provider_params(a.model))
        records.append(rec)
        print(f"{sid}: {len(rec['items'])} items, {len(rec['problems'])} problems")

    out = RESULT / f"csi_{a.label}_{a.set if a.set in ('dev_tune', 'dev_heldout', 'pilot') else 'ids'}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "items.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    summary = {"label": a.label, "model": a.model, "prompt": csi.PROMPT_VERSION, "set": a.set,
               "stories": len(records), "items": sum(len(r["items"]) for r in records),
               "problems": sum(len(r["problems"]) for r in records),
               "cost_usd": round(sum(r["cost"] for r in records), 4),
               "hit_token_cap": sum(r["completion_tokens"] >= a.max_tokens - 8 for r in records)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(summary, "\nwritten", out)


if __name__ == "__main__":
    main()
