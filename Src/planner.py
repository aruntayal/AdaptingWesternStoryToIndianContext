import json
import re

import kb
from csi import read_json
from llm import Request

PROMPT_VERSION = "plan/v6"  # v2: each entity gets its own KB shortlist, nearest in meaning (kb.closest);
                            # v3: only for categories the KB covers, and a kb_id only when the target is that item;
                            # v4: CultureBank norms chosen by meaning per behaviour entity, not by shared words;
                            # v5: norm cut-off 0.45 -> 0.35 (0.45 showed none); v6: back to 0.45, as 0.35 let in
                            # generic norms (Bollywood clubbing for a Saki society story). Frozen.
STRATEGIES = ["localization", "transformation", "globalization", "preservation", "omission", "addition", "creation"]
SHORTLIST = 5  # KB items shown per entity
KB_COVERS = {"material_culture", "social_culture", "festivals_rituals"}  # DIWALI/DOSA have nothing for the rest


def entities(items):
    """CSI items grouped by entity: one row per thing, with every span and scene it appears in."""
    out = {}
    for it in items:
        name = it["entity"]
        if name not in out:
            out[name] = {"entity": name, "category": it["category"], "foreignness": 0,
                         "spans": [], "scenes": [], "situation": False}
        e = out[name]
        e["foreignness"] = max(e["foreignness"], it["foreignness"])
        if it.get("kind") == "situation":
            e["situation"] = True
        if it["span"] not in e["spans"]:
            e["spans"].append(it["span"])
        if it["scene_id"] not in e["scenes"]:
            e["scenes"].append(it["scene_id"])
    return list(out.values())


def kb_state(profile):
    return (profile.state or "uttar-pradesh").replace("-", " ").title()


NORM_MIN = 0.45  # cosine similarity below which a CultureBank norm is not shown (most are generic)


BEHAVIOUR = ("social_norms", "gestures_habits", "festivals_rituals")


def behaviour_queries(ents):
    """One search text per behaviour entity (situations, social norms, gestures, festivals)."""
    queries = []
    for e in ents:
        if e["situation"] or e["category"] in BEHAVIOUR:
            queries.append(f"{e['entity']}: {'; '.join(e['spans'][:2])}")
    return queries


def norm_hints(ents, norms, k=8):
    """CultureBank norms closest in meaning to the behaviour entities (situations, social norms, gestures)."""
    queries = behaviour_queries(ents)
    if not queries or not norms:
        return []
    scores = kb.encode(queries) @ kb.norm_vectors(norms).T  # one row per entity
    best = {}
    for row in scores:
        for i in row.argsort()[::-1][:2]:  # at most two norms per entity
            if row[i] >= NORM_MIN:
                best[i] = max(best.get(i, 0), row[i])

    def minus_score(i):
        return -best[i]
    order = sorted(best, key=minus_score)  # best first
    return [norms[i] for i in order[:k]]


def norm_best(ents, norms, k=3):
    """The k best similarities between the behaviour entities and any norm, to check NORM_MIN."""
    queries = behaviour_queries(ents)
    if not queries or not norms:
        return []
    scores = (kb.encode(queries) @ kb.norm_vectors(norms).T).max(axis=1)
    top = sorted(scores, reverse=True)[:k]
    return [round(float(x), 3) for x in top]


PROMPT = """You are planning how to adapt a story for this setting.

SETTING: {target}. Era: {era}. State: {state}.

STORY OUTLINE (the plot must not change):
{outline}

CULTURE-SPECIFIC ITEMS IN THE STORY (one per line: entity | category | foreignness 1-3 | how it appears | scenes):
{entities}

KNOWLEDGE-BASE ITEMS CLOSEST TO EACH ENTITY (from DIWALI and DOSA; entity -> id: item, states, description):
{shortlist}

NORMS THAT MAY HELP WITH BEHAVIOUR AND RELATIONSHIPS (hints only, use your judgement):
{norms}

For every entity choose one strategy:
- localization: replace with a local item that does the same job in the story
- transformation: change the event or behaviour itself when there is no true equivalent
- globalization: replace with something neutral and general
- preservation: keep it (usual for foreignness 1, or when it is already fine in the setting)
- omission: drop it (only if the plot does not need it)
- addition / creation: only if the plot needs a short explanation or a new detail

Rules:
- First decide one place, one community and one time of year for the whole story. Every choice must fit \
them: no festivals, food or customs from another region, community or season.
- Prefer a knowledge-base item listed for that entity when it does the same job, and give its id. Give a kb_id \
only when your target is that very item; if none fits, name your own target and leave kb_id empty.
- Every custom must be one that people in the setting really practise, with the same meaning.
- Never change who does what in the plot. Avoid stereotypes.
- People's names: give a local name that fits the character's age, community and status.

Reply with JSON only:
{{"setting": {{"place": "...", "community": "...", "time_of_year": "..."}},
"plan": [{{"entity": "...", "strategy": "...", "target": "...", "kb_id": "...", "reason": "at most 15 words"}}]}}
"""


# --- plan/v7, for pipeline_v2 (P1.1), from the Test-1 error analysis; plan/v6 above stays frozen ------------
# 1. each entity comes with the sentence it appears in; 2. the model first says what the item does in the story
# ("job"), and the target must do the same job, also for a transformation; 3. it gets rules v2 (R1-R14) and is
# told to name targets as people say them.
PROMPT_VERSION_V7 = "plan/v7"


def prompt_v7():
    import guide
    p = PROMPT.replace(
        "(one per line: entity | category | foreignness 1-3 | how it appears | scenes):",
        "(one per line: entity | category | foreignness 1-3 | how it appears | scenes | the sentence it is in):")
    p = p.replace("- preservation: keep it (usual for foreignness 1, or when it is already fine in the setting)",
                  "- preservation: keep it only if it already fits the setting as it is (things common in India today: \
a doctor, cricket, a train)")
    p = p.replace("- transformation: change the event or behaviour itself when there is no true equivalent",
                  "- transformation: change the event or behaviour itself when there is no true equivalent, keeping \
its effect, its joke or its stakes in the story")
    p = p.replace("- People's names: give a local name that fits the character's age, community and status.\n",
                  "- People's names: give a local name that fits the character's age, community and status.\n"
                  "- First say what each item does in the story (its job: what it causes, the joke or the stakes it \
carries); the target must do the same job in the setting. Keep the meaning, not the form: a kiss that is scandalous \
or costly in the story becomes something just as improper or costly here (meeting alone, holding hands, lifting a \
veil), never a gesture of respect such as touching feet.\n"
                  "- Write targets in English, as an Indian English writer would. Use a Hindi word only when it is \
the usual word in Indian English (dhoti, chai, haveli) and you are sure of its meaning. Things that are ordinary in \
India too stay plain English (a needle, a knife, ants, an apple) and need no change. Never write a category or \
catalogue name (\"Thandai Consumption\").\n"
                  "- Follow these rules too:\n{rules}\n")
    p = p.replace('"strategy": "...", "target": "..."', '"job": "what it does in the story", "strategy": "...", "target": "..."')
    return p.replace("{rules}", guide.rules_text(2).replace("{", "{{").replace("}", "}}"))


NAME_STOP = {"Mr", "Mrs", "Miss", "Sir", "Madam", "God", "Dear", "Oh", "Yes", "No", "Well", "Then", "But",
             "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
             "North", "South", "East", "West", "Northern", "Southern", "Eastern", "Western", "Government"}


def name_entities(story, ents):
    """plan/v7: capitalised words inside sentences that the detector did not list (names it missed), so every
    name gets one planned replacement instead of being left in or renamed differently in each scene."""
    from checks import load_common
    common = load_common()
    known = []
    for e in ents:
        for sp in e["spans"] + [e["entity"]]:
            known.append(sp.lower())
    covered = " ".join(known)
    found = {}
    for sc in story.scenes:
        for m in re.finditer(r"(?<![.!?\"'\u201c\u2018:]\s)(?<!^)\b([A-Z][a-z]{2,})\b", sc.text):
            w = m.group(1)
            if w.lower() in common or w in NAME_STOP or w.lower() in covered:
                continue
            found.setdefault(w, []).append(sc.scene_id)
    out = []
    for w, scenes in sorted(found.items()):
        out.append({"entity": w, "category": "names", "foreignness": 2, "spans": [w],
                    "scenes": sorted(set(scenes)), "situation": False})
    return out[:30]


def sentence_of(story, e):
    """The sentence of the story where the entity first appears (for plan/v7)."""
    text = ""
    if story:
        text = story.text
        for sc in story.scenes:
            if sc.scene_id == e["scenes"][0]:
                text = sc.text
    span = e["spans"][0].lower()
    for sent in re.split(r"(?<=[.!?\u201d])\s+", " ".join(text.split())):
        if span in sent.lower():
            return sent[:300]
    return ""


def kb_line(it):
    near = []
    for x in it["states"]:
        if x in kb.HINDI_BELT:
            near.append(x)
    more = ""
    if len(it["states"]) > len(near):
        more = f" +{len(it['states']) - len(near)} other states"
    desc = ""
    if it["description"]:
        desc = f" - {it['description'][:80]}"
    return f"{it['id']}: {it['item']} ({', '.join(near)}{more}){desc}"


def entity_line(e, story, version):
    scene_numbers = []
    for sc in e["scenes"]:
        scene_numbers.append(sc.rsplit("_", 1)[-1])
    line = f"{e['entity']} | {e['category']} | {e['foreignness']} | {'; '.join(e['spans'][:3])}"
    if e["situation"]:
        line += " (situation)"
    line += " | " + ", ".join(scene_numbers)
    if version == "v7":
        line += f" | {sentence_of(story, e)}"
    return line


def build_messages(outline, ents, profile, kb_items, norms, vecs=None, story=None, version="v6"):
    state = kb_state(profile)
    if vecs is None:
        vecs = kb.item_vectors(kb_items)
    lines = []
    for e in ents:
        if e["category"] not in KB_COVERS:  # names, plants, money, idioms...: the KB has nothing useful
            continue
        query = f"{e['entity']}: {'; '.join(e['spans'][:3])} ({e['category'].replace('_', ' ')})"
        for it in kb.closest(query, kb_items, vecs, SHORTLIST):
            lines.append(f"{e['entity']} -> {kb_line(it)}")
    ent_lines = []
    for e in ents:
        ent_lines.append(entity_line(e, story, version))
    norm_lines = []
    for n in norm_hints(ents, norms):
        norm_lines.append(f"{n['id']}: {n['text']}")
    if version == "v7":
        template = prompt_v7()
    else:
        template = PROMPT
    user = template.format(target=profile.target, era=profile.era, state=state, outline=outline,
                           entities="\n".join(ent_lines), shortlist="\n".join(lines) or "(none)",
                           norms="\n".join(norm_lines) or "(none)")
    return [{"role": "user", "content": user}]


def parse_plan(text, ents, kb_items):
    """The plan rows, the chosen setting, and problems. Entities the model skipped are kept (preservation)."""
    data = read_json(text)
    by_id = {}
    for it in kb_items:
        by_id[it["id"]] = it
    names = set()
    for e in ents:
        names.add(e["entity"])
    rows = []
    problems = []
    for r in data.get("plan", []):
        ent = str(r.get("entity", ""))
        strat = str(r.get("strategy", "")).lower()
        if ent not in names:
            problems.append(f"plan row for unknown entity {ent!r}")
            continue
        if strat not in STRATEGIES:
            problems.append(f"{ent}: unknown strategy {strat!r}")
            strat = "preservation"
        kb_id = str(r.get("kb_id") or "").strip()
        if kb_id.isdigit():  # the model often drops the "item:" prefix
            kb_id = f"item:{kb_id}"
        if kb_id and kb_id not in by_id:
            problems.append(f"{ent}: kb_id {kb_id} is not in the knowledge base")
            kb_id = ""
        target = str(r.get("target") or "")
        if kb_id:
            item = by_id[kb_id]["item"].lower()
            if item not in target.lower() and target.lower() not in item:
                problems.append(f"{ent}: kb_id {kb_id} ({by_id[kb_id]['item']}) is not the target {target!r}, dropped")
                kb_id = ""
        row = {"entity": ent, "strategy": strat, "target": target, "kb_id": kb_id}
        if r.get("job"):
            row["job"] = str(r["job"])
        row["reason"] = str(r.get("reason", ""))
        rows.append(row)
    planned = set()
    for r in rows:
        planned.add(r["entity"])
    for e in [x["entity"] for x in ents if x["entity"] not in planned]:  # fixed order: same prompt every run
        problems.append(f"{e}: not planned, kept as it is")
        rows.append({"entity": e, "strategy": "preservation", "target": "", "kb_id": "", "reason": "not planned"})
    return data.get("setting", {}), rows, problems


def plan(outline, csi_items, profile, client, model, label="", story=None, version="v6", **params):
    ents = entities(csi_items)
    if version == "v7" and story:
        ents += name_entities(story, ents)
    kb_items = kb.load_items()
    norms = kb.load_norms()
    settings = {"temperature": 0.0, "max_tokens": 8192}
    settings.update(params)
    messages = build_messages(outline, ents, profile, kb_items, norms, story=story, version=version)
    resp = client.call(Request(model, messages, settings, 0), role="plan:" + label)
    try:
        setting, rows, problems = parse_plan(resp.text, ents, kb_items)
    except (json.JSONDecodeError, AttributeError) as e:
        setting = {}
        rows = []
        problems = [f"reply was not JSON: {e}"]
    for r in rows:  # attach what the writer and the checks need
        for x in ents:
            if x["entity"] == r["entity"]:
                r.update(category=x["category"], foreignness=x["foreignness"], spans=x["spans"], scenes=x["scenes"])
                break
    changed = []
    for r in rows:
        if r["strategy"] not in ("preservation", "omission"):
            changed.append(r)
    grounded = None
    if changed:
        with_kb = 0
        for r in changed:
            if r["kb_id"]:
                with_kb += 1
        grounded = round(with_kb / len(changed), 3)
    if version == "v7":
        prompt_name = PROMPT_VERSION_V7
    else:
        prompt_name = PROMPT_VERSION
    norms_shown = []
    for n in norm_hints(ents, norms):
        norms_shown.append(n["id"])
    return {"prompt": prompt_name, "setting": setting, "plan": rows, "problems": problems, "cost": resp.cost,
            "norms_shown": norms_shown, "norm_best": norm_best(ents, norms), "grounded": grounded}
