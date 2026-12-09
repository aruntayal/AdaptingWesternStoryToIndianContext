import pytest

import stories as corpus
from stories import csi_density

SAMPLE = """Title page

CONTENTS

     THE FOX AND THE CROW

     WEDDING OF MRS FOX

     FIRST STORY

     SECOND STORY

     THE SALAD

     THE JUDGES “SPIRITED WOMAN”



THE FOX AND THE CROW

A crow sat on a branch with cheese.

A fox spoke sweetly. The crow sang and dropped the cheese.




THE WEDDING OF MRS FOX

FIRST STORY

An old fox with nine tails pretended to be dead.

SECOND STORY

The old fox died and a young fox came.




THE SALAD

A salad was made.




THE JUDGE'S “SPIRITED WOMAN”

The judge told a tale.
"""


def test_contents_skips_sub_parts():
    titles, _ = corpus.contents_titles(SAMPLE)
    assert titles == ["THE FOX AND THE CROW", "WEDDING OF MRS FOX", "THE SALAD",
                      "THE JUDGES “SPIRITED WOMAN”"]


def test_split_cuts_at_headings_and_keeps_sub_parts_inside():
    with pytest.warns(UserWarning, match="fuzzy"):
        out = corpus.split_collection(SAMPLE.replace("WEDDING OF MRS FOX", "THE WEDDING OF MRS FOX", 1))
    names = [s.title for s in out]
    assert names[0] == "THE FOX AND THE CROW" and len(out) == 4
    wedding = next(s for s in out if "WEDDING" in s.title)
    assert "FIRST STORY" in wedding.body and "young fox" in wedding.body
    assert "salad" not in wedding.body.lower()


def test_missing_title_raises_unless_allowed():
    text = SAMPLE.replace("THE SALAD\n\nA salad was made.", "")
    with pytest.raises(ValueError, match="not found"):
        corpus.split_collection(text)
    with pytest.warns(UserWarning):
        assert len(corpus.split_collection(text, missing_ok=True)) < 4


def test_heading_with_bracketed_note():
    text = "\nCONTENTS\n\n  My Watch\n\n\n\nMY WATCH--[Written about 1870.]\n\nI bought a watch.\n"
    (s,) = corpus.split_collection(text)
    assert s.title == "My Watch" and s.body.startswith("I bought")


def test_scenes_are_stable_and_cover_text():
    paras = "\n\n".join(f"Paragraph {i} " + "word " * 60 for i in range(10))
    scenes = corpus.segment_scenes(paras, "s1", target_words=150)
    assert [s.scene_id for s in scenes] == [f"s1_{i + 1:02d}" for i in range(len(scenes))]
    assert " ".join(s.text for s in scenes).split() == " ".join(paras.split()).split()
    assert corpus.segment_scenes(paras, "s1", target_words=150) == scenes  # deterministic


def test_author_section_breaks_start_new_scenes_and_are_not_kept():
    text = "One two three four.\n\n* * *\n\nFive six seven eight.\n\nII\n\nNine ten eleven twelve."
    scenes = corpus.segment_scenes(text, "s", target_words=100)
    assert [s.text for s in scenes] == ["One two three four.", "Five six seven eight.", "Nine ten eleven twelve."]


def test_oversized_paragraph_is_cut_at_sentence_ends():
    para = " ".join(f"Sentence number {i} is here." for i in range(120))  # 600 words, one paragraph
    scenes = corpus.segment_scenes(para, "s", target_words=250)
    sizes = [len(s.text.split()) for s in scenes]
    assert len(scenes) >= 2 and max(sizes) <= 400
    assert all(s.text.rstrip().endswith(".") for s in scenes)  # cut at sentence ends
    assert " ".join(s.text for s in scenes).split() == para.split()


def test_story_file_roundtrip(tmp_path):
    corpus.write_story_file(tmp_path / "a" / "x.txt", " The Title ", "Para one.\n\nPara two.")
    assert corpus.read_story_file(tmp_path / "a" / "x.txt") == ("The Title", "Para one.\n\nPara two.")


def test_slug():
    assert corpus.slug("The Judge’s “Spirited Woman”") == "the_judges_spirited_woman"
    assert corpus.slug("Springtime à la Carte") == "springtime_a_la_carte"


def test_split_with_explicit_titles_and_body_start():
    text = ("Title page\nTHE FIRST\nby someone\nSTART\n\nTHE FIRST\n\nOnce upon a time.\n\n"
            "THE SECOND.\n\nIt ended.\n")
    got = corpus.split_collection(text, titles=["THE FIRST", "THE SECOND"], body_from="START")
    assert [(s.title, s.body) for s in got] == [("THE FIRST", "Once upon a time."),
                                                ("THE SECOND", "It ended.")]


def test_heading_alias_for_a_contents_typo():
    text = "\nCONTENTS\n\n  A\n  B WALL\n\n\n\nA\n\nx y\n\nB BALL.\n\nz w\n"
    got = corpus.split_collection(text, aliases={"B WALL": "B BALL"})
    assert [s.title for s in got] == ["A", "B WALL"] and got[1].body == "z w"


def test_windows_double_newlines_and_wrapped_lines():
    raw = "First line of a\r\r\nparagraph wrapped.\r\r\n\r\r\nSecond paragraph.\r\r\n"
    assert corpus.normalize_newlines(raw) == "First line of a\nparagraph wrapped.\n\nSecond paragraph.\n"
    assert corpus.clean_story_text(raw) == "First line of a paragraph wrapped.\n\nSecond paragraph."


def test_density_counts_names_and_lexicon_not_sentence_starts():
    plain = "The dog ran home. It was tired. Then it slept."
    rich = "The old squire drank tea in London. Mr. Brown paid three shillings to the vicar."
    lexicon = {"squire", "tea", "shillings", "vicar"}
    assert csi_density(plain, lexicon) == 0.0
    assert csi_density(rich, lexicon) > 15
    assert csi_density("", lexicon) == 0.0


def test_name_after_abbreviation_is_not_a_sentence_start():
    # "London" and "Brown" are names; "Mr" is lexicon. 7 words: 2 names + Mr + tea = 4/7
    lexicon = {"tea"}
    assert csi_density("He had tea in London. Mr. Brown laughed.", lexicon) > 0
    a = csi_density("She met Mr. Brown there", lexicon)
    b = csi_density("She met Mr Brown there", lexicon)
    assert a == b


def test_body_until_cuts_trailing_notes_and_numeral_before_next_title_is_dropped():
    text = ("INTRO\n\nBEGIN\n\nFIRST TALE\n\nOnce upon a time.\n\nII\n\nSECOND TALE\n\nThe end of it.\n\n"
            "NOTES\n\nFIRST TALE is from somewhere.\n")
    out = corpus.split_collection(text, titles=["FIRST TALE", "SECOND TALE"], body_from="BEGIN",
                                  body_until="NOTES")
    assert [s.title for s in out] == ["FIRST TALE", "SECOND TALE"]
    assert out[0].body == "Once upon a time."  # the lone numeral "II" is not part of the first story
    assert out[1].body == "The end of it."      # the notes are not part of the last story


def test_skip_drops_non_story_heading():
    text = "BEGIN\n\nTALE\n\nBody here.\n\nACKNOWLEDGMENT\n\nThanks to the editor.\n"
    out = corpus.split_collection(text, titles=["TALE", "ACKNOWLEDGMENT"], body_from="BEGIN",
                                  skip=("acknowledgment",))
    assert [s.title for s in out] == ["TALE"]


def test_density_with_a_custom_word_list():
    text = "He ate a samosa. The samosa was hot."
    assert corpus.csi_density(text, {"samosa"}) == 12.5   # samosa twice, counted once
    assert corpus.csi_density(text, set()) == 0.0


def test_chapter_numbers_and_a_missing_body_from_are_tolerated():
    book = "\nTHE FOX\n\nOne.\n\nI. THE CROW\n\nTwo.\n"  # the second heading carries a chapter number
    with pytest.warns(UserWarning):
        parts = corpus.split_collection(book, titles=["The Fox", "The Crow"], body_from="NOT THERE")
    assert [p.title for p in parts] == ["The Fox", "The Crow"] and parts[1].body == "Two."


def test_heading_must_follow_a_blank_line():
    book = "\nTHE FOX\n\nA story where the\nTHE CROW\nsits alone on a wrapped line.\n\nTHE CROW\n\nReal story.\n"
    parts = corpus.split_collection(book, titles=["The Fox", "The Crow"])
    assert parts[1].body == "Real story."


def test_density_counts_names_honorifics_and_wikidata_words_but_not_clause_openers():
    from stories import csi_density, csi_words
    hits, n = csi_words('"I’m tired," said Mrs. Brown. "The squire and the shilling: And you?" said Jack.', {"shilling"})
    kinds = dict(hits)
    assert kinds["mrs"] == "honorific" and kinds["squire"] == "honorific"   # even at a clause start
    assert kinds["shilling"] == "item" and kinds["Brown"] == "name" and kinds["Jack"] == "name"
    assert "I'm" not in kinds and "The" not in kinds and "And" not in kinds and "You" not in kinds
    assert csi_density("", None) == 0.0


def test_a_name_that_opens_a_sentence_counts_when_the_story_uses_it_elsewhere():
    from stories import csi_words
    hits, _ = csi_words("Jack ran home. Then he said hello to Jack. Then it rained.", None)
    assert [w for w, k in hits] == ["Jack", "Jack"]          # "Then" is not a name


def test_density_counts_a_repeated_word_once():
    from stories import csi_density
    text = "He met Hans. Then said Hans to Hans: go, Hans. " + "and then " * 20
    assert csi_density(text, None) == round(100 * 1 / len(text.split()), 2)
