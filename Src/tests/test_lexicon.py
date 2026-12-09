import buildLexicon


def row(num, label):
    return {"item": {"value": f"http://www.wikidata.org/entity/Q{num}"}, "label": {"value": label}}


def test_one_word_labels_are_kept_lowercased_and_longer_names_skipped():
    rows = [row(1, "scone"), row(2, "Yorkshire pudding"), row(3, "Christmas")]
    assert buildLexicon.single_words(rows) == {"scone": "Q1", "christmas": "Q3"}


def test_kinds_query_uses_subclasses_and_items_query_uses_instances():
    kinds = buildLexicon.make_query("Q2095", "kinds")
    items = buildLexicon.make_query("Q1197685", "items")
    assert "wdt:P279* wd:Q2095" in kinds and "wdt:P31" not in kinds
    assert "wdt:P31/wdt:P279* wd:Q1197685" in items


def test_queries_keep_only_well_known_things():
    assert "?languages >= 5" in buildLexicon.make_query("Q2095", "kinds")
    assert "?languages >= 20" in buildLexicon.make_query("Q1197685", "items")
