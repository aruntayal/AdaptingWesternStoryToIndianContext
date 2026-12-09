import checks

LEX = {"christmas": "holiday", "diwali": "festival", "lohri": "festival", "pound": "currency", "tea": "drink"}
SOURCE = "She met James and then Mary. James smiled.\n\nIt snowed at Christmas in 1832."


def run(adapted, **kw):
    return checks.check(SOURCE, adapted, lexicon=LEX, india={}, **kw)


def test_clean_adaptation_has_no_flags():
    good = "She met Jitu and then Meera. Jitu smiled.\n\nIt was cold at Diwali in 1832."
    assert run(good)["flags"] == []


def test_source_name_and_year_left_over():
    r = run("She met James and then Meera. James smiled.\n\nIt was cold at Diwali in 1832.")
    assert r["name_leak"] == ["James"] and "source names kept" in r["flags"]
    assert r["years_changed"] == []
    assert run("She met Jitu and then Meera. Jitu smiled.\n\nCold at Diwali in 1982.")["years_changed"] == ["1832", "1982"]


def test_source_festival_kept_is_a_culture_leak():
    r = run("She met Jitu and then Meera. Jitu smiled.\n\nIt was cold at Christmas.")
    assert r["culture_leak"] == ["christmas"]
    assert checks.check(SOURCE, "Cold at Christmas.", lexicon=LEX, india={"christmas": "holiday"})["culture_leak"] == []


def test_two_festivals_and_two_communities():
    r = run("Jitu and Meera visited the temple and the mosque, at Diwali and Lohri.")
    assert "more than one festival" in r["flags"] and "more than one community" in r["flags"]
    assert r["communities"] == {"hindu": ["temple"], "muslim": ["mosque"]}


def test_geography_and_modern_items():
    assert run("Snow fell on Jitu.")["geography"] == ["snow"]
    assert run("Jitu took a car.", era="folk-tale")["modern_items"] == ["car"]
    assert run("Jitu took a car.")["modern_items"] == []


def test_shape_and_artifacts():
    short = run("Jitu left.")
    assert any(f.startswith("words ratio") for f in short["flags"])
    assert "artifact: chapter heading" in run("She met Jitu and Meera. Jitu smiled.\n\nCHAPTER X")["flags"]


def test_western_titles_and_currency():
    r = run("Lord Jitu paid ten pounds.")
    assert r["western_titles"] == ["lord"] and r["currency_units"] == ["pounds"]


def test_india_items_from_the_diwali_file(tmp_path, monkeypatch):
    (tmp_path / "diwali_items.csv").write_text(
        "facet,concept,sub_region\nFood,Samosa,Uttar Pradesh\nFood,Gulab Jamun,Bihar\nFestivals,Diwali,All\n", encoding="utf-8")
    monkeypatch.setattr(checks, "LEXICON_DIR", tmp_path)
    assert checks.load_india() == {"samosa": "Food", "diwali": "Festivals"}
    r = checks.check(SOURCE, "Jitu ate a samosa at Diwali.", lexicon=LEX)
    assert r["india_items"] == ["diwali", "samosa"]


def test_ordinary_capitalised_words_are_not_names_and_lower_case_words_are_not_festivals():
    lex = {"wood": "festival", "diwali": "festival"}
    src = "Then James said Good Morning and the Little ones, and it was a good little morning. The wood was dry."
    r = checks.check(src, "Then James said Good Morning to the Little ones. Diwali came; the wood was dry.", lexicon=lex, india={})
    assert [n.lower() for n in r["name_leak"]] == ["james"]
    assert r["festivals"] == ["diwali"]
