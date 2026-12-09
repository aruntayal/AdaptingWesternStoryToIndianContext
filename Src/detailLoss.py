import argparse
import csv
import json
import re
from datetime import datetime
from statistics import median

import stories as st
from config import RESULT

QUOTE = re.compile(r'[“"]([^”"]{2,}?)[”"]', re.S)


def measure(text):
    paras = []
    for p in text.split("\n\n"):
        if p.strip():
            paras.append(p)
    quotes = QUOTE.findall(text)
    qwords = 0
    for q in quotes:
        qwords += len(q.split())
    words = len(text.split())
    sents = max(len(re.findall(r'[.!?]["”’]?(\s|$)', text)), 1)
    n = len(paras)
    thirds = []
    for i in range(3):
        count = 0
        for p in paras[i * n // 3:(i + 1) * n // 3]:
            count += len(p.split())
        thirds.append(count)
    return {"words": words, "quotes": len(quotes), "qwords": qwords, "narration": words - qwords,
            "sents": sents, "paras": n, "thirds": thirds}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--max-tokens", type=int, default=8192)
    a = ap.parse_args()
    index = st.load_index()
    table = []
    for run in a.runs:
        r_ = {}
        for k in ("words", "quotes", "dialogue_words", "narration", "sentences", "words_per_sentence",
                  "first_third", "middle_third", "last_third"):
            r_[k] = []
        system = ""
        for line in open(RESULT / run / "results.jsonl", encoding="utf-8"):
            r = json.loads(line)
            system = r["system"]
            if r["metrics"].get("completion_tokens", 0) >= a.max_tokens - 8:
                continue  # a runaway reply, not a shortened one
            ad = measure(r["adapted_text"])
            og = measure(st.load_story(r["story_id"], index=index).text)
            r_["words"].append(ad["words"] / og["words"])
            r_["narration"].append(ad["narration"] / og["narration"])
            r_["sentences"].append(ad["sents"] / og["sents"])
            r_["words_per_sentence"].append((ad["words"] / ad["sents"]) / (og["words"] / og["sents"]))
            if og["quotes"] >= 3:
                r_["quotes"].append(ad["quotes"] / og["quotes"])
                r_["dialogue_words"].append(ad["qwords"] / og["qwords"])
            if abs(ad["paras"] - og["paras"]) <= 1 and og["paras"] >= 6:
                for k, i in (("first_third", 0), ("middle_third", 1), ("last_third", 2)):
                    r_[k].append(ad["thirds"][i] / max(og["thirds"][i], 1))
        row = {"system": system, "run": run, "stories_thirds": len(r_["first_third"]), "stories_dialogue": len(r_["quotes"])}
        for k, v in r_.items():
            if v:
                row[k] = round(median(v), 2)
            else:
                row[k] = ""
        table.append(row)
        shown = dict(row)
        del shown["run"]
        print(shown)
    out = RESULT / f"detail_loss_{datetime.now():%Y%m%d-%H%M}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    print("written", out)


if __name__ == "__main__":
    main()
