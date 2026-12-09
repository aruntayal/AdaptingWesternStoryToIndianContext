import hashlib
import json
import time

import guide
import zeroShot
import stories as st
from config import CONFIGS, DATA, PILOT, load_yaml
from llm import Request
from schemas import Story
from settings import load_map, profile_for

PROMPT_VERSION = "b1"  # B0 prompt plus the four worked examples in Data/Examples/b1_examples.json
EXAMPLES_FILE = DATA / "Examples" / "b1_examples.json"
RULES_VERSION = "few_shot_rules/v1"  # few_shot plus the 11 pilot rules (rules v1)
RULES_VERSION_2 = "few_shot_rules/v2"  # the same with rules v2 (R1-R14), for Test set 2

INTRO = (
    "Here are {n} worked examples of the kind of adaptation wanted. Each shows an original story, the "
    "setting it was adapted for, and a good adaptation. Notice how the plot, the characters and the "
    "message stay the same while what is cultural changes. Do not reuse the names or details of the "
    "examples unless they fit your own story.\n\n"
)

EXAMPLE = """EXAMPLE {i}
Setting: {place}. Time: {era}. Language register: standard Indian English.

ORIGINAL TITLE: {title}

ORIGINAL STORY:
{text}

ADAPTATION:
TITLE: {adapted_title}

{adapted_text}

"""

TASK_SEPARATOR = "Now the story to adapt.\n\n"
RULES = "Follow these rules, learned from reviews of earlier adaptations:\n{rules}\n\n"


class Example:
    """One worked example: the original story, its setting and a good adaptation."""

    def __init__(self, story, profile, adapted_title, adapted_text, review=""):
        self.story = story
        self.profile = profile
        self.adapted_title = adapted_title
        self.adapted_text = adapted_text
        self.review = review


def pilot_ids():
    import csv
    ids = set()
    with open(PILOT / "pilot_stories.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ids.add(r["story_id"])
    return ids


def load_examples(path=EXAMPLES_FILE, index=None):
    """Read the examples file and check that each source story is reserved and not in the pilot."""
    reserved = set(load_yaml(CONFIGS / "reserved.yaml")["b1_examples"])  # corpus stories only
    pilot = pilot_ids()
    smap = load_map(CONFIGS / "setting_map.yaml")
    if index is None:
        index = st.load_index()
    out = []
    for e in json.loads(open(path, encoding="utf-8").read()):
        sid = e["story_id"]
        if "source_text" in e:  # written for this project, not in the corpus: needs a stated provenance
            if not e.get("source_provenance"):
                raise ValueError(f"{sid} has its own source text but no source_provenance")
            story = Story(id=sid, title=e["source_title"], text=e["source_text"], source_culture="western")
        else:
            if sid not in reserved:
                raise ValueError(f"{sid} is not listed under b1_examples in configs/reserved.yaml")
            if sid in pilot:
                raise ValueError(f"{sid} is a pilot story and cannot be a B1 example")
            story = st.load_story(sid, index=index)
        profile = profile_for(e["setting_id"], smap)
        out.append(Example(story, profile, e["adapted_title"], e["adapted_text"], e.get("review", "")))
    return out


def examples_text(examples):
    parts = [INTRO.format(n=len(examples))]
    i = 1
    for ex in examples:
        parts.append(EXAMPLE.format(i=i, place=zeroShot.describe_place(ex.profile),
                                    era=zeroShot.ERA_TEXT[ex.profile.era],
                                    title=ex.story.title, text=ex.story.text,
                                    adapted_title=ex.adapted_title, adapted_text=ex.adapted_text))
        i += 1
    return "".join(parts)


LENGTH_VERSION = "length/v1"
LENGTH = """Keep the length of the original: it has {words} words in {paras} paragraphs. Write about {words} words. \
Adapt it paragraph by paragraph, keeping every scene, every exchange of dialogue and every descriptive passage; do not \
summarise or skip anything, and do not add new scenes."""


def build_messages(story, profile, examples, rules=False, length=False):
    """rules: False (few_shot), 1 or True (rules R1-R11) or 2 (rules R1-R14)."""
    task = zeroShot.build_messages(story, profile)[1]["content"]
    if length:  # few_shot_rules_v2_len: the vague "keep the length close" is not enough, stories come out 0.83-0.86
        paras = 0
        for p in story.text.split("\n\n"):
            if p.strip():
                paras += 1
        length_text = LENGTH.format(words=len(story.text.split()), paras=paras)
        task = task.replace("Keep the length close to the original.", length_text)
    extra = ""
    if rules:
        extra = RULES.format(rules=guide.rules_text(int(rules)))
    shown = examples_text(examples) if examples else ""  # no examples: zero_shot_rules (ablation)
    user = shown + extra + (TASK_SEPARATOR if shown or extra else "") + task
    return [{"role": "system", "content": zeroShot.SYSTEM}, {"role": "user", "content": user}]


def build_items(stories, profiles, model, examples, seed=0, rules=False, length=False, **params):
    settings = {"temperature": 0.7, "max_tokens": 8192}
    settings.update(params)
    items = []
    for s in stories:
        request = Request(model, build_messages(s, profiles[s.id], examples, rules, length), settings, seed)
        items.append(zeroShot.Item(s, profiles[s.id], request))
    return items


PROMPT_NAMES = {"few_shot_rules": RULES_VERSION, "few_shot_rules_v2": RULES_VERSION_2,
                "few_shot_rules_v2_len": RULES_VERSION_2 + "+" + LENGTH_VERSION,
                "zero_shot_rules": "zero_shot_rules/v1", "zero_shot_rules_v2": "zero_shot_rules/v2"}  # ablation: no examples


def to_result(item, resp, label, latency=0.0, system="few_shot"):
    r = zeroShot.to_result(item, resp, label, latency)
    version = PROMPT_NAMES.get(system, PROMPT_VERSION)
    h = hashlib.sha256((version + item.request.prompt_hash()).encode()).hexdigest()[:16]
    if system.startswith("few_shot_rules"):
        hash_name = "b1g"
    else:
        hash_name = "b1"
    return r.model_copy(update={"system": system, "prompt_hashes": {hash_name: h}})


def run_live(items, client, label, system="few_shot"):
    out = []
    for it in items:
        t0 = time.time()
        resp = client.call(it.request, role=system + ":" + label)
        out.append((it, to_result(it, resp, label, time.time() - t0, system)))
    return out
