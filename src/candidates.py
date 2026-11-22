#!/usr/bin/env python3
"""Align the two editions of every work and list each candidate pair.

Usage (from the project root):

    python3 -I src/candidates.py                 # all works; writes candidates.jsonl
    python3 -I src/candidates.py --work james-the-american --show 5

The works are listed in data/works.json. For each work, every block of the early
edition is matched to the late edition (src/align.py), the editions are cut into
units that may merge or split blocks, and the units become passages: one unit per
passage in prose, consecutive units grouped until both sides reach 40 words in
verse (docs/spec.md section 2.1). Every passage with text on both sides is a
candidate. A candidate is eligible if it passes the rules of section 2.1; if not,
the record says which rule it failed.

Writes data/pairs/candidates.jsonl, one line per candidate, without passage text.
Every candidate is rebuilt from the raw files by src/build.py.
"""

import argparse
import collections
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import align  # noqa: E402
import texts  # noqa: E402
from normalize import normalize, words, word_count  # noqa: E402

ROOT = texts.ROOT
WORKS = os.path.join(ROOT, "data", "works.json")
SLIPS = os.path.join(ROOT, "data", "transcription_slips.tsv")
CANDIDATES = os.path.join(ROOT, "data", "pairs", "candidates.jsonl")

MIN_WORDS, MAX_WORDS = 40, 200
MIN_SIMILARITY = 0.30
MIN_CHANGED_TOKENS = 3


def load_works(path=WORKS):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)["works"]


def aligned_blocks(source):
    """The blocks of a source that take part in alignment: content with words."""
    return [b for b in source.content_blocks() if words(b.text)]


def key(block):
    """The chapter, part or poem a block belongs to. A passage stays inside one."""
    return texts.poem_of(block.section)


_SPACED_CONTRACTION = re.compile(r"(?<=\w) (?=(?:n't|'d|'ve|'s|'ll|'re|'m)\b)")
# Words that begin with an apostrophe because a letter is left out.
ELISIONS = {"'tis", "'twas", "'twere", "'twill", "'gan", "'em", "'bideth", "'neath", "'mid", "'mongst", "'gainst"}
_OPENING_SINGLE = re.compile(r"(?<![\w'])'(?=[A-Za-z])")
_CLOSING_SINGLE = re.compile(r"(?<=[.,!?;:—)])'|(?<=[A-Za-z])'(?=—)")


def _drop_quotation_marks(text):
    """Remove quotation marks, double and single, and keep apostrophes."""
    text = text.replace('"', "")

    def opening(match):
        word = re.match(r"'[A-Za-z]+", text[match.start():]).group(0).lower()
        return "'" if word in ELISIONS else ""

    text = _OPENING_SINGLE.sub(opening, text)
    return _CLOSING_SINGLE.sub("", text)


def apply_house_style(text, rules):
    """Undo a printer's convention that the other edition does not share."""
    if "spaced_contractions" in rules:
        # The New York Edition prints "did n't", "she 'd". Join them.
        text = _SPACED_CONTRACTION.sub("", text)
    if "quotation_marks" in rules:
        # The 1798 Rime repeats an opening mark at the head of every line of a
        # speech and rarely closes one; the 1834 text as printed in 1912 uses
        # single marks and closes them. Both are dropped; apostrophes stay.
        text = _drop_quotation_marks(text)
    return text


def load_slips(path=SLIPS):
    """Known transcription slips and unresolved readings, by source id."""
    import csv
    slips = collections.defaultdict(list)
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                slips[row["source"]].append(row)
    return slips


def slips_in(slips, source_id, blocks, text):
    """The slips of a source that fall inside a passage: the text matches and the
    passage covers the slip's XML lines or chapter."""
    found = []
    lines = [b.lines for b in blocks if b.lines]
    sections = set(b.section for b in blocks)
    for slip in slips.get(source_id, []):
        if slip["text"] not in text:
            continue
        where = slip["where"]
        if "-" in where and where.replace("-", "").isdigit():
            lo, hi = map(int, where.split("-"))
            if not any(a <= hi and b >= lo for a, b in lines):
                continue
        elif where != "*" and where not in sections:
            continue
        found.append(slip)
    return found


def side_text(source, blocks):
    """(text as shown to models, text as transcribed) for a run of blocks."""
    text = texts.SEPARATOR.join(normalize(b.text) for b in blocks)
    text = apply_house_style(text, source.meta.get("house_style", []))
    return text, texts.SEPARATOR.join(b.text for b in blocks)


def token_changes(early, late):
    """Word tokens removed plus word tokens added between two versions."""
    a, b = words(early), words(late)
    changed = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            changed += (i2 - i1) + (j2 - j1)
    return changed


def similarity(early, late):
    return align.similarity(words(early), words(late))


# ---------------------------------------------------------------------------
# Alignment of one work
# ---------------------------------------------------------------------------

def segments(work, e_blocks, l_blocks, anchors):
    """Stretches of the two editions that keep the same order.

    'whole': the editions as a whole. 'poem': each early poem with the late poem
    that holds most of its anchors.
    """
    if work["segments"] == "whole":
        return [(list(range(len(e_blocks))), list(range(len(l_blocks))))], []
    e_by_key, l_by_key = collections.OrderedDict(), collections.OrderedDict()
    for i, b in enumerate(e_blocks):
        e_by_key.setdefault(key(b), []).append(i)
    for j, b in enumerate(l_blocks):
        l_by_key.setdefault(key(b), []).append(j)
    votes = collections.defaultdict(collections.Counter)
    for i, j in anchors:
        votes[key(e_blocks[i])][key(l_blocks[j])] += 1
    found, report, used = [], [], {}
    for e_key, e_ids in e_by_key.items():
        if not votes[e_key]:
            report.append((e_key, None, 0, 0))
            continue
        l_key, n = sorted(votes[e_key].items(), key=lambda kv: (-kv[1], kv[0]))[0]
        if l_key in used:
            raise ValueError("early poems %r and %r both map to %r" % (used[l_key], e_key, l_key))
        used[l_key] = e_key
        found.append((e_ids, l_by_key[l_key]))
        report.append((e_key, l_key, n, sum(votes[e_key].values())))
    return found, report


def group_verse(units, e_blocks, l_blocks):
    """Group consecutive verse units until both sides reach MIN_WORDS words.

    A group starts and ends with a unit that has text on both sides; a stanza
    cut or added whole inside a group stays in it. A group does not cross a gap
    left by the aligner or a boundary between poems or parts.
    """
    groups, current = [], []

    def words_of(ids, blocks):
        return sum(word_count(normalize(blocks[k].text)) for k in ids)

    def close():
        while current and not (current[-1][0] and current[-1][1]):
            current.pop()
        if current:
            groups.append(current[:])
        del current[:]

    for unit in units:
        if unit is None:
            close()
            continue
        e_ids, l_ids = unit
        two_sided = bool(e_ids) and bool(l_ids)
        if current:
            e_keys = set(key(e_blocks[k]) for u in current + [unit] for k in u[0])
            l_keys = set(key(l_blocks[k]) for u in current + [unit] for k in u[1])
            if len(e_keys) > 1 or len(l_keys) > 1:
                close()
        if not current and not two_sided:
            continue
        current.append(unit)
        e_all = [k for u in current for k in u[0]]
        l_all = [k for u in current for k in u[1]]
        if two_sided and words_of(e_all, e_blocks) >= MIN_WORDS and words_of(l_all, l_blocks) >= MIN_WORDS:
            close()
    close()
    return [([k for u in g for k in u[0]], [k for u in g for k in u[1]], len(g)) for g in groups]


def align_work(work):
    """Align one work. Returns a dict with the sources, blocks, passages and stats."""
    early = texts.load_source(work["early"])
    late = texts.load_source(work["late"])
    e_blocks, l_blocks = aligned_blocks(early), aligned_blocks(late)
    e_tokens = [words(b.text) for b in e_blocks]
    l_tokens = [words(b.text) for b in l_blocks]
    anchors = align.mutual_anchors(e_tokens, l_tokens, n=work["shingle"])
    segs, seg_report = segments(work, e_blocks, l_blocks, anchors)

    units, skipped = [], 0
    for e_ids, l_ids in segs:
        seg_units, seg_skipped = align.align_segment(e_ids, l_ids, e_tokens, l_tokens, anchors)
        units.extend(seg_units)
        units.append(None)          # segments are never grouped together
        skipped += seg_skipped

    if work["genre"] == "poetry":
        passages = group_verse(units, e_blocks, l_blocks)
    else:
        passages = [(u[0], u[1], 1) for u in units if u is not None and u[0] and u[1]]

    real = [u for u in units if u is not None]
    stats = {
        "early_blocks": len(e_blocks),
        "late_blocks": len(l_blocks),
        "anchors": len(anchors),
        "units": len(real),
        "units_two_sided": sum(1 for u in real if u[0] and u[1]),
        "units_early_only": sum(1 for u in real if u[0] and not u[1]),
        "units_late_only": sum(1 for u in real if u[1] and not u[0]),
        "units_merging_blocks": sum(1 for u in real if u[0] and u[1] and (len(u[0]) > 1 or len(u[1]) > 1)),
        "windows_skipped": skipped,
        "early_blocks_aligned": sum(len(u[0]) for u in real if u[0] and u[1]),
        "late_blocks_aligned": sum(len(u[1]) for u in real if u[0] and u[1]),
    }
    return {"work": work, "early": early, "late": late, "e_blocks": e_blocks, "l_blocks": l_blocks,
            "passages": passages, "stats": stats, "segments": seg_report}


# ---------------------------------------------------------------------------
# One candidate
# ---------------------------------------------------------------------------

def where(blocks):
    lines = [b.lines for b in blocks if b.lines]
    pages = []
    for b in blocks:
        for p in b.pages:
            if p not in pages:
                pages.append(p)
    out = {}
    if lines:
        out["raw_lines"] = [min(l[0] for l in lines), max(l[1] for l in lines)]
    if pages:
        out["scan_pages"] = pages
    return out


_SLIPS = None


def evaluate(aligned, e_ids, l_ids, leveller=None):
    """Measure one passage and check it against the rules. Returns (record, texts)."""
    work = aligned["work"]
    eb = [aligned["e_blocks"][k] for k in e_ids]
    lb = [aligned["l_blocks"][k] for k in l_ids]
    e_text, e_orig = side_text(aligned["early"], eb)
    l_text, l_orig = side_text(aligned["late"], lb)
    e_level = leveller(work["id"], e_text, l_text) if leveller else e_text
    record = {
        "work": work["id"],
        "early_blocks": [e_ids[0], e_ids[-1]],
        "late_blocks": [l_ids[0], l_ids[-1]],
        "early_section": eb[0].section,
        "late_section": lb[0].section,
        "early_where": where(eb),
        "late_where": where(lb),
        "words": [word_count(e_text), word_count(l_text)],
        "similarity": round(similarity(e_text, l_text), 3),
        "tokens_changed": token_changes(e_text, l_text),
        "tokens_changed_levelled": token_changes(e_level, l_text),
        "blocks": [len(e_ids), len(l_ids)],
    }
    global _SLIPS
    if _SLIPS is None:
        _SLIPS = load_slips()
    slips = (slips_in(_SLIPS, aligned["early"].id, eb, e_text) +
             slips_in(_SLIPS, aligned["late"].id, lb, l_text))
    record["slips"] = ["%s: %s" % (x["source"], x["text"]) for x in slips]
    wanted_kind = "verse" if work["genre"] == "poetry" else "prose"
    reasons = []
    if slips:
        reasons.append("known transcription slip or unresolved reading")
    if len(set(key(b) for b in eb)) > 1 or len(set(key(b) for b in lb)) > 1:
        reasons.append("crosses a chapter, part or poem boundary")
    if len(set(b.raw_file for b in eb)) > 1 or len(set(b.raw_file for b in lb)) > 1:
        reasons.append("spans two raw files")
    if set(b.kind for b in eb + lb) != {wanted_kind}:
        reasons.append("not %s" % wanted_kind)
    if not all(MIN_WORDS <= n <= MAX_WORDS for n in record["words"]):
        reasons.append("length outside %d to %d words" % (MIN_WORDS, MAX_WORDS))
    if record["similarity"] < MIN_SIMILARITY:
        reasons.append("similarity under %.2f" % MIN_SIMILARITY)
    if record["tokens_changed_levelled"] < MIN_CHANGED_TOKENS:
        reasons.append("fewer than %d words changed once spelling is levelled" % MIN_CHANGED_TOKENS)
    record["eligible"] = not reasons
    record["reason"] = "; ".join(reasons)
    return record, {"early": e_text, "late": l_text, "early_original": e_orig, "late_original": l_orig,
                    "early_levelled": e_level}


def candidate_records(aligned, leveller=None, fame=None):
    out = []
    for n, (e_ids, l_ids, n_units) in enumerate(aligned["passages"], 1):
        record, text = evaluate(aligned, e_ids, l_ids, leveller)
        record = dict([("candidate_id", "%s-c%04d" % (aligned["work"]["id"], n))] + list(record.items()))
        record["units"] = n_units
        if fame is not None:
            record["fame"], record["fame_evidence"] = fame.label(aligned["work"]["id"], text["early"], text["late"])
        out.append(record)
    return out


def main(argv=None):
    import fame
    import spelling

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--work", help="only this work id (nothing is written)")
    parser.add_argument("--show", type=int, default=0, help="print N eligible candidates with diffs")
    args = parser.parse_args(argv)

    leveller = spelling.Leveller.from_table()
    works = [w for w in load_works() if not args.work or w["id"] == args.work]
    fame_rule = fame.Fame(works)
    all_records = []
    for work in works:
        aligned = align_work(work)
        records = candidate_records(aligned, leveller, fame_rule)
        all_records.extend(records)
        eligible = [r for r in records if r["eligible"]]
        s = aligned["stats"]
        print("%-26s blocks %4d/%4d  anchors %4d  units %4d (two-sided %4d, merging %3d, early-only %3d, "
              "late-only %3d)  skipped windows %d" % (
                  work["id"], s["early_blocks"], s["late_blocks"], s["anchors"], s["units"],
                  s["units_two_sided"], s["units_merging_blocks"], s["units_early_only"],
                  s["units_late_only"], s["windows_skipped"]))
        reasons = collections.Counter(r["reason"] for r in records if not r["eligible"])
        print("    candidates %d, eligible %d (famous %d, moderate %d, obscure %d)" % (
            len(records), len(eligible), *[sum(1 for r in eligible if r["fame"] == f)
                                           for f in ("famous", "moderate", "obscure")]))
        for reason, n in reasons.most_common():
            print("      %4d  %s" % (n, reason))
        for e_key, l_key, n, total in aligned["segments"]:
            print("    segment %-28s -> %-40s anchors %d of %d" % (e_key, l_key, n, total))
        for record in eligible[:args.show]:
            e_ids = list(range(record["early_blocks"][0], record["early_blocks"][1] + 1))
            l_ids = list(range(record["late_blocks"][0], record["late_blocks"][1] + 1))
            _, t = evaluate(aligned, e_ids, l_ids, leveller)
            print("\n  %s  %s | %s  words %s  sim %.2f  blocks %s" % (
                record["candidate_id"], record["early_section"], record["late_section"],
                record["words"], record["similarity"], record["blocks"]))
            print("    " + align.word_diff(t["early"], t["late"]))
    if not args.work:
        with open(CANDIDATES, "w", encoding="utf-8") as handle:
            for record in all_records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        print("%d candidates written to %s" % (len(all_records), os.path.relpath(CANDIDATES, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
