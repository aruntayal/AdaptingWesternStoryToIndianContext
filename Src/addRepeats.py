import csv
import re
import sys
from pathlib import Path

import stories as st
from config import DATA

QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})
LOG = DATA / "CSI" / "gold" / "auto_repeats_log.csv"


def plain(text):
    return " ".join(text.translate(QUOTES).lower().split())


# Same words, different thing in the later scene: never repeated.
SKIP = {("lawson_billy_boils_hungerford", "bourke"),  # the town in 01, the explorer (Burke and Wills) in 02
        ("lawson_billy_boils_an_old_mate_of_your_father_s", "father")}  # "Father" as address in 01, the plain word later


def forms(span):
    """The span and, unless it is a name (capitalised), its simple singular/plural forms."""
    s = plain(span).strip("'\".,;:!?")
    out = {s}
    if span.strip("'\u2018 ")[:1].isupper():
        return out
    if s.endswith("ies"):
        out.add(s[:-3] + "y")
    elif s.endswith("ves"):
        out.add(s[:-3] + "f")
    elif s.endswith("s"):
        out.add(s[:-1])
    else:
        out |= {s + "s", s + "es"}
    return {f for f in out if len(f) > 2}


def find_in(text, span):
    """The words of the scene that match the span (or its other number), as written there, or None."""
    for f in sorted(forms(span), key=len, reverse=True):
        pattern = r"(?<![\w-])" + r"\s+".join(re.escape(w) for w in f.split()) + r"(?![\w-])"
        m = re.search(pattern, text.translate(QUOTES), re.I)
        if m:
            return text[m.start():m.end()]
    return None


def overlaps(a, b):
    a, b = plain(a), plain(b)
    return a in b or b in a


def add_repeats(path, index):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    header, body = rows[0], [r for r in rows[1:] if any(x.strip() for x in r)]
    if not body:
        return []
    col = {name: header.index(name) for name in header}
    story = st.load_story(path.stem, index=index)
    scenes = [s.scene_id for s in story.scenes]
    text = {s.scene_id: s.text for s in story.scenes}
    added = []
    for r in list(body):
        if len(r) < len(header):  # a broken row (e.g. a stray cell): leave it for the annotator
            continue
        sid, span = r[col["scene_id"]].strip(), r[col["span"]]
        if (path.stem, plain(span)) in SKIP:
            continue
        if sid not in scenes or r[col["kind"]].strip().lower() == "situation" or len(span.split()) > 5:
            continue
        for later in scenes[scenes.index(sid) + 1:]:
            found = find_in(text[later], span)
            if not found:
                continue
            if any(x[col["scene_id"]].strip() == later and overlaps(x[col["span"]], span) for x in body):
                continue
            new = list(r) + [""] * (len(header) - len(r))
            new[col["scene_id"]] = later
            new[col["span"]] = found
            new[col["note"]] = f"auto-repeat from scene {sid[-2:]}"
            body.append(new)
            added.append((path.parent.name, path.stem, sid, later, found, r[col["category"]]))
    body.sort(key=lambda x: scenes.index(x[col["scene_id"]].strip()) if x[col["scene_id"]].strip() in scenes else 99)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([header] + body)
    return added


def main():
    index = st.load_index()
    log = []
    for folder in map(Path, sys.argv[1:]):
        n = 0
        for path in sorted(folder.glob("*.csv")):
            got = add_repeats(path, index)
            log += got
            n += len(got)
        print(f"{folder}: {n} rows added")
    if log:
        new = not LOG.exists() or LOG.stat().st_size == 0
        with open(LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["annotator", "story_id", "from_scene", "added_to", "span", "category"])
            w.writerows(log)


if __name__ == "__main__":
    main()
