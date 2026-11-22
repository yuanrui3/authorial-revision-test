#!/usr/bin/env python3
"""Surface baselines for T1: how far shallow cues get without reading.

Usage (from the project root):

    python3 -I src/baselines.py

Reads data/pairs/pairs.jsonl and writes results/baselines.csv (one row per
variant, author and baseline) and results/baseline_pairs.csv (each baseline's
verdict on each pair). No model is called.

A model's T1 score only counts if it beats the best of these for that author
(docs/spec.md section 5). Each baseline is run on `text` and on
`text_levelled`, and each picks one version of a pair, whichever is shown first,
so its accuracy is comparable to a model's accuracy per call. A tie counts one
half.

- longer, shorter: always pick the version with more (or fewer) words.
- best cue, in sample: the single surface count (src/surface.py) and direction
  that does best on this author's pairs. It is chosen on the pairs it is scored
  on, so it is an upper bound on what one count can do.
- cue from other authors: the same, chosen on the other three authors.
- surface model, within author: logistic regression on the differences of all
  the surface counts, five-fold cross-validated within the author.
- surface model, other authors: the same, trained on the other three authors.
- n-gram model, within author: logistic regression on word unigrams and bigrams
  present in one version and not the other, five-fold cross-validated.
- n-gram model, other authors: the same, trained on the other three authors and
  tested on the one held out (docs/spec.md section 5).

The models have no intercept, so they cannot simply learn "pick A". Their
settings are fixed in advance (stats.fit_pairs) and were not tuned on these
pairs.
"""

import argparse
import csv
import hashlib
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stats  # noqa: E402
import surface  # noqa: E402

ROOT = surface.ROOT
PAIRS = surface.PAIRS
OUT = os.path.join(ROOT, "results", "baselines.csv")
OUT_PAIRS = os.path.join(ROOT, "results", "baseline_pairs.csv")
FOLDS = 5
MIN_PAIRS = 2          # an n-gram must differ between versions in this many training pairs
VARIANTS = (("text", "text"), ("levelled", "text_levelled"))

NAMES = [
    ("longer", "always the longer version"),
    ("shorter", "always the shorter version"),
    ("best_cue", "best single cue, in sample"),
    ("cue_other_authors", "best single cue of the other authors"),
    ("surface_within", "surface model, within author (5-fold)"),
    ("surface_other_authors", "surface model, other authors"),
    ("ngram_within", "n-gram model, within author (5-fold)"),
    ("ngram_other_authors", "n-gram model, other authors"),
]

_TOKEN = re.compile(r"[^\W_]+(?:'[^\W_]+)*", re.UNICODE)


def grams(text):
    """Word unigrams and bigrams of a text, lower-cased; an elision or a
    contraction ("call'd", "didn't") is one word."""
    toks = _TOKEN.findall(text.lower())
    return set(toks) | set(a + " " + b for a, b in zip(toks, toks[1:]))


def ngram_vector(early, late):
    e, l = grams(early), grams(late)
    x = dict((g, 1.0) for g in l - e)
    x.update((g, -1.0) for g in e - l)
    return x


def surface_vector(early, late):
    fe, fl = surface.features(early), surface.features(late)
    return dict((k, float(fl[k] - fe[k])) for k in surface.FEATURE_NAMES)


def fit_ngram(vectors):
    counts = {}
    for x in vectors:
        for k in x:
            counts[k] = counts.get(k, 0) + 1
    keep = set(k for k, c in counts.items() if c >= MIN_PAIRS)
    return stats.fit_pairs([dict((k, v) for k, v in x.items() if k in keep) for x in vectors])


def fit_surface(vectors):
    """Scale each count difference by its spread in the training pairs (no
    centring, which would add an intercept), then fit."""
    scale = {}
    for k in surface.FEATURE_NAMES:
        values = [x[k] for x in vectors]
        spread = (sum(v * v for v in values) / float(len(values))) ** 0.5 if values else 0.0
        scale[k] = 1.0 / spread if spread > 0 else 0.0
    w = stats.fit_pairs([dict((k, v * scale[k]) for k, v in x.items()) for x in vectors])
    return dict((k, w.get(k, 0.0) * scale[k]) for k in surface.FEATURE_NAMES)


def folds(ids, label, k=FOLDS):
    """Assign each pair id to one of k folds, in a seeded random order."""
    order = sorted(ids)
    random.Random("folds:" + label).shuffle(order)
    return dict((pid, i % k) for i, pid in enumerate(order))


def cue_scores(rows, chosen_on, scored):
    name, sign, _ = surface.best_rule(rows, chosen_on)
    out = {}
    for r in rows:
        if r["author"] in scored:
            s = r["signs"][name]
            out[r["pair_id"]] = 1.0 if s == sign else 0.5 if s == 0 else 0.0
    return out, "later has %s %s" % ("more" if sign > 0 else "fewer", name)


def evaluate(pairs, field):
    """Per-pair scores of every baseline, and a short description of each fit.
    Returns ({baseline: {pair_id: score}}, {(baseline, author): detail})."""
    rows, ngram, surf = [], {}, {}
    for pair in pairs:
        early, late = pair["early"][field], pair["late"][field]
        fe, fl = surface.features(early), surface.features(late)
        rows.append({"pair_id": pair["pair_id"], "author": pair["author"],
                     "signs": dict((n, surface.direction(fe[n], fl[n])) for n in surface.FEATURE_NAMES)})
        ngram[pair["pair_id"]] = ngram_vector(early, late)
        surf[pair["pair_id"]] = surface_vector(early, late)
    authors = []
    for pair in pairs:
        if pair["author"] not in authors:
            authors.append(pair["author"])
    by_author = dict((a, [p["pair_id"] for p in pairs if p["author"] == a]) for a in authors)

    scores = dict((name, {}) for name, _ in NAMES)
    detail = {}
    for r in rows:
        s = r["signs"]["words"]
        scores["longer"][r["pair_id"]] = 1.0 if s > 0 else 0.5 if s == 0 else 0.0
        scores["shorter"][r["pair_id"]] = 1.0 if s < 0 else 0.5 if s == 0 else 0.0
    for author in authors:
        others = [a for a in authors if a != author]
        got, detail[("best_cue", author)] = cue_scores(rows, [author], [author])
        scores["best_cue"].update(got)
        got, detail[("cue_other_authors", author)] = cue_scores(rows, others, [author])
        scores["cue_other_authors"].update(got)
        train = [pid for a in others for pid in by_author[a]]
        for kind, vectors, fit in (("surface", surf, fit_surface), ("ngram", ngram, fit_ngram)):
            w = fit([vectors[pid] for pid in train])
            for pid in by_author[author]:
                scores[kind + "_other_authors"][pid] = stats.pair_score(stats.dot(w, vectors[pid]))
            fold = folds(by_author[author], author)
            for f in range(FOLDS):
                w = fit([vectors[pid] for pid in by_author[author] if fold[pid] != f])
                for pid in by_author[author]:
                    if fold[pid] == f:
                        scores[kind + "_within"][pid] = stats.pair_score(stats.dot(w, vectors[pid]))
            if kind == "surface":
                w = fit([vectors[pid] for pid in train])
                top = sorted(w.items(), key=lambda kv: -abs(kv[1]))[:2]
                detail[("surface_other_authors", author)] = "largest weights: " + ", ".join(
                    "%s %s" % ("more" if v > 0 else "fewer", k) for k, v in top)
    best_all, detail[("best_cue", "all")] = cue_scores(rows, authors, authors)
    detail[("best_cue", "all")] += " (pooled); the 'all' row uses each author's own best cue"
    return scores, detail, authors


def table(pairs, field, variant):
    scores, detail, authors = evaluate(pairs, field)
    author_of = dict((p["pair_id"], p["author"]) for p in pairs)
    out = []
    for name, label in NAMES:
        for group in authors + ["all"]:
            values = [v for pid, v in sorted(scores[name].items()) if group == "all" or author_of[pid] == group]
            lo, hi = stats.bootstrap_ci(values, "%s:%s:%s" % (variant, name, group))
            out.append({"variant": variant, "group": group, "baseline": name, "label": label,
                        "accuracy": round(stats.mean(values), 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                        "pairs": len(values), "detail": detail.get((name, group), "")})
    return out, scores


def pairs_sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


BASE_FIELDS = ["variant", "group", "baseline", "label", "accuracy", "ci_low", "ci_high", "pairs", "detail",
               "pairs_sha256"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pairs", default=PAIRS)
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--out-pairs", default=OUT_PAIRS)
    args = parser.parse_args(argv)
    pairs = surface.load_pairs(args.pairs)
    digest = pairs_sha256(args.pairs)
    rows, per_pair = [], []
    for variant, field in VARIANTS:
        got, scores = table(pairs, field, variant)
        rows.extend(got)
        for name, _ in NAMES:
            for pid, v in sorted(scores[name].items()):
                per_pair.append({"variant": variant, "baseline": name, "pair_id": pid, "score": v})
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=BASE_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(row, pairs_sha256=digest))
    with open(args.out_pairs, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["variant", "baseline", "pair_id", "score"])
        writer.writeheader()
        writer.writerows(per_pair)

    groups = []
    for row in rows:
        if row["group"] not in groups:
            groups.append(row["group"])
    for variant, _ in VARIANTS:
        print("T1 baselines on %s (accuracy per pair; a tie counts one half)" % variant)
        print("%-40s" % "" + "".join("%-11s" % g.split()[-1] for g in groups))
        for name, label in NAMES:
            cells = dict((r["group"], r["accuracy"]) for r in rows if r["variant"] == variant and r["baseline"] == name)
            print("%-40s" % label + "".join("%-11s" % ("%.0f%%" % (100 * cells[g])) for g in groups))
        print()
    print("wrote %s and %s" % (os.path.relpath(args.out, ROOT), os.path.relpath(args.out_pairs, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
