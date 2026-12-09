import random

from stories import csi_density, load_wikidata_lexicon

SEED = 20261007
MIN_WORDS, MAX_WORDS = 700, 1800
GROUPS = {
    "fairy_tale": (["grimm", "andersen"], 6),
    "american": (["o_henry", "twain", "chopin_bayou"], 6),
    "british_nz": (["saki_beasts", "mansfield_garden"], 4),
    "village": (["lawson_billy_boils", "gale_friendship_village", "barrie_auld_licht"], 4),
}
TWAIN_NARRATIVE = {
    "The Story Of The Bad Little Boy", "A Fine Old Man", "The Capitoline Venus",
    "Aurelia's Unfortunate Young Man", "Mr. Bloke's Item", "Riley-Newspaper Correspondent",
    "The Petrified Man", "My Watch",
}


def skip_reason(story, reserved):
    if story["id"] in reserved:
        return "reserved"
    if not MIN_WORDS <= story["words"] <= MAX_WORDS:
        return "wrong_length"
    if story["collection"] == "twain" and story["title"] not in TWAIN_NARRATIVE:
        return "not_narrative"
    return None


def trace(pool, reserved):
    """One row per story of the four groups, with decision: reserved, wrong_length, not_narrative,
    low_density, not_sampled or picked."""
    lexicon = load_wikidata_lexicon()
    if lexicon is None:
        raise SystemExit("Data/Lexicon/wikidata_words.csv is missing: run buildLexicon.py first")
    rng = random.Random(SEED)
    rows = []
    for group, (collections, quota) in GROUPS.items():
        stories = sorted((s for s in pool if s["collection"] in collections), key=lambda s: s["id"])
        row = {}
        for s in stories:
            row[s["id"]] = {"id": s["id"], "title": s["title"], "collection": s["collection"],
                            "words": s["words"], "group": group, "density": None,
                            "decision": skip_reason(s, reserved)}
        eligible = [s for s in stories if row[s["id"]]["decision"] is None]
        for s in eligible:
            row[s["id"]]["density"] = csi_density(s["text"], lexicon)
        eligible.sort(key=lambda s: row[s["id"]]["density"])
        cut = len(eligible) // 3
        for s in eligible[:cut]:
            row[s["id"]]["decision"] = "low_density"
        kept = sorted(eligible[cut:], key=lambda s: s["id"])
        picked = {s["id"] for s in rng.sample(kept, quota)}
        for s in kept:
            row[s["id"]]["decision"] = "picked" if s["id"] in picked else "not_sampled"
        rows += row.values()
    return rows
