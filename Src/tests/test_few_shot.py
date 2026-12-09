import pytest

import zeroShot
import fewShot
from config import DATA
from llm import LLMClient, Response
from schemas import Story
from settings import profile_for

pytestmark = pytest.mark.skipif(not (DATA / "Examples" / "b1_examples.json").exists(),
                                reason="run Src/makeB1Examples.py first")

STORY = Story(id="s1", title="The Tea Party", text="Jack drank tea at five.", source_culture="western")
calls = []


def fake_backend(req):
    calls.append(req)
    return Response("TITLE: Chai Time\n\nRamesh drank chai at five.", 50, 10, 0.001)


def test_examples_are_reserved_and_not_in_the_pilot():
    ex = fewShot.load_examples()
    assert len(ex) == 4
    assert not {e.story.id for e in ex} & fewShot.pilot_ids()


def test_example_adaptations_are_complete_and_close_in_length():
    for e in fewShot.load_examples():
        ratio = len(e.adapted_text.split()) / len(e.story.text.split())
        assert 0.8 <= ratio <= 1.25, (e.story.id, ratio)
        assert e.adapted_title and e.adapted_title.lower() != e.story.title.lower()


def test_example_adaptations_leave_no_source_culture_words():
    for e in fewShot.load_examples():
        for word in ("Princess", "Prince ", "Grimm", "Andersen", "feather", "half-pence", "earthenware",
                     "dollar", "lemonade", "garage", "driveway", "Mrs.", "Mr.", "Main Street", "Thanksgiving", "turkey"):
            assert word not in e.adapted_text, (e.story.id, word)


def test_the_written_example_states_where_it_came_from():
    import json
    rows = {r["story_id"]: r for r in json.loads(fewShot.EXAMPLES_FILE.read_text(encoding="utf-8"))}
    row = rows["synthetic_b1_garage_sale"]
    assert "Written by Claude" in row["source_provenance"] and "never in any evaluation" in row["source_provenance"]
    assert row["story_id"] not in fewShot.pilot_ids()


def test_prompt_is_b0_prompt_plus_examples():
    ex = fewShot.load_examples()
    prof = profile_for("S5", fewShot.load_map(fewShot.CONFIGS / "setting_map.yaml"))
    msgs = fewShot.build_messages(STORY, prof, ex)
    base = zeroShot.build_messages(STORY, prof)
    assert msgs[0] == base[0]
    assert msgs[1]["content"].endswith(base[1]["content"])
    assert all(f"EXAMPLE {i}" in msgs[1]["content"] for i in (1, 2, 3))
    assert ex[0].adapted_text in msgs[1]["content"] and ex[1].story.text in msgs[1]["content"]


def test_run_labels_results_b1_and_caches(tmp_path):
    ex = fewShot.load_examples()
    prof = profile_for("S5", fewShot.load_map(fewShot.CONFIGS / "setting_map.yaml"))
    items = fewShot.build_items([STORY], {"s1": prof}, "m", ex)
    client = LLMClient(tmp_path / "cache", tmp_path / "ledger.jsonl", backend=fake_backend)
    (_, res), = fewShot.run_live(items, client, "lab")
    assert res.system == "few_shot" and "b1" in res.prompt_hashes and "b0" not in res.prompt_hashes
    assert res.adapted_title == "Chai Time"
    n = len(calls)
    fewShot.run_live(items, client, "lab")
    assert len(calls) == n
