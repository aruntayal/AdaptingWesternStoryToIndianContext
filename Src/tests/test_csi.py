import json

import csi
import csiScore
from csi import CSIItem
from llm import LLMClient, Response
from schemas import Scene, Story

STORY = Story(id="t", title="A Winter Tale", source_culture="western", text="", scenes=[
    Scene(scene_id="t_01", text="On Christmas Eve Mrs. Higgins baked a plum pudding and paid a shilling for holly."),
    Scene(scene_id="t_02", text="At church the parson spoke of “Christmas” joy, and Tom went sledging in the snow."),
])


def item(scene, span, cat="material_culture", level=2):
    return CSIItem("t", scene, span, cat, level)


def test_scheme_has_thirteen_categories():
    assert len(csi.load_scheme()["categories"]) == 13


def test_align_ignores_case_and_curly_quotes():
    text = STORY.scenes[1].text
    a = csi.align(item("t_02", "Parson"), text)
    assert text[a.start:a.end] == "parson"
    b = csi.align(item("t_02", '"Christmas" joy'), text)
    assert "Christmas" in text[b.start:b.end]
    assert csi.align(item("t_02", "turkey"), text).start is None


def test_parse_reports_problems():
    reply = "```json\n" + json.dumps({"items": [
        {"scene_id": "t_01", "span": "plum pudding", "category": "material_culture", "foreignness": 3},
        {"scene_id": "t_09", "span": "x", "category": "names", "foreignness": 1},
        {"scene_id": "t_01", "span": "holly", "category": "plants", "foreignness": 5}]}) + "\n```"
    items, problems = csi.parse_items(reply, STORY)
    assert len(items) == 2 and items[0].entity == "plum pudding"
    assert len(problems) == 3


def test_detect_with_fake_model(tmp_path):
    reply = json.dumps({"items": [
        {"scene_id": "t_01", "span": "Christmas Eve", "category": "festivals_rituals", "foreignness": 2, "entity": "Christmas"},
        {"scene_id": "t_02", "span": "sledging", "category": "social_culture", "foreignness": 3}]})
    client = LLMClient(tmp_path / "c", tmp_path / "l.jsonl", backend=lambda req: Response(reply, 10, 10, 0.01))
    rec = csi.detect(STORY, client, "fake/model", "t")
    assert len(rec["items"]) == 2 and rec["problems"] == []
    assert all(it["start"] is not None for it in rec["items"])


def test_score():
    gold = [item("t_01", "plum pudding", level=3), item("t_01", "shilling", "currency_units", 3),
            item("t_02", "parson", "institutions", 2)]
    pred = [item("t_01", "pudding", level=3),                    # overlaps: a match
            item("t_01", "shilling", "material_culture", 2),     # match, wrong category and level
            item("t_02", "snow", "ecology", 2)]                  # not in gold
    csi.align_all(gold, STORY)
    csi.align_all(pred, STORY)
    s = csiScore.score({"t": gold}, {"t": pred})
    assert s["matched"] == 2 and s["span"]["f1"] == 0.667
    assert s["span_and_category"]["precision"] == 0.333 and s["same_foreignness"] == 0.5
    assert csiScore.score({"t": gold}, {"t": pred}, min_level=3)["gold"] == 2


def test_read_sheet(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("scene_id,span,category,foreignness,kind,entity,note\n"
                 "t_01,plum pudding,material_culture,3,word,pudding,\n,,,,,,\nt_02,parson,institutions,x,situation,,\n",
                 encoding="utf-8-sig")
    items = csiScore.read_sheet(p)
    assert len(items) == 2 and items[0].foreignness == 3
    assert items[1].foreignness == 0 and items[1].kind == "situation" and items[0].kind == "word"
