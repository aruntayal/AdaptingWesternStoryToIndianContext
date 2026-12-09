import csv
import re

from config import DATA, LEXICON_DIR

# CSI category each DIWALI facet can replace (facets not listed: languages, states_info, religion)
CATEGORY = {"festivals": "festivals_rituals", "rituals": "festivals_rituals", "traditions": "festivals_rituals",
            "food": "material_culture", "drinks": "material_culture", "clothing": "material_culture",
            "textiles": "material_culture", "jwellery": "material_culture", "architectures": "material_culture",
            "games": "social_culture", "arts": "social_culture", "dance": "social_culture",
            "names": "names", "places": "names"}
ABROAD = re.compile(r"american|british|canad|malaysia|immigra|diaspora|pakistan|various", re.I)
KB = DATA / "KB"


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, records):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)


def main():
    dosa = {r["artifact"].strip().lower(): r for r in rows(LEXICON_DIR / "dosa_items.csv")}
    items = {}
    for r in rows(LEXICON_DIR / "diwali_items.csv"):
        key = (r["concept"].strip().lower(), r["facet"])
        it = items.setdefault(key, {"item": r["concept"].strip(), "facet": r["facet"],
                                    "category": CATEGORY.get(r["facet"], ""), "states": [],
                                    "description": "", "source": "DIWALI"})
        if r["sub_region"] not in it["states"]:
            it["states"].append(r["sub_region"])
        d = dosa.get(key[0])  # a DOSA description only when it is about the same state
        if d and not it["description"] and d["state"].replace("_", " ").title() == r["sub_region"]:
            it["description"] = f"{r['sub_region']}: {d['clues']}"  # DOSA describes it for this state
    # DOSA items that DIWALI does not have
    diwali_names = {k[0] for k in items}
    for name, r in dosa.items():
        if name not in diwali_names:
            items[(name, "")] = {"item": r["artifact"].strip(), "facet": "", "category": "",
                                 "states": [r["state"].replace("_", " ").title()], "description": r["clues"], "source": "DOSA"}
    records = sorted(items.values(), key=lambda it: (it["source"], it["facet"], it["item"].lower()))
    for n, it in enumerate(records, start=1):
        it["states"] = "; ".join(it["states"])
        records[n - 1] = {"id": f"item:{n}", **it}

    norms = []
    for r in rows(KB / "culturebank_india.csv"):
        if float(r["agreement"] or 0) < 0.7:
            continue
        context = r["context"] or ""
        text = f"{context}: {r['actor']} {r['actor_behavior']}"
        if r["recipient"]:
            text += f"; {r['recipient']} {r['recipient_behavior']}"
        abroad = bool(ABROAD.search(r["cultural group"]) or re.search(r"united states|\bUS\b|canada|\bUK\b", context))
        norms.append({"id": f"norm:{len(norms) + 1}", "group": r["cultural group"], "topic": r["topic"],
                      "text": text, "agreement": r["agreement"], "abroad": int(abroad),
                      "source": f"CultureBank ({r['split']})"})

    write(KB / "kb_items.csv", records)
    write(KB / "kb_norms.csv", norms)
    print(f"{len(records)} items ({sum(r['source'] == 'DOSA' for r in records)} only in DOSA), "
          f"{len(norms)} norms ({sum(n['abroad'] for n in norms)} about Indians abroad) -> {KB}")


if __name__ == "__main__":
    main()
