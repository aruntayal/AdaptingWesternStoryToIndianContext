import pandas as pd
from datasets import load_dataset

from config import DATA

CONFIG = "full"


def main():
    data = load_dataset("demelin/moral_stories", CONFIG)
    frames = []
    for split in data:
        df = data[split].to_pandas()
        df["split"] = split
        print(split, len(df), "rows, columns:", list(df.columns))
        frames.append(df)
    out = DATA / "Synthetic"
    out.mkdir(parents=True, exist_ok=True)
    df = pd.concat(frames, ignore_index=True)
    df.to_csv(out / "moral_stories.csv", index=False, encoding="utf-8")
    print(f"{len(df)} rows written to {out / 'moral_stories.csv'}")


if __name__ == "__main__":
    main()
