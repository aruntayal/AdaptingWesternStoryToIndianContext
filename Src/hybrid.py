import argparse
import json
import os
import time
from datetime import datetime

import devset
import fewShot
import skeleton
import stories as st
import zeroShot
from config import RESULT, key_name, make_client, provider_params
from llm import Request
from runCsi import story_ids
from runPipeline import profiles as set_profiles

PROMPT_VERSION = "hybrid/v1"  # rules v1 (R1-R11)
PROMPT_VERSION_2 = "hybrid/v2"  # the same with rules v2 (R1-R14, from the team's Test-1 analysis), for Test set 2

CHECKLIST = """

BEFORE YOU WRITE, two requirements for this story:
1. Keep every one of these events of the original, in this order (they are written without the original's \
cultural details; you choose those):
{events}
2. The original has about {words} words. Your adaptation must be about as long: at least {min_words} words. \
Retell every scene in full, keep the dialogue, and do not summarise or skip anything."""


def events_text(sk):
    return "\n".join(f"- {e['summary']}" for e in sk["events"])


def build_messages(story, profile, examples, sk, rules=1):
    msgs = fewShot.build_messages(story, profile, examples, rules=rules)
    words = len(story.text.split())
    events = events_text(sk) if sk else "- (no outline available: keep every event of the original)"
    extra = CHECKLIST.format(events=events, words=words, min_words=int(words * 0.9))
    msgs[-1] = {**msgs[-1], "content": msgs[-1]["content"] + extra}
    return msgs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--set", required=True, help="dev_tune, dev_heldout, test, or story ids with commas")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--held-out", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--rules-version", type=int, default=1, help="1 (R1-R11, hybrid) or 2 (R1-R14, hybrid_v2)")
    ap.add_argument("--start", type=int, default=0, help="skip the first N stories (helpers that fill the cache from the end)")
    ap.add_argument("--part", default="", help="e.g. 2/3: every third story from the second")
    a = ap.parse_args()
    system = "hybrid_v2" if a.rules_version == 2 else "hybrid"
    version = PROMPT_VERSION_2 if a.rules_version == 2 else PROMPT_VERSION
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")
    ids = story_ids(a.set)[: a.limit or None][a.start:]
    if a.part:
        k, n = map(int, a.part.split("/"))
        ids = ids[k - 1::n]
    if set(ids) & set(devset.load()["dev_heldout"]) and not a.held_out:
        raise SystemExit("This includes held-out Dev stories. Use --held-out only for the final comparison.")

    index = st.load_index()
    examples = fewShot.load_examples(index=index)
    profiles = set_profiles(a.set, ids)
    client = make_client(f"{system}_{a.label}")
    params = {"temperature": 0.7, "max_tokens": a.max_tokens, **provider_params(a.model)}
    rows = []
    for sid in ids:
        story = st.load_story(sid, index=index)
        sk = skeleton.extract(story, client, a.model, a.label, **provider_params(a.model))  # cached from the pipeline runs
        item = zeroShot.Item(story, profiles[sid], Request(a.model, build_messages(story, profiles[sid], examples, sk["skeleton"], a.rules_version),
                                                           params, 0))
        t0 = time.time()
        resp = client.call(item.request, role=f"{system}:{a.label}")
        r = zeroShot.to_result(item, resp, a.label, time.time() - t0).model_copy(update={
            "system": system, "cost": resp.cost + sk["cost"],
            "prompt_hashes": {"hybrid": version, "skeleton": skeleton.PROMPT_VERSION}})
        row = {"setting_id": profiles[sid].setting_id, **r.model_dump(mode="json"),
               "trace": {"events": [e["summary"] for e in (sk["skeleton"] or {}).get("events", [])],
                         "skeleton_recall": sk["recall"]}}
        rows.append(row)
        m = r.metrics
        print(f"{sid}: length ratio {m['words_adapted'] / m['words_source']:.2f}, "
              f"{len(row['trace']['events'])} events, completion tokens {m['completion_tokens']:.0f}")

    out = RESULT / f"{system}_{a.label}_{a.set if ',' not in a.set else 'ids'}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "results.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    ratios = [r["metrics"]["words_adapted"] / r["metrics"]["words_source"] for r in rows]
    summary = {"system": system, "label": a.label, "model": a.model, "set": a.set, "prompt": version,
               "items": len(rows), "cost_usd": round(sum(r["cost"] for r in rows), 4),
               "mean_length_ratio": round(sum(ratios) / len(ratios), 3), "shortened": sum(x < 0.8 for x in ratios),
               "title_missing": sum(not r["adapted_title"] for r in rows),
               "hit_token_cap": sum(r["metrics"]["completion_tokens"] >= a.max_tokens - 8 for r in rows)}
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(summary, "\nwritten", out)


if __name__ == "__main__":
    main()
