import argparse
import json
import os
from datetime import datetime
from math import comb

import stories as st
import zeroShot
from config import RESULT, key_name, make_client, provider_params
from csi import read_json
from llm import Request
from schemas import CulturalProfile

PROMPT_VERSION = "pairwise/v1"

PROMPT = """Below is an ORIGINAL story and two adaptations of it, VERSION 1 and VERSION 2, both set in {place}. \
Read all three, then answer two separate questions.

detail: Which version keeps more of the original's detail: its descriptions, the full content of what characters \
say, and its pacing up to the ending (not rushed or summarised)? Changes made to fit the new culture do not count \
against a version.
read: Which version is the better story to read, as a story set in this culture?

Answer "1", "2" or "same" for each. The two answers may differ.

ORIGINAL:
{original}

VERSION 1:
{v1}

VERSION 2:
{v2}

Reply with JSON only: {{"detail": "1", "read": "2", "why": "one or two sentences"}}"""


def sign_test(wins, losses):
    n = wins + losses
    k = min(wins, losses)
    if n == 0:
        return 1.0
    total = 0
    for i in range(k + 1):
        total += comb(n, i)
    return min(1.0, 2 * total / 2 ** n)


def load(run):
    rows = {}
    for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
        r = json.loads(line)
        rows[r["story_id"]] = r
    return rows


def story_text(r):
    return r["adapted_title"] + "\n\n" + r["adapted_text"]


def winner(x, y, sys_a, sys_b):
    # order 1: "1" = A; order 2: "2" = A
    if x == "1" and y == "2":
        return sys_a
    if x == "2" and y == "1":
        return sys_b
    return "tie"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_a")
    ap.add_argument("run_b")
    ap.add_argument("--model", default="gemini/gemini-3.1-pro-preview")
    ap.add_argument("--label", default="gemini")
    a = ap.parse_args()
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")
    client = make_client("pairwise_" + a.label)
    params = {"temperature": 0.0, "max_tokens": 16384}
    params.update(provider_params(a.model))
    A = load(a.run_a)
    B = load(a.run_b)
    sys_a = list(A.values())[0]["system"]
    sys_b = list(B.values())[0]["system"]
    common = []
    for sid in A:
        if sid in B:
            common.append(sid)
    common.sort()
    index = st.load_index()
    rows = []
    for sid in common:
        story = st.load_story(sid, index=index)
        place = zeroShot.describe_place(CulturalProfile.model_validate(A[sid]["profile"]))
        answers = []
        try:
            for first, second in ((A[sid], B[sid]), (B[sid], A[sid])):  # A first, then B first
                prompt = PROMPT.format(place=place, original=story.text, v1=story_text(first), v2=story_text(second))
                resp = client.call(Request(a.model, [{"role": "user", "content": prompt}], params, 0), role="pairwise")
                answers.append(read_json(resp.text))
            problem = ""
        except Exception as e:  # one failed story must not lose the others; run again to fill it in
            if "exceeded your current quota" in str(e):
                raise SystemExit("Gemini quota used up: wait for the reset, then run the same command again (cached answers are reused)")
            problem = f"failed: {e!r}"[:200]
        row = {"story_id": sid, "problem": problem, "answers": answers}
        if not problem:
            for q in ("detail", "read"):
                x = str(answers[0].get(q, "")).strip()
                y = str(answers[1].get(q, "")).strip()
                row[q] = winner(x, y, sys_a, sys_b)
        rows.append(row)
        print(f"{sid[:40]:40} detail: {row.get('detail', '-'):20} read: {row.get('read', '-'):20} {problem}")
    ok = []
    for r in rows:
        if not r["problem"]:
            ok.append(r)
    summary = {"prompt": PROMPT_VERSION, "model": a.model, "a": sys_a, "b": sys_b, "run_a": a.run_a, "run_b": a.run_b,
               "stories": len(ok), "failed": len(rows) - len(ok)}
    for q in ("detail", "read"):
        wa = 0
        wb = 0
        for r in ok:
            if r[q] == sys_a:
                wa += 1
            if r[q] == sys_b:
                wb += 1
        summary[q] = {sys_a: wa, sys_b: wb, "tie": len(ok) - wa - wb, "p_sign_test": round(sign_test(wa, wb), 3)}
    out = RESULT / f"pairwise_{a.label}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "pairs.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print("written", out)


if __name__ == "__main__":
    main()
