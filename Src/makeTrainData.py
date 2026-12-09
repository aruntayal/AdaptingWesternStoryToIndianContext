import argparse
import csv
import json
import random
import subprocess
import sys
from datetime import datetime

import fewShot
import stories as st
from config import DATA, RESULT
from runCsi import story_ids
from runPipeline import profiles as set_profiles
from schemas import AdaptationResult, CulturalProfile

TRAIN = DATA / "Train"
MODEL = "openrouter/qwen/qwen3-235b-a22b-2507"
JUDGE_MODEL = "openrouter/anthropic/claude-sonnet-5.5"
RULES = 2  # rules v2 (R1-R14) for the teachers and the student
TEACHERS = {"few_shot_rules_v2": ["Src/runFewShot.py", "--rules", "--rules-version", "2"],
            "hybrid_v2": ["Src/hybrid.py", "--rules-version", "2"]}
FIT_MIN, PLOT_MIN, LENGTH_MIN = 3, 4, 0.8  # D25: fit >= 3 (not 4): on Test 2 only 3 of 20 outputs per teacher reached 4
VAL_SHARE, SEED = 0.10, 20261112
EVAL_SETS = {"test": False, "dev_heldout": True, "test2": False}  # set -> needs --held-out; test2 to compare with the team's students
PY = sys.executable


def run(*args):
    print("$", " ".join(args))
    subprocess.run([PY, *args], check=True)


def latest(prefix):
    found = sorted(RESULT.glob(f"{prefix}_*"), key=lambda p: p.name)
    if not found:
        raise SystemExit(f"no run folder Result/{prefix}_*: run the step before")
    return found[-1].name


def student_messages(story, profile):
    """The student's prompt: zero_shot_rules with rules v2 (system message + one user message)."""
    return fewShot.build_messages(story, profile, [], rules=RULES)


def generate(a):
    """Both teachers at the same time (about 2.5-3 h for 198 stories; one after the other would take about 5 h)."""
    TRAIN.mkdir(parents=True, exist_ok=True)
    procs = []
    for teacher, cmd in TEACHERS.items():
        c = [*cmd, "--label", "teacher", "--model", MODEL, "--set", "train"]
        log = open(TRAIN / f"generate_{teacher}.log", "w", encoding="utf-8")
        print("$", " ".join(c), "->", log.name)
        procs.append((subprocess.Popen([PY, *c], stdout=log, stderr=subprocess.STDOUT), log))
    failed = [p.args for p, log in procs if p.wait() != 0]
    for _, log in procs:
        log.close()
    if failed:
        raise SystemExit(f"failed: {failed} (see the logs in {TRAIN}); re-run: finished calls come from the cache")


def teacher_runs():
    return {"train": {t: latest(f"{t}_teacher_train") for t in TEACHERS}}


def judge(a):
    runs = teacher_runs()
    path = TRAIN / "teacher_runs.json"
    path.write_text(json.dumps(runs, indent=1), encoding="utf-8")
    run("Src/cultureJudge.py", "score", "--model", JUDGE_MODEL, "--runs", str(path))


def keep(rating, row, fit_min=FIT_MIN, no_major=False):
    """Does a judged teacher output pass the filter? Returns (passes, reason)."""
    if rating is None or not rating.get("fit"):
        return False, "not judged"
    ratio = row["metrics"]["words_adapted"] / row["metrics"]["words_source"]
    if int(rating["fit"]) < fit_min:
        return False, f"fit {rating['fit']}"
    if int(rating["plot"]) < PLOT_MIN:
        return False, f"plot {rating['plot']}"
    if str(rating["offensive"]) == "1":
        return False, "offensive"
    if no_major and str(rating.get("major")) == "1":
        return False, "major problem"
    if ratio < LENGTH_MIN:
        return False, f"length {ratio:.2f}"
    return True, ""


def example(story, profile, row, teacher, rating):
    title = row.get("adapted_title") or story.title
    return {"messages": student_messages(story, profile) + [{"role": "assistant",
                                                            "content": f"TITLE: {title}\n\n{row['adapted_text']}"}],
            "story_id": story.id, "teacher": teacher, "fit": int(rating["fit"]), "plot": int(rating["plot"])}


def judged_file(set_name, runs):
    """per_story.csv of the latest judge run that scored these runs."""
    for p in sorted(RESULT.glob("judge_*/runs.json"), key=lambda p: p.parent.name, reverse=True):
        got = json.loads(p.read_text(encoding="utf-8")).get(set_name) or {}
        if all(got.get(t) == runs[t] for t in runs):
            return p.parent / "per_story.csv"
    raise SystemExit("no judge run for these teacher runs: run `python Src/makeTrainData.py judge` first")


def val_stories(ids):
    """The validation stories: the same for every teacher, so the students are comparable."""
    return set(random.Random(SEED).sample(sorted(ids), max(1, round(len(ids) * VAL_SHARE))))


def build_from(set_name, runs, teacher, out_dir, fit_min=FIT_MIN, no_major=False):
    """Filter one teacher's judged outputs of one story set into train/val chat files in out_dir."""
    with open(judged_file(set_name, runs), newline="", encoding="utf-8") as f:
        ratings = {(r["system"], r["story_id"]): r for r in csv.DictReader(f)}
    with open(RESULT / runs[teacher] / "results.jsonl", encoding="utf-8") as f:
        outputs = {r["story_id"]: r for r in map(json.loads, f)}
    ids = story_ids(set_name)
    profiles, index = set_profiles(set_name, ids), st.load_index()
    examples, log = [], []
    for sid in ids:
        row, rating = outputs.get(sid), ratings.get((teacher, sid))
        ok, why = keep(rating, row, fit_min, no_major) if row else (False, "no output")
        log.append({"story_id": sid, "teacher": teacher, "kept": int(ok), "why": why,
                    "fit": (rating or {}).get("fit"), "plot": (rating or {}).get("plot")})
        if ok:
            examples.append(example(st.load_story(sid, index=index), profiles[sid], row, teacher, rating))
    write_split(examples, ids, out_dir, log, teacher)
    return examples


def write_split(examples, ids, out_dir, log, name):
    val = val_stories(ids)
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = {"train": [e for e in examples if e["story_id"] not in val], "val": [e for e in examples if e["story_id"] in val]}
    for part_name, part in parts.items():
        with open(out_dir / f"{part_name}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in part)
    with open(out_dir / "build_log.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(log[0]))
        w.writeheader()
        w.writerows(log)
    print(f"{name}: {len(examples)} examples (train {len(parts['train'])}, val {len(parts['val'])}) -> {out_dir}")


def build(a):
    """Three datasets: one per teacher, and "combined" = for each story the better passing output of the two
    (higher fit, then higher plot). Filter (D25, fixed before any training data was generated):
    fit >= 3, plot >= 4, not offensive, length ratio >= 0.8. Each folder gets build_info.json and eval_prompts.jsonl."""
    import shutil
    runs = teacher_runs()["train"]
    ids = story_ids("train")
    rule = {"fit_min": FIT_MIN, "plot_min": PLOT_MIN, "length_min": LENGTH_MIN, "not_offensive": True}
    per = {t: build_from("train", runs, t, TRAIN / t) for t in TEACHERS}
    best = {}
    for t, examples in per.items():
        for e in examples:
            if e["story_id"] not in best or (e["fit"], e["plot"]) > (best[e["story_id"]]["fit"], best[e["story_id"]]["plot"]):
                best[e["story_id"]] = e
    combined = [best[s] for s in sorted(best)]
    log = [{"story_id": e["story_id"], "teacher": e["teacher"], "kept": 1, "why": "best of both", "fit": e["fit"],
            "plot": e["plot"]} for e in combined] or [{"story_id": "", "teacher": "", "kept": 0, "why": "none", "fit": "", "plot": ""}]
    write_split(combined, ids, TRAIN / "combined", log, "combined")
    for name, examples in {**per, "combined": combined}.items():
        info = {"variant": name, "rule": rule, "examples": len(examples), "teacher_runs": runs,
                "by_teacher": {t: sum(e["teacher"] == t for e in examples) for t in TEACHERS},
                "date": f"{datetime.now():%Y-%m-%d %H:%M}"}
        (TRAIN / name / "build_info.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        if (TRAIN / "eval_prompts.jsonl").exists():
            shutil.copy(TRAIN / "eval_prompts.jsonl", TRAIN / name / "eval_prompts.jsonl")  # each folder holds the 3 notebook files
    if min(len(v) for v in per.values()) < 60:
        print("NOTE: fewer than 60 examples for one teacher; the combined set is the safer one to train first.")


SMOKE_RUNS = {"few_shot_rules": "few_shot_rules_qwen_dev_tune_20261112-0731", "hybrid": "hybrid_qwen_dev_tune_20261112-0747"}


def smoke(a):
    """A small trial dataset from the Dev tune outputs that are already judged (Dev tune stories are training
    stories too), so the notebook can be tested before the real data exists. fit >= 3 so there are enough rows."""
    import shutil
    out = TRAIN / "smoke"
    examples = []
    for teacher in SMOKE_RUNS:
        examples += build_from("dev_tune", SMOKE_RUNS, teacher, out / teacher, fit_min=3)
    for name in ("train", "val"):  # both teachers together: only to test the notebook
        rows = [l for t in SMOKE_RUNS for l in open(out / t / f"{name}.jsonl", encoding="utf-8")]
        (out / f"{name}.jsonl").write_text("".join(rows), encoding="utf-8")
    shutil.copy(TRAIN / "eval_prompts.jsonl", out / "eval_prompts.jsonl")
    print(f"smoke-test files ready in {out} ({len(examples)} examples): only for testing the notebook")


def eval_prompts(a):
    out, index = [], st.load_index()
    for set_name in EVAL_SETS:
        ids = story_ids(set_name)
        profiles = set_profiles(set_name, ids)
        for sid in ids:
            out.append({"set": set_name, "story_id": sid, "profile": profiles[sid].model_dump(mode="json"),
                        "messages": student_messages(st.load_story(sid, index=index), profiles[sid])})
    path = TRAIN / "eval_prompts.jsonl"
    TRAIN.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
    print(f"{len(out)} prompts -> {path}")


def import_outputs(a):
    """Notebook outputs (one JSON per line: set, story_id, text) -> Result/student_<name>_<set>_<date>/."""
    from zeroShot import parse_reply
    prompts = {(r["set"], r["story_id"]): r for r in map(json.loads, open(TRAIN / "eval_prompts.jsonl", encoding="utf-8"))}
    rows = [json.loads(l) for l in open(a.file, encoding="utf-8")]
    index = st.load_index()
    stamp = f"{datetime.now():%Y%m%d-%H%M}"
    for set_name in sorted({r["set"] for r in rows}):
        out = RESULT / f"student_{a.name}_{set_name}_{stamp}"
        out.mkdir(parents=True)
        lines = []
        for r in (x for x in rows if x["set"] == set_name):
            p = prompts[(set_name, r["story_id"])]
            title, body = parse_reply(r["text"])
            story = st.load_story(r["story_id"], index=index)
            res = AdaptationResult(story_id=r["story_id"], profile=CulturalProfile.model_validate(p["profile"]),
                                   system=f"student_{a.name}", adapted_title=title, adapted_text=body,
                                   metrics={"words_source": float(len(story.text.split())), "words_adapted": float(len(body.split())),
                                            "title_found": float(bool(title))},
                                   model_ids={"generator": r.get("model", a.name), "label": a.name},
                                   prompt_hashes={"student": fewShot.PROMPT_NAMES["zero_shot_rules_v2" if RULES == 2 else "zero_shot_rules"]})
            lines.append(json.dumps({"setting_id": p["profile"].get("setting_id"), **res.model_dump(mode="json")},
                                    ensure_ascii=False) + "\n")
        (out / "results.jsonl").write_text("".join(lines), encoding="utf-8")
        (out / "summary.json").write_text(json.dumps({"system": f"student_{a.name}", "set": set_name,
                                                      "items": len(lines), "source": str(a.file)}, indent=1), encoding="utf-8")
        print(f"{len(lines)} outputs -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["generate", "judge", "build", "smoke", "eval-prompts", "import"])
    ap.add_argument("file", nargs="?", help="import: the notebook's output file")
    ap.add_argument("--name", help="import: a short name for the student, e.g. qwen3_4b_lora")
    a = ap.parse_args()
    if a.command == "import" and not (a.file and a.name):
        raise SystemExit("import needs the output file and --name")
    {"generate": generate, "judge": judge, "build": build, "smoke": smoke, "eval-prompts": eval_prompts,
     "import": import_outputs}[a.command](a)


if __name__ == "__main__":
    main()
