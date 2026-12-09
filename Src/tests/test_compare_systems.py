import compareSystems as cs
from llm import LLMClient, Response


def item(span, category="material_culture"):
    return {"span": span, "category": category, "level": 3}


def test_phrase_left_ignores_case_and_needs_whole_words():
    assert cs.is_left(item("plum pudding"), "She served Plum Pudding at dinner.")
    assert not cs.is_left(item("plum pudding"), "She served kheer at dinner.")
    assert not cs.is_left(item("pint"), "He was painting the wall.")  # inside another word
    assert cs.is_left(item("$20 a week"), "He earned $20 a week then.")  # punctuation at the edge


def test_partial_change_counts_as_changed():
    assert not cs.is_left(item("great white snails"), "The snails crept along.")


def test_names_are_matched_by_capitalised_token_and_case():
    name = item("Mrs. Bebberly Cumble", "names")
    assert cs.is_left(name, "Then Bebberly arrived.")
    assert not cs.is_left(name, "Mrs. Sharma arrived.")  # "Mrs" is in the keep list
    assert not cs.is_left(item("Will", "names"), "He will come.")  # too short, and a common word in lower case
    assert not cs.is_left(item("Hans", "names"), "the hans of the forest")  # names are case-sensitive


def test_curly_apostrophes_match():
    assert cs.is_left(item("o'clock tea"), "at five o’clock tea was served")


def test_left_share():
    share, left = cs.left_share([item("sleigh"), item("farthing")], "a sleigh and a paisa")
    assert share == 0.5 and left == ["sleigh"]
    assert cs.left_share([], "anything") == (None, [])


def test_gold_items_need_two_annotators_and_level_two(tmp_path, monkeypatch):
    head = "scene_id,span,category,foreignness,kind,entity,note\n"
    rows = {"annotator_1": ["s_01,shilling,currency_units,3,word,,", "s_01,bread,material_culture,1,word,,",
                            "s_01,moor,ecology,2,word,,"],
            "annotator_2": ["s_01,Shilling,currency_units,2,Word,,", "s_01,bread,material_culture,2,word,,",
                            "s_02,a girl out alone,social_norms,3,situation,,"]}
    for a, lines in rows.items():
        (tmp_path / a).mkdir()
        (tmp_path / a / "s.csv").write_text(head + "\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.setattr(cs, "GOLD", tmp_path)
    gold = cs.gold_items("s")
    assert [g["span"].lower() for g in gold] == ["shilling"]  # bread: one annotator said 1; moor: only one annotator
    assert gold[0]["level"] == 2  # the lower of the two levels
    assert cs.gold_items("other_story") is None


def test_silver_items_keep_level_three_words_once():
    row = {"trace": {"csi_items": [
        {"span": "sleigh", "category": "material_culture", "foreignness": 3, "kind": "word"},
        {"span": "Sleigh", "category": "material_culture", "foreignness": 3, "kind": "word"},
        {"span": "church", "category": "institutions", "foreignness": 2, "kind": "word"},
        {"span": "went out alone", "category": "social_norms", "foreignness": 3, "kind": "situation"}]}}
    assert [s["span"] for s in cs.silver_items(row)] == ["sleigh"]


def test_plot_scores():
    assert cs.plot_scores({"E1": "kept", "E2": "kept", "E3": "changed", "E4": "missing"}) == \
        {"plot_kept": 0.5, "plot_changed": 0.25, "plot_missing": 0.25}
    assert cs.plot_scores(None)["plot_kept"] is None


def test_judge_reads_verdicts_and_retries_a_bad_reply(tmp_path):
    replies = iter(["not json at all", '{"E1": "kept", "E2": "Changed: the son goes, not the daughter"}'])
    temps = []

    def backend(req):
        temps.append(req.params["temperature"])
        return Response(next(replies))

    judge = cs.Judge(LLMClient(tmp_path / "c", tmp_path / "l.jsonl", backend=backend), "fake/model")
    verdicts = judge.check(["a", "b", "c"], "T", "text")
    assert verdicts == {"E1": "kept", "E2": "changed", "E3": "no answer"}
    assert temps == [0.0, 0.3]  # the retry is a new request, not the cached bad reply


def test_summary_has_all_row_and_intervals():
    rows = [{"set": s, "system": "pipeline", "length_ratio": x, "plot_kept": x, "gold_left": None, "silver_left": 0.1}
            for s, x in [("test", 0.9), ("test", 1.0), ("dev_heldout", 0.7), ("dev_heldout", 1.1)]]
    summary = cs.summarise(rows)
    allrow = next(r for r in summary if r["set"] == "all")
    assert allrow["stories"] == 4 and allrow["length_ratio"] == 0.925 and allrow["shortened"] == 1
    assert allrow["gold_left"] is None and allrow["length_ratio_ci"] is not None


def test_repeat_rate_finds_a_passage_told_twice():
    once = "the old man walked slowly to the river and sat down on the bank to wait for his son"
    assert cs.repeat_rate(once) == 0.0
    assert cs.repeat_rate(once + " then " + once) > 0.3  # 12 of 32 sequences are repeats


def test_extra_systems_are_summarised_after_the_usual_five():
    rows = [{"set": "test", "system": s, "length_ratio": 1.0} for s in ("pipeline_fix", "zero_shot")]
    assert [r["system"] for r in cs.summarise(rows) if r["set"] == "test"] == ["zero_shot", "pipeline_fix"]


def test_copy_rate():
    src = "the old man walked slowly to the river and sat down on the bank to wait for his son"
    assert cs.copy_rate(src, src) == 1.0
    assert cs.copy_rate(src, "ramu walked to the ganga ghat and waited quietly for his son to come home at dusk") == 0.0
