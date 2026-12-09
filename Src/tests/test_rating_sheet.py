import csv
import json
from types import SimpleNamespace

import collectRatings
import makeRatingSheet as m
import pytest


def setup(tmp_path, monkeypatch):
    result, pilot, ratings = tmp_path / "Result", tmp_path / "Pilot", tmp_path / "Ratings"
    pilot.mkdir()
    (pilot / "story_settings.json").write_text(json.dumps({
        "s1": {"target": "a village in Uttar Pradesh", "era": "present-day"},
        "s2": {"target": "a raja's kingdom", "era": "folk-tale"}}), encoding="utf-8")
    for label, tag in (("pilot_gemini", "G"), ("pilot_qwen", "Q")):
        run = result / f"b0_{label}_2026"
        run.mkdir(parents=True)
        (run / "summary.json").write_text(json.dumps({"label": label}), encoding="utf-8")
        (run / "results.jsonl").write_text("".join(json.dumps(
            {"story_id": s, "adapted_title": f"T{tag}", "adapted_text": f"{tag} adapted {s}"}) + "\n" for s in ("s1", "s2")),
            encoding="utf-8")
    monkeypatch.setattr(m, "RESULT", result)
    monkeypatch.setattr(m, "PILOT", pilot)
    monkeypatch.setattr(m.st, "load_index", list)
    monkeypatch.setattr(m.st, "load_story", lambda sid, index=None: SimpleNamespace(title=f"Title {sid}", text=f"original {sid}"))
    monkeypatch.setattr(collectRatings, "RATINGS", ratings)
    return ratings


def test_sheet_is_blind_and_key_is_complete(tmp_path, monkeypatch):
    ratings = setup(tmp_path, monkeypatch)
    sheet, key_path, n = m.build(["b0_pilot_gemini_2026", "b0_pilot_qwen_2026"], ["reviewer_1", "reviewer_2"], 1, out_root=ratings)
    assert n == 4
    for f in (sheet / "items").glob("R*.txt"):
        t = f.read_text(encoding="utf-8").lower()
        assert "gemini" not in t and "qwen" not in t and "flag" not in t
        assert "original story: title" in t and "adapted story" in t
    key = collectRatings.read_csv(key_path)
    assert sorted(k["system"] for k in key) == ["gemini", "gemini", "qwen", "qwen"]
    assert (sheet / "ratings_reviewer_1.csv").exists() and (sheet / "ratings_reviewer_2.csv").exists()
    again = m.build(["b0_pilot_gemini_2026", "b0_pilot_qwen_2026"], ["reviewer_1"], 1, out_root=ratings)[1]
    assert [k["code"] for k in collectRatings.read_csv(again)] == [k["code"] for k in key]


def test_collect_joins_key_and_rejects_bad_scores(tmp_path, monkeypatch):
    ratings = setup(tmp_path, monkeypatch)
    sheet, _, _ = m.build(["b0_pilot_gemini_2026", "b0_pilot_qwen_2026"], ["reviewer_1"], 1, out_root=ratings)
    path = sheet / "ratings_reviewer_1.csv"
    rows = collectRatings.read_csv(path)
    with pytest.raises(SystemExit):
        collectRatings.collect(1, out_root=ratings)  # still empty
    for r in rows:
        r.update(fit="4", plot="5", major="0", offensive="0")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    out, n = collectRatings.collect(1, out_root=ratings)
    got = collectRatings.read_csv(out)
    assert n == 4 and {g["system"] for g in got} == {"gemini", "qwen"}
    rows[0]["fit"] = "7"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(SystemExit):
        collectRatings.collect(1, out_root=ratings)
