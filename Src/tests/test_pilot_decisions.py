
import pytest

import decisions as d
import pilot


def R(sid, rater, fit, plot, major=False, off=False):
    return d.Rating(sid, rater, fit, plot, major, off)


def test_pass_needs_all_four_tests():
    assert d.judge_story([R("a", "x", 4, 4), R("a", "y", 5, 4)])["pass"]
    # mean fit 3.5 < 4
    assert d.judge_story([R("a", "x", 4, 4), R("a", "y", 3, 5)])["failed"] == ["fit_ok"]
    # mean plot 4.0 is enough (>=)
    assert d.judge_story([R("a", "x", 5, 5), R("a", "y", 5, 3)])["pass"]


def test_one_raters_major_or_offensive_tick_fails_the_story():
    assert d.judge_story([R("a", "x", 5, 5), R("a", "y", 5, 5, major=True)])["failed"] == ["no_major_problem"]
    assert d.judge_story([R("a", "x", 5, 5, off=True), R("a", "y", 5, 5)])["failed"] == ["not_offensive"]


@pytest.mark.parametrize("n_pass,expected", [(20, "Adapts well"), (16, "Adapts well"),
                                             (15, "Mixed"), (11, "Mixed"),
                                             (10, "Does not adapt well"), (0, "Does not adapt well")])
def test_verdict_bands_for_20_stories(n_pass, expected):
    assert d.verdict(n_pass, 20).startswith(expected)


@pytest.mark.xfail(reason="the Wikidata word list behind the CSI-density proxy changed after the pilot was frozen, so re-drawing picks a different story; the frozen list Data/Pilot/pilot_ids_frozen_2026-10-07.json is what every run uses", strict=False)
def test_pilot_trace_reproduces_frozen_selection():
    """The rule redraws exactly the 20 frozen ids."""
    import json

    import pickPilot
    from config import PILOT, STORIES

    frozen_file = PILOT / "pilot_ids_frozen_2026-10-07.json"
    if not (STORIES / "index.csv").exists() or not frozen_file.exists():
        pytest.skip("run Src/splitStories.py and Src/pickPilot.py first")
    rows = pilot.trace(pickPilot.load_pool(), pickPilot.reserved_ids())
    assert sorted(r["id"] for r in rows if r["decision"] == "picked") == sorted(json.loads(frozen_file.read_text()))
