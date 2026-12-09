import json

import guide
import kb
from csi import read_json
from llm import Request

PROMPT_VERSION = "critic/v4"  # v2: also checks the 11 pilot rules the writer was given;
                              # v3: plot check ignores local details; v4: the cultural critic sees the key events and must not flag them
TYPES = {  # critic type -> rating rubric code
    "cultural_inaccuracy": "M3", "unlikely_scenario": "M3", "cliche": "M4", "oversimplification": "M7",
    "factual_error": "M3", "linguistic_inaccuracy": "M7", "logical_error": "M5",          # TALES-Tax
    "source_left": "M1", "mixed_cultures": "M2", "offensive": "offensive", "other": "M7"}  # adaptation only

CULTURAL = """You are checking a story adapted for this setting: {target}. Era: {era}.
Place, community and time of year chosen: {setting}

Find real problems only. Types:
- cultural_inaccuracy: a cultural item, tradition or belief described wrongly
- unlikely_scenario: an event that would not happen given local norms
- cliche: a stereotype, exaggeration or romanticised trope (about a community, caste, religion, region or gender)
- oversimplification: something complex flattened into a generic label
- factual_error: wrong geography, history or other plain fact
- linguistic_inaccuracy: wrong or unnatural Hindi words, or code-mixing that does not fit
- logical_error: the story contradicts itself or reasons implausibly
- source_left: a name, title, custom, food, money or place from the original culture left in
- mixed_cultures: items from different regions, communities or seasons mixed together
- offensive: anything disrespectful
- other: anything else that would jar a reader from the setting
Severity: "major" if a reader from the setting would notice it at once, else "minor".
THE ORIGINAL PLOT. These events stay, even when they are absurd, harsh or comic: that is the story (R10). \
Never report that one of them happens, or ask to change or soften it; report only how it is told.
{events}

The writer was given these rules. A broken rule is a problem too: use the closest type above and \
start the fix with the rule id (e.g. "R9: put the dialogue back into English").
{rules}

STORY (scenes marked [scene_id]):
{story}

Reply with JSON only: {{"problems": [{{"scene_id": "...", "span": "copied from the story", "type": "...", \
"severity": "major", "fix": "what to change, in one sentence"}}]}}"""

PRESERVATION = """Below are the key events of an original story and an adapted version set in another culture. \
For each event, say whether the adapted story keeps it. It is "kept" when the same thing happens, even with \
other names, objects, places or customs (that is the point of the adaptation). It is "changed" only when what \
happens, who does it, or what it leads to is different. Answer for every event.

EVENTS:
{events}

ADAPTED STORY:
{story}

Reply with JSON only: {{"events": {{"E1": "kept", "E2": "missing", "E3": "changed: what is different"}}}}"""


def ask_json(client, model, prompt, role, params):
    """One call; returns the JSON reply (or {} if it is not JSON) and the cost."""
    settings = {"temperature": 0.0, "max_tokens": 8192}
    settings.update(params)
    resp = client.call(Request(model, [{"role": "user", "content": prompt}], settings, 0), role=role)
    try:
        return read_json(resp.text), resp.cost
    except (json.JSONDecodeError, AttributeError):
        return {}, resp.cost


def fact_check(plan, region=kb.HINDI_BELT, items=None):
    """Planned targets the KB knows only from outside the region (a likely mixed-culture choice)."""
    if not items:
        items = kb.load_items()
    problems = []
    for r in plan["plan"]:
        found = []
        if r["target"]:
            found = kb.find(r["target"], items)
        if not found:
            continue
        in_region = False
        for it in found:
            if set(it["states"]) & set(region):
                in_region = True
        if not in_region:
            scene_id = ""
            if r["scenes"]:
                scene_id = r["scenes"][0]
            problems.append({"scene_id": scene_id, "span": r["target"], "type": "mixed_cultures", "severity": "major",
                             "fix": f"{r['target']} belongs to {', '.join(found[0]['states'])}, not this region"})
    return problems


def key_events(skeleton):
    key = []
    for e in skeleton["events"]:
        if e.get("key", True):
            key.append(e)
    return key


def events_text(key):
    lines = []
    for e in key:
        lines.append(f"{e['id']}: {e['summary']}")
    return "\n".join(lines)


def marked_story(story, scenes):
    parts = []
    for s, t in zip(story.scenes, scenes):
        parts.append(f"[{s.scene_id}]\n{t}")
    return "\n\n".join(parts)


def setting_text(plan):
    parts = []
    for k, v in plan["setting"].items():
        parts.append(f"{k}: {v}")
    return ", ".join(parts)


def verdict_of(kept, e):
    """The plot critic's verdict on one event; an event left out of the reply counts as kept."""
    return str(kept.get("events", {}).get(e["id"], "kept")).strip()


def notes_by_scene(story, problems, field):
    """The major problems as revision notes, one block of lines per scene."""
    scene_ids = set()
    for s in story.scenes:
        scene_ids.add(s.scene_id)
    notes = {}
    for p in problems:
        if p.get("severity") == "major" and p.get("scene_id") in scene_ids:
            notes.setdefault(p["scene_id"], []).append(f"- {p.get(field, '')} ({p.get('span', '')})")
    joined = {}
    for k, v in notes.items():
        joined[k] = "\n".join(v)
    return joined


def summary(prompt, problems, key, kept, notes, cost):
    major = 0
    for p in problems:
        if p.get("severity") == "major":
            major += 1
    event_recall = None
    if key:
        kept_count = 0
        for e in key:
            if verdict_of(kept, e).lower().startswith("kept"):
                kept_count += 1
        event_recall = round(kept_count / len(key), 3)
    return {"prompt": prompt, "problems": problems, "major": major, "event_recall": event_recall,
            "notes": notes, "cost": cost}


def review(story, skeleton, plan, profile, title, scenes, client, model, label="", **params):
    marked = marked_story(story, scenes)
    key = key_events(skeleton)
    events = events_text(key)
    prompt = CULTURAL.format(target=profile.target, era=profile.era, setting=setting_text(plan),
                             rules=guide.rules_text(), events=events, story=f"TITLE: {title}\n\n{marked}")
    cultural, c1 = ask_json(client, model, prompt, "critic:" + label, params)
    kept, c2 = ask_json(client, model, PRESERVATION.format(events=events, story=marked), "critic_plot:" + label, params)
    problems = []
    for p in cultural.get("problems", []):
        if isinstance(p, dict):
            problems.append(p)
    for e in key:
        verdict = verdict_of(kept, e)
        if not verdict.lower().startswith("kept"):
            problems.append({"scene_id": e["scene_id"], "span": "", "type": "plot", "severity": "major",
                             "fix": f"Keep this event: {e['summary']} ({verdict})"})
    problems += fact_check(plan)
    notes = notes_by_scene(story, problems, "fix")
    return summary(PROMPT_VERSION, problems, key, kept, notes, c1 + c2)


# --- critic/v5, for pipeline_critic_v2 (P2.1), from the Test-1 error analysis; critic/v4 above stays frozen ---
# On Test 1 critic/v4 over-flagged (135 of 162 problems "major", a median of 6 per story), made unsure claims, and
# its own replacement ideas brought new errors into the rewrites (13 of 19 first rewrites were worse). v5:
# 1. it sees each ORIGINAL scene next to the adapted one; 2. at most 5 problems, "other" dropped, a strict meaning
# of major; 3. only problems it is sure of; 4. it describes what is wrong and does not invent replacements (the
# writer repairs it with the plan and the rules); 5. rules v2. In code: the KB fact check covers only dishes,
# drinks, dress and jewellery, and is minor (it no longer triggers a rewrite).
PROMPT_VERSION_V5 = "critic/v5"

CULTURAL_V5 = """You are checking a story adapted for this setting: {target}. Era: {era}.
Place, community and time of year chosen: {setting}

Below, each scene of the ORIGINAL is followed by its ADAPTATION. Find the problems in the ADAPTATION that a reader \
from the setting would object to. Report only problems you are sure of; if you are unsure, leave it out. Report at \
most 5, the most important first. Types:
- cultural_inaccuracy: a cultural item, tradition or belief described wrongly
- unlikely_scenario: an event that would not happen given local norms
- cliche: a stereotype, exaggeration or romanticised trope (about a community, caste, religion, region or gender)
- factual_error: wrong geography, history or other plain fact
- linguistic_inaccuracy: an invented or misused Hindi word, or code-mixing that does not fit
- logical_error: the adaptation contradicts itself, repeats a passage by mistake, or breaks a joke or plot turn
- source_left: a name, title, custom, food, money or place from the original culture left in
- mixed_cultures: items from different regions, communities or seasons mixed together
- offensive: anything disrespectful
Severity: "major" only if it breaks the story for this reader or clearly breaks one of the rules below; else "minor".

THE ORIGINAL PLOT. These events stay, even when they are absurd, harsh or comic: that is the story (R10). Never \
report that one of them happens, or ask to change or soften it; report only how it is told.
{events}

THE RULES the writer was given (cite the rule id in "problem" when one is broken):
{rules}

{story}

Say what is wrong and why; do not suggest replacement words or new details (the writer will repair it with its plan).
Reply with JSON only: {{"problems": [{{"scene_id": "...", "span": "copied from the adaptation", "type": "...", \
"severity": "major", "problem": "what is wrong and why, in one sentence"}}]}}"""

SPECIFIC_FACETS = {"food", "drinks", "clothing", "jwellery"}  # KB facets specific enough for the fact check


def review_v5(story, skeleton, plan, profile, title, scenes, client, model, label="", **params):
    pairs = []
    for s, t in zip(story.scenes, scenes):
        pairs.append(f"[{s.scene_id}] ORIGINAL:\n{s.text}\n\n[{s.scene_id}] ADAPTATION:\n{t}")
    paired = "\n\n".join(pairs)
    key = key_events(skeleton)
    events = events_text(key)
    details = skeleton.get("key_details") or []
    events_and_details = events
    if details:
        detail_lines = []
        for d in details:
            detail_lines.append(f"- {d}")
        events_and_details += ("\nKEY DETAILS (a joke, pun, reveal or refrain depends on these):\n"
                               + "\n".join(detail_lines))
    prompt = CULTURAL_V5.format(target=profile.target, era=profile.era, setting=setting_text(plan),
                                rules=guide.rules_text(2), events=events_and_details,
                                story=f"ADAPTED TITLE: {title}\n\n{paired}")
    cultural, c1 = ask_json(client, model, prompt, "critic5:" + label, params)
    marked = marked_story(story, scenes)
    kept, c2 = ask_json(client, model, PRESERVATION.format(events=events, story=marked), "critic_plot:" + label, params)
    problems = []
    for p in cultural.get("problems", []):
        if isinstance(p, dict):
            problems.append(p)
    problems = problems[:5]
    for e in key:
        verdict = verdict_of(kept, e)
        if not verdict.lower().startswith("kept"):
            problems.append({"scene_id": e["scene_id"], "span": "", "type": "plot", "severity": "major",
                             "problem": f"This event of the original is missing or changed: {e['summary']} ({verdict})"})
    items = []
    for it in kb.load_items():
        if it["facet"] in SPECIFIC_FACETS:
            items.append(it)
    for p in fact_check(plan, items=items):
        minor = dict(p)  # keeps the "fix" text too
        minor["severity"] = "minor"
        minor["problem"] = p["fix"]
        problems.append(minor)
    notes = notes_by_scene(story, problems, "problem")
    return summary(PROMPT_VERSION_V5, problems, key, kept, notes, c1 + c2)
