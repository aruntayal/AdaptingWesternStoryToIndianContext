import re

import guide
from zeroShot import parse_reply
from llm import Request

PROMPT_VERSION = "write/v2"  # v2: the 11 pilot rules (Data/Guide/guide_rules.csv) in every scene prompt
CHANGE = ("localization", "transformation", "globalization", "creation", "addition")

PROMPT = """You are adapting a story, one scene at a time, for this setting: {target}. Era: {era}.
Place, community and time of year for the whole story: {setting}

STORY OUTLINE (keep every event, in order):
{outline}

ADAPTATION PLAN (use these choices exactly, the same way in every scene):
{plan}

RULES (follow all of them):
{rules}

{before}SCENE TO WRITE NOW ({n} of {total}, about {words} words in the original):
{scene}
{after}{last}{notes}
Write the adapted version of this scene only. Keep the same events, characters, relationships and \
tone, and about the same length; do not summarise. Use standard Indian English, no notes or comments.
{title_rule}"""


def plan_text(rows):
    lines = []
    for r in rows:
        if r["strategy"] == "preservation":
            lines.append(f"- {r['entity']}: keep")
        elif r["strategy"] == "omission":
            lines.append(f"- {r['entity']}: leave out")
        else:
            job = ""
            if r.get("job"):  # only plan/v7 gives a job
                job = f" (job: {r['job']})"
            lines.append(f"- {r['entity']} ({'; '.join(r['spans'][:2])}) -> {r['target']} [{r['strategy']}]{job}")
    return "\n".join(lines)


def setting_text(plan):
    parts = []
    for k, v in plan["setting"].items():
        parts.append(f"{k}: {v}")
    return ", ".join(parts) or "choose one and keep to it"


def title_rule(i):
    if i == 0:
        return ('Begin your reply with the adapted title on its own line as "TITLE: ...", then a blank line, '
                "then the scene.")
    return "Reply with the scene text only."


def scene_messages(story, i, done, outline, plan, profile, notes="", last=""):
    s = story.scenes[i]
    before = ""
    if i:
        before = "ADAPTED STORY SO FAR:\n" + "\n\n".join(done[:i]) + "\n\n"
    after = ""
    if i + 1 < len(story.scenes):
        after = "\nTHE NEXT SCENE IN THE ORIGINAL BEGINS: " + " ".join(story.scenes[i + 1].text.split()[:50]) + " ...\n"
    last_text = ""
    if last:
        last_text = f"\nYOUR LAST DRAFT OF THIS SCENE:\n{last}\n"
    notes_text = ""
    if notes:
        notes_text = f"\nFIX THESE PROBLEMS FROM THE LAST DRAFT:\n{notes}\n"
    user = PROMPT.format(target=profile.target, era=profile.era, setting=setting_text(plan), outline=outline,
                         plan=plan_text(plan["plan"]), rules=guide.rules_text(),
                         before=before, n=i + 1, total=len(story.scenes),
                         words=len(s.text.split()), scene=s.text, after=after,
                         last=last_text, notes=notes_text, title_rule=title_rule(i))
    return [{"role": "user", "content": user}]


def write(story, outline, plan, profile, client, model, label="", draft=None, notes=None, **params):
    """Write every scene, or with a previous draft, only the scenes that have notes.
    Returns (title, scenes, cost)."""
    settings = {"temperature": 0.7, "max_tokens": 4096}
    settings.update(params)
    if notes is None:
        notes = {}
    if draft:
        title = draft[0]
        scenes = list(draft[1])
    else:
        title = ""
        scenes = [""] * len(story.scenes)
    cost = 0.0
    for i in range(len(story.scenes)):
        scene_id = story.scenes[i].scene_id
        if draft and not notes.get(scene_id):
            continue
        note = notes.get(scene_id, "")
        last = ""
        if draft:
            last = scenes[i]
        messages = scene_messages(story, i, scenes, outline, plan, profile, note, last)
        resp = client.call(Request(model, messages, settings, 0), role="write:" + label)
        cost += resp.cost
        text = resp.text.strip()
        if i == 0:
            new_title, text = parse_reply(text)
            if new_title:
                title = new_title
        scenes[i] = text
    return title, scenes, cost


def audit(plan, scenes):
    """Marker audit: which planned targets appear, and which source spans of changed entities are left."""
    text = "\n".join(scenes).lower()
    changed = []
    for r in plan["plan"]:
        if r["strategy"] in CHANGE and r["target"]:
            changed.append(r)
    missing = []
    for r in changed:
        if r["target"].lower() not in text:
            missing.append(r["target"])
    left = set()
    for r in plan["plan"]:
        if r["strategy"] == "preservation":
            continue
        for sp in r["spans"]:
            if re.search(rf"\b{re.escape(sp.lower())}\b", text):
                left.add(sp)
    present = None
    if changed:
        present = round(1 - len(missing) / len(changed), 3)
    return {"targets_present": present, "missing_targets": missing, "source_left": sorted(left)}


# --- write/v3, for pipeline_v2 (P1.1) -----------------------------------------------------------------------
# Changes from write/v2, from the TALES judge's notes on Test set 1 (evaluated on Test set 2 only):
# 1. the same 4 worked examples as few_shot_rules, so both see the same examples and rules;
# 2. rules v2 (R1-R14);
# 3. a story-facts sheet: after each scene a short call lists the facts it fixed (names, places, years, ages,
#    season, money); later scenes get the list, so facts do not drift;
# 4. no opening of the next original scene (the writer sometimes wrote it, and the next scene wrote it again);
#    instead the events still to come, and "continue where the story so far ends; repeat nothing";
# 5. the outline uses names, never ids (C2 leaked into a story);
# 6. code: a long paragraph that nearly repeats an earlier one is dropped.
PROMPT_VERSION_V3 = "write/v3"

PROMPT_V3 = """{examples}YOUR STORY. You are adapting it one scene at a time, for this setting: {target}. Era: {era}.
Place, community and time of year for the whole story: {setting}

STORY OUTLINE (keep every event, in order):
{outline}

ADAPTATION PLAN (use these choices the same way in every scene; if a choice would break a joke or a turn of the \
plot, R14, keep something that does the same job instead):
{plan}

RULES (follow all of them):
{rules}

{facts}{before}SCENE TO WRITE NOW ({n} of {total}, about {words} words in the original):
{scene}
{next_events}
Write the adapted version of this scene only, continuing exactly where the story so far ends. Do not repeat \
passages already written, unless the original scene itself repeats them on purpose (a refrain or pattern of the \
story), and do not write events of later scenes. Keep the same events, characters, relationships and tone, and \
about the same length; do not summarise. Never contradict STORY FACTS. Write the narration and ALL dialogue in \
standard Indian English, as in the examples: no Hindi sentences or Hindi dialogue, at most a few common Hindi words \
(R9, R12). No notes or comments.
{title_rule}"""

FACTS = """Here is one scene of an adapted story. List the facts in it that later scenes must keep the same: names \
and who each person is, places, dates, years and ages, season or festival, sums of money, objects that matter later. \
Not what happens (the outline has the events): only facts that must not change. At most 8 short lines, only facts \
that are new in this scene. Reply with the lines only.

FACTS ALREADY KNOWN:
{known}

SCENE:
{scene}"""


def drop_repeats(text, earlier, min_words=25, similar=0.85):
    """Drop a long paragraph that nearly repeats one in the earlier text or earlier in this scene."""
    from difflib import SequenceMatcher
    seen = []
    for p in re.split(r"\n\s*\n", earlier):
        if len(p.split()) >= min_words:
            seen.append(p)
    kept = []
    for p in re.split(r"\n\s*\n", text):
        long_paragraph = len(p.split()) >= min_words
        if long_paragraph:
            repeat = False
            for q in seen[-12:]:
                if SequenceMatcher(None, p, q).ratio() >= similar:
                    repeat = True
                    break
            if repeat:
                continue
        kept.append(p)
        if long_paragraph:
            seen.append(p)
    return "\n\n".join(kept)


REVISE = """
YOUR LAST DRAFT OF THIS SCENE:
{last}

A READER FOUND THESE PROBLEMS IN IT. Rewrite the scene to repair them, using the plan and the rules; change nothing \
else, keep its length and keep it joining the scenes around it.
{notes}
{following}"""


def write_v3(story, sk, plan, profile, client, model, label="", examples="", draft=None, notes=None, **params):
    """Write every scene with write/v3, or with a draft (title, scenes, facts) and critic notes, rewrite only the
    scenes that have notes. Returns (title, scenes, facts, cost)."""
    import skeleton
    settings = {"temperature": 0.7, "max_tokens": 4096}
    settings.update(params)
    facts_settings = dict(settings)
    facts_settings["temperature"] = 0.0
    facts_settings["max_tokens"] = 600
    if notes is None:
        notes = {}
    outline = skeleton.outline_names(sk)
    setting = setting_text(plan)
    title = ""
    scenes = []
    facts = []
    cost = 0.0
    if draft:
        title = draft[0]
        scenes = list(draft[1])
        facts = list(draft[2])
    for i in range(len(story.scenes)):
        s = story.scenes[i]
        revise = ""
        if draft:
            if not notes.get(s.scene_id):
                continue
            nxt = ""
            if i + 1 < len(scenes):
                nxt = " ".join(scenes[i + 1].split()[:60])
            following = ""
            if nxt:
                following = f"THE NEXT SCENE (already written) BEGINS: {nxt} ...\n"
            revise = REVISE.format(last=scenes[i], notes=notes[s.scene_id], following=following)
        later = []
        for sc in story.scenes[i + 1:]:
            later += skeleton.scene_events(sk, sc.scene_id)
        examples_text = ""
        if examples:
            examples_text = examples + "=" * 60 + "\n\n"
        facts_text = ""
        if facts:
            facts_text = "STORY FACTS (fixed by the scenes already written):\n" + "\n".join(facts) + "\n\n"
        before = ""
        if i:
            before = "ADAPTED STORY SO FAR:\n" + "\n\n".join(scenes[:i]) + "\n\n"
        next_events = ""
        if later:
            next_events = "\nSTILL TO COME IN LATER SCENES (do not write them now): " + " ".join(later[:4]) + "\n"
        user = PROMPT_V3.format(target=profile.target, era=profile.era, setting=setting, examples=examples_text,
                                outline=outline, plan=plan_text(plan["plan"]), rules=guide.rules_text(2),
                                facts=facts_text, before=before, n=i + 1, total=len(story.scenes),
                                words=len(s.text.split()), scene=s.text, next_events=next_events,
                                title_rule=title_rule(i))
        user = user + revise
        resp = client.call(Request(model, [{"role": "user", "content": user}], settings, 0), role="write3:" + label)
        cost += resp.cost
        text = resp.text.strip()
        if i == 0:
            new_title, text = parse_reply(text)
            if new_title:
                title = new_title
        elif text.upper().startswith("TITLE:"):  # a stray title line on a later scene
            text = text.split("\n", 1)[-1].strip()
        text = drop_repeats(text, "\n\n".join(scenes[:i]))
        if draft:
            scenes[i] = text
            continue  # a revision keeps the facts sheet of the first draft
        scenes.append(text)
        if i + 1 < len(story.scenes):
            prompt = FACTS.format(known="\n".join(facts) or "(none)", scene=text)
            r = client.call(Request(model, [{"role": "user", "content": prompt}], facts_settings, 0),
                            role="facts:" + label)
            cost += r.cost
            new_facts = []
            for ln in r.text.splitlines():
                if ln.strip():
                    new_facts.append(ln.strip())
            facts += new_facts[:8]
    return title, scenes, facts, cost


# --- onepass/v1, for pipeline_onepass (P3): the plan of P1.1, written in ONE call like few_shot_rules_v2 -----------
# Question: does a plan help a single well-instructed prompt? (P1.1 lost on cultural naturalness; P3 separates the
# value of planning from the cost of writing scene by scene.) The prompt is exactly few_shot_rules_v2 (examples, rules
# v2, zero_shot task) with the plan and the key details inserted before the task.
PROMPT_VERSION_ONEPASS = "onepass/v1"

ONEPASS_PLAN = """A PLAN FOR THIS STORY, made beforehand. Place, community and time of year: {setting}

How to adapt its culture-specific items (use these choices the same way throughout; if a choice would break a joke or \
a turn of the plot, keep something that does the same job instead):
{plan}
{details}
Keep the whole story: every scene and event, about the same length as the original; do not summarise. Write the \
narration and all dialogue in standard Indian English.

"""


def write_onepass(story, sk, plan, profile, client, model, label="", **params):
    """The whole story in one call. Returns (title, scenes, cost); the story is one block in scenes[0]."""
    import fewShot
    settings = {"temperature": 0.7, "max_tokens": 8192}
    settings.update(params)
    msgs = fewShot.build_messages(story, profile, fewShot.load_examples(), rules=2)
    details = []
    if sk and sk.get("key_details"):
        details = sk["key_details"]
    details_text = ""
    if details:
        detail_lines = []
        for d in details:
            detail_lines.append(f"- {d}")
        details_text = ("\nKEY DETAILS (a joke, pun, reveal or refrain depends on these; keep what they do):\n"
                        + "\n".join(detail_lines) + "\n")
    block = ONEPASS_PLAN.format(setting=setting_text(plan), plan=plan_text(plan["plan"]), details=details_text)
    user = msgs[1]["content"]
    msgs[1]["content"] = user.replace(fewShot.TASK_SEPARATOR, block + fewShot.TASK_SEPARATOR, 1)
    resp = client.call(Request(model, msgs, settings, 0), role="onepass:" + label)
    title, text = parse_reply(resp.text.strip())
    return title, [text], resp.cost
