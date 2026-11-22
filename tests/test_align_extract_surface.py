"""Tests for alignment, the pair checks and the surface counts. Sample text is invented."""

import json
import os
import subprocess
import sys

import pytest

import align
import extract
import surface

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EARLY = [
    "The kettle sat on the stove all morning and nobody came to lift it off.",
    "A grey cat watched the steam rise and thought about the fish in the pantry.",
    "This paragraph was cut from the later edition and has no partner anywhere at all.",
]
LATE = [
    "A new opening paragraph that the early edition never had in any form.",
    "A grey cat watched the white steam rise and considered the fish in the pantry.",
    "The kettle sat on the stove all the long morning and nobody came to lift it.",
]


def test_fuzzy_join_finds_moved_blocks_and_leaves_cut_blocks_unmatched():
    result = align.fuzzy_join(EARLY, LATE, n=3)
    assert result[0][0] == 2 and result[0][1] > 0.8
    assert result[1][0] == 1 and result[1][1] > 0.8
    assert result[2][0] is None or result[2][1] < 0.3


def test_similarity_is_one_for_identical_and_zero_for_disjoint():
    assert align.similarity(["a", "b"], ["a", "b"]) == 1.0
    assert align.similarity(["a", "b"], ["c", "d"]) == 0.0


def test_word_diff_marks_removed_and_added_words():
    assert align.word_diff("the old kettle sang", "the kettle sang loudly") == \
        "the [-old-] kettle sang {+loudly+}"


def test_house_style_joins_spaced_contractions_only():
    text = "She did n't say it 's so, and he 'd have said 'so' anyway."
    joined = extract.apply_house_style(text, ["spaced_contractions"])
    assert joined == "She didn't say it's so, and he'd have said 'so' anyway."
    assert extract.apply_house_style(text, []) == text


def test_token_changes_counts_removed_plus_added_words():
    assert extract.token_changes("the old kettle sang", "the kettle sang loudly") == 2
    assert extract.token_changes("The kettle, sang!", "the kettle sang") == 0


def test_surface_features_count_what_they_say():
    text = "\"Stop,\" she said—the lid look'd loose .... The Kettle was LOUD;\n\n\"well-worn\" it wasn't."
    f = surface.features(text)
    assert f["commas"] == 1
    assert f["dashes"] == 1
    assert f["dot_runs"] == 1          # the four-dot run; single full stops are not runs
    assert f["elided_d"] == 1
    assert f["contractions"] == 1
    assert f["all_caps_words"] == 1
    assert f["paragraph_breaks"] == 1
    assert f["lines"] == 2
    assert f["line_initial_quotes"] == 2
    assert f["hyphenated_words"] == 1
    assert f["semicolons_colons"] == 1


def test_direction_and_rule_accuracy_treat_ties_as_coin_flips():
    assert surface.direction(3, 5) == 1
    assert surface.direction(5, 3) == -1
    assert surface.direction(4, 4) == 0
    assert surface.rule_accuracy([1, 1, -1, 0], 1) == pytest.approx(0.625)
    assert surface.rule_accuracy([1, 1, -1, 0], -1) == pytest.approx(0.375)
    assert surface.rule_accuracy([], 1) == 0.0


def test_curly_quotes_are_counted_in_transcribed_text():
    assert surface.curly_quotes("“yes” and 'no'") == 2


PAIRS = os.path.join(ROOT, "data", "pairs", "pairs.jsonl")
PILOT = os.path.join(ROOT, "data", "pairs", "pilot.jsonl")
RAW_PRESENT = os.path.exists(os.path.join(ROOT, "data", "raw", "pg41445", "41445-0.txt"))


@pytest.mark.parametrize("path", [PAIRS, PILOT])
def test_pairs_files_obey_the_spec(path):
    if not os.path.exists(path):
        pytest.skip("%s not built" % path)
    pairs = surface.load_pairs(path)
    ids = [p["pair_id"] for p in pairs]
    assert len(ids) == len(set(ids))
    for pair in pairs:
        assert pair["genre"] in ("poetry", "prose")
        # The pilot keeps milestone 1's three labels; the sample has two (spec 2.3).
        assert pair["fame"] in ("famous", "moderate", "obscure", "not famous")
        assert set(pair["change_types"]) <= {"cut", "expansion", "substitution", "reordering"}
        for side in ("early", "late"):
            assert 40 <= pair["word_counts"][side] <= 200
            for key in ("edition", "text", "text_original", "source_url", "raw_file", "raw_sha256", "section"):
                assert pair[side][key]
            assert isinstance(pair[side]["edition_stated"], bool)
            assert "raw_lines" in pair[side] or "scan_pages" in pair[side]
        for key in ("checked_by_hand", "transcription_checked", "normalized"):
            assert isinstance(pair[key], bool)
        assert 0.0 < pair["similarity"] < 1.0 and pair["tokens_changed"] >= 3
        assert pair["early"]["text"] != pair["late"]["text"]


@pytest.mark.skipif(not (RAW_PRESENT and os.path.exists(PILOT)), reason="raw files not downloaded")
def test_extraction_reproduces_the_committed_pilot_file(tmp_path):
    before = open(PILOT, encoding="utf-8").read()
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "src", "extract.py")],
                   check=True, stdout=subprocess.DEVNULL)
    after = open(PILOT, encoding="utf-8").read()
    assert [json.loads(l) for l in after.splitlines()] == [json.loads(l) for l in before.splitlines()]
