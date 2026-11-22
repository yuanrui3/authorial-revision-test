#!/usr/bin/env python3
"""Compare a source with a second transcription of the same edition.

Usage (from the project root):

    python3 -I src/transcheck.py          # writes data/pairs/transcription_check.json

A raw file is a transcription, and reading a passage against it cannot catch an
error the transcriber made (docs/spec.md section 5). Where a second
transcription of the same edition exists, the two are compared word by word:
Whitman poem by poem, Shelley and Coleridge paragraph by paragraph or stanza by
stanza, aligned as in src/candidates.py. Every disagreement is listed with the
lines of our source.

The Frankenstein Variorum's licences conflict (data/sources.md), so for it only
our own words and the counts are written out, never its readings.

Disagreements are of two kinds. A "form" disagreement is in hyphenation,
accents or capitals only ("pond-side" against "pondside"). A "word"
disagreement changes a word. Each word disagreement was read: where our source
is wrong or the reading could not be settled, it is listed in
data/transcription_slips.tsv, and any passage containing it is dropped. The
others were judged errors of the second transcription (most are OCR slips such
as "cast" for "east").

A side of a pair counts as checked if all its lines fall in one stretch that was
compared, and every word disagreement inside it has been read (for the pairs in
the sample).
"""

import collections
import difflib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import align  # noqa: E402
import candidates  # noqa: E402
import texts  # noqa: E402
from normalize import normalize, words  # noqa: E402

OUT = os.path.join(texts.ROOT, "data", "pairs", "transcription_check.json")

# (our source, second transcription, how they are paired, publish the second's readings)
CHECKS = [
    ("wa_lg1855", "ws_log1855", "order", True),
    ("wa_lg1891", "pg1322", "title", True),
    ("pg41445", "fv_chapters:f1818", "blocks", False),
    ("pg42324", "fv_chapters:f1831", "blocks", False),
    ("pg9622", "ws_rime1798", "blocks", True),
]

_ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10,
          "xi": 11, "xii": 12, "xiii": 13, "xiv": 14, "xv": 15, "xvi": 16, "xvii": 17, "xviii": 18,
          "xix": 19, "xx": 20, "xxi": 21, "xxii": 22, "xxiii": 23, "xxiv": 24}


def _variorum_order(name):
    """f1818_vol_2_chapter_ix.xml -> (2, 2, 9): volume, kind, number."""
    stem = name[:-4]
    vol = int(re.search(r"_vol_(\d)", stem).group(1)) if "_vol_" in stem else 1
    if "preface" in stem or "introduction" in stem:
        return (vol, 0, 0)
    kind, number = stem.rsplit("_", 2)[-2:]
    return (vol, 1 if kind == "letter" else 2, _ROMAN[number])


def load_variorum(edition):
    """Paragraph blocks of the Variorum's transcription of one edition, in reading
    order: the text of every <p> and <l> in the body, with headings and notes
    left out and page breaks inside words closed."""
    import html
    item = next(i for i in texts.read_manifest()["items"] if i["id"] == "fv_chapters")
    names = sorted((f["file"] for f in item["files"] if f["file"].startswith(edition + "_")), key=_variorum_order)
    blocks = []
    for name in names:
        rel = item["dest_dir"] + "/" + name
        raw = texts._read(rel)
        if re.search(r"<!(DOCTYPE|ENTITY)", raw):
            raise ValueError("refusing %s: DOCTYPE or ENTITY declaration" % name)
        body = raw[raw.index("<body"):raw.index("</body>")]
        body = re.sub(r"<note\b.*?</note>", "", body, flags=re.S)
        body = re.sub(r"<head\b.*?</head>", "", body, flags=re.S)
        body = re.sub(r"\s*<pb\b[^>]*/>\s*(?=\w)", lambda m: "" if m.string[m.start() - 1:m.start()].isalpha() else " ", body)
        for m in re.finditer(r"<(p|l)\b[^>]*>(.*?)</\1>", body, flags=re.S):
            text = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
            text = re.sub(r"\s+", " ", text).strip()
            if words(text):
                blocks.append(texts.Block(text, "prose", name[:-4], rel))
    return blocks


def _second_blocks(second_id):
    if second_id.startswith("fv_chapters:"):
        return load_variorum(second_id.split(":", 1)[1])
    return candidates.aligned_blocks(texts.load_source(second_id))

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


def compare_blocks(ours_id, other_id, publish_second):
    """Align two transcriptions of one edition block by block, then word by word."""
    ours = candidates.aligned_blocks(texts.load_source(ours_id))
    other = _second_blocks(other_id)
    a_tok = [words(b.text) for b in ours]
    b_tok = [words(b.text) for b in other]
    anchors = align.mutual_anchors(a_tok, b_tok, n=3)
    units, _ = align.align_segment(list(range(len(ours))), list(range(len(other))), a_tok, b_tok, anchors)
    covered, spots, compared = [], [], 0
    for unit in units:
        if unit is None or not unit[0] or not unit[1]:
            continue
        compared += len(unit[0])
        lines = [ours[k].lines for k in unit[0]]
        lo, hi = lines[0][0], lines[-1][1]
        if covered and covered[-1]["lines"][1] < lo and covered[-1]["next"] == unit[0][0]:
            covered[-1]["lines"][1] = hi
        else:
            covered.append({"lines": [lo, hi]})
        covered[-1]["next"] = unit[0][-1] + 1
        a = [w for k in unit[0] for w in _TOKEN.findall(normalize(ours[k].text))]
        b = [w for k in unit[1] for w in _TOKEN.findall(normalize(other[k].text))]
        matcher = difflib.SequenceMatcher(None, [w.lower() for w in a], [w.lower() for w in b], autojunk=False)
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            if op == "equal":
                continue
            kind = "form" if _plain("".join(a[i1:i2])) == _plain("".join(b[j1:j2])) else "word"
            at = ours[unit[0][0]]
            # the line of the first block of the unit whose words reach i1
            count, line = 0, at.lines
            for k in unit[0]:
                n = len(_TOKEN.findall(normalize(ours[k].text)))
                if count + n > i1 or k == unit[0][-1]:
                    line = ours[k].lines
                    break
                count += n
            spots.append({"lines": list(line), "kind": kind, "ours": " ".join(a[i1:i2]),
                          "second": " ".join(b[j1:j2]), "context": " ".join(a[max(0, i1 - 5):i1])})
    for c in covered:
        c.pop("next", None)
    return {"second": other_id, "paired_by": "blocks", "blocks_compared": compared, "blocks": len(ours),
            "poems_compared": covered, "disagreements": spots, "second_readings_published": publish_second}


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
    for ours, other, by, publish in CHECKS:
        report[ours] = compare_blocks(ours, other, publish) if by == "blocks" else compare(ours, other, by)
        r = report[ours]
        if not publish:
            for spot in r["disagreements"]:
                del spot["second"]
        kinds = collections.Counter(s["kind"] for s in r["disagreements"])
        print("%-10s against %-18s stretches compared %3d, disagreements: %d in words, %d in form" % (
            ours, other, len(r["poems_compared"]), kinds["word"], kinds["form"]))
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print("written to %s" % os.path.relpath(OUT, texts.ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
