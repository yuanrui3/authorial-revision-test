"""Tests for typographic normalization. All sample text is invented."""

import pytest

from normalize import normalize, original_span, word_count, words

MESSY = (
    "“Stop,” she said--“the _green_ kettle’s lid is "
    "loose——quite loose.” Then:  nothing…"
)


def test_quotes_become_straight():
    assert normalize("“yes” and ‘no’") == "\"yes\" and 'no'"


def test_dashes_become_one_em_dash_without_spaces():
    assert normalize("on--off") == "on—off"
    assert normalize("on —— off") == "on—off"
    assert normalize("on – off") == "on—off"


def test_single_hyphen_is_kept():
    assert normalize("a well-worn step") == "a well-worn step"


def test_italic_underscores_and_odd_spaces_are_removed():
    assert normalize("the _green_ kettle") == "the green kettle"
    assert normalize("zero​width") == "zerowidth"


def test_ellipsis_character_becomes_dots_but_dot_runs_are_kept():
    assert normalize("wait…") == "wait..."
    assert normalize("wait .... here") == "wait .... here"


def test_spaced_dot_runs_are_closed_up():
    assert normalize("my ease . . . . observing") == "my ease .... observing"
    assert normalize("end. . . . and") == "end.... and"
    assert normalize("drugshelf . . laudanum") == "drugshelf .. laudanum"
    assert normalize("one. Two. Three.") == "one. Two. Three."


def test_line_breaks_survive_and_blank_runs_collapse():
    assert normalize("one  \n two\n\n\n\nthree") == "one\ntwo\n\nthree"


def test_normalization_keeps_the_word_sequence():
    assert words(normalize(MESSY)) == words(MESSY)


def test_spelling_and_wording_are_untouched():
    text = "The auncient kettel was cauld, and colour'd grey."
    assert normalize(text) == text


def test_word_count_counts_reader_words():
    assert word_count("don't stop") == 2
    assert word_count("a well-worn step") == 3
    assert word_count("on—off") == 2
    assert word_count("on--off") == 2
    assert word_count("wait .... here") == 2
    assert word_count("") == 0


def test_original_span_recovers_transcribed_text_with_its_punctuation():
    original = "He left. “Stop,” she said--“the _green_ kettle.” Then quiet."
    normalized = normalize(original)
    passage = "\"Stop,\" she said—\"the green kettle.\""
    at = normalized.index(passage)
    before = len(words(normalized[:at]))
    inside = len(words(passage))
    start, end = original_span(original, before, inside)
    assert original[start:end] == "“Stop,” she said--“the _green_ kettle.”"


def test_original_span_rejects_bad_ranges():
    with pytest.raises(ValueError):
        original_span("one two", 1, 5)
    with pytest.raises(ValueError):
        original_span("one two", 0, 0)
