import argparse
import csv
import re
import time
import urllib.request
from pathlib import Path

# name -> (Gutenberg ebook number, public-domain basis noted by hand)
# Basis: first published before 1929 (public domain in the US) and the author or translator
# died more than 70 years ago (public domain in life+70 countries such as India and the UK).
GUTENBERG = {
    "aesop":    (28,    "Aesop; ancient. Edition per the Gutenberg file"),
    "grimm":    (2591,  "Grimm d.1863/1859; translation 19th c."),
    "andersen": (1597,  "Andersen d.1875; translation 19th c."),
    "o_henry":  (2776,  "O. Henry d.1910; published 1900s-10s"),
    "twain":    (3189,  "Twain d.1910; published 19th c."),
    "saki_beasts":      (269,   "Saki d.1916; Beasts and Super-Beasts, 1914"),
    "chopin_bayou":     (46650, "Kate Chopin d.1904; Bayou Folk, 1894"),
    "london_love":      (710,   "Jack London d.1916; Love of Life and Other Stories, 1906"),
    "mansfield_garden": (1429,  "Katherine Mansfield d.1923; The Garden Party, 1922"),
    "chekhov_darling":  (13416, "Chekhov d.1904; Constance Garnett (d.1946) translation, 1916. "
                                "Translator died >70 years ago"),
    # more short stories
    "saki_clovis":                  (3688,  "Saki d.1916; The Chronicles of Clovis, 1911"),
    "o_henry_trimmed_lamp":         (3707,  "O. Henry d.1910; The Trimmed Lamp, 1907"),
    "o_henry_voice_city":           (1444,  "O. Henry d.1910; The Voice of the City, 1908"),
    "o_henry_heart_west":           (1725,  "O. Henry d.1910; Heart of the West, 1907"),
    "mansfield_bliss":              (44385, "Katherine Mansfield d.1923; Bliss and Other Stories, 1920"),
    "jacobs_english_fairy_tales":   (7439,  "Joseph Jacobs d.1916; English Fairy Tales, 1890"),
    "jacobs_more_english_fairy":    (14241, "Joseph Jacobs d.1916; More English Fairy Tales, 1894"),
    "wilde_happy_prince":           (30120, "Oscar Wilde d.1900; The Happy Prince and Other Tales, 1888"),
    # realistic village and small-town stories
    "anderson_winesburg":           (416,   "Sherwood Anderson d.1941; Winesburg, Ohio, 1919"),
    "chekhov_horse_stealers":       (13409, "Chekhov d.1904; Constance Garnett (d.1946) translation, c.1921. "
                                            "Translator died >70 years ago"),
    "jewett_strangers":             (31857, "Sarah Orne Jewett d.1909; Strangers and Wayfarers, 1890"),
    "jewett_old_friends":           (32382, "Sarah Orne Jewett d.1909; Old Friends and New, 1879"),
    # village and small-town realism, moral tales (US public domain per Gutenberg)
    "gale_friendship_village":  (26644, "Zona Gale d.1938; Friendship Village, 1908"),
    "gale_love_stories":        (54676, "Zona Gale d.1938; Friendship Village Love Stories, 1909"),
    "lang_blue_fairy":          (503,   "Andrew Lang d.1912; The Blue Fairy Book, 1889 (tales translated by several "
                                        "hands: check translators before use)"),
    # more whole stories of village and small-town life (US public domain per Gutenberg)
    "chopin_acadie":            (63025, "Kate Chopin d.1904; A Night in Acadie, 1897"),
    "lawson_billy_boils":       (7144,  "Henry Lawson d.1922; While the Billy Boils, 1896"),
    "o_henry_sixes_sevens":     (2851,  "O. Henry d.1910; Sixes and Sevens, 1911"),
    "o_henry_strictly_business": (2141, "O. Henry d.1910; Strictly Business, 1910"),
    # village stories (US public domain per Gutenberg)
    "scott_viger":              (48998, "Duncan Campbell Scott d.1947; In the Village of Viger, 1896"),
    "barrie_auld_licht":        (20918, "J. M. Barrie d.1937; Auld Licht Idylls, 1888 (US edition 1896)"),
    # short village and moral stories (US public domain per Gutenberg)
    "tolstoy_stories_children": (38025, "Tolstoy d.1910; Leo Wiener (d.1939) translation, 1904. "
                                        "Translator died >70 years ago"),
    "dunbar_folks_dixie":       (74993, "Paul Laurence Dunbar d.1906; Folks from Dixie, 1898"),
    "dunbar_strength_gideon":   (15886, "Paul Laurence Dunbar d.1906; The Strength of Gideon, 1900"),
}

START = re.compile(r"\*\*\* ?START OF TH(E|IS) PROJECT GUTENBERG EBOOK.*?\*\*\*", re.S)
END = re.compile(r"\*\*\* ?END OF TH(E|IS) PROJECT GUTENBERG EBOOK|^End of (the )?Project Gutenberg",
                 re.I | re.M)


def clean_gutenberg_text(text: str) -> str:
    # Strip standard Project Gutenberg boilerplate headers and footers, and make every line
    # ending a single "\n" (Gutenberg sends "\r\n"; Windows would double it when saving)
    text = text.replace("\r\r\n", "\n").replace("\r\n", "\n").replace("\r", "\n")
    header_end = START.search(text)
    footer_start = END.search(text)
    start_pos = header_end.end() if header_end else 0
    end_pos = footer_start.start() if footer_start else len(text)
    return text[start_pos:end_pos].strip()


def header_info(text: str) -> dict:
    """Read the metadata lines Gutenberg puts before the START marker, and flag anything odd."""
    m = START.search(text)
    head = text[: m.start()] if m else text[:3000]
    info = {}
    for key in ("Title", "Author", "Translator", "Release date", "Language", "Copyright status"):
        hit = re.search(rf"^{key}:\s*(.+)$", head, re.I | re.M)
        info[key.lower().replace(" ", "_")] = hit.group(1).strip() if hit else ""
    flags = []
    if not m:
        flags.append("no START marker")
    if not END.search(text):
        flags.append("no END marker")
    if re.search(r"copyright status:\s*(?!not)\S", head, re.I):
        flags.append("copyright status line is not 'Not copyrighted'")
    if re.search(r"\bcopyrighted\b", head, re.I) and not re.search(r"not copyrighted", head, re.I):
        flags.append("header says copyrighted")
    if info["language"] and info["language"].lower() != "english":
        flags.append(f"language is {info['language']}")
    info["flags"] = "; ".join(flags)
    return info


def download(url: str, tries: int = 3) -> str:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as e:  # network hiccup, retry
            last = e
            time.sleep(2 * (i + 1))
    raise last


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download Project Gutenberg story collections.")
    parser.add_argument("--output_dir", default=".", help="Folder to save the .txt and .csv files in")
    parser.add_argument("--names", nargs="+", choices=list(GUTENBERG), default=list(GUTENBERG),
                         help="Collection names to download (default: all)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for name in args.names:
        num, basis = GUTENBERG[name]
        out = output_dir / f"{name}.txt"
        url = f"https://www.gutenberg.org/cache/epub/{num}/pg{num}.txt"
        try:
            raw_text = download(url)
        except Exception as e:
            print(f"FAILED {name} (#{num}): {e}")
            rows.append({"name": name, "ebook": num, "flags": f"download failed: {e}"})
            continue
        info = header_info(raw_text)
        out.write_text(clean_gutenberg_text(raw_text), encoding="utf-8", newline="\n")
        rows.append({"name": name, "ebook": num, "url": url, "pd_basis": basis, **info})
        status = "CHECK: " + info["flags"] if info["flags"] else "ok"
        print(f"{name}.txt  #{num}  {info['title'][:40]!r}  {info['release_date']}  [{status}]")

    cols = ["name", "ebook", "title", "author", "translator", "release_date", "language",
            "copyright_status", "pd_basis", "flags", "url"]
    with open(output_dir / "gutenberg_licences.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {output_dir / 'gutenberg_licences.csv'} for License information and metadata")


if __name__ == "__main__":
    main()
