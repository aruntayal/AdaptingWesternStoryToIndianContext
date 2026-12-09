import json

import skeleton
from llm import LLMClient, Response
from schemas import Scene, Story

STORY = Story(id="t", title="The Carving Knife", source_culture="western", text="word " * 600, scenes=[
    Scene(scene_id="t_01", text="Daniel left home after a quarrel. His mother writes that his father is ill."),
    Scene(scene_id="t_02", text="Daniel comes home for the feast. His father hands him the knife."),
])
SK = {"characters": [{"id": "C1", "name": "Daniel", "role": "the son", "relationships": [{"to": "C2", "relation": "son"}]},
                     {"id": "C2", "name": "Father", "role": "the proud father"}],
      "events": [{"id": "E1", "scene_id": "t_01", "summary": "The son leaves after a quarrel."},
                 {"id": "E2", "scene_id": "t_02", "summary": "The son comes home for the feast.", "causes": ["E1"]},
                 {"id": "E3", "scene_id": "t_02", "summary": "The father hands his duty to the son."}],
      "conflict": "Pride.", "resolution": "Reconciled.", "theme": "Love outlasts pride.", "tone": "quiet"}


def fake(present_by_round):
    """Answers the three kinds of prompt; the check answer can change between rounds."""
    state = {"round": 0}

    def call(req):
        text = req.messages[-1]["content"]
        if text.startswith("Write the skeleton"):
            state["round"] += 1
            sk = json.loads(json.dumps(SK))
            sk["tone"] += "!" * state["round"]  # a re-extraction differs, so it is not served from the cache
            return Response(json.dumps(sk), 10, 10, 0.01)
        if text.startswith("Retell"):
            return Response(f"A retold story, take {state['round']}.", 10, 10, 0.001)
        present = present_by_round[min(state["round"], len(present_by_round)) - 1]
        return Response(json.dumps({"present": present}), 10, 10, 0.001)
    return call


ALL = {"E1": True, "E2": True, "E3": True}
LOST = {"E1": True, "E2": True, "E3": False}


def test_outline_text():
    text = skeleton.outline_text(SK)
    assert "Daniel (C1): the son; son of Father" in text and "E2 [t_02]" in text and "because of E1" in text


def test_valid_first_time(tmp_path):
    rec = skeleton.extract(STORY, LLMClient(tmp_path / "c", tmp_path / "l", backend=fake([ALL])), "m")
    assert rec["valid"] and len(rec["attempts"]) == 1


def test_lost_event_gets_one_retry(tmp_path):
    rec = skeleton.extract(STORY, LLMClient(tmp_path / "c", tmp_path / "l", backend=fake([LOST, ALL])), "m")
    assert rec["valid"] and len(rec["attempts"]) == 2


def test_still_lost_after_retry(tmp_path):
    rec = skeleton.extract(STORY, LLMClient(tmp_path / "c", tmp_path / "l", backend=fake([LOST, LOST])), "m")
    assert not rec["valid"] and rec["recall"] == 0.667 and rec["missing"] == ["E3"]
