import csv

from config import DATA

RULES_FILE = DATA / "Guide" / "guide_rules.csv"


def rules_text(version=1):
    with open(RULES_FILE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if version == 1:
        rows = [r for r in rows if int(r["rule_id"][1:]) <= 11]
    return "\n".join(f"{r['rule_id']}. {r['rule']}" for r in rows)
