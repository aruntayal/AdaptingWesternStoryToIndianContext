import csv
import re

import yaml

from config import CONFIGS, LEXICON_DIR
from stories import csi_words

LISTS = yaml.safe_load((CONFIGS / "check_lists.yaml").read_text(encoding="utf-8"))
TITLE_OR_ARTIFACT = {
    "chapter heading": re.compile(r"^\s*chapter\s+[ivxl\d]+\s*$", re.I | re.M),
    "markdown": re.compile(r"\*\*|^#+ ", re.M),
    "reply preamble": re.compile(r"^\s*(here is|here's|sure[,!])", re.I),
    "note": re.compile(r"^\s*(note|\(note)\b", re.I | re.M),
}


def load_lexicon(name="wikidata_words.csv") -> dict:
    """word -> category, or an empty dict if the file has not been built."""
    path = LEXICON_DIR / name
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["word"]: r["category"] for r in csv.DictReader(f)}


def load_india() -> dict:
    """one-word Indian items -> facet or state: DIWALI (diwali_items.csv) and DOSA (dosa_items.csv); empty if not built."""
    out = {}
    one = r"[A-Za-z]{3,}"
    path = LEXICON_DIR / "dosa_items.csv"
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            out.update({r["artifact"]: "dosa:" + r["state"] for r in csv.DictReader(f) if re.fullmatch(one, r["artifact"])})
    path = LEXICON_DIR / "diwali_items.csv"
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            out.update({r["concept"].lower(): r["facet"] for r in csv.DictReader(f) if re.fullmatch(one, r["concept"])})
    return out


def words_of(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z'-]*", text.replace("’", "'"))


def quotes(text: str) -> int:
    text = text.replace("“", '"').replace("”", '"')
    return text.count('"') // 2


def sentences(text: str) -> int:
    return len(re.findall(r"[.!?]+[\"”')]*\s", text + " "))


def paragraphs(text: str) -> int:
    return len([p for p in re.split(r"\n\s*\n", text) if p.strip()])


def word_forms(text: str):
    """Yield (word in lower case, form) for every word: 'mid' = capitalised inside a sentence,
    'start' = capitalised at the start of a sentence or line, 'lower' = written in lower case."""
    text = text.replace("\u2019", "'")
    for m in re.finditer(r"[A-Za-z][A-Za-z'-]*", text):
        w = m.group().strip("'-")
        if not w:
            continue
        before = text[:m.start()].rstrip(" \t\"'\u201c\u2018*_(")
        if w[0].isupper() and not w.isupper():
            yield w.lower(), ("start" if (not before) or before[-1] in ".!?:\n" else "mid")
        elif w[0].islower():
            yield w.lower(), "lower"


def caps_and_lowers(text: str) -> tuple[set[str], set[str], set[str]]:
    """Words of a text by how they are written: capitalised mid-sentence, capitalised anywhere, written in lower case.

    The Wikidata word list holds many ordinary words as 'names' or 'festivals' (Good, Little, hard, wood).
    A real name is capitalised in the middle of a sentence and never appears in lower case."""
    mid, anywhere, lower = set(), set(), set()
    for w, form in word_forms(text):
        if form == "lower":
            lower.add(w)
        else:
            anywhere.add(w)
            if form == "mid":
                mid.add(w)
    return mid, anywhere, lower


def load_common() -> set:
    """Ordinary English words (Data/Lexicon/common_words.csv, built by buildCommonWords.py), or empty if not built."""
    path = LEXICON_DIR / "common_words.csv"
    if not path.exists():
        return set()
    with open(path, newline="", encoding="utf-8") as f:
        return {r["word"] for r in csv.DictReader(f)}


def ratio_flag(name, source_count, adapted_count, flags, ratios):
    if source_count < LISTS["thresholds"]["min_count_for_ratio"]:
        return
    ratio = round(adapted_count / source_count, 2)
    ratios[name] = ratio
    low, high = LISTS["thresholds"][name]
    if not low <= ratio <= high:
        flags.append(f"{name} ratio {ratio}")


def check(source: str, adapted: str, era: str = "present-day", lexicon: dict | None = None,
          india: dict | None = None, common: set | None = None) -> dict:
    lexicon = load_lexicon() if lexicon is None else lexicon
    india = load_india() if india is None else india
    common = load_common() if common is None else common
    keep = set(LISTS["keep"])
    adapted_words = {w.strip("'-").lower() for w in words_of(adapted)}
    flags, ratios = [], {}

    hits, _ = csi_words(source, set(lexicon))
    source_names = {w for w, kind in hits if kind == "name"}
    source_items = {w for w, kind in hits if kind == "item"}
    src_mid, _, src_lower = caps_and_lowers(source)
    _, ad_caps, ad_lower = caps_and_lowers(adapted)
    name_leak = sorted(n for n in source_names if n.lower() in adapted_words and n.lower() not in keep
                       and n.lower() in src_mid and n.lower() not in src_lower and n.lower() not in common)
    ordinary = src_lower | ad_lower
    named = set(LISTS["named_categories"])
    culture_leak = sorted(w for w in source_items if w in adapted_words and lexicon.get(w) in named
                          and w not in india and w not in keep and w in ad_caps and w not in ordinary)

    def found(key):
        return sorted(adapted_words & set(LISTS[key]))

    found_lists = {"western_titles": found("western_titles"), "currency_units": sorted(
        adapted_words & set(LISTS["currency"] + LISTS["units"])), "geography": found("geography")}
    if "£" in adapted or "$" in adapted:
        found_lists["currency_units"].append("£/$")
    found_lists["modern_items"] = found("modern_items") if era == "folk-tale" else []

    festivals = sorted(w for w in adapted_words if lexicon.get(w) in ("festival", "holiday")
                       and w in ad_caps and w not in ad_lower)
    communities = {c: sorted(adapted_words & set(ws)) for c, ws in LISTS["communities"].items()}
    communities = {c: found_words for c, found_words in communities.items() if found_words}
    year = re.compile(r"\b\d{4}\b")
    years_changed = sorted(set(year.findall(source)) ^ set(year.findall(adapted)))
    artifacts = [name for name, pattern in TITLE_OR_ARTIFACT.items() if pattern.search(adapted)]

    name_leak = [n for n in name_leak if len(n) > 1]
    if name_leak:
        flags.append("source names kept")
    if culture_leak:
        flags.append("source culture words kept")
    for key, found_words in found_lists.items():
        if found_words:
            flags.append(key.replace("_", " "))
    if len(festivals) > 1:
        flags.append("more than one festival")
    if len(communities) > 1:
        flags.append("more than one community")
    if years_changed:
        flags.append("years changed")
    if artifacts:
        flags.append("artifact: " + ", ".join(artifacts))

    ratio_flag("words", len(words_of(source)), len(words_of(adapted)), flags, ratios)
    ratio_flag("paragraphs", paragraphs(source), paragraphs(adapted), flags, ratios)
    ratio_flag("dialogue", quotes(source), quotes(adapted), flags, ratios)

    india_items = sorted(adapted_words & set(india))
    return {"flags": flags, "ratios": ratios, "india_items": india_items, "name_leak": name_leak, "culture_leak": culture_leak,
            **found_lists, "festivals": festivals, "communities": communities,
            "years_changed": years_changed, "artifacts": artifacts}
