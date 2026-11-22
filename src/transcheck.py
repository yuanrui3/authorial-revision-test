#!/usr/bin/env python3
"""Compare a source with a second transcription of the same edition.

Usage (from the project root):

    python3 -I src/transcheck.py          # writes data/pairs/transcription_check.json

A raw file is a transcription, and reading a passage against it cannot catch an
error the transcriber made (docs/spec.md section 5). Where a second
transcription of the same edition exists, the two are compared word by word,
poem by poem. Every disagreement is listed with the XML lines of our source.

Disagreements are of two kinds. A "form" disagreement is in hyphenation,
accents or capitals only ("pond-side" against "pondside"). A "word"
disagreement changes a word. Each word disagreement was read: where our source
is wrong or the reading could not be settled, it is listed in
data/transcription_slips.tsv, and any passage containing it is dropped. The
others were judged errors of the second transcription (most are OCR slips such
as "cast" for "east").

A side of a pair counts as checked if all its XML lines fall in a poem that was
compared.
"""

import collections
import difflib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import candidates  # noqa: E402
import texts  # noqa: E402
from normalize import normalize  # noqa: E402

OUT = os.path.join(texts.ROOT, "data", "pairs", "transcription_check.json")

# (our source, second transcription, how poems are paired)
CHECKS = [
    ("wa_lg1855", "ws_log1855", "order"),
    ("wa_lg1891", "pg1322", "title"),
]

_TOKEN = re.compile(r"[^\W_]+(?:['-][^\W_]+)*", re.UNICODE)


def _title(section):
    title = texts.poem_of(section)
    title = re.sub(r"\[[^\]]*\]", "", title)
    return re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", title.lower())).strip()


def _poems(source, by):
    poems = collections.OrderedDict()
    for block in candidates.aligned_blocks(source):
        key = texts.poem_of(block.section) if by == "order" else _title(block.section)
        for m in _TOKEN.finditer(normalize(block.text)):
            poems.setdefault(key, []).append((m.group(0), block))
    return poems


def _plain(word):
    """A word without hyphens, accents or capitals."""
    word = unicodedata.normalize("NFKD", word.lower())
    return "".join(c for c in word if c.isalnum())


def compare(ours_id, other_id, by):
    ours, other = texts.load_source(ours_id), texts.load_source(other_id)
    p_ours, p_other = _poems(ours, by), _poems(other, by)
    if by == "order":
        pairs = list(zip(p_ours.items(), p_other.items()))
    else:
        pairs = [((k, v), (k, p_other[k])) for k, v in p_ours.items() if k in p_other]
    covered, spots = [], []
    for (k_ours, toks_ours), (k_other, toks_other) in pairs:
        lines = [b.lines for _, b in toks_ours if b.lines]
        covered.append({"poem": texts.poem_of(toks_ours[0][1].section), "second": k_other,
                        "lines": [min(l[0] for l in lines), max(l[1] for l in lines)]})
        a = [w for w, _ in toks_ours]
        b = [w for w, _ in toks_other]
        matcher = difflib.SequenceMatcher(None, [w.lower() for w in a], [w.lower() for w in b], autojunk=False)
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            if op == "equal":
                continue
            ours_words, other_words = a[i1:i2], b[j1:j2]
            at = toks_ours[min(i1, len(toks_ours) - 1)][1]
            kind = "form" if _plain("".join(ours_words)) == _plain("".join(other_words)) else "word"
            spots.append({"lines": list(at.lines), "kind": kind,
                          "ours": " ".join(ours_words), "second": " ".join(other_words)})
    return {"second": other_id, "paired_by": by, "poems_compared": covered, "disagreements": spots}


def side_checked(report, source_id, raw_lines):
    """True if a side's lines lie inside one compared poem."""
    entry = report.get(source_id)
    if not entry or not raw_lines:
        return False
    return any(p["lines"][0] <= raw_lines[0] and raw_lines[1] <= p["lines"][1] for p in entry["poems_compared"])


def load(path=OUT):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def main():
    report = {}
    for ours, other, by in CHECKS:
        report[ours] = compare(ours, other, by)
        r = report[ours]
        kinds = collections.Counter(s["kind"] for s in r["disagreements"])
        print("%-10s against %-10s poems compared %3d, disagreements: %d in words, %d in form" % (
            ours, other, len(r["poems_compared"]), kinds["word"], kinds["form"]))
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print("written to %s" % os.path.relpath(OUT, texts.ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
