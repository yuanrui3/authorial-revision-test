#!/usr/bin/env python3
"""Count what the models' reasons talk about, by author.

Usage (from the project root, after src/score.py):

    python3 -I src/reasons.py

Reads results/judgments.csv. Writes results/reasons.csv: for every scored
model, task (T1 and T2 on `text`) and author, the share of replies whose text
matches each theme below. Prints the table.

The themes are plain word matches, so a reply that says "no padding" counts for
concision as much as one that praises it. The list was written after reading a
sample of Haiku 5.5's replies (docs/milestone-4-report.md), so the counts
describe the replies; they test nothing. The quotations in the report come from
the same file and can be found by pair id and order.
"""

import argparse
import collections
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JUDGMENTS = os.path.join(ROOT, "results", "judgments.csv")
OUT = os.path.join(ROOT, "results", "reasons.csv")

# (theme, pattern, case-insensitive)
THEMES = [
    ("rhythm", r"rhythm|cadence|\bmet(er|re)\b|metrical|incantat", True),
    ("concision", r"tight|concise|concision|padding|redundan|wordy|leaner|economy|\btrim", True),
    ("imagery", r"vivid|concrete|imagery|sensory", True),
    ("punctuation", r"punctuat|comma|semicolon|\bdash", True),
    ("spelling or archaism", r"spell|archai|moderni[sz]", True),
    ("ellipses", r"ellips", True),
    ("contractions", r"contraction", True),
    ("names the author or work", r"Whitman|Coleridge|James|Shelley|Frankenstein|Mariner|Leaves of Grass|"
                                 r"Song of Myself|The American\b", False),
    ("names a year or edition", r"\b1[78]\d\d\b|\b190\d\b|edition", True),
    # T2 never says that one version is a revision. A T2 reply that speaks of one
    # treats the preference as a question of which version came later.
    ("speaks of revision", r"\brevis|\brevamp|\boriginal\b|\b(earlier|later|first|final) "
                           r"(version|text|reading|draft|edition)", True),
]
TASKS = (("t1", "text"), ("t2", "text"))
REVISION = "speaks of revision"
FIELDS = ["model", "task", "variant", "author", "replies"] + [t for t, _, _ in THEMES] + [
    "t2_later_if_revision", "t2_later_otherwise"]


def count(rows):
    """[{model, task, variant, author, replies, <theme>: share}] for every
    model, task and author, plus an "all" row per model and task. T2 rows also
    give how often a reply preferred the later version when it spoke of
    revision, and when it did not."""
    compiled = [(name, re.compile(p, re.I if fold else 0)) for name, p, fold in THEMES]
    groups = collections.OrderedDict()
    for r in rows:
        if (r["task"], r["variant"]) not in TASKS or not r["answer"]:
            continue
        for author in (r["author"], "all"):
            groups.setdefault((r["model"], r["task"], r["variant"], author), []).append((r["reply"], r["choice"]))
    out = []
    for (model, task, variant, author), replies in sorted(groups.items(), key=lambda kv: (
            kv[0][0], kv[0][1], kv[0][3] == "all")):
        row = {"model": model, "task": task, "variant": variant, "author": author, "replies": len(replies)}
        for name, rx in compiled:
            row[name] = round(sum(1 for text, _ in replies if rx.search(text)) / float(len(replies)), 4)
        if task == "t2":
            rx = dict(compiled)[REVISION]
            for field, keep in (("t2_later_if_revision", True), ("t2_later_otherwise", False)):
                picks = [c for text, c in replies if bool(rx.search(text)) == keep]
                row[field] = round(sum(1 for c in picks if c == "late") / float(len(picks)), 4) if picks else ""
        out.append(row)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--judgments", default=JUDGMENTS)
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--models", default="",
                        help="comma-separated; default the models src/score.py scored (results/scores_t1.csv)")
    args = parser.parse_args(argv)
    with open(args.judgments, encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if args.models:
        keep = set(args.models.split(","))
    else:
        with open(os.path.join(os.path.dirname(args.out), "scores_t1.csv"), encoding="utf-8") as handle:
            keep = set(r["model"] for r in csv.DictReader(handle))
    table = count([r for r in rows if r["model"] in keep])
    with open(args.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(table)
    print("columns: " + "; ".join(t for t, _, _ in THEMES))
    for r in table:
        print("%-12s %s %-24s %4d  %s" % (r["model"], r["task"], r["author"], r["replies"], " ".join(
            "%3.0f%%" % (100 * r[t]) for t, _, _ in THEMES)))
    print("wrote %s" % os.path.relpath(args.out, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
