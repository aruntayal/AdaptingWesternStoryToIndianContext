import re

import pandas as pd
from datasets import load_dataset

from config import DATA

INDIA = re.compile(r"\b(india|indian|indians|hindu|hindus|sikh|sikhs|punjabi|bengali|gujarati|marathi|tamil|"
                   r"telugu|kannada|malayali|bihari|rajasthani|south asian|desi)\b", re.I)


def main():
    data = load_dataset("SALT-NLP/CultureBank")
    frames = []
    for split in data:
        df = data[split].to_pandas()
        df["split"] = split
        print(split, len(df), "rows, columns:", list(df.columns))
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)

    group = next((c for c in df.columns if "cultural" in c.lower() and "group" in c.lower()), None)
    if group is None:
        raise SystemExit(f"no 'cultural group' column in {list(df.columns)}: check the dataset page and fix this script")
    india = df[df[group].astype(str).str.contains(INDIA)]

    out = DATA / "KB"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "culturebank_all.csv", index=False, encoding="utf-8")
    india.to_csv(out / "culturebank_india.csv", index=False, encoding="utf-8")
    print(f"\n{len(df)} rows in culturebank_all.csv, {len(india)} India rows in culturebank_india.csv")
    print("\nIndia rows by cultural group:")
    print(india[group].value_counts().head(20).to_string())


if __name__ == "__main__":
    main()
