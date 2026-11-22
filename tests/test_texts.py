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
lift it off.[1]

[Footnote 1: A note that is not the story.]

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


TEI_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
<teiHeader><fileDesc><titleStmt><title>Header text to skip</title></titleStmt></fileDesc></teiHeader>
<text><body>
<pb facs="k.010.jpg" n="2"/>
<lg type="poem">
  <note type="work_relations" target="x"></note>
  <head type="main-authorial">SONG OF THE KETTLE,</head>
  <head type="sub">(1854.)</head>
  <lg type="section" n="1">
    <head type="main-authorial">1</head>
    <lg type="linegroup">
      <l>T<hi rend="smallcaps">HE</hi> kettle hums at <choice><orig>inter-<lb/>vals</orig><reg>intervals</reg></choice> all day,</l>
      <l>And its <choice><orig>colour</orig><reg>color</reg></choice> is a sooty grey,<lb/>like the hob,</l>
    </lg>
    <lg type="linegroup">
      <l>The steam-<lb/>cloud rises<ref target="n1">*</ref> like a cloud and the <hi rend="italic">lid</hi> goes bob.</l>
      <pb facs="k.011.jpg" n="3"/>
      <l>A small and <choice><orig>father-<lb/>stuff</orig><reg>father-stuff</reg></choice> thing.</l>
    </lg>
  </lg>
  <note type="authorial" place="inline">[A prose note of the poet's own.]</note>
</lg>
</body></text>
</TEI>
"""


def tei_verse():
    return [b for b in texts.parse_tei_whitman(TEI_SAMPLE, "k.xml") if b.kind == "verse"]


def test_tei_takes_printed_spelling_and_joins_only_line_end_hyphens():
    first, second = tei_verse()
    assert first.text == ("The kettle hums at intervals all day,\n"
                          "And its colour is a sooty grey, like the hob,")
    assert "steam-cloud" in second.text          # "cloud" is a word of the file, so the hyphen stays
    assert "father-stuff" in second.text          # a real compound broken at a line end


def test_tei_skips_header_notes_and_footnote_marks():
    joined = " ".join(b.text for b in texts.parse_tei_whitman(TEI_SAMPLE, "k.xml"))
    assert "Header" not in joined and "prose note" not in joined and "*" not in joined
    assert "the lid goes bob." in joined


def test_tei_blocks_carry_section_lines_and_pages():
    first, second = tei_verse()
    assert first.section == "Song of the Kettle, section 1"
    raw = TEI_SAMPLE.split("\n")
    assert "kettle hums" in raw[first.lines[0] - 1]
    assert "father-" in raw[second.lines[1] - 1]
    assert first.pages == ["k.010.jpg (page 2)"]
    assert second.pages == ["k.010.jpg (page 2)", "k.011.jpg (page 3)"]


def test_tei_refuses_entity_declarations():
    with pytest.raises(ValueError):
        texts.parse_tei_whitman('<!DOCTYPE x [<!ENTITY a "b">]><TEI/>', "bad.xml")


TEI_TWO_POEMS = """<TEI><text><body>
<lg type="poem"><head>LEAVES.</head><lg type="linegroup"><l>One.</l></lg></lg>
<lg type="poem"><head>LEAVES.</head><lg type="linegroup"><l>Two.</l></lg></lg>
<lg type="poem"><lg type="linegroup"><l>Three.</l></lg></lg>
</body></text></TEI>"""


def test_tei_poems_with_a_shared_or_missing_title_are_numbered():
    blocks = [b for b in texts.parse_tei_whitman(TEI_TWO_POEMS, "t.xml") if b.kind == "verse"]
    assert [b.section for b in blocks] == ["Leaves, poem 1", "Leaves, poem 2", "Poem 3"]
    assert texts.poem_of("Song of Myself, section 3") == "Song of Myself"


def test_wikisource_prose_treats_a_bare_chapter_number_as_a_heading():
    html = '<div><p>THE KETTLE</p><p>IV</p><p>It boiled. "OH!" said nobody.</p><p>V</p></div>'
    blocks = texts.parse_wikisource_html(html, "c.html", "prose", "Chapter 4")
    assert [b.kind for b in blocks] == ["heading", "heading", "prose", "heading"]


TEI_BREAKS = """<TEI><text><body><lg type="poem"><head>BREAKS.</head><lg type="linegroup">
<l>The fan-shaped explo-<lb/>sion, and was faith <lb/>ful of days, the entrench-<lb/>ments,</l>
<l>An explosion, a faithful friend, a sharp-
   eyed sharp look, a <choice><orig>mo-<pb facs="p.2.jpg" n="2"/>ment</orig><reg>moment</reg></choice> and the
   <choice><orig>shoul-<lb/>der</orig><reg>shoulder-side</reg></choice>-side, be <lb/>fused.</l>
</lg></lg></body></text></TEI>"""


def test_tei_closes_line_breaks_the_markup_leaves_open_by_the_files_own_words():
    (block,) = [b for b in texts.parse_tei_whitman(TEI_BREAKS, "b.xml") if b.kind == "verse"]
    first, second = block.text.split("\n")
    assert first == "The fan-shaped explosion, and was faithful of days, the entrenchments,"
    assert second == ("An explosion, a faithful friend, a sharp-eyed sharp look, a moment and the "
                      "shoulder-side, be fused.")
