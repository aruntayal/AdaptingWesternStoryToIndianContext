import csv
import shutil
import warnings

import stories as st
from config import RAW, STORIES
from sources import COLLECTIONS, SPLIT_OPTIONS


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    wikidata = st.load_wikidata_lexicon()  # None until buildLexicon.py has been run
    if wikidata is None:
        raise SystemExit("Data/Lexicon/wikidata_words.csv is missing: run buildLexicon.py first")
    shutil.rmtree(STORIES, ignore_errors=True)  # start clean, so no stale story files
    index, report = [], []
    for name, (ebook, _title, year, kind) in COLLECTIONS.items():
        src = RAW / f"{name}.txt"
        if not src.exists():
            print(f"missing {src.name}: skipped")
            continue
        text = st.normalize_newlines(src.read_text(encoding="utf-8"))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                parts = st.split_collection(text, missing_ok=True, **SPLIT_OPTIONS.get(name, {}))
            except ValueError as e:  # e.g. no usable CONTENTS block: say so and go on with the other books
                print(f"{name}: NOT SPLIT ({e}); add a SPLIT_OPTIONS entry in sources.py")
                report.append({"collection": name, "stories": 0, "warnings": f"not split: {e}"})
                continue
        for p in parts:
            story_id = f"{name}_{st.slug(p.title)}"
            clean = st.clean_story_text(p.body)
            st.write_story_file(STORIES / name / f"{story_id}.txt", p.title, clean)
            index.append({"story_id": story_id, "collection": name, "title": p.title.strip(),
                          "words": len(clean.split()), "kind": kind, "year": year, "ebook": ebook,
                          "csi_density": st.csi_density(clean, wikidata),
                          "file": f"{name}/{story_id}.txt"})
        report.append({"collection": name, "stories": len(parts),
                       "warnings": " | ".join(str(w.message) for w in caught)})
        print(f"{name}: {len(parts)} stories")

    ids = [r["story_id"] for r in index]
    if len(ids) != len(set(ids)):
        raise SystemExit("two stories have the same id")
    index.sort(key=lambda r: (r["collection"], r["story_id"]))
    write_csv(STORIES / "index.csv", index)
    write_csv(STORIES / "split_report.csv", report)
    print(f"{len(index)} stories in {STORIES / 'index.csv'}")


if __name__ == "__main__":
    main()
