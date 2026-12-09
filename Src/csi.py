import json
import re

from config import CONFIGS, load_yaml
from llm import Request

PROMPT_VERSION = "csi/v3"  # v2 added rules on repeats, names, idioms, units; v3 drops the item count and lists what is not a CSI
FIELDS = ["scene_id", "span", "category", "foreignness", "kind", "entity", "note"]


def load_scheme():
    return load_yaml(CONFIGS / "csi_categories.yaml")


class CSIItem:
    """One culture-specific item found in a scene."""

    def __init__(self, story_id, scene_id, span, category, foreignness, kind="word", entity="", note="",
                 start=None, end=None):
        self.story_id = story_id
        self.scene_id = scene_id
        self.span = span
        self.category = category
        self.foreignness = foreignness
        self.kind = kind  # "word": named by a word or name; "situation": a behaviour or situation with no single word
        self.entity = entity
        self.note = note
        self.start = start  # where the span is in the scene text (set by align)
        self.end = end

    def to_dict(self):
        return {"story_id": self.story_id, "scene_id": self.scene_id, "span": self.span,
                "category": self.category, "foreignness": self.foreignness, "kind": self.kind,
                "entity": self.entity, "note": self.note, "start": self.start, "end": self.end}


QUOTES = str.maketrans("’‘“”", "''\"\"")


def plain(text):
    """Lower case, straight quotes: used only to find spans, so the length must not change."""
    return text.translate(QUOTES).lower()


def align(item, scene_text):
    """Find the item's span in the scene text and set start/end (left None if not found)."""
    span = " ".join(item.span.split())  # a line break counts as a space
    span = plain(span.strip("\"'.,;:!?“”‘’"))
    pos = -1
    if span:
        pos = plain(scene_text).find(span)
    if pos >= 0:
        item.start = pos
        item.end = pos + len(span)
    return item


def align_all(items, story):
    scenes = {}
    for sc in story.scenes:
        scenes[sc.scene_id] = sc.text
    for it in items:
        if it.scene_id in scenes:
            align(it, scenes[it.scene_id])
    return items


PROMPT = """Find the culture-specific items (CSIs) in the story below.

A CSI is a word, phrase or described situation whose meaning depends on the culture of the story's \
original setting, so that the target reader would find it foreign or read it differently.

Target reader: {reader}

Categories (use the key on the left):
{categories}
If two fit, prefer in this order: names, festivals_rituals, currency_units, social_norms, then the others.

Foreignness for the target reader:
{levels}

Rules:
- The story is split into scenes marked [scene_id]. List each item once per scene, at its first \
mention there. If it comes back in a later scene, list it again for that scene. Go through the scenes \
one by one; do not skip an item just because you listed it in an earlier scene.
- Names: list every personal name, nickname and place name in every scene where it appears.
- Language: list idioms, slang, dialect words, oaths and sayings ("smoke-ho", "by Jove", "a pretty penny").
- Money and measures: list every coin, price, unit of weight, length or volume ("shilling", "mile", "pint").
- Habits and manners: list greetings, forms of address, table manners, gestures and dress that belong \
to the original culture.
- NOT CSIs (leave them out): everyday objects an Indian reader also has (needle, knife, axe, pocket, \
bottle); common animals and plants also found in India (apple, ants, snails, dog); months, dates, clock \
times and plain numbers; ordinary actions (ran away, set out, tied its legs); family words (daughter, \
mother); violence or cruelty in the plot unless the act itself is taboo in Indian culture.
- "span": copied exactly from the text, as short as possible ("plum pudding", not "a large plum pudding").
- "kind": "word" when a word or name points to the item; "situation" when it is a behaviour or situation \
with no single word for it (e.g. a girl going out alone with a young man): then copy the shortest clause that shows it.
- "entity": a short name, the same in every scene ("Christmas" for "Christmas Eve" and "Christmas Day").
- Include level-1 items. Universal things (bread, a river, a king in a fairy tale) are not CSIs.
- "note": at most eight words on why.

Reply with JSON only:
{{"items": [{{"scene_id": "...", "span": "...", "category": "...", "foreignness": 2, "kind": "word", \
"entity": "...", "note": "..."}}]}}

STORY TITLE: {title}

{scenes}
"""


def build_messages(story):
    scheme = load_scheme()
    cat_lines = []
    for k, v in scheme["categories"].items():
        examples = ", ".join(str(x) for x in v["examples"][:4])
        cat_lines.append(f"- {k}: {v['define']} (e.g. {examples})")
    level_lines = []
    for k, v in scheme["foreignness"].items():
        level_lines.append(f"- {k}: {v}")
    scene_parts = []
    for sc in story.scenes:
        scene_parts.append(f"[{sc.scene_id}]\n{sc.text}")
    user = PROMPT.format(reader=scheme["target_reader"], categories="\n".join(cat_lines),
                         levels="\n".join(level_lines), title=story.title, scenes="\n\n".join(scene_parts))
    return [{"role": "system", "content": "You annotate culture-specific items in stories carefully."},
            {"role": "user", "content": user}]


def read_json(text):
    """The JSON in a model reply, with or without a ```json fence."""
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        return json.loads(m.group(0))
    return json.loads(text)


def parse_items(text, story):
    """Items from the model's reply, and a list of problems worth looking at."""
    scenes = set()
    for sc in story.scenes:
        scenes.add(sc.scene_id)
    categories = load_scheme()["categories"]
    items = []
    problems = []
    for r in read_json(text).get("items", []):
        sid = str(r.get("scene_id", "")).strip("[] ")
        cat = str(r.get("category", "")).lower()
        if sid not in scenes:
            problems.append(f"unknown scene {sid!r} for {r.get('span')!r}")
            continue
        if cat not in categories:
            problems.append(f"unknown category {cat!r} for {r.get('span')!r}")
        level = str(r.get("foreignness"))
        if level not in ("1", "2", "3"):
            problems.append(f"bad foreignness {level!r} for {r.get('span')!r}")
            level = "2"
        span = str(r.get("span", ""))
        kind = "word"
        if str(r.get("kind", "")).lower() == "situation":
            kind = "situation"
        entity = r.get("entity") or span
        items.append(CSIItem(story.id, sid, span, cat, int(level), kind, entity, r.get("note", "")))
    return items, problems


def detect(story, client, model, label="", **params):
    """Run the detector on one story and return a record for items.jsonl."""
    settings = {"temperature": 0.0, "max_tokens": 16384}
    settings.update(params)
    req = Request(model, build_messages(story), settings, 0)
    resp = client.call(req, role="csi:" + label)
    try:
        items, problems = parse_items(resp.text, story)
    except (json.JSONDecodeError, AttributeError) as e:
        items = []
        problems = [f"reply was not JSON: {e}"]
    if not items:  # an empty list is never right for a story; ask once more
        retry_settings = dict(settings)
        retry_settings["temperature"] = 0.3
        req = Request(model, build_messages(story), retry_settings, 0)
        resp = client.call(req, role="csi_retry:" + label)
        try:
            items, problems = parse_items(resp.text, story)
            problems.append("first reply had no items; retried")
        except (json.JSONDecodeError, AttributeError) as e:
            problems.append(f"retry reply was not JSON: {e}")
    align_all(items, story)
    for it in items:
        if it.start is None:
            problems.append(f"span not found in {it.scene_id}: {it.span!r}")
    return {"story_id": story.id, "model": model, "label": label, "prompt": PROMPT_VERSION,
            "items": [it.to_dict() for it in items], "problems": problems, "cost": resp.cost,
            "completion_tokens": resp.completion_tokens}
