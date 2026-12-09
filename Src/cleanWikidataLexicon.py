import collections
import csv

from checks import word_forms
from config import LEXICON_DIR, STORIES

KEEP_VEHICLE = {
    "hansom", "brougham", "landau", "phaeton", "surrey", "buggy", "gig", "sleigh", "sledge", "troika",
    "stagecoach", "omnibus", "tram", "trolley", "gondola", "sedan", "carriage", "chariot", "wagon",
    "steamer", "steamboat", "schooner", "galleon", "clipper", "locomotive", "cab", "coach", "cart",
}
PROTECTED = {"festival", "holiday", "religion", "currency"}   # real culture words are capitalised (Christmas, Easter)
MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december"}
# Ordinary words that should still count as culture words. Currency words are always kept (penny, shilling).
# The rest are everyday garments and foods that a Hindi-belt adaptation usually changes. Edit freely.
KEEP_COMMON = {"cloak", "coat", "trousers", "jacket", "gloves", "hat", "cap", "boots", "bonnet", "cream", "spaghetti"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def name_like_words() -> set[str]:
    """Words the stories write capitalised inside a sentence at least 3 times, and more often than in lower case."""
    lower, mid = collections.Counter(), collections.Counter()
    for path in sorted(STORIES.rglob("*.txt")):
        for word, form in word_forms(path.read_text(encoding="utf-8", errors="ignore")):
            if form == "lower":
                lower[word] += 1
            elif form == "mid":
                mid[word] += 1
    return {w for w, n in mid.items() if n >= 3 and n > lower[w]}


def clean(rows: list[dict], common: set[str], names: set[str] = frozenset()) -> list[dict]:
    out = []
    for r in rows:
        w, c = r["word"], r["category"]
        if w in MONTHS:
            continue
        if c == "vehicle":
            keep = w in KEEP_VEHICLE
        else:
            keep = (w not in common or w in KEEP_COMMON or c == "currency") and (c in PROTECTED or w not in names)
        if keep:
            out.append(r)
    return out


def main() -> None:
    rows = read(LEXICON_DIR / "wikidata_words.csv")
    common = {next(iter(r.values())) for r in read(LEXICON_DIR / "common_words.csv")}
    kept = clean(rows, common, name_like_words())
    before, after = collections.Counter(r["category"] for r in rows), collections.Counter(r["category"] for r in kept)
    print(f"{'category':22}{'before':>8}{'after':>8}")
    for c, n in before.most_common():
        print(f"{c:22}{n:>8}{after[c]:>8}")
    print(f"{'total':22}{len(rows):>8}{len(kept):>8}")
    present = sorted(w for w in KEEP_VEHICLE if w not in {r['word'] for r in kept})
    if present:
        print("KEEP_VEHICLE words that are not in the Wikidata list at all:", ", ".join(present))
    with open(LEXICON_DIR / "wikidata_clean.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["word", "category", "wikidata_id"])
        w.writeheader()
        w.writerows(kept)
    print("written", LEXICON_DIR / "wikidata_clean.csv")


if __name__ == "__main__":
    main()
