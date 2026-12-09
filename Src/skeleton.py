import json
import re

from csi import read_json
from llm import Request

PROMPT_VERSION = "skeleton/v1"

EXTRACT = """Write the skeleton of the story below as JSON.

Keep it culture-neutral: say what happens and why in plain terms, not in the story's cultural surface \
("a family harvest feast", not "Thanksgiving dinner"; "a small coin", not "a shilling"). Character \
names go only in the "name" field.

- characters: everyone who acts or matters. id "C1", "C2", ...; role ("the youngest daughter"); \
relationships to others by id; arc = how they change, or "".
- events: the plot in order, 6 to 20 events. id "E1", "E2", ...; scene_id = the [scene_id] where it \
happens; one plain sentence; actors (ids); causes = ids of earlier events that lead to it; \
key = true if removing it would change the plot.
- conflict, resolution, theme, tone: one sentence each.
{lost}
Reply with JSON only:
{{"characters": [{{"id": "C1", "name": "...", "role": "...", "relationships": [{{"to": "C2", "relation": "..."}}], "arc": "..."}}],
"events": [{{"id": "E1", "scene_id": "...", "summary": "...", "actors": ["C1"], "causes": [], "key": true}}],
"conflict": "...", "resolution": "...", "theme": "...", "tone": "..."}}

STORY TITLE: {title}

{scenes}
"""

RETELL = "Retell this story in plain prose, about {words} words, using only what the outline says.\n\n{outline}"

CHECK = """For each event below, say whether the story contains it (the same thing happens, maybe in other words).

EVENTS:
{events}

STORY:
{story}

Reply with JSON only: {{"present": {{"E1": true, "E2": false}}}}"""


def ask_model(client, model, prompt, role, label, params, costs):
    """One call; its cost is added to the list costs."""
    resp = client.call(Request(model, [{"role": "user", "content": prompt}], params, 0), role=role + ":" + label)
    costs.append(resp.cost)
    return resp.text


def scenes_text(story):
    parts = []
    for s in story.scenes:
        parts.append(f"[{s.scene_id}]\n{s.text}")
    return "\n\n".join(parts)


def relations_text(c, names):
    parts = []
    for r in c.get("relationships", []):
        parts.append(f"{r['relation']} of {names.get(r['to'], r['to'])}")
    return "; ".join(parts)


def outline_text(sk):
    """The skeleton as plain text, for the retelling and for later stages."""
    names = {}
    for c in sk["characters"]:
        names[c["id"]] = c.get("name") or c["id"]
    lines = ["CHARACTERS:"]
    for c in sk["characters"]:
        rel = relations_text(c, names)
        line = f"- {names[c['id']]} ({c['id']}): {c['role']}"
        if rel:
            line += f"; {rel}"
        if c.get("arc"):
            line += f". Arc: {c['arc']}"
        lines.append(line)
    lines.append("EVENTS:")
    for e in sk["events"]:
        why = ""
        if e.get("causes"):
            why = f" (because of {', '.join(e['causes'])})"
        lines.append(f"- {e['id']} [{e['scene_id']}] {e['summary']}{why}")
    for k in ("conflict", "resolution", "theme", "tone"):
        lines.append(f"{k.upper()}: {sk[k]}")
    return "\n".join(lines)


def extract(story, client, model, label="", **params):
    """Extract a skeleton and check it; extract once more if a key event is lost. Returns a record."""
    settings = {"temperature": 0.0, "max_tokens": 8192}
    settings.update(params)
    costs = []
    scenes = scenes_text(story)
    words = max(150, min(800, len(story.text.split()) // 3))
    lost = ""
    attempts = []
    best = None
    for _ in range(2):
        retry = dict(settings, temperature=0.3) if attempts and "error" in attempts[-1] else settings  # a fresh request
        try:
            reply = ask_model(client, model, EXTRACT.format(lost=lost, title=story.title, scenes=scenes),
                              "skeleton", label, retry, costs)
            sk = read_json(reply)
            outline = outline_text(sk)
        except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as e:
            attempts.append({"error": f"bad skeleton: {e!r}"[:300]})
            continue
        retold = ask_model(client, model, RETELL.format(words=words, outline=outline), "skeleton_retell",
                           label, settings, costs)
        key = []
        for e in sk["events"]:
            if e.get("key", True):
                key.append(e)
        events = "\n".join(f"{e['id']}: {e['summary']}" for e in key)
        try:
            reply = ask_model(client, model, CHECK.format(events=events, story=retold), "skeleton_check",
                              label, settings, costs)
            present = read_json(reply).get("present", {})
        except (json.JSONDecodeError, AttributeError):
            present = {}
        missing = []
        for e in key:
            if not present.get(e["id"]):
                missing.append(e)
        missing_ids = [e["id"] for e in missing]
        if key:
            recall = round(1 - len(missing) / len(key), 3)
        else:
            recall = 0.0
        attempts.append({"recall": recall, "missing": missing_ids})
        if best is None or recall > best["recall"]:
            best = {"skeleton": sk, "recall": recall, "missing": missing_ids, "retelling": retold}
        if not missing:
            break
        lost = ("\nAn earlier outline lost these events when the story was retold from it; make sure the "
                "plot leading to them is complete:\n" + "\n".join(f"- {e['summary']}" for e in missing) + "\n")
    if best is None:
        best = {"skeleton": None, "recall": 0.0, "missing": [], "retelling": ""}
    record = {"story_id": story.id, "model": model, "label": label, "prompt": PROMPT_VERSION,
              "valid": best["recall"] == 1.0}
    record.update(best)
    record["attempts"] = attempts
    record["cost"] = round(sum(costs), 5)
    return record


def replace_ids(text, names):
    """Put character names in place of ids such as C3."""
    def swap(m):
        return names.get(m.group(), m.group())
    return re.sub(r"\bC\d+\b", swap, str(text))


def outline_names(sk):
    """The skeleton for the v3 writer: names instead of ids (C1, E3), so no id can leak into the story."""
    names = {}
    for c in sk["characters"]:
        names[c["id"]] = c.get("name") or c.get("role") or c["id"]
    lines = ["CHARACTERS:"]
    for c in sk["characters"]:
        rel = relations_text(c, names)  # "son of X": this one is X's son
        line = f"- {names[c['id']]}: {replace_ids(c['role'], names)}"
        if rel:
            line += f"; {rel}"
        lines.append(line)
    lines.append("EVENTS, IN ORDER:")
    for e in sk["events"]:
        lines.append(f"- [scene {e['scene_id'][-2:]}] {replace_ids(e['summary'], names)}")
    if sk.get("key_details"):
        lines.append("KEY DETAILS (a joke, pun, reveal or refrain depends on these; keep what they do):")
        for d in sk["key_details"]:
            lines.append(f"- {replace_ids(d, names)}")
    for k in ("conflict", "resolution", "theme", "tone"):
        lines.append(f"{k.upper()}: {replace_ids(sk.get(k, ''), names)}")
    return "\n".join(lines)


def scene_events(sk, scene_id):
    names = {}
    for c in sk["characters"]:
        names[c["id"]] = c.get("name") or c["id"]
    events = []
    for e in sk["events"]:
        if e["scene_id"] == scene_id:
            events.append(replace_ids(e["summary"], names))
    return events


# --- skeleton/v2, for pipeline_v2 and pipeline_critic_v2 (from the Test-1 error analysis); v1 above stays frozen ---
# 1. the check compares the outline with the ORIGINAL (v1 only checked that a retelling of the outline contained the
#    outline's own events, so a missing event could never be found); 2. only the cultural surface is neutralised,
#    plot-driving acts stay concrete (with what they mean in the story); 3. "key_details": what a joke, pun, reveal or refrain
#    depends on; 4. relation = what this character is to the other; 5. summaries name people by role, never by id;
#    6. scene_id = the scene where the event is told.
PROMPT_VERSION_V2 = "skeleton/v2"

EXTRACT_V2 = """Write the skeleton of the story below as JSON.

Neutralise only the cultural surface: say "a family harvest feast", not "Thanksgiving dinner"; "a small coin", not \
"a shilling"; no names of people, places, foods or festivals in the summaries. But keep plot-driving acts concrete \
and say what they mean in the story: "the princess pays with kisses, a humiliation for a royal", "a theft", "a lie". \
This is a record of the original; how to adapt an act is decided later. Character names go only in the "name" field.

- characters: everyone who acts or matters. id "C1", "C2", ...; role ("the youngest daughter"); relationships: \
"relation" is what this character is to the other one ("son", "wife", "employer"); arc = how they change, or "".
- events: the plot in order, 6 to 20 events. id "E1", "E2", ...; scene_id = the [scene_id] where the event is told; \
one plain sentence that names people by role ("the lad gives the girl a needle"), never by id; actors (ids); \
causes = ids of earlier events that lead to it; key = true if removing it would change the plot.
- key_details: what a joke, pun, reveal or refrain of the story depends on (a word, an object, an act), one short \
line each, or [] if none.
- conflict, resolution, theme, tone: one sentence each.
{lost}
Reply with JSON only:
{{"characters": [{{"id": "C1", "name": "...", "role": "...", "relationships": [{{"to": "C2", "relation": "..."}}], "arc": "..."}}],
"events": [{{"id": "E1", "scene_id": "...", "summary": "...", "actors": ["C1"], "causes": [], "key": true}}],
"key_details": ["..."], "conflict": "...", "resolution": "...", "theme": "...", "tone": "..."}}

STORY TITLE: {title}

{scenes}
"""

CHECK_V2 = """Here is a story and an outline of it. Which important events of the story are missing from the \
outline, or told wrongly there (wrong person, wrong act, wrong order or wrong scene)? Ignore small details.

OUTLINE:
{outline}

STORY:
{scenes}

Reply with JSON only: {{"missing": ["one plain sentence per missing event"], "wrong": ["what is wrong, one sentence each"]}}"""


def extract_v2(story, client, model, label="", **params):
    """skeleton/v2: extract, check against the original, extract once more if events are missing or wrong."""
    settings = {"temperature": 0.0, "max_tokens": 8192}
    settings.update(params)
    costs = []
    scenes = scenes_text(story)
    lost = ""
    attempts = []
    best = None
    for _ in range(2):
        try:
            reply = ask_model(client, model, EXTRACT_V2.format(lost=lost, title=story.title, scenes=scenes),
                              "skeleton2", label, settings, costs)
            sk = read_json(reply)
            sk.setdefault("key_details", [])
            outline = outline_names(sk)
        except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as e:
            attempts.append({"error": f"bad skeleton: {e!r}"[:300]})
            continue
        try:
            reply = ask_model(client, model, CHECK_V2.format(outline=outline, scenes=scenes), "skeleton2_check",
                              label, settings, costs)
            found = read_json(reply)
            gaps = []
            for x in found.get("missing", []) + found.get("wrong", []):
                if str(x).strip():
                    gaps.append(str(x))
        except (json.JSONDecodeError, AttributeError):
            gaps = []
        key = []
        for e in sk["events"]:
            if e.get("key", True):
                key.append(e)
        if key:
            recall = round(len(key) / (len(key) + len(gaps)), 3)
        else:
            recall = 0.0
        attempts.append({"recall": recall, "gaps": gaps})
        if best is None or recall > best["recall"]:
            best = {"skeleton": sk, "recall": recall, "missing": gaps, "retelling": ""}
        if not gaps:
            break
        lost = ("\nA check against the story found these gaps in an earlier outline; fix them:\n"
                + "\n".join(f"- {g}" for g in gaps) + "\n")
    if best is None:
        best = {"skeleton": None, "recall": 0.0, "missing": [], "retelling": ""}
    record = {"story_id": story.id, "model": model, "label": label, "prompt": PROMPT_VERSION_V2,
              "valid": not best["missing"] and best["skeleton"] is not None}
    record.update(best)
    record["attempts"] = attempts
    record["cost"] = round(sum(costs), 5)
    return record
