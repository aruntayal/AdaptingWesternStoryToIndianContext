import argparse
import csv
import json
import os

import devset
import pilot
import stories as st
from config import CONFIGS, DATA, key_name, load_yaml, make_client, model_for, provider_params
from csi import read_json
from llm import Request

PROMPT_VERSION = "label/v1"
TRAIN = DATA / "Train"

PROMPT = """A story will be adapted to the Hindi-speaking belt of north India. Choose the one setting label that fits \
the world the story takes place in.

LABELS (source world -> Indian target, era):
{labels}

RULES:
{rules}
- Fairy tales and fables (kings, talking animals, magic, "once upon a time") take S1-S4; realistic stories take S5-S9.
- Choose by where most of the story happens and who it is about, not by a single scene.

Reply with JSON only: {{"setting": "S3", "reason": "one sentence: the world of the story and why this label"}}

STORY TITLE: {title}

{text}
"""


def label_lines():
    m = load_yaml(CONFIGS / "setting_map.yaml")
    labels = "\n".join(f"{k}: {v['source']} -> {v['target']} ({v['era']})" for k, v in m["settings"].items())
    return labels, "\n".join(f"- {r}" for r in m["rules"])


def team_labels():
    out = {}
    for name in ("pilot_settings.yaml", "dev_settings.yaml", "test_settings.yaml"):
        out.update({k: v["setting"] for k, v in load_yaml(CONFIGS / name).items()})
    return out


def candidates():
    """Training stories that need a label (see the module docstring), in a fixed order."""
    test = set(json.loads((DATA / "Test" / "test_ids_frozen_2026-10-24.json").read_text(encoding="utf-8"))["test"])
    dev = devset.load()
    reserved = {i for v in load_yaml(CONFIGS / "reserved.yaml").values() for i in v}
    with open(DATA / "collection_use.csv", newline="", encoding="utf-8") as f:
        excluded = {r["collection"] for r in csv.DictReader(f) if r["use"] in ("control_only", "review_first")}
    labelled = set(team_labels())
    out = []
    for r in st.load_index():
        sid = r["story_id"]
        if sid in test or sid in dev["dev_heldout"] or sid in reserved or r["collection"] in excluded:
            continue
        if pilot.skip_reason({"id": sid, "title": r["title"], "collection": r["collection"], "words": int(r["words"])}, set()):
            continue
        if sid not in labelled:
            out.append(r)
    return out


def label(client, model, story):
    labels, rules = label_lines()
    req = Request(model, [{"role": "user", "content": PROMPT.format(labels=labels, rules=rules, title=story.title,
                                                                  text=story.text)}],
                  {"temperature": 0.0, "max_tokens": 1024, **provider_params(model)}, 0)
    for extra in ({}, {"temperature": 0.3}):
        resp = client.call(Request(req.model, req.messages, {**req.params, **extra}, 0), role="label")
        try:
            data = read_json(resp.text)
            if str(data.get("setting", "")).upper() in {f"S{i}" for i in range(1, 10)}:
                return str(data["setting"]).upper(), str(data.get("reason", ""))
        except (json.JSONDecodeError, AttributeError):
            pass
    return "", "no readable label"


def setup():
    model = model_for("open_generator")
    if key_name(model) and not os.getenv(key_name(model)):
        raise SystemExit(f"{key_name(model)} is not set (environment variable or .env file)")
    return make_client("label_settings"), model


def check(a):
    client, model = setup()
    gold, index = team_labels(), st.load_index()
    rows = []
    for sid, want in sorted(gold.items()):
        got, reason = label(client, model, st.load_story(sid, index=index))
        rows.append((sid, want, got, reason))
    same = sum(w == g for _, w, g, _ in rows)
    folk = lambda s: s in ("S1", "S2", "S3", "S4")  # noqa: E731
    same_kind = sum(folk(w) == folk(g) for _, w, g, _ in rows)
    print(f"labeller vs team on {len(rows)} stories: same label {same} ({same / len(rows):.0%}); "
          f"same kind (folk tale vs realistic) {same_kind} ({same_kind / len(rows):.0%})")
    for sid, w, g, r in rows:
        if w != g:
            print(f"  {sid}: team {w}, labeller {g} -- {r}")


def draft(a):
    client, model = setup()
    index = st.load_index()
    cands = candidates()
    TRAIN.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in cands:
        story = st.load_story(r["story_id"], index=index)
        got, reason = label(client, model, story)
        rows.append({"story_id": r["story_id"], "collection": r["collection"], "title": r["title"], "words": r["words"],
                     "label_model": got, "label": got, "reason": reason, "checked": "",
                     "opening": " ".join(story.text.split()[:60]) + " ..."})
        print(f"{r['story_id']}: {got}")
    with open(TRAIN / "label_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(DATA / "collection_use.csv", newline="", encoding="utf-8") as f:
        excluded = {r["collection"] for r in csv.DictReader(f) if r["use"] in ("control_only", "review_first")}
    collection = {r["story_id"]: r["collection"] for r in index}
    labelled = [s for s in team_labels() if collection[s] not in excluded and s in set(devset.load()["dev_tune"]) |
                set(json.loads((DATA / "Pilot" / "pilot_ids_frozen_2026-10-07.json").read_text(encoding="utf-8")))]
    ids = sorted({r["story_id"] for r in rows} | set(labelled))
    (TRAIN / "train_ids.json").write_text(json.dumps({"train": ids, "rule": "Src/labelSettings.py docstring"}, indent=1), encoding="utf-8")
    print(f"{len(rows)} drafted -> {TRAIN / 'label_review.csv'}; {len(ids)} training stories in train_ids.json")


def accept(a):
    """Write the reviewed labels to train_settings.yaml. Every row must be marked checked."""
    with open(TRAIN / "label_review.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    unchecked = [r["story_id"] for r in rows if not r["checked"].strip()]
    if unchecked:
        raise SystemExit(f"{len(unchecked)} rows are not marked checked yet, e.g. {unchecked[:3]}")
    bad = [r["story_id"] for r in rows if r["label"].strip().upper() not in {f"S{i}" for i in range(1, 10)} | {"SKIP"}]
    if bad:
        raise SystemExit(f"label must be S1-S9 or SKIP: {bad[:5]}")
    team = {k: v for k, v in team_labels().items()}
    ids = json.loads((TRAIN / "train_ids.json").read_text(encoding="utf-8"))["train"]
    lines = ["# Setting labels for the training stories: model-drafted (labelSettings.py), checked by the team.",
             "# Pilot and Dev tune stories keep the team's labels."]
    for sid in ids:
        r = next((x for x in rows if x["story_id"] == sid), None)
        lab = team.get(sid) if r is None else r["label"].strip().upper()
        if lab and lab != "SKIP":
            note = "team label" if r is None else ("model label kept" if lab == r["label_model"] else f"changed from {r['label_model']}")
            lines.append(f"{sid}: {{setting: {lab}, note: \"{note}\"}}")
    (CONFIGS / "train_settings.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines) - 2} labels -> {CONFIGS / 'train_settings.yaml'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["check", "draft", "accept"])
    a = ap.parse_args()
    {"check": check, "draft": draft, "accept": accept}[a.command](a)


if __name__ == "__main__":
    main()
