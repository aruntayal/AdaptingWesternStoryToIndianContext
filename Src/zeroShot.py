import hashlib
import re
import time

from llm import Request
from schemas import AdaptationResult

PROMPT_VERSION = "b0/v2"  # v2: per-story setting and era instead of three fixed profiles

SYSTEM = (
    "You are a skilled literary adapter. You rewrite stories so that they feel native to a "
    "different culture while keeping the story itself intact."
)

USER = """Adapt the story below for this cultural setting.

Setting: {place}. Time: {era}. Language register: {register_text}.

Keep the same plot, the same characters and their relationships, the same conflict, resolution, \
theme and tone. Change what is culturally specific so that it fits the setting: names, food, \
clothing, places, institutions, occupations, money, festivals, customs, forms of address, idioms \
and humour. Leave alone what is already universal. Do not add commentary, notes or explanations. \
Keep the length close to the original.

Reply with the adapted title on the first line as "TITLE: ...", then a blank line, then the \
adapted story and nothing else.

STORY TITLE: {title}

STORY:
{text}
"""

ERA_TEXT = {"present-day": "the present day",
            "folk-tale": "folk-tale time, once upon a time, not tied to any date"}


def describe_place(p):
    target = p.target.lower()
    if "hindi" in target or "uttar pradesh" in target:
        return p.target
    return p.target + ", in the Hindi-speaking belt of northern India"


def build_messages(story, profile):
    user = USER.format(place=describe_place(profile), era=ERA_TEXT[profile.era],
                       register_text="standard Indian English", title=story.title, text=story.text)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


class Item:
    """One story to adapt: the story, its setting and the request for the model."""

    def __init__(self, story, profile, request):
        self.story = story
        self.profile = profile
        self.request = request


def build_items(stories, profiles, model, seed=0, **params):
    """One request per story, each into its own profile (profiles maps story id -> profile)."""
    settings = {"temperature": 0.7, "max_tokens": 8192}
    settings.update(params)
    items = []
    for s in stories:
        request = Request(model, build_messages(s, profiles[s.id]), settings, seed)
        items.append(Item(s, profiles[s.id], request))
    return items


def parse_reply(text):
    """Split 'TITLE: ...' from the story. If the model ignored the format, keep everything."""
    m = re.match(r"\s*\**TITLE:?\**\s*(.+?)\s*\n+(.*)", text, re.S | re.I)
    if not m:
        return "", text.strip()
    title = m.group(1).strip().strip("*")
    return title, m.group(2).strip()


def to_result(item, resp, label, latency=0.0):
    title, body = parse_reply(resp.text)
    metrics = {"words_source": float(len(item.story.text.split())),
               "words_adapted": float(len(body.split())),
               "title_found": float(bool(title)),
               "prompt_tokens": float(resp.prompt_tokens),
               "completion_tokens": float(resp.completion_tokens)}
    prompt_hash = hashlib.sha256((PROMPT_VERSION + item.request.prompt_hash()).encode()).hexdigest()[:16]
    return AdaptationResult(
        story_id=item.story.id, profile=item.profile, system="zero_shot", adapted_title=title, adapted_text=body,
        metrics=metrics, cost=resp.cost, latency=latency,
        model_ids={"generator": item.request.model, "label": label},
        prompt_hashes={"b0": prompt_hash},
        seed=item.request.seed,
    )


def run_live(items, client, label):
    out = []
    for it in items:
        t0 = time.time()
        resp = client.call(it.request, role="zero_shot:" + label)
        out.append((it, to_result(it, resp, label, time.time() - t0)))
    return out
