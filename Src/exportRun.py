from __future__ import annotations

import hashlib
import json
import sys

import zeroShot
import fewShot
import stories as st
from config import RESULT
from llm import Request
from schemas import CulturalProfile


def export(run_dir) -> int:
    rows = [json.loads(l) for l in (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    index = st.load_index()
    examples = fewShot.load_examples(index=index) if summary["prompt"].startswith("b1") else []
    out = run_dir / "stories"
    out.mkdir(exist_ok=True)
    for r in rows:
        story = st.load_story(r["story_id"], index=index)
        profile = CulturalProfile.model_validate(r["profile"])
        if summary["prompt"].startswith("b1"):
            messages, version, key = fewShot.build_messages(story, profile, examples), fewShot.PROMPT_VERSION, "b1"
        else:
            messages, version, key = zeroShot.build_messages(story, profile), zeroShot.PROMPT_VERSION, "b0"
        same = hashlib.sha256((version + Request(summary["model"], messages, {}, 0).prompt_hash())
                              .encode()).hexdigest()[:16] == r["prompt_hashes"][key]
        p = r["profile"]
        head = [f"STORY: {r['story_id']}", f"MODEL: {summary['model']}   PROMPT VERSION: {summary['prompt']}",
                f"SETTING: {p['setting_id']} · {p['target']} · {p['era']}",
                (f"WORDS: source {r['metrics']['words_source']:.0f}, adapted {r['metrics']['words_adapted']:.0f}   "
                 f"COST: ${r['cost']:.4f}"),
                f"PROMPT CHECK: {'identical to the request sent' if same else 'REBUILT PROMPT DIFFERS from the request sent (prompt or story text changed since the run)'}"]
        parts = ["\n".join(head), "=" * 70 + "\nPROMPT (system)\n" + "=" * 70 + "\n" + messages[0]["content"],
                 "=" * 70 + "\nPROMPT (user)\n" + "=" * 70 + "\n" + messages[1]["content"],
                 "=" * 70 + "\nADAPTED TITLE\n" + "=" * 70 + "\n" + (r.get("adapted_title") or "(none)"),
                 "=" * 70 + "\nADAPTED STORY\n" + "=" * 70 + "\n" + r["adapted_text"]]
        (out / f"{r['story_id']}.txt").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return len(rows)


def main() -> None:
    names = sys.argv[1:] or sorted(p.name for p in [*RESULT.glob("b0_*"), *RESULT.glob("b1_*"), *RESULT.glob("zero_shot_*"), *RESULT.glob("few_shot_*")] if (p / "results.jsonl").exists())
    for name in names:
        print(name, export(RESULT / name), "files ->", RESULT / name / "stories")


if __name__ == "__main__":
    main()
