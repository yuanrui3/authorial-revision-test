#!/usr/bin/env python3
"""Which edition does Gutenberg #177 follow? Compare it with the 1877 Osgood scan.

Usage (from the project root):

    python3 -I src/editioncheck.py        # writes data/pairs/edition_check.json

Gutenberg #177, the early text of *The American*, names no edition. The Internet
Archive holds the OCR of a scan of the first American book edition (Boston,
Osgood, 1877; raw source ia_american1877). For every James pair in the sample
(data/pairs/sample.json), the early passage is found in the OCR and the two are
aligned word by word. Each disagreement is sorted by rule:

- "form": the same letters, split or joined differently ("ill-made", "illmade");
- "ocr": the OCR word looks like a misreading of the #177 word (similar letters,
  or digits or stray marks where letters should be), the kind of noise the OCR has
  throughout;
- "word": anything else. These are read by hand; a real difference between #177
  and the 1877 text would show here.

Every disagreement was read by hand, whatever its kind. Where #177 is wrong, or
the reading could not be settled, the spot is listed in
data/transcription_slips.tsv, which makes the passage ineligible. The other
differences are OCR noise or readings of the later printing #177 follows (see
data/sources.md). src/build.py then records the early side as checked.

No text from the scan enters the dataset. The OCR is used only to compare.
Run it after src/sample.py and before src/build.py.
"""

import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import candidates  # noqa: E402
import sample  # noqa: E402
import texts  # noqa: E402
from normalize import normalize, words  # noqa: E402

ROOT = texts.ROOT
WORK = "james-the-american"
OUT = os.path.join(ROOT, "data", "pairs", "edition_check.json")
SOURCE = "ia_american1877"
RUN = 5


def ocr_tokens():
    """Word tokens of the OCR, with line-end hyphens closed."""
    item = next(i for i in texts.read_manifest()["items"] if i["id"] == SOURCE)
    raw = texts._read(item["dest"])
    raw = re.sub(r"(\w)-[ \t]*\n\s*(?=\w)", r"\1", raw)
    return words(normalize(raw))


def locate(passage, ocr, index):
    """The OCR range most likely to hold the passage, or None."""
    offsets = {}
    for i in range(len(passage) - RUN + 1):
        for j in index.get(tuple(passage[i:i + RUN]), ()):
            offsets[j - i] = offsets.get(j - i, 0) + 1
    if not offsets:
        return None
    start = max(offsets.items(), key=lambda kv: (kv[1], -kv[0]))[0]
    lo = max(0, start - 40)
    return lo, min(len(ocr), start + len(passage) + 40)


def classify(ours, theirs):
    a, b = "".join(ours), "".join(theirs)
    if a == b:
        return "form"
    if not ours or not theirs:
        return "ocr" if all(len(t) <= 2 or re.search(r"\d", t) for t in ours + theirs) else "word"
    if re.search(r"\d", b) and not re.search(r"\d", a):
        return "ocr"
    if difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() >= 0.6:
        return "ocr"
    return "word"


def compare(passage, ocr, lo, hi):
    window = ocr[lo:hi]
    matcher = difflib.SequenceMatcher(None, passage, window, autojunk=False)
    blocks = [m for m in matcher.get_matching_blocks() if m.size]
    first, last = blocks[0].b, blocks[-1].b + blocks[-1].size
    window = window[first:last]
    matcher = difflib.SequenceMatcher(None, passage, window, autojunk=False)
    spots = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            continue
        ours, theirs = passage[i1:i2], window[j1:j2]
        spots.append({"kind": classify(ours, theirs), "gutenberg": " ".join(ours), "ocr": " ".join(theirs),
                      "context": " ".join(passage[max(0, i1 - 5):i1])})
    return matcher.ratio(), spots


def main():
    ocr = ocr_tokens()
    index = {}
    for j in range(len(ocr) - RUN + 1):
        index.setdefault(tuple(ocr[j:j + RUN]), []).append(j)
    with open(sample.SAMPLE, encoding="utf-8") as handle:
        chosen = [cid for cid in sample.selected(json.load(handle)) if cid.startswith(WORK + "-")]
    with open(candidates.CANDIDATES, encoding="utf-8") as handle:
        records = dict((r["candidate_id"], r) for r in map(json.loads, handle))
    work = next(w for w in candidates.load_works() if w["id"] == WORK)
    aligned = candidates.align_work(work)
    report = {"source": SOURCE, "compared_with": work["early"], "pairs": {}}
    totals = {"form": 0, "ocr": 0, "word": 0}
    n_words = 0
    for cid in sorted(chosen):
        first, last = records[cid]["early_blocks"]
        text, _ = candidates.side_text(aligned["early"], aligned["e_blocks"][first:last + 1])
        passage = words(text)
        n_words += len(passage)
        where = locate(passage, ocr, index)
        if where is None:
            report["pairs"][cid] = {"found": False}
            print("%s: not found in the OCR" % cid)
            continue
        ratio, spots = compare(passage, ocr, *where)
        for s in spots:
            totals[s["kind"]] += 1
        report["pairs"][cid] = {"found": True, "words": len(passage), "agreement": round(ratio, 4),
                                "disagreements": spots}
    report["summary"] = {"pairs": len(report["pairs"]), "words": n_words, "disagreements": totals}
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    found = [v for v in report["pairs"].values() if v["found"]]
    print("%d of %d James passages found in the OCR; %d words" % (len(found), len(report["pairs"]), n_words))
    print("mean word agreement %.4f; lowest %.4f" % (
        sum(v["agreement"] for v in found) / len(found), min(v["agreement"] for v in found)))
    print("disagreements: %(form)d in form, %(ocr)d OCR-like, %(word)d in words" % totals)
    print("written to %s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
