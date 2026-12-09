import json
import re
import sys

import kb
from checks import load_common
from config import RESULT


def kb_names():
    common = load_common()
    names = {}
    for it in kb.load_items():
        name = it["item"].strip().lower()
        if it["source"].startswith("CultureBank") or it["facet"] in kb.SKIP_FACETS | {"places"} or len(name) < 4 or name in common:
            continue
        names.setdefault(name, set()).update(it["states"])
    return names


def found_in(text, names):
    text = " " + re.sub(r"[^a-z0-9]+", " ", text.lower()) + " "
    return {n: s for n, s in names.items() if f" {re.sub(r'[^a-z0-9]+', ' ', n).strip()} " in text}


def score_run(folder, names):
    rows = [json.loads(l) for l in open(RESULT / folder / "results.jsonl", encoding="utf-8")]
    per = []
    for r in rows:
        f = found_in(r["adapted_title"] + "\n" + r["adapted_text"], names)
        belt = sum(bool(s & set(kb.HINDI_BELT)) for s in f.values())
        plan = (r.get("trace") or {}).get("plan") or {}
        per.append({"items": len(f), "belt": belt, "other": len(f) - belt, "grounded": plan.get("grounded")})
    n, total = len(per), sum(p["items"] for p in per)
    grounded = [p["grounded"] for p in per if p["grounded"] is not None]
    return {"run": folder, "system": rows[0]["system"] if rows else "", "stories": n,
            "kb_items": round(total / n, 1) if n else 0,
            "hindi_belt": round(sum(p["belt"] for p in per) / total, 3) if total else None,
            "other_region": round(sum(p["other"] for p in per) / total, 3) if total else None,
            "plan_grounded": round(sum(grounded) / len(grounded), 3) if grounded else None}


if __name__ == "__main__":
    names = kb_names()
    for folder in sys.argv[1:]:
        print(score_run(folder, names))
