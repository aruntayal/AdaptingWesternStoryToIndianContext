import csv
from collections import Counter

from datasets import load_dataset

from config import LEXICON_DIR


def column(names: list[str], part: str) -> str:
    for name in names:
        if part in name.lower():
            return name
    raise SystemExit(f"no column with '{part}' in {names}: check the dataset page and fix this script")


def main() -> None:
    data = load_dataset("nlip/DIWALI")
    rows = []
    for split in data:
        names = data[split].column_names
        print(split, "columns:", names)
        facet, concept, region = column(names, "facet"), column(names, "concept"), column(names, "state")
        for r in data[split]:
            rows.append({"facet": r[facet], "concept": str(r[concept]).strip(), "sub_region": r[region]})
    LEXICON_DIR.mkdir(parents=True, exist_ok=True)
    path = LEXICON_DIR / "diwali_items.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=["facet", "concept", "sub_region"])
        out.writeheader()
        out.writerows(rows)
    for facet, n in Counter(r["facet"] for r in rows).most_common():
        print(f"{facet}: {n}")
    print(f"{len(rows)} items written to {path}")


if __name__ == "__main__":
    main()
