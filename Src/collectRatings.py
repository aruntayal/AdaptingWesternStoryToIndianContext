from __future__ import annotations

import argparse
import csv
import io

from config import RATINGS


def read_csv(path) -> list[dict]:
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"), newline="")))


def collect(seed: int, out_root=RATINGS):
    key = {r["code"]: r for r in read_csv(out_root / f"key_{seed}.csv")}
    rows, seen = [], set()
    for path in sorted((out_root / f"sheet_{seed}").glob("ratings_*.csv")):
        for r in read_csv(path):
            where = f"{path.name} {r['code']}"
            if r["code"] not in key:
                raise SystemExit(f"{where}: code is not in the key")
            try:
                fit, plot = int(r["fit"]), int(r["plot"])
                major, offensive = int(r["major"]), int(r["offensive"])
            except ValueError:
                raise SystemExit(f"{where}: fit, plot, major and offensive must all be filled with numbers") from None
            if not (1 <= fit <= 5 and 1 <= plot <= 5 and major in (0, 1) and offensive in (0, 1)):
                raise SystemExit(f"{where}: fit and plot must be 1-5, major and offensive 0 or 1")
            if (r["rater"], r["code"]) in seen:
                raise SystemExit(f"{where}: rated twice")
            seen.add((r["rater"], r["code"]))
            k = key[r["code"]]
            rows.append({"story_id": k["story_id"], "system": k["system"], "rater": r["rater"], "fit": fit, "plot": plot,
                         "major": major, "offensive": offensive, "problems": r.get("problems", ""), "notes": r.get("notes", "")})
    out = out_root / "pilot_ratings.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["story_id", "system", "rater", "fit", "plot", "major", "offensive", "problems", "notes"])
        w.writeheader()
        w.writerows(rows)
    return out, len(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261008)
    out, n = collect(ap.parse_args().seed)
    print(f"{n} ratings -> {out}")


if __name__ == "__main__":
    main()
