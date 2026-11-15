"""Tests for the raw-file readers. All sample text is invented."""

import pytest

import texts
from texts import Block, Source

GUTENBERG_NOVEL = """Title: A Made-Up Book

*** START OF THE PROJECT GUTENBERG EBOOK A MADE-UP BOOK ***

LETTER I.

The kettle sat on the
stove all morning.

CHAPTER I.

Nobody came to
lift it off.

END OF VOL. I.

CHAPTER I.

In the second volume the
kettle boiled dry.

*** END OF THE PROJECT GUTENBERG EBOOK A MADE-UP BOOK ***
Licence text that must not be read.
""".split("\n")


def test_gutenberg_body_excludes_header_and_footer():
    first, last = texts.gutenberg_body(GUTENBERG_NOVEL)
    body = GUTENBERG_NOVEL[first:last]
    assert not any("Title:" in line or "Licence" in line for line in body)


def test_gutenberg_body_needs_both_markers():
    with pytest.raises(ValueError):
        texts.gutenberg_body(["no markers here"])


def test_prose_paragraphs_are_unwrapped_and_carry_line_numbers():
    blocks = texts.parse_gutenberg_prose(GUTENBERG_NOVEL, "x.txt")
    prose = [b for b in blocks if b.kind == "prose"]
    assert [b.text for b in prose] == [
        "The kettle sat on the stove all morning.",
        "Nobody came to lift it off.",
        "In the second volume the kettle boiled dry.",
    ]
    assert prose[0].lines == (7, 8)
    assert GUTENBERG_NOVEL[prose[0].lines[0] - 1] == "The kettle sat on the"


def test_prose_sections_include_the_volume_when_the_file_marks_volumes():
    blocks = texts.parse_gutenberg_prose(GUTENBERG_NOVEL, "x.txt")
    prose = [b for b in blocks if b.kind == "prose"]
    assert [b.section for b in prose] == ["Vol. 1, Letter I", "Vol. 1, Chapter I", "Vol. 2, Chapter I"]
    assert not any("END OF VOL" in b.text for b in blocks)


GUTENBERG_POEM = """*** START OF THE PROJECT GUTENBERG EBOOK POEMS ***

THE SONG OF THE KETTLE[10:1]

ARGUMENT

A prose summary that is not verse.

PART I

[Sidenote: The kettle is filled.]

  The kettle hums upon the hob,
  And no one hears it sing;[10:2]
  The steam goes up, the lid goes bob,                                 5
  A small and cheerful thing.

  A second stanza follows here,
  Of two short lines.

PART II

  The fire is out, the room is cold.                                  10

FOOTNOTES:

[10:1] An editor's note that is not the poem.

*** END OF THE PROJECT GUTENBERG EBOOK POEMS ***
""".split("\n")


def parse_poem():
    return texts.parse_gutenberg_verse(
        GUTENBERG_POEM, "p.txt",
        start_re=r"^THE SONG OF THE KETTLE\[", end_re=r"^FOOTNOTES:$", part_re=r"^PART [IVX]+$")


def test_verse_drops_gloss_line_numbers_note_marks_and_front_matter():
    verse = [b for b in parse_poem() if b.kind == "verse"]
    assert verse[0].text == (
        "The kettle hums upon the hob,\n"
        "And no one hears it sing;\n"
        "The steam goes up, the lid goes bob,\n"
        "A small and cheerful thing.")
    joined = " ".join(b.text for b in verse)
    assert "Sidenote" not in joined and "summary" not in joined and "editor" not in joined
    assert verse[-1].text == "The fire is out, the room is cold."


def test_verse_sections_are_the_parts():
    verse = [b for b in parse_poem() if b.kind == "verse"]
    assert [b.section for b in verse] == ["Part I", "Part I", "Part II"]


WHITMAN_STYLE = """*** START OF THE PROJECT GUTENBERG EBOOK LEAVES ***

BOOK I.  KETTLES

Song of the Kettle

       1
  I sing the kettle, the long day of the kettle, the hob and the
      steam of it,
  And the lid.

       2
  A second section.

*** END OF THE PROJECT GUTENBERG EBOOK LEAVES ***
""".split("\n")


def test_whitman_layout_joins_wrapped_lines_and_reads_section_numbers():
    blocks = texts.parse_gutenberg_whitman(WHITMAN_STYLE, "w.txt")
    verse = [b for b in blocks if b.kind == "verse"]
    assert verse[0].text == (
        "I sing the kettle, the long day of the kettle, the hob and the steam of it,\n"
        "And the lid.")
    assert [b.section for b in verse] == ["Song of the Kettle, section 1", "Song of the Kettle, section 2"]


WIKISOURCE_POEM = (
    '<div class="mw-parser-output"><div class="ws-noexport"><style>.x{color:red}</style></div>'
    '<div class="wst-header-structure wst-header">Header text to skip</div>'
    '<div class="prp-pages-output">'
    '<span><span class="pagenum ws-pagenum" data-page-name="Page:Kettle.djvu/7">'
    '<span class="pagenum-inner ws-noexport">&#8203;</span></span></span>'
    '<div class="ws-poem"><div class="ws-poem-stanza">'
    '<span class="ws-poem-line">First line of one,<span class="ws-poem-break"><br /></span></span>'
    '<span class="ws-poem-line">Second line of one.<span class="ws-poem-break"><br /></span></span>'
    '</div><div class="ws-poem-stanza">'
    '<span><span class="pagenum ws-pagenum" data-page-name="Page:Kettle.djvu/8"></span></span>'
    '<span class="ws-poem-line">Only line of two.<span class="ws-poem-break"><br /></span></span>'
    '</div></div></div></div>')


def test_wikisource_verse_keeps_lines_and_stanzas_and_skips_page_furniture():
    blocks = texts.parse_wikisource_html(WIKISOURCE_POEM, "k.html", "verse", "Kettle")
    assert [b.text for b in blocks] == ["First line of one,\nSecond line of one.", "Only line of two."]
    assert all(b.kind == "verse" and b.section == "Kettle" for b in blocks)


def test_wikisource_blocks_name_their_scan_pages():
    blocks = texts.parse_wikisource_html(WIKISOURCE_POEM, "k.html", "verse", "Kettle")
    assert blocks[0].pages == ["Page:Kettle.djvu/7"]
    assert blocks[1].pages == ["Page:Kettle.djvu/7", "Page:Kettle.djvu/8"]


def test_wikisource_prose_makes_one_block_per_paragraph():
    html = '<div><p>One  paragraph\nhere.</p><p>And <i>another</i> one.&#32;</p></div>'
    blocks = texts.parse_wikisource_html(html, "c.html", "prose", "Chapter 1")
    assert [b.text for b in blocks] == ["One paragraph here.", "And another one."]


def make_source():
    blocks = [
        Block("CHAPTER I.", "heading", "Chapter I", "f.txt", (1, 1)),
        Block("The kettle sat there. “Lift it,” said one--and nobody did.", "prose", "Chapter I", "f.txt", (3, 4)),
        Block("Nobody came. The kettle sat there.", "prose", "Chapter II", "f.txt", (6, 6)),
        Block("At last it boiled dry.", "prose", "Chapter II", "f.txt", (8, 8)),
    ]
    return Source("toy", {"id": "toy"}, blocks)


def test_locate_returns_normalized_and_transcribed_text_and_lines():
    found = make_source().locate("\"Lift it,\"", "nobody did.")
    assert found["text"] == "\"Lift it,\" said one—and nobody did."
    assert found["text_original"] == "“Lift it,” said one--and nobody did."
    assert found["lines"] == [3, 4]
    assert found["section"] == "Chapter I"


def test_locate_can_span_blocks():
    found = make_source().locate("Nobody came.", "boiled dry.")
    assert found["text"] == "Nobody came. The kettle sat there.\n\nAt last it boiled dry."
    assert found["lines"] == [6, 8]


def test_locate_refuses_an_ambiguous_start_anchor():
    with pytest.raises(LookupError):
        make_source().locate("The kettle sat there.", "dry.")


def test_locate_within_a_section_resolves_the_ambiguity():
    found = make_source().locate("The kettle sat there.", "there.", section="Chapter II")
    assert found["lines"] == [6, 6]


def test_locate_refuses_a_missing_end_anchor_and_a_runaway_passage():
    with pytest.raises(LookupError):
        make_source().locate("Nobody came.", "not in the text")
    with pytest.raises(LookupError):
        make_source().locate("Nobody came.", "boiled dry.", max_chars=10)
