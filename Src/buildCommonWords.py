
import csv
from collections import Counter

from checks import word_forms
from config import LEXICON_DIR, STORIES


def main() -> None:
    lower, mid = Counter(), Counter()
    for path in sorted(STORIES.rglob("*.txt")):
        for word, form in word_forms(path.read_text(encoding="utf-8", errors="ignore")):
            if form == "lower":
                lower[word] += 1
            elif form == "mid":
                mid[word] += 1
    common = sorted(w for w, n in lower.items() if n >= 5 and n >= 3 * mid[w])
    LEXICON_DIR.mkdir(parents=True, exist_ok=True)
    out = LEXICON_DIR / "common_words.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["word"])
        w.writerows([x] for x in common)
    print(f"{len(common)} ordinary words written to {out}")


if __name__ == "__main__":
    main()
