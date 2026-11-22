"""Typographic normalization and word tokens.

The two versions of a pair usually come from different transcriptions. One file
has curly quotes and the other straight ones; one writes a dash as "--" and the
other as an em dash. Those differences belong to the transcribers, not to the
author, and a model could use them to tell the files apart. normalize() removes
them. It does not touch spelling, wording or the choice of punctuation mark.

normalize() never changes the sequence of word tokens, which is what lets a span
found in normalized text be mapped back to the text as transcribed.
"""

import re
import unicodedata

# A word token: a run of letters or digits. The underscore is excluded because
# Project Gutenberg uses it to mark italics.
WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)

_QUOTES = {
    "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'",
    "“": '"', "”": '"', "„": '"', "‟": '"', "″": '"',
}
_SPACES = {
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ",
    " ": " ", "\t": " ",
}
_INVISIBLE = ["​", "‌", "‍", "﻿", "­"]
_DASH_RUN = re.compile(r"[ ]*(?:-{2,}|[‒–—―])+[ ]*")
_SPACED_DOTS = re.compile(r"\.(?: \.)+")


def words(text):
    """Lower-cased word tokens, for alignment and comparison."""
    return [w.lower() for w in WORD_RE.findall(text)]


_WORD_BREAK = re.compile(r"(?:\s|-{2,}|[‒–—―])+")


def word_count(text):
    """Number of words as a reader would count them: tokens separated by
    whitespace or a dash, each containing a letter or digit. A hyphenated
    compound or a contraction is one word."""
    return sum(1 for tok in _WORD_BREAK.split(text) if WORD_RE.search(tok))


def normalize(text):
    """Remove transcription-level typographic differences."""
    text = unicodedata.normalize("NFC", text)
    for char in _INVISIBLE:
        text = text.replace(char, "")
    for src, dst in _QUOTES.items():
        text = text.replace(src, dst)
    for src, dst in _SPACES.items():
        text = text.replace(src, dst)
    text = text.replace("…", "...")
    # A run of full stops typed with spaces between them (". . . .") is closed
    # up ("...."). Spaces around the run are left alone.
    text = _SPACED_DOTS.sub(lambda m: m.group(0).replace(" ", ""), text)
    text = text.replace("_", "")
    text = _DASH_RUN.sub("—", text)
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r" *\n", "\n", text)
    text = re.sub(r"\n ", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def original_span(original, tokens_before, tokens_inside):
    """Return (start, end) in `original` covering a run of word tokens.

    The run starts after `tokens_before` word tokens and holds `tokens_inside`
    of them. The span is widened over punctuation that touches its first and last
    word, so opening quotes and closing stops are kept.
    """
    if tokens_inside <= 0:
        raise ValueError("a passage must contain at least one word")
    matches = list(WORD_RE.finditer(original))
    if tokens_before + tokens_inside > len(matches):
        raise ValueError("token range runs past the end of the text")
    start = matches[tokens_before].start()
    end = matches[tokens_before + tokens_inside - 1].end()
    while start > 0 and _is_punct(original[start - 1]):
        start -= 1
    while end < len(original) and _is_punct(original[end]):
        end += 1
    return start, end


def _is_punct(char):
    return not char.isspace() and not char.isalnum()
