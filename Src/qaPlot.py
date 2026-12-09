import argparse
import csv
import json
import os
from datetime import datetime
from pathlib import Path

import stories as st
from config import RESULT, key_name, make_client, provider_params
from csi import read_json
from llm import Request

PROMPT_VERSION = "qa/v1"

QUESTIONS = """Here is a story. Write 10 questions about what happens in it, covering the whole story from beginning \
to end: who does what, what is given, taken or lost, why people act, what goes wrong, and how it ends. Each question \
must have one clear answer in the story. Write the questions so that a version of the story set in another culture \
can still answer them: ask about roles and acts ("What does the girl give the lad the second time?"), not about \
names, foods, places or customs ("What does Gretel give Hans?").

STORY:
{story}

Reply with JSON only: {{"questions": [{{"q": "...", "answer": "the answer in this story, a few words"}}]}}"""

CHECK = """Below are questions about an original story with their answers, and an ADAPTATION of the story set in \
another culture. For each question, say what the ADAPTATION tells:
- "kept": the same thing happens (a local name, object or custom that does the same job counts as the same)
- "changed": the adaptation tells something different (another act, person, outcome or reason)
- "missing": the adaptation does not tell it at all
Judge only from the adaptation.

QUESTIONS AND ORIGINAL ANSWERS:
{questions}

ADAPTATION:
{story}

Reply with JSON only: {{"answers": [{{"n": 1, "verdict": "kept", "adaptation_says": "a few words"}}]}}"""


RESOLVE_VERSION = "qa-resolve/v1"

RESOLVE = """An ORIGINAL story was adapted to another culture. For some questions about the original, the ADAPTATION \
tells something different. For each one, decide:
- "adapted": the adaptation uses a different act, item or person that plays the SAME role in the plot (same cause and \
the same consequence for the story), as a cultural adaptation should (for example a scandalous kiss becomes holding \
hands in public, sheep shearing becomes cotton picking)
- "plot_changed": the story really goes differently here (another cause, outcome, motive or turn), or a turn of the \
plot is lost

ORIGINAL:
{original}

ADAPTATION:
{adapted}

QUESTIONS WHERE THE ADAPTATION DIFFERS:
{items}

Reply with JSON only: {{"answers": [{{"n": 1, "verdict": "adapted", "why": "one sentence"}}]}}"""


def systems_in_order(rows):
    systems = []
    for r in rows:
        if r["system"] not in systems:
            systems.append(r["system"])
    return systems


def read_results(run):
    """The adapted stories of one run, by story id."""
    texts = {}
    for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
        row = json.loads(line)
        texts[row["story_id"]] = row
    return texts


def resolve(folder, client, model, params):
    """Second pass over a finished QA run: split every "changed" answer into adapted / plot_changed."""
    folder = Path(folder)
    questions = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    rows = []
    for line in open(folder / "qa.jsonl", encoding="utf-8"):
        rows.append(json.loads(line))
    index = st.load_index()
    texts = {}
    out = []
    for r in rows:
        changed = []
        for x in r["answers"]:
            if isinstance(x, dict) and str(x.get("verdict", "")).lower() == "changed":
                changed.append(x)
        r["adapted"] = 0
        r["plot_changed"] = 0
        r["resolve_problem"] = ""
        if changed and not r["problem"]:
            if r["run"] not in texts:
                texts[r["run"]] = read_results(r["run"])
            ad = texts[r["run"]][r["story_id"]]
            qs = questions[r["story_id"]]
            lines = []
            for x in changed:
                n = x.get("n", 0)
                if 0 < n <= len(qs):
                    lines.append(f"{x['n']}. {qs[n - 1]['q']} (original: {qs[n - 1].get('answer', '')}; "
                                 f"adaptation: {x.get('adaptation_says', '')})")
            items = "\n".join(lines)
            try:
                prompt = RESOLVE.format(original=st.load_story(r["story_id"], index=index).text,
                                        adapted=ad["adapted_title"] + "\n\n" + ad["adapted_text"], items=items)
                res = ask(client, model, prompt, "qa_resolve", params).get("answers", [])
                r["resolved"] = res
                adapted = 0
                for x in res:
                    if isinstance(x, dict) and str(x.get("verdict", "")).lower() == "adapted":
                        adapted += 1
                r["adapted"] = adapted
                r["plot_changed"] = r["changed"] - r["adapted"]  # anything not clearly "adapted" stays a plot change
            except Exception as e:
                if "exceeded your current quota" in str(e):
                    raise SystemExit("Gemini quota used up: wait for the reset, then run the same command again (cached answers are reused)")
                r["resolve_problem"] = f"failed: {e!r}"[:200]
                r["plot_changed"] = r["changed"]
        print(f"{r['system']:20} {r['story_id'][:38]:38} changed {r['changed']:2} -> adapted {r['adapted']:2} plot_changed {r['plot_changed']:2} {r['resolve_problem']}")
        out.append(r)
    with open(folder / "qa_resolved.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            line = {"resolve_prompt": RESOLVE_VERSION}
            line.update(r)
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    summary = []
    for system in systems_in_order(out):
        mine = []
        for r in out:
            if r["system"] == system and not r["problem"]:
                mine.append(r)
        total = 0
        sums = {"kept": 0, "adapted": 0, "plot_changed": 0, "missing": 0}
        for r in mine:
            total += r["questions"]
            for k in sums:
                sums[k] += r[k]
        if total == 0:
            total = 1
        summary.append({"system": system, "stories": len(mine),
                        "kept": round(sums["kept"] / total, 3),
                        "adapted": round(sums["adapted"] / total, 3),
                        "kept_or_adapted": round((sums["kept"] + sums["adapted"]) / total, 3),
                        "plot_changed": round(sums["plot_changed"] / total, 3),
                        "missing": round(sums["missing"] / total, 3)})
    with open(folder / "summary_resolved.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    for x in summary:
        print(x)
    print("written", folder / "summary_resolved.csv")


def ask(client, model, prompt, role, params):
    resp = client.call(Request(model, [{"role": "user", "content": prompt}], params, 0), role=role)
    return read_json(resp.text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*")
    ap.add_argument("--resolve", help="a finished Result/qa_... folder: split its 'changed' answers into adapted / plot_changed")
    ap.add_argument("--model", default="gemini/gemini-3.1-pro-preview")
    ap.add_argument("--label", default="gemini")
    ap.add_argument("--questions", nargs="*", default=[], help="questions.json files of earlier qa runs to reuse, so new "
                                                                "systems answer the same questions (others are generated)")
    a = ap.parse_args()
    if key_name(a.model) and not os.getenv(key_name(a.model)):
        raise SystemExit(f"{key_name(a.model)} is not set (environment variable or .env file)")
    client = make_client("qa_" + a.label)
    params = {"temperature": 0.0, "max_tokens": 16384}
    params.update(provider_params(a.model))
    if a.resolve:
        resolve(a.resolve, client, a.model, params)
        return
    if not a.runs:
        raise SystemExit("give run folders, or --resolve Result/qa_...")
    index = st.load_index()
    questions = {}
    for f in a.questions:  # reuse earlier questions: results stay comparable with the earlier runs
        questions.update(json.loads(Path(f).read_text(encoding="utf-8")))
    rows = []
    for run in a.runs:
        for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
            r = json.loads(line)
            sid = r["story_id"]
            try:
                if sid not in questions:
                    prompt = QUESTIONS.format(story=st.load_story(sid, index=index).text)
                    qs = ask(client, a.model, prompt, "qa_questions", params)["questions"][:10]
                    good = []
                    for q in qs:
                        if isinstance(q, dict) and q.get("q"):
                            good.append(q)
                    questions[sid] = good
                qlines = []
                n = 1
                for q in questions[sid]:
                    qlines.append(f"{n}. {q['q']} (original: {q.get('answer', '')})")
                    n += 1
                prompt = CHECK.format(questions="\n".join(qlines), story=r["adapted_title"] + "\n\n" + r["adapted_text"])
                ans = ask(client, a.model, prompt, "qa_check", params).get("answers", [])
                verdicts = []
                for x in ans:
                    if isinstance(x, dict):
                        verdicts.append(str(x.get("verdict", "")).lower())
                verdicts = verdicts[:len(questions[sid])]
                if len(verdicts) == len(questions[sid]):
                    problem = ""
                else:
                    problem = f"{len(verdicts)} answers for {len(questions[sid])} questions"
            except Exception as e:  # one failed story must not lose the others; run again to fill it in
                if "exceeded your current quota" in str(e):  # every later call would fail too; finished calls are cached
                    raise SystemExit("Gemini quota used up: top up / wait, then run the same command again (cached answers are reused)")
                ans = []
                verdicts = []
                problem = f"failed: {e!r}"[:200]
            c = {"kept": 0, "changed": 0, "missing": 0, "unclear": 0}
            for v in verdicts:
                if v in ("kept", "changed", "missing"):
                    c[v] += 1
                else:
                    c["unclear"] += 1
            row = {"run": run, "system": r["system"], "story_id": sid, "questions": len(questions.get(sid, []))}
            row.update(c)
            row["answers"] = ans
            row["problem"] = problem
            rows.append(row)
            print(f"{r['system']:20} {sid[:38]:38} kept {c['kept']:2} changed {c['changed']:2} missing {c['missing']:2} {problem}")
    out = RESULT / f"qa_{a.label}_{datetime.now():%Y%m%d-%H%M}"
    out.mkdir(parents=True)
    with open(out / "qa.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            line = {"prompt": PROMPT_VERSION, "model": a.model}
            line.update(r)
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    (out / "questions.json").write_text(json.dumps(questions, indent=1, ensure_ascii=False), encoding="utf-8")
    summary = []
    for system in systems_in_order(rows):
        mine = []
        for r in rows:
            if r["system"] == system and not r["problem"]:
                mine.append(r)
        total = 0
        sums = {"kept": 0, "changed": 0, "missing": 0}
        for r in mine:
            total += r["questions"]
            for k in sums:
                sums[k] += r[k]
        if total == 0:
            total = 1
        row = {"system": system, "stories": len(mine)}
        for k in ("kept", "changed", "missing"):
            row[k] = round(sums[k] / total, 3)
        summary.append(row)
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)
    print("written", out)


if __name__ == "__main__":
    main()
