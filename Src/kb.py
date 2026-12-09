import csv

from config import DATA

HINDI_BELT = ["Uttar Pradesh", "Bihar", "Madhya Pradesh", "Rajasthan", "Delhi", "Haryana",
              "Uttarakhand", "Jharkhand", "Chhattisgarh", "Himachal Pradesh"]


def _rows(name):
    with open(DATA / "KB" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_items():
    items = _rows("kb_items.csv")
    for it in items:
        it["states"] = it["states"].split("; ") if it["states"] else []
    return items


def load_norms(include_abroad=False):
    return [n for n in _rows("kb_norms.csv") if include_abroad or n["abroad"] == "0"]


def candidates(category, state="Uttar Pradesh", region=HINDI_BELT, only_region=True, items=None):
    """Items that can replace a CSI of this category, ranked: the story's state, then the rest of the
    target region (items found in more of its states first), then the rest of India if only_region is False."""
    found = {}
    for it in items or load_items():
        if it["category"] == category and (not only_region or set(it["states"]) & set(region)):
            found.setdefault(it["item"].lower(), it)  # the same item can be listed under two facets

    def rank(it):
        in_region = len(set(it["states"]) & set(region))
        return (state not in it["states"], in_region == 0, -in_region, -len(it["states"]), it["item"])
    return sorted(found.values(), key=rank)


def find(name, items=None):
    """KB records whose item name matches (case-insensitive), to check a planned replacement."""
    name = name.strip().lower()
    return [it for it in (items or load_items()) if it["item"].lower() == name]


# --- Closest items by meaning (plan/v2) ---------------------------------------------------------
# Each CSI gets its own shortlist: the KB items nearest in meaning, found with a small sentence-embedding
# model (all-MiniLM-L6-v2, runs on a laptop). The item vectors are computed once and saved.
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBED_FILE = DATA / "KB" / "kb_embeddings.npy"
SKIP_FACETS = {"languages", "states_info", "religion", "names"}  # not replacements for a story item
_model = None


def encode(texts):
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # pip install sentence-transformers
        _model = SentenceTransformer(EMBED_MODEL)
    return _model.encode(texts, normalize_embeddings=True, batch_size=64)


def item_text(it):
    return f"{it['item']} ({it['facet'] or 'item'}): {it['description'][:200]}"


def item_vectors(items):
    """One vector per KB item, read from EMBED_FILE if it matches the KB, else computed and saved."""
    import numpy as np
    if EMBED_FILE.exists():
        vecs = np.load(EMBED_FILE)
        if len(vecs) == len(items):
            return vecs
    vecs = encode([item_text(it) for it in items])
    np.save(EMBED_FILE, vecs)
    return vecs


def closest(query, items, vecs, k=5, region=HINDI_BELT):
    """The k KB items of the region nearest in meaning to the query, best first, one per item name."""
    scores = vecs @ encode([query])[0]
    out, seen = [], set()
    for i in scores.argsort()[::-1]:
        it = items[i]
        if it["facet"] in SKIP_FACETS or not set(it["states"]) & set(region) or it["item"].lower() in seen:
            continue
        seen.add(it["item"].lower())
        out.append(it)
        if len(out) == k:
            break
    return out


NORM_FILE = DATA / "KB" / "kb_norm_embeddings.npy"


def norm_vectors(norms):
    """One vector per CultureBank norm, read from NORM_FILE if it matches, else computed and saved."""
    import numpy as np
    if NORM_FILE.exists():
        vecs = np.load(NORM_FILE)
        if len(vecs) == len(norms):
            return vecs
    vecs = encode([n["text"] for n in norms])
    np.save(NORM_FILE, vecs)
    return vecs
