from pathlib import Path

import zeroShot
from llm import LLMClient, Response
from schemas import Story
from settings import KIND, load_map, profile_for

SMAP = load_map(Path(__file__).parents[1] / "configs" / "setting_map.yaml")
STORY = Story(id="s1", title="The Tea Party", text="Jack drank tea at five.", source_culture="western")
calls = []


def fake_backend(req):
    calls.append(req)
    return Response("TITLE: Chai Time\n\nRamesh drank chai at five.", 50, 10, 0.001)


def test_prompt_has_setting_era_and_story():
    u = zeroShot.build_messages(STORY, profile_for("S1", SMAP))[1]["content"]
    assert "raja's or maharaja's kingdom" in u and "folk-tale time" in u
    assert "standard Indian English" in u and "Jack drank tea" in u
    u = zeroShot.build_messages(STORY, profile_for("S5", SMAP))[1]["content"]
    assert "Hindi-belt city" in u and "the present day" in u


def test_parse_reply_with_and_without_title():
    assert zeroShot.parse_reply("TITLE: A\n\nbody") == ("A", "body")
    assert zeroShot.parse_reply("**Title:** A\n\nbody") == ("A", "body")
    assert zeroShot.parse_reply("just a story") == ("", "just a story")


def test_one_item_per_story_then_cached(tmp_path):
    other = Story(id="s2", title="Cab", text="He drove a hansom.", source_culture="western")
    profiles = {"s1": profile_for("S1", SMAP), "s2": profile_for("S5", SMAP)}
    items = zeroShot.build_items([STORY, other], profiles, "m")
    assert [(i.story.id, i.profile.setting_id) for i in items] == [("s1", "S1"), ("s2", "S5")]
    client = LLMClient(tmp_path / "cache", tmp_path / "ledger.jsonl", backend=fake_backend)
    results = zeroShot.run_live(items, client, "lab")
    assert results[0][1].adapted_title == "Chai Time"
    assert results[0][1].adapted_text == "Ramesh drank chai at five." and results[0][1].system == "zero_shot"
    assert results[0][1].metrics["title_found"] == 1.0 and len(calls) == 2
    zeroShot.run_live(items, client, "lab")  # second run reads the cache
    assert len(calls) == 2


def test_every_label_builds_a_profile():
    assert {profile_for(k, SMAP).era for k in KIND} == {"folk-tale", "present-day"}
