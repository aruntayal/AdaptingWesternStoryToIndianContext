
import csv
import io
import json
import zipfile

from config import DATA

KB = DATA / "KB"
OUT = KB / "candle_india.csv"
SUBJECTS = {"India", "Hinduism", "Islam", "Shia Islam", "Sunni Islam", "Sikhism"}


def lines():
    plain = KB / "candle_dataset_v1.jsonl"
    if plain.exists():
        yield from open(plain, encoding="utf-8")
        return
    with zipfile.ZipFile(KB / "candle_dataset_v1.jsonl.zip") as z:
        name = next(n for n in z.namelist() if n.endswith(".jsonl"))
        yield from io.TextIOWrapper(z.open(name), encoding="utf-8")


def main():
    rows = []
    for line in lines():
        r = json.loads(line)
        if r["subject"] in SUBJECTS:
            rows.append({"id": f"candle:{r['id']}", "subject": r["subject"], "facet": r["facet"],
                         "text": r["assertion"], "score": round(r["combined_score"], 3)})
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "subject", "facet", "text", "score"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows ({', '.join(sorted(SUBJECTS))}) -> {OUT}")


if __name__ == "__main__":
    main()
