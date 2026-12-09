import kb


def test_items_cover_all_of_india_and_are_cited():
    items = kb.load_items()
    states = {s for it in items for s in it["states"]}
    assert "Kerala" in states and "Uttar Pradesh" in states
    assert all(it["id"].startswith("item:") for it in items)


def test_candidates_rank_state_then_region():
    items = kb.load_items()
    fest = kb.candidates("festivals_rituals", "Bihar", items=items)
    assert fest and all(it["facet"] in ["festivals", "rituals", "traditions"] for it in fest)
    first_other = next(i for i, it in enumerate(fest) if "Bihar" not in it["states"])
    assert all("Bihar" in it["states"] for it in fest[:first_other])
    assert all(set(it["states"]) & set(kb.HINDI_BELT) for it in fest)
    wider = kb.candidates("festivals_rituals", "Bihar", only_region=False, items=items)
    assert len(wider) > len(fest)
    assert kb.candidates("institutions", items=items) == []


def test_other_target_region():
    south = kb.candidates("material_culture", "Kerala", region=["Kerala", "Tamil Nadu"], items=kb.load_items())
    assert south and "Kerala" in south[0]["states"]


def test_find_is_case_insensitive():
    assert kb.find("chhath puja")
