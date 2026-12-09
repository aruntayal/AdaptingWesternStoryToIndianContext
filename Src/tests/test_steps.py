import csv
import json

import config
import segmentScenes
import splitStories
import stories


def _setup(tmp_path, monkeypatch):
    raw, st_dir, sc_dir = tmp_path / "raw", tmp_path / "Stories", tmp_path / "Scenes"
    raw.mkdir()
    book = ("\nCONTENTS\n\n  THE FOX\n\n  THE CROW\n\n\n\nTHE FOX\n\nA fox ran.\nIt ran far.\n\n"
            "[Illustration: a fox]\n\nThe end.\n\nTHE CROW\n\nA crow sat.\n\n* * *\n\nIt flew.\n")
    (raw / "tiny.txt").write_text(book, encoding="utf-8")
    monkeypatch.setattr(splitStories, "COLLECTIONS", {"tiny": (1, "Tiny", 1900, "fable")})
    monkeypatch.setattr(splitStories, "SPLIT_OPTIONS", {})
    for mod in (splitStories, segmentScenes, stories, config):
        for name, val in (("STORIES", st_dir), ("SCENES", sc_dir)):
            if hasattr(mod, name):
                monkeypatch.setattr(mod, name, val)
    monkeypatch.setattr(splitStories, "RAW", raw)
    return st_dir, sc_dir


def test_one_file_per_story_then_scenes_from_those_files(tmp_path, monkeypatch):
    st_dir, sc_dir = _setup(tmp_path, monkeypatch)
    splitStories.main()
    files = sorted(p.name for p in (st_dir / "tiny").glob("*.txt"))
    assert files == ["tiny_the_crow.txt", "tiny_the_fox.txt"]
    title, text = stories.read_story_file(st_dir / "tiny" / "tiny_the_fox.txt")
    assert title == "THE FOX" and "Illustration" not in text and text.startswith("A fox ran. It ran far.")
    rows = list(csv.DictReader(open(st_dir / "index.csv", encoding="utf-8")))
    assert [r["story_id"] for r in rows] == ["tiny_the_crow", "tiny_the_fox"]

    segmentScenes.main()
    d = json.loads((sc_dir / "tiny" / "tiny_the_crow.json").read_text(encoding="utf-8"))
    assert [s["scene_id"] for s in d["scenes"]] == ["tiny_the_crow_01", "tiny_the_crow_02"]  # split at "* * *"
    assert stories.load_story("tiny_the_crow").scenes[0].text == "A crow sat."


def test_a_book_that_cannot_be_split_is_reported_and_the_rest_still_runs(tmp_path, monkeypatch):
    st_dir, _ = _setup(tmp_path, monkeypatch)
    (tmp_path / "raw" / "bad.txt").write_text("no contents here, just prose.\n", encoding="utf-8")
    monkeypatch.setattr(splitStories, "COLLECTIONS", {"bad": (2, "Bad", 1900, "x"), "tiny": (1, "Tiny", 1900, "fable")})
    splitStories.main()
    report = list(csv.DictReader(open(st_dir / "split_report.csv", encoding="utf-8")))
    assert [r["collection"] for r in report] == ["bad", "tiny"] and "not split" in report[0]["warnings"]
    assert (st_dir / "tiny" / "tiny_the_fox.txt").exists()
