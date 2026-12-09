import csv
import json
import re
import time
import urllib.parse
import urllib.request

from config import LEXICON_DIR

URL = "https://query.wikidata.org/sparql"

# category -> (Wikidata class, "kinds" or "items"). The ids are from memory, so the script prints
# how many words each one gives; an empty or huge category points to a wrong id.
# The specific categories come first because a word is kept only under the first category it appears in.
CATEGORIES = {
    "drink": ("Q40050", "kinds"), "dish": ("Q746549", "kinds"), "food": ("Q2095", "kinds"),
    "clothing": ("Q11460", "kinds"), "textile": ("Q28823", "kinds"), "jewellery": ("Q161439", "kinds"),
    "vehicle": ("Q42889", "kinds"), "building": ("Q41176", "kinds"), "occupation": ("Q12737077", "kinds"),
    "festival": ("Q132241", "items"), "holiday": ("Q1197685", "items"), "religion": ("Q9174", "items"),
    "architectural_style": ("Q32880", "items"), "currency": ("Q8142", "items"),
}
# a well-known thing has pages in many Wikipedia languages; this drops obscure and brand names
MIN_LANGUAGES = {"kinds": 5, "items": 20}

QUERY = """SELECT DISTINCT ?item ?label ?languages WHERE {{
  ?item {path} wd:{cls} .
  ?item wikibase:sitelinks ?languages . FILTER(?languages >= {min_languages})
  ?item rdfs:label ?label . FILTER(LANG(?label) = "en")
}} ORDER BY DESC(?languages) LIMIT 20000"""
PATH = {"kinds": "wdt:P279*", "items": "wdt:P31/wdt:P279*"}
ONE_WORD = re.compile(r"^[A-Za-z]{3,}$")


def make_query(cls: str, mode: str) -> str:
    return QUERY.format(path=PATH[mode], cls=cls, min_languages=MIN_LANGUAGES[mode])


def ask(cls: str, mode: str) -> list[dict]:
    url = URL + "?" + urllib.parse.urlencode({"query": make_query(cls, mode), "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": "StoryAdapt/0.1 (research project)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["results"]["bindings"]


def single_words(bindings: list[dict]) -> dict[str, str]:
    """lowercased word -> wikidata id, for labels that are one word (Christmas, scone)"""
    out = {}
    for b in bindings:
        label = b["label"]["value"]
        if ONE_WORD.match(label):
            out.setdefault(label.lower(), b["item"]["value"].rsplit("/", 1)[-1])
    return out


def main() -> None:
    LEXICON_DIR.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    for category, (cls, mode) in CATEGORIES.items():
        try:
            items = ask(cls, mode)
        except Exception as e:  # one slow category should not lose the others
            print(f"{category}: FAILED ({e})")
            continue
        words = single_words(items)
        new = {w: q for w, q in words.items() if w not in seen}
        seen.update(new)
        rows += [{"word": w, "category": category, "wikidata_id": q} for w, q in sorted(new.items())]
        print(f"{category}: {len(items)} items from Wikidata, {len(words)} one-word, {len(new)} new")
        time.sleep(2)  # be polite to the public endpoint

    path = LEXICON_DIR / "wikidata_words.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=["word", "category", "wikidata_id"])
        out.writeheader()
        out.writerows(rows)
    print(f"{len(rows)} words written to {path}")


if __name__ == "__main__":
    main()
