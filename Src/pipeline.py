import csi
import critics
import planner
import skeleton
import writer
from schemas import AdaptationResult

MAX_ROUNDS = 2


EMPTY_SKELETON = {"characters": [], "events": [], "conflict": "", "resolution": "", "theme": "", "tone": ""}


def run(story, profile, client, model, label="", critic=True, version="v1", **params):
    """version "v1": pipeline and pipeline_critic as frozen. version "v2": pipeline_v2 (P1.1) and,
    with critic, pipeline_critic_v2 (P2.1): the same skeleton and detector, plan/v7, write/v3 and critic/v5.
    version "v3": pipeline_onepass (P3), P1.1's plan with the whole story written in one call."""
    new_version = version in ("v2", "v3")
    # 1. skeleton
    if new_version:  # skeleton/v2: checked against the original, concrete acts, key details, names not ids
        sk = skeleton.extract_v2(story, client, model, label, **params)
        outline = ""
        if sk["skeleton"]:
            outline = skeleton.outline_names(sk["skeleton"])
    else:
        sk = skeleton.extract(story, client, model, label, **params)
        outline = ""
        if sk["skeleton"]:
            outline = skeleton.outline_text(sk["skeleton"])
    # 2. culture-specific items
    det = csi.detect(story, client, model, label, **params)
    # 3. plan
    plan_version = "v6"
    if new_version:
        plan_version = "v7"
    pl = planner.plan(outline, det["items"], profile, client, model, label, story=story, version=plan_version,
                      **params)
    # 4. write
    facts = []
    examples = ""
    if version == "v3":
        critic = False
        title, scenes, cost = writer.write_onepass(story, sk["skeleton"], pl, profile, client, model, label, **params)
    elif version == "v2":
        import fewShot
        examples = fewShot.examples_text(fewShot.load_examples())
        title, scenes, facts, cost = writer.write_v3(story, sk["skeleton"] or EMPTY_SKELETON, pl, profile, client,
                                                     model, label, examples=examples, **params)
    else:
        title, scenes, cost = writer.write(story, outline, pl, profile, client, model, label, **params)
    # 5. critic and revision (pipeline with critic only)
    rounds = []
    best = None
    if critic and sk["skeleton"]:
        for n in range(MAX_ROUNDS + 1):
            if version == "v2":
                rev = critics.review_v5(story, sk["skeleton"], pl, profile, title, scenes, client, model, label,
                                        **params)
            else:
                rev = critics.review(story, sk["skeleton"], pl, profile, title, scenes, client, model, label, **params)
            rounds.append({"round": n, "major": rev["major"], "event_recall": rev["event_recall"],
                           "problems": rev["problems"], "cost": rev["cost"]})
            if best is None or rev["major"] < best["major"]:  # a revision can make things worse: keep the best draft
                best = {"major": rev["major"], "round": n, "title": title, "scenes": scenes}
            if not rev["major"] or n == MAX_ROUNDS or not rev["notes"]:
                break
            if version == "v2":
                title, scenes, facts, c = writer.write_v3(story, sk["skeleton"], pl, profile, client, model, label,
                                                          examples=examples, draft=(title, scenes, facts),
                                                          notes=rev["notes"], **params)
            else:
                title, scenes, c = writer.write(story, outline, pl, profile, client, model, label,
                                                draft=(title, scenes), notes=rev["notes"], **params)
            cost += c
        title = best["title"]
        scenes = best["scenes"]
        rounds[best["round"]]["kept"] = True

    text = "\n\n".join(scenes)
    rounds_cost = 0
    for r in rounds:
        rounds_cost += r["cost"]
    total = sk["cost"] + det["cost"] + pl["cost"] + cost + rounds_cost
    if version == "v3":
        system = "pipeline_onepass"
        write_prompt = writer.PROMPT_VERSION_ONEPASS
    else:
        if critic:
            system = "pipeline_critic"
        else:
            system = "pipeline"
        if version == "v2":
            system += "_v2"
            write_prompt = writer.PROMPT_VERSION_V3
        else:
            write_prompt = writer.PROMPT_VERSION
    critic_prompt = ""
    if critic:
        if version == "v2":
            critic_prompt = critics.PROMPT_VERSION_V5
        else:
            critic_prompt = critics.PROMPT_VERSION
    metrics = {"words_source": float(len(story.text.split())), "words_adapted": float(len(text.split())),
               "title_found": float(bool(title)), "skeleton_recall": float(sk["recall"]),
               "csi_items": float(len(det["items"])), "rounds": float(len(rounds))}
    prompts = {"skeleton": sk["prompt"], "csi": csi.PROMPT_VERSION, "plan": pl["prompt"], "write": write_prompt,
               "critic": critic_prompt}
    result = AdaptationResult(story_id=story.id, profile=profile, system=system, adapted_title=title,
                              adapted_text=text, metrics=metrics, cost=total,
                              model_ids={"generator": model, "label": label}, prompt_hashes=prompts, seed=0)
    trace = {"skeleton": sk["skeleton"], "csi_items": det["items"], "csi_problems": det["problems"],
             "plan": pl, "audit": writer.audit(pl, scenes), "rounds": rounds, "scenes": scenes, "facts": facts}
    return result, trace


def readable(story_id, trace):
    """The skeleton, CSIs and plan of one story as plain text, to read next to the adapted story."""
    lines = [f"STORY: {story_id}", "", "== SKELETON =="]
    if trace["skeleton"]:
        lines.append(skeleton.outline_text(trace["skeleton"]))
    else:
        lines.append("(no valid skeleton)")
    lines += ["", f"== CSIs ({len(trace['csi_items'])}) ==", "scene | span | category | foreignness"]
    for it in trace["csi_items"]:
        lines.append(f"{it['scene_id'][-2:]} | {it['span']} | {it['category']} | {it['foreignness']}")
    lines += ["", "== PLAN ==", writer.plan_text(trace["plan"]["plan"])]
    return "\n".join(lines) + "\n"
