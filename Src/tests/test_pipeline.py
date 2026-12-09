import json

import pytest

import kb
import pipeline
import planner
import critics
from llm import LLMClient, Response
from schemas import CulturalProfile, Scene, Story

STORY = Story(id="t", title="A Winter Gift", source_culture="western", text="word " * 120, scenes=[
    Scene(scene_id="t_01", text="At Christmas Tom had only a shilling for his mother's present."),
    Scene(scene_id="t_02", text="On Christmas morning she wept with joy at the little gift."),
])
PROFILE = CulturalProfile(setting="urban", era="present-day", state="uttar-pradesh", setting_id="S6",
                          target="a district town in Uttar Pradesh")
DIWALI = kb.find("Diwali")[0]["id"]


def _fake_encode(texts):
    """Stand-in for the sentence-embedding model: a bag of words hashed into 64 numbers."""
    import numpy as np
    out = np.zeros((len(texts), 64))
    for i, t in enumerate(texts):
        for w in t.lower().split():
            out[i, hash(w) % 64] += 1
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


@pytest.fixture(autouse=True)
def no_embedding_model(monkeypatch, tmp_path):
    monkeypatch.setattr(kb, "encode", _fake_encode)
    monkeypatch.setattr(kb, "EMBED_FILE", tmp_path / "kb_embeddings.npy")
    monkeypatch.setattr(kb, "NORM_FILE", tmp_path / "kb_norm_embeddings.npy")
SK = {"characters": [{"id": "C1", "name": "Tom", "role": "a poor boy"}, {"id": "C2", "name": "Mother", "role": "his mother"}],
      "events": [{"id": "E1", "scene_id": "t_01", "summary": "The boy has little money for a festival gift."},
                 {"id": "E2", "scene_id": "t_02", "summary": "The mother is moved by the small gift."}],
      "conflict": "Poverty.", "resolution": "Love matters more.", "theme": "Love.", "tone": "warm"}
ITEMS = {"items": [
    {"scene_id": "t_01", "span": "Christmas", "category": "festivals_rituals", "foreignness": 2, "entity": "Christmas"},
    {"scene_id": "t_01", "span": "shilling", "category": "currency_units", "foreignness": 3, "entity": "shilling"},
    {"scene_id": "t_02", "span": "Christmas morning", "category": "festivals_rituals", "foreignness": 2, "entity": "Christmas"}]}
PLAN = {"setting": {"place": "Ballia", "community": "Hindu", "time_of_year": "Kartik"},
        "plan": [{"entity": "Christmas", "strategy": "localization", "target": "Diwali", "kb_id": DIWALI, "reason": "main family festival"},
                 {"entity": "shilling", "strategy": "localization", "target": "ten rupees", "kb_id": "", "reason": "small coin"}]}


def fake(critic_majors):
    """Answers every stage's prompt. critic_majors: number of major problems in each cultural review."""
    calls = {"critic": 0, "write": []}

    def call(req):
        t = req.messages[-1]["content"]
        if t.startswith("Write the skeleton"):
            return Response(json.dumps(SK), 1, 1, 0.01)
        if t.startswith("Retell"):
            return Response("A boy gives his mother a small gift.", 1, 1, 0)
        if t.startswith("For each event below"):
            return Response(json.dumps({"present": {"E1": True, "E2": True}}), 1, 1, 0)
        if t.startswith("Find the culture-specific items"):
            return Response(json.dumps(ITEMS), 1, 1, 0.01)
        if t.startswith("You are planning"):
            return Response(json.dumps(PLAN), 1, 1, 0.01)
        if t.startswith("You are adapting"):
            calls["write"].append(t)
            n = len(calls["write"])
            if "(1 of 2" in t:
                return Response(f"TITLE: A Diwali Gift\n\nAt Diwali Raju had only ten rupees. (draft {n})", 1, 1, 0.01)
            return Response(f"On Diwali morning his mother wept with joy. (draft {n})", 1, 1, 0.01)
        if t.startswith("You are checking"):
            k = critic_majors[min(calls["critic"], len(critic_majors) - 1)]
            calls["critic"] += 1
            probs = [{"scene_id": "t_02", "span": "wept", "type": "other", "severity": "major", "fix": "make it warmer"}] * k
            return Response(json.dumps({"problems": probs}), 1, 1, 0.01)
        if t.startswith("Below are the key events"):
            return Response(json.dumps({"events": {"E1": "kept", "E2": "kept"}}), 1, 1, 0)
        raise AssertionError("unexpected prompt: " + t[:60])
    return call, calls


def client(tmp_path, backend):
    return LLMClient(tmp_path / "c", tmp_path / "l", backend=backend)


def test_p1_follows_the_plan(tmp_path):
    backend, calls = fake([0])
    result, trace = pipeline.run(STORY, PROFILE, client(tmp_path, backend), "fake/m", critic=False)
    assert result.system == "pipeline" and result.adapted_title == "A Diwali Gift"
    assert trace["rounds"] == [] and len(calls["write"]) == 2
    assert trace["audit"] == {"targets_present": 1.0, "missing_targets": [], "source_left": []}
    assert trace["plan"]["grounded"] == 0.5  # Diwali from the KB, "ten rupees" not


def test_p2_revises_only_the_scene_with_a_major_problem(tmp_path):
    backend, calls = fake([1, 0])
    result, trace = pipeline.run(STORY, PROFILE, client(tmp_path, backend), "fake/m", critic=True)
    assert result.system == "pipeline_critic" and [r["major"] for r in trace["rounds"]] == [1, 0]
    assert len(calls["write"]) == 3 and "FIX THESE PROBLEMS" in calls["write"][-1] and "(2 of 2" in calls["write"][-1]


def test_p2_stops_after_two_revisions(tmp_path):
    backend, calls = fake([1])
    _, trace = pipeline.run(STORY, PROFILE, client(tmp_path, backend), "fake/m", critic=True)
    assert len(trace["rounds"]) == 3 and len(calls["write"]) == 4


def test_plan_keeps_unplanned_entities_and_drops_unknown_kb_ids():
    ents = planner.entities(ITEMS["items"])
    reply = json.dumps({"setting": {}, "plan": [{"entity": "Christmas", "strategy": "localization", "target": "Diwali",
                                                 "kb_id": "item:999999"}]})
    _, rows, problems = planner.parse_plan(reply, ents, kb.load_items())
    assert {r["entity"]: r["strategy"] for r in rows} == {"Christmas": "localization", "shilling": "preservation"}
    assert rows[0]["kb_id"] == "" and len(problems) == 2


def test_fact_check_flags_items_from_another_region():
    plan = {"plan": [{"entity": "Christmas", "target": "Onam", "scenes": ["t_01"]}]}
    assert critics.fact_check(plan)[0]["type"] == "mixed_cultures"


def test_closest_gives_each_entity_its_own_hindi_belt_items():
    items = kb.load_items()
    vecs = kb.item_vectors(items)
    found = kb.closest("lassi a yoghurt drink", items, vecs, k=5)
    assert len(found) == 5 and len({f["item"].lower() for f in found}) == 5
    assert all(set(f["states"]) & set(kb.HINDI_BELT) and f["facet"] not in kb.SKIP_FACETS for f in found)
    msg = planner.build_messages("OUTLINE", planner.entities(ITEMS["items"]), PROFILE, items, [], vecs)[0]["content"]
    assert "Christmas -> " in msg and "shilling -> " not in msg  # the KB has no money items


def test_plan_drops_a_kb_id_that_is_not_the_target():
    ents = planner.entities(ITEMS["items"])
    reply = json.dumps({"setting": {}, "plan": [
        {"entity": "Christmas", "strategy": "localization", "target": "Holi", "kb_id": DIWALI, "reason": "x"}]})
    _, rows, problems = planner.parse_plan(reply, ents, kb.load_items())
    assert rows[0]["kb_id"] == "" and any("dropped" in p for p in problems)


def test_writer_default_is_the_frozen_v2_prompt():
    import writer
    plan = {"setting": {"place": "Kanpur"}, "plan": []}
    first = writer.scene_messages(STORY, 0, ["", ""], "OUTLINE", plan, PROFILE)[0]["content"]
    assert "THE NEXT SCENE IN THE ORIGINAL BEGINS: On Christmas morning" in first
    assert "FOR CONTEXT ONLY" not in first and "Stop where this scene" not in first
