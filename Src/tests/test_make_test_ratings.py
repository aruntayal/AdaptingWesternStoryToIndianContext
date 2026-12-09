import csv

import makeTestRatings as mt


def test_story_pick_is_fixed_and_covers_every_group():
    ids, groups = mt.pick_stories()
    assert ids == mt.pick_stories()[0]  # same seed, same stories
    assert len(ids) == 10 and len(set(ids)) == 10
    assert all(sum(g == x for g in groups.values()) >= 2 for x in set(groups.values()))
    assert len(set(groups.values())) == 4


def test_make_and_collect_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(mt, "RATINGS", tmp_path)
    args = type("A", (), {"seed": 7, "n": 10, "raters": ["r1", "r2"], "judge": "no_such_judge"})()
    mt.make(args)
    sheet = tmp_path / "test_sheet_7"
    assert len(list((sheet / "stories").glob("S*.txt"))) == 10
    text = (sheet / "stories" / "S01.txt").read_text(encoding="utf-8")
    assert "ORIGINAL STORY" in text and "VERSION C" in text
    for name in mt.RUNS:  # blind: no system name in any story file
        assert name not in text
    for rater, fit in (("r1", "4"), ("r2", "3")):
        p = sheet / f"ratings_{rater}.csv"
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        for r in rows:
            r.update(fit=fit, plot="5", major="0", offensive="0", rank="1")
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=mt.FIELDS)
            w.writeheader()
            w.writerows(rows)
    mt.collect(args)
    out = (tmp_path / "test_results_7.md").read_text(encoding="utf-8")
    assert "| few_shot_rules | 3.50 | 5.00 |" in out
