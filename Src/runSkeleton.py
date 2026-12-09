import argparse
import json
import os
from datetime import datetime

import skeleton
import stories as st
from config import RESULT, key_name, make_client, provider_params
from runCsi import story_ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--set", required=True, help="dev_tune, dev_heldout, pilot, or story ids with commas")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-tokens", type=int, default=8192)
    a = ap.parse_args()
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")

    client = make_client(f"skeleton_{a.label}")
    index = st.load_index()
    records = []
    for sid in story_ids(a.set)[: a.limit or None]:
        rec = skeleton.extract(st.load_story(sid, index=index), client, a.model, a.label,
                               max_tokens=a.max_tokens, **provider_params(a.model))
        records.append(rec)
        print(f"{sid}: key-event recall {rec['recall']}, {len(rec['attempts'])} attempt(s)")

    out = RESULT / f"skeleton_{a.label}_{a.set if a.set in ('dev_tune', 'dev_heldout', 'pilot') else 'ids'}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "skeletons.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
    for r in records:  # one readable outline per story
        text = skeleton.outline_text(r["skeleton"]) if r["skeleton"] else "(no valid skeleton)"
        (out / f"{r['story_id']}.txt").write_text(text + "\n", encoding="utf-8")
    summary = {"label": a.label, "model": a.model, "prompt": skeleton.PROMPT_VERSION, "set": a.set,
               "stories": len(records), "valid": sum(r["valid"] for r in records),
               "cost_usd": round(sum(r["cost"] for r in records), 4)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(summary, "\nwritten", out)


if __name__ == "__main__":
    main()
