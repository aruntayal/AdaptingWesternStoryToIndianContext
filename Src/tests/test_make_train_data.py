import json

import makeTrainData as mt
import stories as st
from settings import load_map, profile_for
from config import CONFIGS

ROW = {"adapted_title": "Ramu", "adapted_text": "word " * 900, "metrics": {"words_adapted": 900.0, "words_source": 1000.0}}


def rating(**kw):
    return {"fit": "4", "plot": "5", "offensive": "0", **kw}


def test_filter():
    assert mt.keep(rating(), ROW) == (True, "")
    assert mt.keep(rating(fit="3"), ROW)[0] is True   # D25: fit >= 3
    assert mt.keep(rating(fit="2"), ROW)[0] is False
    assert mt.keep(rating(plot="3"), ROW)[0] is False
    assert mt.keep(rating(offensive="1"), ROW)[0] is False
    short = {**ROW, "metrics": {"words_adapted": 700.0, "words_source": 1000.0}}
    assert mt.keep(rating(), short) == (False, "length 0.70")
    assert mt.keep(None, ROW)[0] is False


def test_example_is_a_chat_with_the_zero_shot_rules_prompt():
    story = st.load_story("grimm_clever_hans")
    prof = profile_for("S3", load_map(CONFIGS / "setting_map.yaml"))
    ex = mt.example(story, prof, ROW, "hybrid", rating())
    roles = [m["role"] for m in ex["messages"]]
    assert roles == ["system", "user", "assistant"]
    assert ex["messages"][1]["content"].startswith("Follow these rules")  # rules, no worked examples
    assert "Here are 4 worked examples" not in ex["messages"][1]["content"]
    assert ex["messages"][2]["content"].startswith("TITLE: Ramu\n\n")
    json.dumps(ex)  # serialisable


def test_import_turns_notebook_outputs_into_a_run_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "RESULT", tmp_path)
    prompts = [json.loads(l) for l in open(mt.TRAIN / "eval_prompts.jsonl", encoding="utf-8")][:2]
    out = tmp_path / "student.jsonl"
    out.write_text("".join(json.dumps({"set": p["set"], "story_id": p["story_id"],
                                       "text": "TITLE: Naya Naam\n\nOnce upon a time."}) + "\n" for p in prompts))
    args = type("A", (), {"file": out, "name": "tiny"})()
    mt.import_outputs(args)
    folders = list(tmp_path.glob("student_tiny_*"))
    assert folders
    row = json.loads((folders[0] / "results.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["system"] == "student_tiny" and row["adapted_title"] == "Naya Naam"
    assert row["adapted_text"] == "Once upon a time." and row["profile"]["target"]


def test_fallback_filter_also_rejects_major_problems():
    assert mt.keep(rating(fit="3"), ROW, fit_min=3, no_major=True) == (True, "")
    assert mt.keep(rating(fit="3", major="1"), ROW, fit_min=3, no_major=True) == (False, "major problem")
    assert mt.keep(rating(fit="3", major="1"), ROW, fit_min=3) == (True, "")  # main rule ignores major
