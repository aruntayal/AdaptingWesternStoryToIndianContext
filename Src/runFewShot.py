import argparse
import json
import os
from datetime import datetime

import fewShot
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


def system_name(a):
    if a.no_examples:  # ablation: the rules without the worked examples
        if not a.rules or a.length:
            raise SystemExit("--no-examples goes with --rules (and without --length)")
        return "zero_shot_rules" + ("_v2" if a.rules_version == 2 else "")
    if not a.rules:
        system = "few_shot"
    elif a.rules_version == 2:
        system = "few_shot_rules_v2"
    else:
        system = "few_shot_rules"
    if a.length:
        if system != "few_shot_rules_v2":
            raise SystemExit("--length goes with --rules --rules-version 2")
        system = "few_shot_rules_v2_len"
    return system


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--limit", type=int, default=0, help="only the first N stories")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--set", default="pilot", help="pilot, dev_tune, dev_heldout, test")
    ap.add_argument("--held-out", action="store_true")
    ap.add_argument("--part", default="", help="e.g. 2/3: every third story from the second (run parts in parallel)")
    ap.add_argument("--start", type=int, default=0, help="skip the first N stories (helpers that fill the cache from the end)")
    ap.add_argument("--rules", action="store_true", help="few_shot_rules: add the 11 pilot rules")
    ap.add_argument("--rules-version", type=int, default=1, help="with --rules: 1 (R1-R11) or 2 (R1-R14)")
    ap.add_argument("--no-examples", action="store_true", help="with --rules: zero_shot_rules (ablation, no worked examples)")
    ap.add_argument("--length", action="store_true", help="with --rules-version 2: give the word count, adapt paragraph by paragraph (few_shot_rules_v2_len)")
    a = ap.parse_args()
    key = key_name(a.model)
    if key and not os.getenv(key):
        raise SystemExit(f"{key} is not set (environment variable or .env file)")

    index = st.load_index()
    examples = [] if a.no_examples else fewShot.load_examples(index=index)
    not_approved = []
    example_ids = []
    for e in examples:
        example_ids.append(e.story.id)
        if not e.review.lower().startswith("approved"):
            not_approved.append(e.story.id)
    if not_approved:
        print("NOTE: these examples are still drafts (review is not 'approved' in b1_examples.json):", not_approved)

    ids = story_ids(a.set)
    if a.limit:
        ids = ids[:a.limit]
    ids = ids[a.start:]
    if a.part:
        k, n = a.part.split("/")
        ids = ids[int(k) - 1::int(n)]
    check_ids(ids, a.held_out)
    stories = load_stories(ids, index)
    profiles = set_profiles(a.set, ids)
    system = system_name(a)
    rules = False
    if a.rules:
        rules = a.rules_version
    items = fewShot.build_items(stories, profiles, a.model, examples, rules=rules, length=a.length,
                                max_tokens=a.max_tokens, **provider_params(a.model))
    client = make_client(f"{system}_{a.label}")
    results = fewShot.run_live(items, client, a.label, system)

    rows = make_rows(results)
    summary = {"label": a.label, "set": a.set, "system": system, "model": a.model,
               "prompt": fewShot.PROMPT_NAMES.get(system, fewShot.PROMPT_VERSION), "items": len(rows),
               "examples": example_ids, "examples_approved": not not_approved}
    add_totals(summary, rows, a.max_tokens)
    warn_cap(summary, a.max_tokens)
    part = ""
    if a.part:
        part = "-part" + a.part.replace("/", "of")
    write_run(RESULT / f"{system}_{a.label}_{a.set}{part}_{datetime.now():%Y%m%d-%H%M}", rows, summary)


if __name__ == "__main__":
    main()
