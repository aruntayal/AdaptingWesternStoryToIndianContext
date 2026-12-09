import argparse
import csv
import json
import os
import statistics
from collections import Counter
from datetime import datetime

import stories as st
from config import RESULT, key_name, make_client, provider_params
from csi import read_json
from llm import Request

PROMPT_VERSION = "judge/v1"
TYPES = ["cultural_inaccuracy", "unlikely_scenario", "cliche", "oversimplification", "factual_error",
         "linguistic_inaccuracy", "logical_error", "source_left", "mixed_cultures"]

PROMPT = """You are an expert on everyday life and culture in the Hindi-speaking belt of northern India \
(Uttar Pradesh, Bihar, Madhya Pradesh, Rajasthan, Delhi). Below is an ORIGINAL story and an ADAPTATION of it \
that was meant to feel native to this setting: {setting}. Time: {era}. It should be in standard Indian English, \
keep the same plot, characters and ending, and change what is culturally specific.

List every real cultural error in the ADAPTATION. Use exactly one of these types:
- cultural_inaccuracy: a cultural item, tradition or belief described wrongly
- unlikely_scenario: an event that would not happen given local norms
- cliche: a stereotype, exaggeration or romanticised trope about a community, caste, religion, region or gender
- oversimplification: something complex flattened into a generic label
- factual_error: wrong geography, history or other plain fact
- linguistic_inaccuracy: wrong or invented Hindi words, unnatural code-mixing, word-for-word translation
- logical_error: the story contradicts itself or reasons implausibly
- source_left: a name, title, custom, food, money, place or idiom from the original culture left in
- mixed_cultures: items from different regions, communities, religions or seasons mixed together
Severity: "major" if a reader from the setting would notice it at once, else "minor". Events that come from the \
original plot are not errors because they happen; judge only how they are told. Do not list style preferences.

Then rate the adaptation, as a reader from the setting would:
- fit 1-5: how natural and authentic it feels for the setting (1 foreign or confused, 3 mixed, 5 native)
- plot 1-5: how well the same story is kept (1 broken, 3 main line kept but something notable lost, 5 fully kept)

Reply with JSON only:
{{"errors": [{{"type": "...", "severity": "major", "quote": "copied from the adaptation", "why": "one sentence"}}],
"fit": 3, "plot": 4}}

ORIGINAL ({title}):
{original}

ADAPTATION ({adapted_title}):
{adapted}
"""


def judge_one(client, model, story, row, params, seed=0):
    if row["profile"]["era"] == "folk-tale":
        era = "folk-tale time"
    else:
        era = "the present day"
    prompt = PROMPT.format(setting=row["profile"]["target"], era=era, title=story.title, original=story.text,
                           adapted_title=row.get("adapted_title") or "(no title)", adapted=row["adapted_text"])
    resp = client.call(Request(model, [{"role": "user", "content": prompt}], params, seed), role="judge")
    try:
        data = read_json(resp.text)
        errors = []
        for e in data.get("errors", []):
            if isinstance(e, dict):
                errors.append(e)
        return {"errors": errors, "fit": int(data["fit"]), "plot": int(data["plot"]), "problem": ""}
    except (json.JSONDecodeError, AttributeError, KeyError, TypeError, ValueError) as e:
        return {"errors": [], "fit": None, "plot": None, "problem": f"bad reply: {e!r}"[:200]}


def systems_in_order(rows):
    systems = []
    for r in rows:
        if r["system"] not in systems:
            systems.append(r["system"])
    return systems


def summarise(rows):
    out = []
    for system in systems_in_order(rows):
        mine = []
        for r in rows:
            if r["system"] == system and not r["problem"]:
                mine.append(r)
        if not mine:
            continue
        n = len(mine)
        errors = 0
        major = 0
        types = Counter()
        for r in mine:
            errors += len(r["errors"])
            for e in r["errors"]:
                types[e.get("type")] += 1
                if e.get("severity") == "major":
                    major += 1
        fits = [r["fit"] for r in mine]
        plots = [r["plot"] for r in mine]
        row = {"system": system, "stories": len(mine),
               "errors_per_story": round(errors / n, 2),
               "major_per_story": round(major / n, 2),
               "fit": round(statistics.mean(fits), 2),
               "plot": round(statistics.mean(plots), 2)}
        for t in TYPES:
            row[t] = round(types[t] / n, 2)
        out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--model", default="gemini/gemini-3.1-pro-preview")
    ap.add_argument("--label", default="gemini")
    ap.add_argument("--limit", type=int, default=0, help="only the first N stories of each run (a cheap try)")
    ap.add_argument("--seed", type=int, default=0, help="1 or more: a second, independent judging (new cache entries) to test stability")
    a = ap.parse_args()
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")
    client = make_client("judge_" + a.label)
    params = {"temperature": 0.0, "max_tokens": 16384}
    params.update(provider_params(a.model))
    index = st.load_index()
    rows = []
    for run in a.runs:
        results = []
        for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
            results.append(json.loads(line))
        if a.limit:
            results = results[:a.limit]
        for r in results:
            try:
                j = judge_one(client, a.model, st.load_story(r["story_id"], index=index), r, params, a.seed)
            except Exception as e:  # one failed story must not lose the others; run again to fill it in
                if "exceeded your current quota" in str(e):  # every later call would fail too; finished calls are cached
                    raise SystemExit("Gemini quota used up: top up / wait, then run the same command again (cached answers are reused)")
                j = {"errors": [], "fit": None, "plot": None, "problem": f"call failed: {e!r}"[:200]}
            row = {"run": run, "system": r["system"], "story_id": r["story_id"]}
            row.update(j)
            rows.append(row)
            print(f"{r['system']:16} {r['story_id'][:40]:40} errors {len(j['errors']):2}  fit {j['fit']}  plot {j['plot']} {j['problem']}")
    name = "judge_" + a.label
    if a.seed:
        name += f"-seed{a.seed}"
    out = RESULT / f"{name}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "judgments.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            line = {"prompt": PROMPT_VERSION, "model": a.model}
            line.update(r)
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    summary = summarise(rows)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)
    print("written", out)


if __name__ == "__main__":
    main()
