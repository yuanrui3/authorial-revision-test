"""Tests for the milestone 2 pipeline: alignment units, levelling, change types,
fame, sampling and the dataset build. Sample text is invented."""

import difflib
import json
import os
import subprocess
import sys

import pytest

import align
import build
import candidates
import changes
import fame
import sample
import spelling
import transcheck
from texts import Block

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PRESENT = os.path.exists(os.path.join(ROOT, "data", "raw", "wa_lg1855", "ppp.00271.xml"))


# -- alignment ----------------------------------------------------------------

def test_increasing_chain_keeps_the_longest_run_in_order():
    assert align.increasing_chain([(0, 0), (1, 5), (2, 1), (3, 2), (4, 3), (5, 9)]) == \
        [(0, 0), (2, 1), (3, 2), (4, 3), (5, 9)]


def test_ties_between_late_blocks_go_to_the_first_block():
    # Two identical late blocks tie; the match must not depend on hash order.
    early = [["a", "b", "c", "d"]]
    late = [["x", "y", "z"], ["a", "b", "c", "d"], ["a", "b", "c", "d"]]
    assert align.best_matches(early, late, n=2) == [(1, 1.0)]


def test_window_units_merge_split_and_cut_blocks():
    # Two early paragraphs joined into one late paragraph.
    assert align.window_units([["a", "b", "c"], ["d", "e", "f"]], [["a", "b", "c", "d", "e", "f"]]) == \
        [([0, 1], [0])]
    # A paragraph cut whole is a unit with no late side.
    assert align.window_units([["a", "b", "c"], ["x", "y"], ["d", "e"]], [["a", "b", "c"], ["d", "e"]]) == \
        [([0], [0]), ([1], []), ([2], [1])]
    # A boundary moved: both blocks on each side form one unit.
    assert align.window_units([["a", "b", "c", "d"], ["e", "f"]], [["a", "b"], ["c", "d", "e", "f"]]) == \
        [([0, 1], [0, 1])]


def test_an_added_run_is_slid_onto_the_paragraph_boundary():
    early = [["the", "murderer", "straw"], ["i", "do", "not", "know"]]
    late = [["the", "murderer", "straw", "i", "saw", "him"], ["i", "do", "not", "know"]]
    assert align.window_units(early, late) == [([0], [0]), ([1], [1])]


def test_align_segment_uses_anchors_and_finds_a_merge_between_them():
    e = [["one", "two", "three", "four"], ["five", "six", "seven"], ["eight", "nine", "ten"],
         ["eleven", "twelve", "thirteen", "fourteen"]]
    l = [["one", "two", "three", "four"], ["five", "six", "seven", "eight", "nine", "ten"],
         ["eleven", "twelve", "thirteen", "fourteen"]]
    anchors = align.mutual_anchors(e, l, n=2)
    units, skipped = align.align_segment([0, 1, 2, 3], [0, 1, 2], e, l, anchors)
    assert skipped == 0
    assert units == [([0], [0]), ([1, 2], [1]), ([3], [2])]


def _verse(text, section="Part I"):
    return Block(text, "verse", section, "x.txt", (1, 1))


def test_verse_units_are_grouped_until_both_sides_reach_forty_words():
    stanza = "word " * 25
    e = [_verse(stanza) for _ in range(4)]
    l = [_verse(stanza) for _ in range(4)]
    units = [([0], [0]), ([1], [1]), ([2], []), ([3], [2]), ([], [3])]
    groups = candidates.group_verse(units, e, l)
    # Closed after two stanzas (50 words a side). The stanza cut whole after it
    # cannot start a group; the last group is short and the word filter drops it.
    assert [(g[0], g[1]) for g in groups] == [([0, 1], [0, 1]), ([3], [2])]
    units = [([0], [0]), ([1], []), ([2], [1]), ([3], [2])]
    assert [(g[0], g[1]) for g in candidates.group_verse(units, e, l)] == [([0, 1, 2], [0, 1]), ([3], [2])]


def test_verse_groups_do_not_cross_a_part():
    stanza = "word " * 25
    e = [_verse(stanza), _verse(stanza, "Part II")]
    l = [_verse(stanza), _verse(stanza, "Part II")]
    groups = candidates.group_verse([([0], [0]), ([1], [1])], e, l)
    assert [(g[0], g[1]) for g in groups] == [([0], [0]), ([1], [1])]


# -- house style and slips ----------------------------------------------------

def test_quotation_marks_are_dropped_and_apostrophes_kept():
    early = 'And he stoppeth one of three:\n"By thy long grey beard\n"Now wherefore stoppest me?'
    late = "May'st hear the merry din.'\nA three years' child:\nI am a-feared'—'Push on!'\n'Twas so, 'em thro'."
    assert candidates.apply_house_style(early, ["quotation_marks"]) == \
        "And he stoppeth one of three:\nBy thy long grey beard\nNow wherefore stoppest me?"
    assert candidates.apply_house_style(late, ["quotation_marks"]) == \
        "May'st hear the merry din.\nA three years' child:\nI am a-feared—Push on!\n'Twas so, 'em thro'."


def test_house_style_joins_spaced_contractions():
    assert candidates.apply_house_style("She did n't say it 's so.", ["spaced_contractions"]) == \
        "She didn't say it's so."


def test_a_slip_counts_only_inside_its_lines_or_chapter():
    slips = {"src": [{"source": "src", "where": "10-12", "text": "aman"},
                     {"source": "src", "where": "Chapter 4", "text": "Pare"}]}
    inside = [Block("x", "verse", "Poem", "f", (9, 11))]
    outside = [Block("x", "verse", "Poem", "f", (20, 25))]
    assert len(candidates.slips_in(slips, "src", inside, "with aman armed")) == 1
    assert candidates.slips_in(slips, "src", outside, "with aman armed") == []
    chapter = [Block("x", "prose", "Chapter 4", "f")]
    assert len(candidates.slips_in(slips, "src", chapter, "the Pare Monceau")) == 1
    assert candidates.slips_in(slips, "src", [Block("x", "prose", "Chapter 5", "f")], "the Pare Monceau") == []


# -- spelling -------------------------------------------------------------------

def test_spelling_proposals_take_respellings_and_leave_other_words():
    assert spelling.looks_like_spelling("kill'd", "killed")
    assert spelling.looks_like_spelling("try'd", "tried")
    assert spelling.looks_like_spelling("to-day", "today")
    assert not spelling.looks_like_spelling("cold", "bold")
    found = list(spelling.aligned_forms("He look'd to-day at every one.", "He looked today at everyone."))
    assert found == [("look'd to-day", "looked today")] or set(found) >= {("look'd", "looked")}


def _leveller():
    rows = [{"work": "w", "early": "looked", "late": "look'd", "decision": "yes"},
            {"work": "w", "early": "called", "late": "call'd", "decision": "yes"},
            {"work": "w", "early": "any one", "late": "anyone", "decision": "yes"},
            {"work": "w", "early": "honor", "late": "honour", "decision": "no"}]
    return spelling.Leveller(rows)


def test_levelling_applies_a_pair_only_where_the_late_text_has_the_other_spelling():
    lev = _leveller()
    early = "What is called good, he looked, and Any one saw the honor."
    late = "What is called good, he look'd, and anyone saw the honour."
    # "called" stays (the late text has it too); "honor" stays (pair not confirmed);
    # "Any one" takes the late spelling, and then the late lower case mid-sentence.
    assert lev("w", early, late) == "What is called good, he look'd, and anyone saw the honor."


def test_levelling_takes_the_later_capital_in_mid_sentence_only():
    lev = spelling.Leveller([])
    assert lev("w", "The Sun rose. Bright sky", "The sun rose. bright sky") == "The sun rose. Bright sky"


# -- change types -------------------------------------------------------------

def test_change_types_follow_the_net_change():
    base = "one two three four five six seven eight nine ten eleven twelve"
    assert changes.change_types(base, base.replace("six", "SIX")) == []
    assert changes.change_types(base, base.replace("six", "sixty")) == ["substitution"]
    assert changes.change_types(base, base.replace("six seven eight nine", "")) == ["cut"]
    assert changes.change_types(base, base + " and four more words here") == ["expansion"]
    assert "reordering" in changes.change_types("a b c d e f g", "e f g a b c d")


# -- fame -------------------------------------------------------------------------

def test_wikiquote_page_text_skips_notes_and_navigation():
    html = ('<div><p>Quote one here.<sup class="reference">[1]</sup></p>'
            '<div class="navbox">Navigation</div><style>.x{}</style><p>Two.</p></div>')
    text = fame.page_text(html)
    assert "Quote one here." in text and "Two." in text
    assert "[1]" not in text and "Navigation" not in text and ".x" not in text


def test_fame_needs_eight_words_in_a_row():
    f = fame.Fame.__new__(fame.Fame)
    f.runs = {"w": dict((r, "Page") for r in fame.ngrams("a b c d e f g h".split()))}
    assert f.label("w", "x a b c d e f g h y", "z") == ("famous", "Page: a b c d e f g h")
    assert f.label("w", "z", "a b c d e f g h") [0] == "famous"
    assert f.label("w", "a b c d e f g x h", "z") == ("not famous", "")


# -- sampling -------------------------------------------------------------------

def test_the_draw_is_fixed_by_the_seed_and_ignores_input_order():
    ids = ["w-c%04d" % i for i in range(50)]
    assert sample.draw(ids, 7, "w") == sample.draw(list(reversed(ids)), 7, "w")
    assert sample.draw(ids, 7, "w") != sample.draw(ids, 8, "w")


def test_removed_and_skipped_pairs_are_replaced_by_the_next_in_the_order():
    s = {"cap": 2, "removed": {"b": "hand check"}, "works": {"w": {"order": ["a", "b", "c", "d"]}}}
    assert sample.selected(s) == ["a", "c"]
    s["skipped"] = {"a": "known transcription slip"}
    assert sample.selected(s) == ["c", "d"]


def test_a_side_is_transcription_checked_only_inside_a_compared_poem():
    report = {"src": {"second": "other", "poems_compared": [{"lines": [100, 200]}]}}
    assert transcheck.side_checked(report, "src", [120, 130])
    assert not transcheck.side_checked(report, "src", [190, 210])
    assert not transcheck.side_checked(report, "nope", [120, 130])


# -- the dataset ----------------------------------------------------------------

@pytest.mark.skipif(not (RAW_PRESENT and os.path.exists(build.PAIRS)), reason="raw files not downloaded")
def test_sampled_pairs_carry_the_milestone_2_fields():
    pairs = [json.loads(l) for l in open(build.PAIRS, encoding="utf-8")]
    with open(sample.SAMPLE, encoding="utf-8") as handle:
        drawn = json.load(handle)
    assert sorted(p["pair_id"] for p in pairs) == sorted(sample.selected(drawn))
    per_author = {}
    for p in pairs:
        per_author[p["author"]] = per_author.get(p["author"], 0) + 1
        assert p["tokens_changed_levelled"] >= candidates.MIN_CHANGED_TOKENS
        assert p["tokens_changed_levelled"] <= p["tokens_changed"]
        assert p["late"]["text_levelled"] == p["late"]["text"]
        assert p["fame"] in ("famous", "not famous") and (p["fame"] == "famous") == bool(p["fame_evidence"])
        assert p["change_types"]
    assert all(n <= sample.CAP for n in per_author.values())
    assert 150 <= len(pairs) <= 300


@pytest.mark.skipif(not (RAW_PRESENT and os.path.exists(build.PAIRS)), reason="raw files not downloaded")
def test_build_reproduces_the_committed_pairs_file():
    before = open(build.PAIRS, encoding="utf-8").read()
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "src", "build.py")],
                   check=True, stdout=subprocess.DEVNULL)
    after = open(build.PAIRS, encoding="utf-8").read()
    assert after == before, "".join(list(difflib.unified_diff(before.splitlines(True), after.splitlines(True)))[:20])


# -- second witnesses ------------------------------------------------------------

def test_variorum_files_are_read_in_book_order():
    import transcheck as tc
    names = ["f1818_vol_1_chapter_ii.xml", "f1818_vol_2_chapter_i.xml", "f1818_vol_1_letter_iv.xml",
             "f1818_vol_1_preface.xml", "f1818_vol_1_chapter_x.xml", "f1818_vol_1_chapter_ix.xml"]
    assert sorted(names, key=tc._variorum_order) == [
        "f1818_vol_1_preface.xml", "f1818_vol_1_letter_iv.xml", "f1818_vol_1_chapter_ii.xml",
        "f1818_vol_1_chapter_ix.xml", "f1818_vol_1_chapter_x.xml", "f1818_vol_2_chapter_i.xml"]


def test_edition_check_sorts_ocr_noise_from_real_differences():
    import editioncheck
    assert editioncheck.classify(["ill", "made"], ["illmade"]) == "form"
    assert editioncheck.classify(["laugh"], ["langh"]) == "ocr"
    assert editioncheck.classify(["is"], ["18"]) == "ocr"
    assert editioncheck.classify(["scant"], ["little"]) == "word"


def test_no_variorum_reading_is_written_to_the_committed_check_file():
    path = os.path.join(ROOT, "data", "pairs", "transcription_check.json")
    if not os.path.exists(path):
        pytest.skip("transcription_check.json not built")
    report = json.load(open(path, encoding="utf-8"))
    for source, entry in report.items():
        if entry["second"].startswith("fv_chapters"):
            assert entry["second_readings_published"] is False
            assert all("second" not in spot for spot in entry["disagreements"])
