import csv
import sys
from pathlib import Path

MAP = {"1": "1", "2": "2", "3": "2", "4": "3", "5": "3"}


def rescale(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    header, changed = rows[0], 0
    fi, ni = header.index("foreignness"), header.index("note")
    for r in rows[1:]:
        if len(r) <= ni or "orig_foreignness=" in r[ni]:
            continue
        old = r[fi].strip()
        if old in MAP:
            r[fi] = MAP[old]
            r[ni] = f"{r[ni]}; orig_foreignness={old}".lstrip("; ")
            changed += 1
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows)
    return changed


def main():
    folder = Path(sys.argv[1])
    total = 0
    for path in sorted(folder.glob("*.csv")):
        n = rescale(path)
        total += n
        print(f"{path.stem}: {n} rows")
    print(f"{total} rows mapped in {folder}")


if __name__ == "__main__":
    main()
