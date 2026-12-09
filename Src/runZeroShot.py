import argparse
import json
import os
from datetime import datetime

import zeroShot
import stories as st
from config import RESULT, key_name, make_client, provider_params
import devset
from runCsi import story_ids
from runPipeline import profiles as set_profiles



def make_rows(results):
    rows = []
    for it, r in results:
        row = {"setting_id": it.profile.setting_id}
        row.update(r.model_dump(mode="json"))
        rows.append(row)
    return rows


def add_totals(summary, rows, max_tokens):
    cost = 0
    ratio = 0
    title_missing = 0
    hit_cap = 0
    for r in rows:
        cost += r["cost"]
        ratio += r["metrics"]["words_adapted"] / r["metrics"]["words_source"]
        if not r["metrics"]["title_found"]:
            title_missing += 1
        if r["metrics"]["completion_tokens"] >= max_tokens - 8:
            hit_cap += 1
    summary["cost_usd"] = round(cost, 4)
    summary["mean_length_ratio"] = round(ratio / len(rows), 3)
    summary["title_missing"] = title_missing
    summary["hit_token_cap"] = hit_cap


def write_run(out, rows, summary):
    out.mkdir(parents=True, exist_ok=False)
    with open(out / "results.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(out, json.dumps(summary))


def check_ids(ids, held_out_ok):
    held_out = devset.load()["dev_heldout"]
    for i in ids:
        if i in held_out and not held_out_ok:
            raise SystemExit("This includes held-out Dev stories. Use --held-out only for the final comparison.")


def load_stories(ids, index):
    stories = []
    for i in ids:
        stories.append(st.load_story(i, index=index))
    return stories


def warn_cap(summary, max_tokens):
    if summary["hit_token_cap"]:
        print(f"WARNING: {summary['hit_token_cap']} replies used the whole token limit ({max_tokens}); "
              "they are probably cut off. Run again with a higher --max-tokens.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--limit", type=int, default=0, help="only the first N stories")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--set", default="pilot", help="pilot, dev_tune, dev_heldout, test")
    ap.add_argument("--held-out", action="store_true")
    a = ap.parse_args()
    key = key_name(a.model)
    if key and not os.getenv(key):
        raise SystemExit(f"{key} is not set (environment variable or .env file)")

    ids = story_ids(a.set)
    if a.limit:
        ids = ids[:a.limit]
    check_ids(ids, a.held_out)
    index = st.load_index()
    stories = load_stories(ids, index)
    profiles = set_profiles(a.set, ids)
    items = zeroShot.build_items(stories, profiles, a.model, max_tokens=a.max_tokens, **provider_params(a.model))
    client = make_client(f"zero_shot_{a.label}")
    results = zeroShot.run_live(items, client, a.label)

    rows = make_rows(results)
    summary = {"label": a.label, "set": a.set, "model": a.model, "prompt": zeroShot.PROMPT_VERSION, "items": len(rows)}
    add_totals(summary, rows, a.max_tokens)
    warn_cap(summary, a.max_tokens)
    write_run(RESULT / f"zero_shot_{a.label}_{a.set}_{datetime.now():%Y%m%d-%H%M}", rows, summary)


if __name__ == "__main__":
    main()
