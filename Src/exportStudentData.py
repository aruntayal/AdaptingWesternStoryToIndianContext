import argparse
import json
import random

import fewShot
import stories as st
import zeroShot
from config import DATA, RESULT
from runCsi import story_ids
from runPipeline import profiles as set_profiles
from schemas import CulturalProfile

STUDENT = DATA / "Student"


def write_jsonl(path, data):
    with open(path, "w", encoding="utf-8") as f:
        for x in data:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teacher", default="pipeline_v2", help="system name of the teacher runs")
    ap.add_argument("--min-length", type=float, default=0.75, help="keep teacher stories with at least this length ratio")
    ap.add_argument("--val", type=int, default=12, help="examples kept back for validation")
    a = ap.parse_args()
    index = st.load_index()
    rows = {}
    for folder in sorted(RESULT.glob(f"{a.teacher}_qwen_student*")):
        for line in open(folder / "results.jsonl", encoding="utf-8"):
            r = json.loads(line)
            rows[r["story_id"]] = r  # a later part or re-run replaces an earlier one
    kept = []
    dropped = {}
    for sid in sorted(rows):
        r = rows[sid]
        ratio = r["metrics"]["words_adapted"] / r["metrics"]["words_source"]
        if ratio < a.min_length or not r["adapted_title"]:
            dropped[sid] = round(ratio, 2)
            continue
        story = st.load_story(sid, index=index)
        msgs = zeroShot.build_messages(story, CulturalProfile.model_validate(r["profile"]))
        msgs.append({"role": "assistant", "content": f"TITLE: {r['adapted_title']}\n\n{r['adapted_text']}"})
        kept.append({"story_id": sid, "messages": msgs})
    random.Random(20261112).shuffle(kept)
    val = kept[:a.val]
    train = kept[a.val:]
    out = STUDENT / a.teacher  # one folder per teacher, so two exports do not overwrite each other
    out.mkdir(parents=True, exist_ok=True)
    write_jsonl(out / "train.jsonl", train)
    write_jsonl(out / "val.jsonl", val)
    tests = []
    for set_name in ("test", "test2"):
        ids = story_ids(set_name)
        profs = set_profiles(set_name, ids)
        for sid in ids:
            story = st.load_story(sid, index=index)
            tests.append({"story_id": sid, "set": set_name, "profile": profs[sid].model_dump(mode="json"),
                          "words_source": len(story.text.split()),
                          "messages": zeroShot.build_messages(story, profs[sid])})
    write_jsonl(out / "test_prompts.jsonl", tests)
    # the same test stories with the full few_shot_rules_v2 prompt (4 examples + guidance R1-R14), for the untrained
    # Qwen3-8B baseline on Colab ("does training beat simply giving the small model the best prompt?")
    examples = fewShot.load_examples(index=index)
    fewshot_tests = []
    for x in tests:
        story = st.load_story(x["story_id"], index=index)
        y = dict(x)
        y["messages"] = fewShot.build_messages(story, CulturalProfile.model_validate(x["profile"]), examples, rules=2)
        fewshot_tests.append(y)
    write_jsonl(out / "test_prompts_fewshot.jsonl", fewshot_tests)
    summary = {"teacher": a.teacher, "teacher_stories": len(rows), "kept": len(kept), "train": len(train),
               "val": len(val), "dropped (too short or no title)": dropped, "min_length": a.min_length,
               "test_prompts": len(tests)}
    (out / "export_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    shown = dict(summary)
    del shown["dropped (too short or no title)"]
    print(json.dumps(shown), f"dropped {len(dropped)}")


if __name__ == "__main__":
    main()
