import argparse
import csv
import textwrap

import devset
import stories as st
from config import DATA
from csi import FIELDS


def wrap(text, width=100):
    """Wrap each paragraph for easy reading; spans copied across a line break still match."""
    return "\n".join(textwrap.fill(p, width, break_on_hyphens=False, break_long_words=False) if p.strip() else p for p in text.split("\n"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotators", nargs="+", required=True)
    ap.add_argument("--practice", nargs="+", default=[], help="pilot story ids")
    a = ap.parse_args()
    dev = devset.load()["dev_tune"] + devset.load()["dev_heldout"]
    if set(a.practice) & set(dev):
        raise SystemExit("Practice stories must not be Dev stories.")
    ids, folder = (a.practice, DATA / "CSI" / "practice") if a.practice else (dev, DATA / "CSI")

    (folder / "sheets").mkdir(parents=True, exist_ok=True)
    index = st.load_index()
    for sid in ids:
        story = st.load_story(sid, index=index)
        text = f"{story.title}\nstory_id: {sid}\n\n" + "\n".join(f"===== [{s.scene_id}] =====\n{wrap(s.text)}\n" for s in story.scenes)
        (folder / "sheets" / f"{sid}.txt").write_text(text, encoding="utf-8")
        for who in a.annotators:
            path = folder / "gold" / who / f"{sid}.csv"
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "w", newline="", encoding="utf-8-sig") as f:
                    csv.writer(f).writerow(FIELDS)
    print(f"{len(ids)} stories: texts in {folder / 'sheets'}, sheets in {folder / 'gold'}/<annotator>")


if __name__ == "__main__":
    main()
