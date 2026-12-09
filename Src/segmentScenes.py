import json
import shutil

import stories as st
from config import SCENES, STORIES


def main(target_words=250):
    shutil.rmtree(SCENES, ignore_errors=True)  # always rebuilt whole
    total = 0
    for row in st.load_index():
        title, text = st.read_story_file(STORIES / row["file"])
        scenes = st.segment_scenes(text, row["story_id"], target_words=target_words)
        out = SCENES / row["collection"] / f"{row['story_id']}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        data = {"story_id": row["story_id"], "title": title, "scenes": [s.model_dump() for s in scenes]}
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        total += len(scenes)
    print(f"{total} scenes written to {SCENES}")


if __name__ == "__main__":
    main()
