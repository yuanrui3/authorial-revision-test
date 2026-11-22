#!/usr/bin/env python3
"""Measure surface cues that could give away the later version without reading.

Usage (from the project root):

    python3 -I src/surface.py                     # the 261-pair sample, text as shown
    python3 -I src/surface.py --levelled          # the same, spelling levelled
    python3 -I src/surface.py --pairs data/pairs/pilot.jsonl

Reads data/pairs/pairs.jsonl. Writes results/surface_cues.csv, or
results/surface_cues_levelled.csv (one row per pair and feature), and prints
three tables:

1. For each feature and author, in how many pairs the later version has more of
   it, fewer, or the same. A feature that always points one way is a cue.
2. The accuracy of the rule "the later version is the one with more (or less) of
   this feature", for the best feature, in sample and with one author held out.
3. The same count on the text as transcribed, before typographic normalization,
   for the quotation-mark style that normalization removes.

No model is called. These describe the pairs given. The baselines that scoring
compares models with are fitted by src/baselines.py, which reuses these counts.
"""

import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from normalize import word_count  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = os.path.join(ROOT, "data", "pairs", "pairs.jsonl")
OUT = os.path.join(ROOT, "results", "surface_cues.csv")

_FEATURES = [
    ("words", lambda t: word_count(t)),
    ("characters", lambda t: len(t)),
    ("lines", lambda t: len([l for l in t.split("\n") if l.strip()])),
    ("paragraph_breaks", lambda t: t.count("\n\n")),
    ("commas", lambda t: t.count(",")),
    ("semicolons_colons", lambda t: t.count(";") + t.count(":")),
    ("dashes", lambda t: t.count("—")),
    ("exclamations", lambda t: t.count("!")),
    ("dot_runs", lambda t: len(re.findall(r"\.{2,}", t))),
    ("elided_d", lambda t: len(re.findall(r"[a-z]'d\b", t))),
    ("contractions", lambda t: len(re.findall(r"[a-z]'(?:s|t|re|ve|ll|m)\b", t))),
    ("capitals_mid_sentence", lambda t: len(re.findall(r"(?<=[a-z,;] )[A-Z][a-z]+", t))),
    ("all_caps_words", lambda t: len(re.findall(r"\b[A-Z]{3,}\b", t))),
    ("line_initial_quotes", lambda t: len(re.findall(r"(?m)^[\"']", t))),
    ("hyphenated_words", lambda t: len(re.findall(r"[a-z]-[a-z]", t))),
]
FEATURE_NAMES = [name for name, _ in _FEATURES]


def features(text):
    """Surface counts for one version of a passage."""
    return dict((name, fn(text)) for name, fn in _FEATURES)


def curly_quotes(text):
    return sum(text.count(c) for c in "‘’“”")


def load_pairs(path=PAIRS):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def direction(early_value, late_value):
    """+1 if the later version has more, -1 if fewer, 0 if the same."""
    return (late_value > early_value) - (late_value < early_value)


def rule_accuracy(signs, sign):
    """Accuracy of "later has more" (sign=+1) or "later has fewer" (sign=-1).
    A tie is a coin flip and counts one half."""
    if not signs:
        return 0.0
    score = sum(1.0 if s == sign else 0.5 if s == 0 else 0.0 for s in signs)
    return score / len(signs)


def best_rule(rows, authors):
    """Best (feature, sign, accuracy) on the pairs of the given authors."""
    best = (None, 0, 0.0)
    for name in FEATURE_NAMES:
        signs = [r["signs"][name] for r in rows if r["author"] in authors]
        for sign in (1, -1):
            acc = rule_accuracy(signs, sign)
            if acc > best[2]:
                best = (name, sign, acc)
    return best


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--levelled", action="store_true", help="use text_levelled")
    parser.add_argument("--pairs", default=PAIRS, help="pairs file (default data/pairs/pairs.jsonl)")
    args = parser.parse_args(argv)
    pairs = load_pairs(args.pairs)
    field = "text_levelled" if args.levelled else "text"
    out = OUT.replace(".csv", "_levelled.csv") if args.levelled else OUT
    if os.path.abspath(args.pairs) != os.path.abspath(PAIRS):
        out = os.path.join(os.path.dirname(OUT), "surface_cues_%s.csv" % os.path.splitext(os.path.basename(args.pairs))[0])
    rows = []
    for pair in pairs:
        early = features(pair["early"].get(field, pair["early"]["text"]))
        late = features(pair["late"].get(field, pair["late"]["text"]))
        rows.append({
            "pair_id": pair["pair_id"],
            "author": pair["author"],
            "early": early,
            "late": late,
            "signs": dict((n, direction(early[n], late[n])) for n in FEATURE_NAMES),
            "curly": (curly_quotes(pair["early"]["text_original"]), curly_quotes(pair["late"]["text_original"])),
        })

    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["pair_id", "author", "feature", "early", "late", "later_has"])
        for row in rows:
            for name in FEATURE_NAMES:
                label = {1: "more", -1: "fewer", 0: "same"}[row["signs"][name]]
                writer.writerow([row["pair_id"], row["author"], name, row["early"][name], row["late"][name], label])

    authors = []
    for row in rows:
        if row["author"] not in authors:
            authors.append(row["author"])
    short = dict((a, a.split()[-1]) for a in authors)

    print("Table 1. Pairs in which the later version has more / fewer / the same")
    print("%-22s" % "feature" + "".join("%-12s" % short[a] for a in authors) + "all")
    for name in FEATURE_NAMES:
        cells = []
        for group in [[a] for a in authors] + [authors]:
            signs = [r["signs"][name] for r in rows if r["author"] in group]
            cells.append("%d/%d/%d" % (signs.count(1), signs.count(-1), signs.count(0)))
        print("%-22s" % name + "".join("%-12s" % c for c in cells[:-1]) + cells[-1])

    print()
    print("Table 2. Best single-feature rule (a tie counts one half)")
    name, sign, acc = best_rule(rows, authors)
    print("  all %d pairs (%s), in sample: later has %s %s -> %.0f%%" % (
        len(rows), field, "more" if sign > 0 else "fewer", name, 100 * acc))
    for author in authors:
        name, sign, acc = best_rule(rows, [author])
        print("  %-10s in sample: later has %s %s -> %.0f%%" % (short[author], "more" if sign > 0 else "fewer", name, 100 * acc))
    held_scores = []
    for author in authors:
        others = [a for a in authors if a != author]
        name, sign, _ = best_rule(rows, others)
        signs = [r["signs"][name] for r in rows if r["author"] == author]
        acc = rule_accuracy(signs, sign)
        held_scores.append(acc)
        print("  %-10s held out: rule from the other authors (later has %s %s) -> %.0f%%" % (
            short[author], "more" if sign > 0 else "fewer", name, 100 * acc))
    print("  mean with one author held out: %.0f%%" % (100 * sum(held_scores) / len(held_scores)))
    for label, sign in (("longer", 1), ("shorter", -1)):
        acc = rule_accuracy([r["signs"]["words"] for r in rows], sign)
        print("  always pick the %s version: %.0f%%" % (label, 100 * acc))

    print()
    print("Table 3. Curly quotation marks in the text as transcribed (removed by normalization)")
    for group in [[a] for a in authors] + [authors]:
        sub = [r for r in rows if r["author"] in group]
        only_early = sum(1 for r in sub if r["curly"][0] > 0 and r["curly"][1] == 0)
        only_late = sum(1 for r in sub if r["curly"][1] > 0 and r["curly"][0] == 0)
        both = sum(1 for r in sub if r["curly"][0] > 0 and r["curly"][1] > 0)
        neither = len(sub) - only_early - only_late - both
        label = short[group[0]] if len(group) == 1 else "all"
        print("  %-10s only early %d, only late %d, both %d, neither %d" % (label, only_early, only_late, both, neither))
    print()
    print("wrote %s" % os.path.relpath(out, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
