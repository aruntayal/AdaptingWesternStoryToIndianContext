import bisect
import csv
import difflib
import json
import re
import unicodedata
import warnings
from dataclasses import dataclass
from pathlib import Path

from config import LEXICON_DIR, SCENES, STORIES
from schemas import Scene, Story


@dataclass
class RawStory:
    title: str
    body: str

    @property
    def words(self) -> int:
        return len(self.body.split())


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def contents_titles(text: str, scan: int = 12000) -> tuple[list[str], int]:
    """Top-level titles listed under a CONTENTS heading, and the offset just after the block.

    Entries indented deeper than the least-indented line are sub-parts of a story (for example
    "1. How they went ...") and are skipped, so a story is not cut at its own sub-headings.
    """
    head = text[:scan]
    m = re.search(r"\n\s*contents[:.]?\s*\n", head, re.I)
    if not m:
        raise ValueError("no CONTENTS block found")
    raw: list[str] = []
    blank = 0
    pos = m.end()
    for line in text[m.end():scan].split("\n"):
        pos += len(line) + 1
        if not line.strip():
            blank += 1
            if blank >= 3 and raw:
                break
            continue
        blank = 0
        raw.append(line.rstrip())
    indent = min(len(r) - len(r.lstrip()) for r in raw)
    top = [r.strip() for r in raw if len(r) - len(r.lstrip()) == indent]
    # Sub-parts can share the indent ("FIRST STORY", "1. HOW THEY WENT ..."); drop them.
    sub = re.compile(r"^((first|second|third|fourth) (story|part)|\d+\.\s.*)$", re.I)
    seen: set[str] = set()
    titles = []
    for x in top:
        key = _norm(x).rstrip(".")
        if sub.match(x) or key in seen:  # a repeated line is stray text after the list
            continue
        seen.add(key)
        titles.append(x)
    return titles, pos


_NUMBER_WORDS = "one two three four five six seven eight nine ten eleven twelve".split()
_CHAPTER_NUMBER = re.compile(rf"^([ivxl]+|\d+|{'|'.join(_NUMBER_WORDS)})[.:]\s+")


def _starts_a_block(lines: list[str], i: int) -> bool:
    """A heading follows a blank line, or a lone chapter number ("II." above "THE SLEUTHS")."""
    before = lines[i - 1].strip() if i else ""
    return not before or bool(re.fullmatch(r"([IVXL]+|\d+)\.?", before))


def _is_heading(line: str, want: str) -> bool:
    """A heading is the title alone on a line, or the title followed by '--' or a bracketed
    note, as in 'MY WATCH--[Written about 1870.]'."""
    got = _CHAPTER_NUMBER.sub("", _norm(line)).rstrip(".")  # "I. The Side Door" == "The Side Door"
    want = _CHAPTER_NUMBER.sub("", want).rstrip(".")
    if got == want:
        return True
    return got.startswith(want) and got[len(want):len(want) + 2] in ("--", " [", "[") and len(got) < len(want) + 70


def split_collection(
    text: str,
    *,
    skip: tuple[str, ...] = ("preface", "a short history of the æsopic fable"),
    missing_ok: bool = False,
    titles: list[str] | None = None,
    body_from: str | None = None,
    body_until: str | None = None,
    aliases: dict[str, str] | None = None,
) -> list[RawStory]:
    """Cut a collection at its titles, found as heading lines after the contents block.

    Titles are located anywhere after the block and then sorted by position, because some
    collections list stories in a different order from the body. A title that is not found
    raises an error instead of being guessed.
    """
    if titles is None:
        titles, pos = contents_titles(text)
    else:  # no usable contents block: the caller lists the titles and where the body begins
        pos = 0
        if body_from:
            found = text.find(body_from)
            if found >= 0:
                pos = found + len(body_from)
            else:
                warnings.warn(f"body_from not found, starting at the top: {body_from!r}")
    body = text[pos:]
    if body_until:  # end of the last story, e.g. where a notes section begins
        cut = body.find(body_until)
        if cut >= 0:
            body = body[:cut]
        else:  # e.g. a footer line the downloader has already removed
            warnings.warn(f"body_until not found, nothing cut: {body_until!r}")
    lines = body.split("\n")
    offsets, running = [], 0
    for ln in lines:
        offsets.append(running)
        running += len(ln) + 1
    marks: list[tuple[str, int, int]] = []  # title, heading start, body start
    for title in titles:
        want = _norm((aliases or {}).get(title, title))
        for i, ln in enumerate(lines):
            if _is_heading(ln, want) and _starts_a_block(lines, i):
                marks.append((title, offsets[i], offsets[i] + len(ln) + 1))
                break
        else:
            # The contents list and the heading can differ in a word ("Judges" / "JUDGE'S").
            best, best_i = 0.0, -1
            for i, ln in enumerate(lines):
                got = _norm(ln)
                if got and len(got) <= len(want) + 6 and (i == 0 or not lines[i - 1].strip()):
                    r = difflib.SequenceMatcher(None, got, want).ratio()
                    if r > best:
                        best, best_i = r, i
            if best < 0.88:
                if missing_ok:
                    warnings.warn(f"title not found, left out: {title!r}")
                    continue
                raise ValueError(f"title not found after the contents block: {title!r}")
            warnings.warn(f"fuzzy heading match ({best:.2f}): {title!r} -> {lines[best_i].strip()!r}")
            marks.append((title, offsets[best_i], offsets[best_i] + len(lines[best_i]) + 1))
    marks.sort(key=lambda m: m[1])
    if len({m[1] for m in marks}) != len(marks):
        raise ValueError("two titles matched the same heading")
    out = []
    for k, (title, _start, body_start) in enumerate(marks):
        end = marks[k + 1][1] if k + 1 < len(marks) else len(body)
        chunk = re.sub(r"\n\s*[IVXL]+\.?\s*$", "", body[body_start:end].rstrip())  # next story's numeral
        out.append(RawStory(title, chunk.strip()))
    for s in out:
        if len(s.body.split()) < 30:
            warnings.warn(f"very short story, check the heading match: {s.title!r} ({len(s.body.split())} words)")
    return [s for s in out if _norm(s.title) not in skip]


def normalize_newlines(text: str) -> str:
    """Make every line ending a single "\\n". Files saved by a Windows script come out as
    "\\r\\r\\n", which Python would otherwise read as a blank line after every line."""
    return text.replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")


def clean_story_text(body: str) -> str:
    """Remove Gutenberg illustration markers and join lines wrapped at 70 columns, so that a
    blank line means a real paragraph break. (Verse loses its line breaks: a known cost.)"""
    body = re.sub(r"\[Illustration[^\]]*\]", "", normalize_newlines(body))
    body = re.sub(r"\[Illustration:?\s*\Z", "", body.rstrip())  # a marker cut off at the end
    paras = [" ".join(ln.strip() for ln in p.split("\n") if ln.strip())
             for p in re.split(r"\n\s*\n", body)]
    return "\n\n".join(p for p in paras if p).strip()


# A line the author uses to mark a change of scene: "* * *", or a lone roman numeral.
_SECTION_BREAK = re.compile(r"^(\*\s*){3,}$|^[IVXL]+\.?$")
_SENTENCE_END = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"\u201d\u2019)]))\s+(?=[\"\u201c\u2018(]?[A-Z0-9])")


def _split_long_paragraph(p: str, limit: int) -> list[str]:
    """Cut a paragraph longer than `limit` words at sentence ends, into pieces under the limit."""
    if len(p.split()) <= limit:
        return [p]
    pieces, buf, count = [], [], 0
    for sent in _SENTENCE_END.split(p):
        w = len(sent.split())
        if buf and count + w > limit:
            pieces.append(" ".join(buf))
            buf, count = [], 0
        buf.append(sent)
        count += w
    if buf:
        pieces.append(" ".join(buf))
    return pieces


def segment_scenes(text: str, story_id: str, *, target_words: int = 250) -> list[Scene]:
    """Group paragraphs into scenes of about `target_words` words.

    1. The author's own scene breaks ("* * *", a lone roman numeral) always start a new scene.
    2. Inside a section, whole paragraphs are grouped until a scene reaches `target_words`; a
       paragraph is never split unless it alone is longer than 1.5 x `target_words`, and then
       only at sentence ends.
    3. A short tail (under 40% of the target) is folded into the previous scene.
    Scene ids are stable: <story_id>_<nn> in reading order.
    """
    limit = int(target_words * 1.5)
    sections: list[list[str]] = [[]]
    for p in (x.strip() for x in re.split(r"\n\s*\n", text)):
        if not p:
            continue
        if _SECTION_BREAK.match(p):
            if sections[-1]:
                sections.append([])
            continue
        sections[-1].extend(_split_long_paragraph(p, limit))
    scenes: list[str] = []
    for section in sections:
        buf: list[str] = []
        count = 0
        made: list[str] = []
        for p in section:
            w = len(p.split())
            if buf and count + w > limit:
                made.append("\n\n".join(buf))
                buf, count = [], 0
            buf.append(p)
            count += w
            if count >= target_words:
                made.append("\n\n".join(buf))
                buf, count = [], 0
        if buf:
            if made and count < target_words * 0.4:
                made[-1] += "\n\n" + "\n\n".join(buf)  # fold a short tail into the previous scene
            else:
                made.append("\n\n".join(buf))
        scenes.extend(made)
    return [Scene(scene_id=f"{story_id}_{i + 1:02d}", text=t) for i, t in enumerate(scenes)]


# ---- one file per story ----
def write_story_file(path, title: str, text: str) -> None:
    """A story file is the title, a blank line, then the story text (paragraphs separated by blank lines)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(f"{title.strip()}\n\n{text.strip()}\n", encoding="utf-8", newline="\n")


def read_story_file(path) -> tuple[str, str]:
    title, _, text = Path(path).read_text(encoding="utf-8").partition("\n\n")
    return title.strip(), text.strip()


def slug(title: str) -> str:
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# ---- CSI density ----

ABBREVIATIONS = {"mr", "mrs", "ms", "dr", "st", "messrs", "col", "capt", "gen", "sgt", "lt", "rev"}
# Western forms of address and ranks, which need a Hindi-belt equivalent (Mr -> Shri, King -> Raja)
HONORIFICS = {"mr", "mrs", "ms", "miss", "mis", "messrs", "madam", "madame", "mademoiselle", "monsieur",
              "sir", "lord", "lady", "king", "queen", "prince", "princess", "duke", "duchess", "squire",
              "knight", "emperor", "bishop", "parson", "colonel", "captain", "gentleman"}
# capitalised only because they open a clause, so they are not names
NOT_NAMES = {"i", "the", "a", "an", "and", "but", "or", "so", "then", "there", "when", "what", "why",
             "how", "who", "where", "you", "he", "she", "it", "we", "they", "yes", "no", "oh", "well",
             "if", "this", "that", "these", "those", "my", "your", "his", "her", "our", "their", "not", "do"}
WORD = re.compile(r"[A-Za-zÀ-ÿ'-]+")
CLAUSE_START = re.compile(r"([A-Za-zÀ-ÿ]+)?([.!?]+[\"')]*\s+|\s*(?::|;|--|—|–)\s*)[\"'(]?")


def looks_like_name(word: str) -> bool:
    low = word.lower()
    return word[:1].isupper() and low.split("'")[0] not in NOT_NAMES and not low.endswith("'s")


def csi_words(text: str, lexicon: set | None = None) -> tuple[list[tuple[str, str]], int]:
    """The words csi_density counts as (word, kind), kind being honorific, item or name,
    and the number of words in the text."""
    lexicon = lexicon or set()
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    spans = [m.span() for m in WORD.finditer(text)]
    words = [text[a:b].strip("'-") for a, b in spans]
    ends = [b for _, b in spans]

    # indexes of words that open a clause (first word, or after . ! ? : ; or a dash),
    # except after "Mr." or "St.", where the next word is a name
    starts = {0}
    for m in CLAUSE_START.finditer(text):
        if m.group(1) and m.group(1).lower() in ABBREVIATIONS and "." in m.group(0):
            continue
        starts.add(bisect.bisect_right(ends, m.end()))

    # a name that opens a clause still counts if the story uses it as a name elsewhere
    names_in_story = {w for i, w in enumerate(words) if i not in starts and looks_like_name(w)}
    hits = []
    for i, w in enumerate(words):
        if w.lower() in HONORIFICS:
            hits.append((w.lower(), "honorific"))
        elif w.lower() in lexicon:
            hits.append((w.lower(), "item"))
        elif (i not in starts and looks_like_name(w)) or (i in starts and w in names_in_story):
            hits.append((w, "name"))
    return hits, len(words)


def csi_density(text: str, lexicon: set | None = None) -> float:
    """Distinct culture-specific words per 100 words: honorifics, words from the Wikidata list and
    names. A word used many times counts once, since it is adapted once."""
    hits, n = csi_words(text, lexicon)
    distinct = {word.lower() for word, _ in hits}
    return round(100 * len(distinct) / n, 2) if n else 0.0


# ---- reading the story files back (Data/Stories, Data/Scenes) ----
def load_index() -> list[dict]:
    """Rows of Data/Stories/index.csv: one dict per story (words and density are numbers)."""
    with open(STORIES / "index.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["words"], r["csi_density"] = int(r["words"]), float(r["csi_density"])
    return rows


def load_story(story_id: str, *, index: list[dict] | None = None) -> Story:
    """A Story built from its file in Data/Stories, with scenes from Data/Scenes when present."""
    row = next(r for r in (index or load_index()) if r["story_id"] == story_id)
    title, text = read_story_file(STORIES / row["file"])
    scene_file = SCENES / row["collection"] / f"{story_id}.json"
    if scene_file.exists():
        scenes = [Scene(**s) for s in json.loads(scene_file.read_text(encoding="utf-8"))["scenes"]]
    else:
        scenes = segment_scenes(text, story_id)
    return Story(id=story_id, title=title, text=text, source_culture="western", scenes=scenes)


# the Wikidata "title" class is mostly everyday words (city, chair, cross, member), and real titles
# are in HONORIFICS. Occupations stay: master, servant, clerk, peasant and maid are social roles.
NOISY = {"title_of_nobility"}


def load_wikidata_lexicon() -> set | None:
    """Words from Data/Lexicon/wikidata_words.csv (made by buildLexicon.py), or None if not built.
    The NOISY categories are left out."""
    path = LEXICON_DIR / "wikidata_words.csv"
    if not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as f:
        return {r["word"] for r in csv.DictReader(f) if r["category"] not in NOISY}
