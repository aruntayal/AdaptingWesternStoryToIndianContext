import cultureJudge as cj


def test_parse_rating_tidies_and_derives_major():
    r = cj.parse_rating({"problems": [{"code": "m3 ", "quote": "Diwali tree", "why": "no such thing", "major": "true"},
                                      {"code": "M7", "quote": "x", "why": "y", "major": False}],
                         "fit": "2", "plot": 4.6, "major": 0, "offensive": 0})
    assert (r["fit"], r["plot"]) == (2, 5)
    assert r["major"] == 1  # a major problem is listed, even though "major" says 0
    assert r["codes"] == ["M3"]  # only major problems give codes


def test_parse_rating_rejects_bad_scores():
    assert cj.parse_rating({"fit": 7, "plot": 3}) is None
    assert cj.parse_rating({"fit": "good", "plot": 3}) is None
    assert cj.parse_rating(None) is None
    assert cj.parse_rating({"fit": 4, "plot": 5})["major"] == 0  # no problems listed


def test_kappa():
    assert cj.kappa([1, 1, 0, 0], [1, 1, 0, 0]) == 1.0
    assert cj.kappa([1, 0, 1, 0], [0, 1, 0, 1]) == -1.0
    assert cj.kappa([1, 1, 1], [1, 1, 1]) is None  # no variation: undefined


def test_judge_pass_uses_the_pilot_rule():
    ok = {"fit": 4, "plot": 4, "major": 0, "offensive": 0}
    assert cj.judge_pass(ok)
    assert not cj.judge_pass({**ok, "fit": 3})
    assert not cj.judge_pass({**ok, "major": 1})
    assert not cj.judge_pass({**ok, "offensive": 1})


def test_read_human_has_two_raters_for_all_40_items():
    h = cj.read_human()
    assert len(h) == 40
    assert all(set(v) == {"reviewer_1", "reviewer_2"} for v in h.values())
    r = h[("qwen", "andersen_the_little_match_girl")]["reviewer_1"]
    assert (r["fit"], r["major"], r["codes"]) == (2, 1, ["M2", "M3"])


def test_agreement_report_has_every_section():
    def rating(fit, major, codes):
        return {"fit": fit, "plot": 5, "major": major, "offensive": 0, "codes": codes}
    items = [{"system": s, "judge": rating(f, m, c),
              "humans": {"reviewer_1": rating(f, m, c), "reviewer_2": rating(max(1, f - 1), m, c)}}
             for s, f, m, c in [("a", 4, 0, []), ("a", 2, 1, ["M1"]), ("b", 3, 1, ["M3"]), ("b", 5, 0, [])]]
    text = "\n".join(cj.agreement(items))
    for part in ("### fit", "### plot", "### major", "### offensive", "### pass rule", "### problem codes", "### system means"):
        assert part in text
    assert "| judge vs reviewer_1 | 1.0 |" in text  # identical fit ratings: Spearman 1


def test_prefer_asks_both_orders_and_cancels_position_bias(tmp_path):
    from llm import LLMClient, Response
    from schemas import Story

    def run(answers):
        it = iter(answers)
        judge = cj.CultureJudge(LLMClient(tmp_path / f"c{len(list(tmp_path.iterdir()))}", tmp_path / "l.jsonl",
                                          backend=lambda req: Response(next(it))), "fake/model")
        story = Story(id="s", title="T", text="orig", source_culture="w")
        return judge.prefer(story, {"target": "a village", "era": "folk-tale"}, ("ta", "text a"), ("tb", "text b"))

    always_a = run(['{"better": "A"}', '{"better": "A"}'])  # picks whatever comes first: pure position bias
    assert always_a == {"score": 0, "votes": [1, -1], "consistent": False}
    real = run(['{"better": "A"}', '{"better": "B"}'])  # prefers the same adaptation in both orders
    assert real == {"score": 1, "votes": [1, 1], "consistent": True}
    assert run(['{"better": "same"}', '{"better": "A"}'])["score"] == -1  # one vote for b, one undecided
    assert run(['{"better": "maybe"}', '{"better": "maybe"}', '{"better": "x"}', '{"better": "y"}']) is None


def test_identical_adaptations_are_judged_once(tmp_path):
    from llm import LLMClient, Response
    from schemas import Story
    calls = []

    def backend(req):
        calls.append(1)
        return Response('{"problems": [], "fit": %d, "plot": 5, "major": 0, "offensive": 0}' % (3 + len(calls) % 2))

    judge = cj.CultureJudge(LLMClient(tmp_path / "c", tmp_path / "l.jsonl", backend=backend), "fake/model")
    story = Story(id="s", title="T", text="orig", source_culture="w")
    prof = {"target": "a village", "era": "folk-tale"}
    out = cj.rate_all(judge, [(story, prof, "t", "same text"), (story, prof, "t", "same text"),
                              (story, prof, "t", "other text")], workers=4)
    assert len(calls) == 2  # two distinct texts
    assert out[0] == out[1]  # identical texts, identical scores
