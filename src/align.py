#!/usr/bin/env python3
"""Find which block of the late text each block of the early text became.

Usage (from the project root):

    python3 -I src/align.py pg41445 pg42324                 # candidate pairs
    python3 -I src/align.py pg9622 pg29091 --all --shingle 2  # every block, in order
    python3 -I src/align.py pg41445 pg42324 --diff          # with word-level diffs

The match is a fuzzy join. Each late block is indexed by its word n-grams. For
an early block, the late blocks sharing most n-grams are compared with difflib
and the best one is kept. A block that was moved still finds its partner, and a
block that was cut or wholly rewritten finds none.

This is the candidate finder for milestone 1. It works one block at a time and
does not merge or split blocks; milestone 2 needs that.
"""

import argparse
import collections
import difflib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from normalize import normalize, words, word_count  # noqa: E402


def shingles(tokens, n):
    return set(tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1))


def similarity(tokens_a, tokens_b):
    """Share of word tokens the two sequences have in common, in order (0 to 1)."""
    return difflib.SequenceMatcher(None, tokens_a, tokens_b, autojunk=False).ratio()


def fuzzy_join(early_texts, late_texts, n=3, shortlist=5):
    """Return one (late_index or None, ratio) per early text."""
    early_tokens = [words(t) for t in early_texts]
    late_tokens = [words(t) for t in late_texts]
    index = collections.defaultdict(set)
    for j, tokens in enumerate(late_tokens):
        for sh in shingles(tokens, n):
            index[sh].add(j)
    result = []
    for tokens in early_tokens:
        votes = collections.Counter()
        for sh in shingles(tokens, n):
            for j in index.get(sh, ()):
                votes[j] += 1
        best = (None, 0.0)
        for j, _ in votes.most_common(shortlist):
            ratio = similarity(tokens, late_tokens[j])
            if ratio > best[1]:
                best = (j, ratio)
        result.append(best)
    return result


def word_diff(early, late):
    """Inline word diff: [-removed-] and {+added+}."""
    a, b = early.split(), late.split()
    out = []
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            out.extend(a[i1:i2])
            continue
        if i2 > i1:
            out.append("[-" + " ".join(a[i1:i2]) + "-]")
        if j2 > j1:
            out.append("{+" + " ".join(b[j1:j2]) + "+}")
    return " ".join(out)


def main(argv=None):
    import texts

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("early")
    parser.add_argument("late")
    parser.add_argument("--shingle", type=int, default=3, help="n-gram size (use 2 for short stanzas)")
    parser.add_argument("--min-ratio", type=float, default=0.35)
    parser.add_argument("--max-ratio", type=float, default=0.97)
    parser.add_argument("--min-words", type=int, default=40)
    parser.add_argument("--max-words", type=int, default=200)
    parser.add_argument("--section", help="only early blocks in this section")
    parser.add_argument("--all", action="store_true", help="list every early block in order, unfiltered")
    parser.add_argument("--diff", action="store_true", help="print a word diff under each pair")
    parser.add_argument("--brief", action="store_true", help="one line per block")
    args = parser.parse_args(argv)

    early = texts.load_source(args.early)
    late = texts.load_source(args.late)
    e_blocks = early.content_blocks()
    l_blocks = late.content_blocks()
    e_texts = [normalize(b.text) for b in e_blocks]
    l_texts = [normalize(b.text) for b in l_blocks]
    matches = fuzzy_join(e_texts, l_texts, n=args.shingle)

    shown = 0
    for i, (j, ratio) in enumerate(matches):
        block = e_blocks[i]
        if args.section and block.section != args.section:
            continue
        wc_e = word_count(e_texts[i])
        wc_l = word_count(l_texts[j]) if j is not None else 0
        if not args.all:
            if j is None or not (args.min_ratio <= ratio <= args.max_ratio):
                continue
            if not (args.min_words <= wc_e <= args.max_words and args.min_words <= wc_l <= args.max_words):
                continue
        shown += 1
        late_section = l_blocks[j].section if j is not None else "-"
        if args.brief:
            print("%4d -> %4s %.2f %3d/%3d %-9s| %-44s| %s" % (
                i, j if j is not None else "-", ratio, wc_e, wc_l, block.section[:9],
                e_texts[i].replace("\n", " / ")[:44],
                l_texts[j].replace("\n", " / ")[:44] if j is not None else ""))
            continue
        print("%5d -> %5s  ratio %.2f  words %3d/%3d  %s | %s" % (
            i, j if j is not None else "-", ratio, wc_e, wc_l, block.section, late_section))
        head_e = e_texts[i].replace("\n", " / ")[:78]
        head_l = l_texts[j].replace("\n", " / ")[:78] if j is not None else ""
        print("        E: %s" % head_e)
        print("        L: %s" % head_l)
        if args.diff and j is not None:
            print("        D: %s" % word_diff(e_texts[i], l_texts[j]))
    print("%d of %d early blocks shown" % (shown, len(matches)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
