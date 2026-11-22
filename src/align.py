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

The command line above is milestone 1's candidate finder and works one block at
a time. Milestone 2 adds align_segment(), which cuts two editions into units
that may merge or split blocks; src/candidates.py uses it.
"""

import argparse
import bisect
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
    return best_matches([words(t) for t in early_texts], [words(t) for t in late_texts], n, shortlist)


def best_matches(early_tokens, late_tokens, n=3, shortlist=5):
    """For each early token list, the late one most similar to it: (index or None, ratio)."""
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
        # Ties are broken by block number, never by the order of a hash set,
        # so that every run gives the same matches.
        for j, _ in sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[:shortlist]:
            ratio = similarity(tokens, late_tokens[j])
            if ratio > best[1]:
                best = (j, ratio)
        result.append(best)
    return result


# ---------------------------------------------------------------------------
# Units that may merge or split blocks (milestone 2)
# ---------------------------------------------------------------------------

ANCHOR_RATIO = 0.6          # an anchor block pair shares at least this much
MAX_WINDOW_TOKENS = 30000   # a window larger than this is left unaligned


def mutual_anchors(early_tokens, late_tokens, n=3, min_ratio=ANCHOR_RATIO):
    """Block pairs (i, j) that are each other's best match, with ratio >= min_ratio."""
    forward = best_matches(early_tokens, late_tokens, n)
    backward = best_matches(late_tokens, early_tokens, n)
    return [(i, j) for i, (j, ratio) in enumerate(forward)
            if j is not None and ratio >= min_ratio and backward[j][0] == i]


def increasing_chain(pairs):
    """The longest run of (i, j) pairs that increases in both i and j."""
    pairs = sorted(set(pairs))
    tails, tail_at, previous = [], [], [None] * len(pairs)
    for k, (i, j) in enumerate(pairs):
        pos = bisect.bisect_left(tails, j)
        # Pairs sharing an i must not chain to each other.
        while pos > 0 and pairs[tail_at[pos - 1]][0] == i:
            pos -= 1
        if pos == len(tails):
            tails.append(j)
            tail_at.append(k)
        elif j < tails[pos]:
            tails[pos] = j
            tail_at[pos] = k
        else:
            continue
        previous[k] = tail_at[pos - 1] if pos else None
    chain = []
    k = tail_at[-1] if tail_at else None
    while k is not None:
        chain.append(pairs[k])
        k = previous[k]
    return chain[::-1]


def _flatten(token_lists):
    flat, bounds = [], [0]
    for tokens in token_lists:
        if not tokens:
            raise ValueError("a block with no word tokens cannot be aligned")
        flat.extend(tokens)
        bounds.append(len(flat))
    return flat, dict((b, k) for k, b in enumerate(bounds))


def window_units(early_tokens, late_tokens):
    """Cut a window of blocks into units.

    The words of the window are aligned with difflib. A unit boundary is placed
    where a block boundary on the early side meets a block boundary on the late
    side on the alignment path. Where one edition joined two paragraphs or split
    a stanza, the boundaries do not meet there, so the unit takes every block
    involved. A block cut or added whole becomes a unit with one empty side.

    Returns a list of (early block offsets, late block offsets) within the window.
    """
    e_flat, e_at = _flatten(early_tokens)
    l_flat, l_at = _flatten(late_tokens)
    points = []
    opcodes = difflib.SequenceMatcher(None, e_flat, l_flat, autojunk=False).get_opcodes()
    for op, i1, i2, j1, j2 in slide_gaps(opcodes, e_flat, l_flat, e_at, l_at):
        if op == "equal":
            path = [(i1 + k, j1 + k) for k in range(i2 - i1 + 1)]
        else:
            path = [(i1, j1), (i2, j2)]
        for i, j in path:
            if i in e_at and j in l_at:
                cut = (e_at[i], l_at[j])
                if not points or points[-1] != cut:
                    points.append(cut)
    return [(list(range(a0, a1)), list(range(b0, b1)))
            for (a0, b0), (a1, b1) in zip(points, points[1:])]


MAX_SLIDE = 50


def slide_gaps(opcodes, a, b, a_cuts, b_cuts):
    """Move each pure insertion or deletion to the place that meets block boundaries.

    When an added run of words begins with the same words that follow it, it can
    sit in several places that are equally good alignments ("straw. [I saw him.]
    I do not" or "straw. I [saw him. I] do not"). difflib picks one without
    regard to paragraphs. This picks the place where most of the run's two ends
    fall on a boundary in both texts, keeping difflib's place on a tie.
    """
    ops = [list(op) for op in opcodes]

    def cuts(i1, i2, j1, j2):
        return int(i1 in a_cuts and j1 in b_cuts) + int(i2 in a_cuts and j2 in b_cuts)

    k = 0
    while k < len(ops):
        tag, i1, i2, j1, j2 = ops[k]
        if tag not in ("insert", "delete"):
            k += 1
            continue
        prev = ops[k - 1] if k > 0 and ops[k - 1][0] == "equal" else None
        nxt = ops[k + 1] if k + 1 < len(ops) and ops[k + 1][0] == "equal" else None
        seq, lo, hi = (b, j1, j2) if tag == "insert" else (a, i1, i2)
        best, best_cuts = 0, cuts(i1, i2, j1, j2)
        # Slide right while the word after the run equals the run's first word.
        room = min(MAX_SLIDE, nxt[2] - nxt[1]) if nxt else 0
        for d in range(1, room + 1):
            if seq[lo + d - 1] != seq[hi + d - 1]:
                break
            c = cuts(i1 + d, i2 + d, j1 + d, j2 + d)
            if c > best_cuts:
                best, best_cuts = d, c
        room = min(MAX_SLIDE, prev[2] - prev[1]) if prev else 0
        for d in range(1, room + 1):
            if seq[hi - d] != seq[lo - d]:
                break
            c = cuts(i1 - d, i2 - d, j1 - d, j2 - d)
            if c > best_cuts:
                best, best_cuts = -d, c
        if best:
            d = best
            ops[k] = [tag, i1 + d, i2 + d, j1 + d, j2 + d]
            if d > 0:
                if prev:
                    prev[2] += d
                    prev[4] += d
                else:
                    ops.insert(k, ["equal", i1, i1 + d, j1, j1 + d])
                    k += 1
                nxt = ops[k + 1]
                nxt[1] += d
                nxt[3] += d
                if nxt[1] == nxt[2]:
                    del ops[k + 1]
            else:
                prev[2] += d
                prev[4] += d
                if prev[1] == prev[2]:
                    del ops[k - 1]
                    k -= 1
                if nxt:
                    nxt[1] += d
                    nxt[3] += d
                else:
                    ops.insert(k + 1, ["equal", i2 + d, i2, j2 + d, j2])
        k += 1
    return [tuple(op) for op in ops]


def _cut_holds(early_tokens, late_tokens):
    """True if two adjacent block pairs keep their boundary in the word alignment."""
    return len(window_units(early_tokens, late_tokens)) == 2


def align_segment(early_ids, late_ids, early_tokens, late_tokens, anchors):
    """Cut a stretch of two editions that keep the same order into units.

    early_ids and late_ids are the block numbers of the stretch, in order;
    early_tokens and late_tokens hold the word tokens of every block; anchors are
    (early, late) block pairs from mutual_anchors(). The longest increasing chain
    of anchors splits the stretch into windows wherever two anchors sit side by
    side in both editions and the word alignment agrees that the boundary between
    them holds. Each window is then cut by window_units().

    Returns units as (early block numbers, late block numbers), in order, with
    None where a window was left unaligned because it was too large, and the
    number of such windows.
    """
    e_pos = dict((b, k) for k, b in enumerate(early_ids))
    l_pos = dict((b, k) for k, b in enumerate(late_ids))
    local = [(e_pos[i], l_pos[j]) for i, j in anchors if i in e_pos and j in l_pos]
    chain = increasing_chain(local)
    cuts = [(0, 0)]
    for (a, b), (c, d) in zip(chain, chain[1:]):
        if c == a + 1 and d == b + 1 and _cut_holds(
                [early_tokens[early_ids[a]], early_tokens[early_ids[c]]],
                [late_tokens[late_ids[b]], late_tokens[late_ids[d]]]):
            cuts.append((c, d))
    cuts.append((len(early_ids), len(late_ids)))

    units, skipped = [], 0
    for (a0, b0), (a1, b1) in zip(cuts, cuts[1:]):
        e_win, l_win = early_ids[a0:a1], late_ids[b0:b1]
        if not e_win or not l_win or (len(e_win) == 1 and len(l_win) == 1):
            units.append((list(e_win), list(l_win)))
            continue
        size = max(sum(len(early_tokens[b]) for b in e_win), sum(len(late_tokens[b]) for b in l_win))
        if size > MAX_WINDOW_TOKENS:
            skipped += 1
            units.append(None)      # a gap: nothing may be grouped across it
            continue
        for e_off, l_off in window_units([early_tokens[b] for b in e_win],
                                         [late_tokens[b] for b in l_win]):
            units.append(([e_win[k] for k in e_off], [l_win[k] for k in l_off]))
    return units, skipped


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
