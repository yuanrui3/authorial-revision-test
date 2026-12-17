#!/usr/bin/env python3
"""Score the model judgments and set them beside the baselines.

Usage (from the project root):

    python3 -I src/baselines.py     # first, after any change to pairs.jsonl
    python3 -I src/score.py

Reads data/pairs/pairs.jsonl, results/judgments.csv, results/baselines.csv and
results/baseline_pairs.csv. Writes:

- results/scores_t1.csv: T1 accuracy for every model, text variant and group
  (all pairs, author, genre, change type, fame, recognized or not, editions
  stated), with a 95% bootstrap interval, the share of pairs right in both
  orders, the share of answers that were A, and the best baseline for the same
  pairs;
- results/scores_t2.csv: how often each model prefers the later version;
- results/recognition.csv: how often the probe named the author and the work;
- results/per_pair.csv: every model's answers, pair by pair;
- results/summary.md: the headline tables.

How T1 is scored. A pair is shown in both orders. Each call scores 1 if it picks
the later version and 0 if it picks the earlier one or gives no readable answer.
A pair's score is the mean of its two calls, so position bias cannot raise it
above 50% on its own. Accuracy is the mean over pairs (chance 50%); "both
orders" is the share of pairs answered right both times (chance 25%). Intervals
come from resampling pairs.

Two bars, two verdicts (owner's decision, 2026-11-22). For each group and text
variant:

- the bar is the best baseline on the same pairs (docs/spec.md section 5),
  including models trained on the author's own labelled pairs. Beating it
  means beating every shallow cue this benchmark measures;
- the transfer bar is the best baseline fitted without the group's own author
  (the "other authors" baselines). A model sees no labelled pairs either, so
  beating it means doing better than cues that need none.

Every T1 score gets a verdict against each: "clearly above" when the lower end
of its interval is above the bar, "above, within noise" when only the point is,
and "not above". Neither verdict replaces the other.

Which models are scored (2026-11-28). Only a model whose T1 judgments cover
every pair, in both orders and on both text variants. A smoke run on a few pairs
per author is named in the summary with its coverage but has no scores, since a
handful of pairs from each author is not the sample. Its rows stay in
results/judgments.csv.
"""

import argparse
import collections
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import baselines  # noqa: E402
import prompts  # noqa: E402
import stats  # noqa: E402
from normalize import word_count  # noqa: E402

ROOT = baselines.ROOT
PAIRS = baselines.PAIRS
JUDGMENTS = os.path.join(ROOT, "results", "judgments.csv")
RESULTS = os.path.join(ROOT, "results")
WORKS = os.path.join(ROOT, "data", "works.json")
NEAR_CEILING = 0.85
TRANSFER = ("cue_other_authors", "surface_other_authors", "ngram_other_authors")
ORDERS = ("early_first", "late_first")


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_baselines(results, pairs_path):
    rows = read_csv(os.path.join(results, "baselines.csv"))
    digest = baselines.pairs_sha256(pairs_path)
    if any(r["pairs_sha256"] != digest for r in rows):
        raise SystemExit("results/baselines.csv was built from another pairs.jsonl; rerun src/baselines.py")
    per_pair = collections.defaultdict(dict)
    for r in read_csv(os.path.join(results, "baseline_pairs.csv")):
        per_pair[(r["variant"], r["baseline"])][r["pair_id"]] = float(r["score"])
    labels = dict((r["baseline"], r["label"]) for r in rows)
    details = dict(((r["variant"], r["baseline"], r["group"]), r["detail"]) for r in rows)
    return per_pair, labels, details


def bar(per_pair, variant, ids, names=None):
    """(accuracy, baseline) of the best baseline on these pairs."""
    best = (float("-inf"), "")
    for (v, name), scores in sorted(per_pair.items()):
        if v != variant or (names and name not in names):
            continue
        values = [scores[pid] for pid in ids if pid in scores]
        if len(values) == len(ids) and values:
            acc = stats.mean(values)
            if acc > best[0]:
                best = (acc, name)
    return best


def work_of(pair, works):
    return next(w for w in works if pair["pair_id"].startswith(w["id"] + "-"))


def index(rows):
    """{model: {(task, variant, pair_id, order): row}}"""
    out = collections.defaultdict(dict)
    for r in rows:
        out[r["model"]][(r["task"], r["variant"], r["pair_id"], r["order"])] = r
    return out


def t1_calls(judged, variant, pid):
    """The two T1 rows of a pair, or None if either order is missing."""
    got = [judged.get(("t1", variant, pid, o)) for o in ORDERS]
    return got if all(got) else None


def recognition(judged, pairs, works):
    """{pair_id: (author named, work named)} from the probe, for pairs probed."""
    out = {}
    for pair in pairs:
        probe = [r for (task, _, pid, _), r in judged.items() if task == "probe" and pid == pair["pair_id"]]
        if probe:
            pattern = work_of(pair, works)["recognition"]
            out[pair["pair_id"]] = (prompts.named(pattern["author"], probe[0]["named_author"]),
                                    prompts.named(pattern["work"], probe[0]["named_work"]))
    return out


def groups(pairs, recog):
    """(kind, group, pair ids) for every split the spec asks for."""
    out = [("all", "all pairs", [p["pair_id"] for p in pairs])]
    stated = [p["pair_id"] for p in pairs if p["early"]["edition_stated"] and p["late"]["edition_stated"]]
    out.append(("editions", "both editions stated", stated))
    for kind, key in (("author", lambda p: [p["author"]]), ("genre", lambda p: [p["genre"]]),
                      ("change_type", lambda p: p["change_types"]), ("fame", lambda p: [p["fame"]])):
        found = collections.OrderedDict()
        for p in pairs:
            for g in key(p):
                found.setdefault(g, []).append(p["pair_id"])
        out.extend((kind, g, ids) for g, ids in found.items())
    if recog:
        named = [p["pair_id"] for p in pairs if recog.get(p["pair_id"], (False,))[0]]
        unnamed = [p["pair_id"] for p in pairs if p["pair_id"] in recog and not recog[p["pair_id"]][0]]
        out.append(("recognized", "author named by the probe", named))
        out.append(("recognized", "author not named", unnamed))
    return out


def lengths(pairs):
    """{(variant, pair_id): "late" or "early", whichever version has more words;
    None on a tie}. Words are counted as the length baseline counts them."""
    out = {}
    for p in pairs:
        for variant, field in (("text", "text"), ("levelled", "text_levelled")):
            e = word_count(p["early"].get(field, p["early"]["text"]))
            l = word_count(p["late"].get(field, p["late"]["text"]))
            out[(variant, p["pair_id"])] = None if e == l else ("late" if l > e else "early")
    return out


def longer_share(picks, side):
    """1/0 per answered call: did it pick the longer version? Nothing on a tie."""
    return [1.0 if c == side else 0.0 for c in picks if c] if side else []


def t1_summary(judged, variant, ids, label, longer=None):
    """Besides accuracy: "decided" is the share of pairs where the model picked
    the same version in both orders (a model that only reads the position never
    does), "later_when_decided" how often that version was the later one, and
    "picks_longer" the share of answered calls that chose the longer version."""
    scores, both, answers, unanswered, decided, later_decided, longer_picks = [], [], [], 0, 0, 0, []
    for pid in ids:
        calls = t1_calls(judged, variant, pid)
        if not calls:
            continue
        right = [1.0 if r["correct"] == "1" else 0.0 for r in calls]
        scores.append(sum(right) / 2.0)
        both.append(right[0] * right[1])
        picks = [r.get("choice", "") for r in calls]
        if picks[0] and picks[0] == picks[1]:
            decided += 1
            later_decided += picks[0] == "late"
        longer_picks += longer_share(picks, (longer or {}).get((variant, pid)))
        for r in calls:
            if r["answer"]:
                answers.append(r["answer"])
            else:
                unanswered += 1
    lo, hi = stats.bootstrap_ci(scores, label)
    n = len(scores)
    return {"pairs": n, "accuracy": stats.mean(scores), "ci_low": lo, "ci_high": hi,
            "both_orders": stats.mean(both), "picks_a": stats.mean(1.0 if a == "A" else 0.0 for a in answers),
            "unanswered": unanswered, "decided": decided / float(n) if n else float("nan"),
            "later_when_decided": later_decided / float(decided) if decided else float("nan"),
            "picks_longer": stats.mean(longer_picks)}


# A line holding only a letter, perhaps in markdown or after "Answer:" or "Version".
LONE_LETTER = re.compile(r"(?m)^[\s*_#>]*(?:[Aa]nswer\s*:\s*)?(?:[Vv]ersion\s+)?([AB])[\s*_.:)]*$")


def any_line_choice(row):
    """The version a reply picks if a lone letter on any line counted, not only
    on the first. A row with a first-line answer keeps it. A reply with lone A
    and lone B lines, or neither, still has no answer. Used only for the
    sensitivity line in the summary; the score reads the first line."""
    if row.get("answer"):
        return row.get("choice", "")
    letters = set(LONE_LETTER.findall(row.get("reply", "")))
    if len(letters) != 1:
        return ""
    other = "late" if row["a_is"] == "early" else "early"
    return row["a_is"] if letters.pop() == "A" else other


def any_line_summary(judged, variant, ids, label):
    scores, recovered = [], 0
    for pid in ids:
        calls = t1_calls(judged, variant, pid)
        if not calls:
            continue
        picks = [any_line_choice(r) for r in calls]
        recovered += sum(1 for r, c in zip(calls, picks) if not r["answer"] and c)
        scores.append(sum(1.0 for c in picks if c == "late") / 2.0)
    lo, hi = stats.bootstrap_ci(scores, label)
    return {"any_line_accuracy": stats.mean(scores), "any_line_ci_low": lo, "any_line_ci_high": hi,
            "any_line_recovered": recovered}


def t2_summary(judged, ids, label, longer=None):
    later, consistent_later, consistent_early, answers, unanswered, longer_picks = [], 0, 0, [], 0, []
    for pid in ids:
        calls = [judged.get(("t2", "text", pid, o)) for o in ORDERS]
        if not all(calls):
            continue
        picks = [r["choice"] for r in calls]
        later.append(sum(1.0 for c in picks if c == "late") / 2.0)
        consistent_later += picks == ["late", "late"]
        consistent_early += picks == ["early", "early"]
        longer_picks += longer_share(picks, (longer or {}).get(("text", pid)))
        for r in calls:
            if r["answer"]:
                answers.append(r["answer"])
            else:
                unanswered += 1
    lo, hi = stats.bootstrap_ci(later, label)
    n = len(later)
    return {"pairs": n, "prefers_later": stats.mean(later), "ci_low": lo, "ci_high": hi,
            "later_both_orders": consistent_later / float(n) if n else float("nan"),
            "earlier_both_orders": consistent_early / float(n) if n else float("nan"),
            "picks_a": stats.mean(1.0 if a == "A" else 0.0 for a in answers), "unanswered": unanswered,
            "picks_longer": stats.mean(longer_picks)}


def pct(x):
    return "n/a" if x != x else "%.0f%%" % (100 * x)


def r4(x):
    return "" if x != x else round(x, 4)


def complete(judged, pairs):
    """True when a model has both T1 calls, on both text variants, for every pair."""
    return all(t1_calls(judged, v, p["pair_id"]) for p in pairs for v in ("text", "levelled"))


def score(pairs, rows, per_pair, labels, works):
    """Returns (t1, t2, recognition, per_pair, partial); partial lists the models
    not scored, as (model, pairs with T1 on `text` in both orders)."""
    judged_by = index(rows)
    longer = lengths(pairs)
    t1, t2, rec, per, partial = [], [], [], [], []
    for model in sorted(judged_by):
        judged = judged_by[model]
        if not complete(judged, pairs):
            partial.append((model, sum(1 for p in pairs if t1_calls(judged, "text", p["pair_id"]))))
            continue
        recog = recognition(judged, pairs, works)
        for kind, group, ids in groups(pairs, recog):
            for variant in ("text", "levelled"):
                s = t1_summary(judged, variant, ids, "%s:t1:%s:%s" % (model, variant, group), longer)
                if not s["pairs"]:
                    continue
                scored = [pid for pid in ids if t1_calls(judged, variant, pid)]
                b, b_name = bar(per_pair, variant, scored)
                tb, tb_name = bar(per_pair, variant, scored, TRANSFER)
                row = dict(s, model=model, variant=variant, kind=kind, group=group, bar=b, bar_baseline=b_name,
                           verdict=verdict(s["accuracy"], s["ci_low"], b), transfer_bar=tb,
                           transfer_baseline=tb_name,
                           transfer_verdict=verdict(s["accuracy"], s["ci_low"], tb))
                if kind == "all" and s["unanswered"]:
                    row.update(any_line_summary(judged, variant, ids, "%s:t1-any-line:%s" % (model, variant)))
                t1.append(row)
            s = t2_summary(judged, ids, "%s:t2:%s" % (model, group), longer)
            if s["pairs"]:
                t2.append(dict(s, model=model, kind=kind, group=group))
        for author in collections.OrderedDict((p["author"], 1) for p in pairs):
            ids = [p["pair_id"] for p in pairs if p["author"] == author and p["pair_id"] in recog]
            if ids:
                rec.append({"model": model, "author": author, "pairs": len(ids),
                            "author_named": stats.mean(1.0 if recog[i][0] else 0.0 for i in ids),
                            "work_named": stats.mean(1.0 if recog[i][1] else 0.0 for i in ids)})
        for p in pairs:
            pid = p["pair_id"]
            row = {"model": model, "pair_id": pid, "author": p["author"]}
            for task, variant in (("t1", "text"), ("t1", "levelled"), ("t2", "text")):
                for o in ORDERS:
                    r = judged.get((task, variant, pid, o))
                    row["%s_%s_%s" % (task, variant, o)] = r["choice"] if r and r["answer"] else ("" if not r else "?")
            probe = [r for (task, _, q, _), r in judged.items() if task == "probe" and q == pid]
            row["probe_author"] = probe[0]["named_author"] if probe else ""
            row["probe_work"] = probe[0]["named_work"] if probe else ""
            row["author_named"] = int(recog[pid][0]) if pid in recog else ""
            per.append(row)
    return t1, t2, rec, per, partial


def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(dict((k, r4(v) if isinstance(v, float) else v) for k, v in row.items() if k in fields))


def verdict(acc, lo, b):
    if lo > b:
        return "clearly above"
    if acc > b:
        return "above, within noise"
    return "not above"


def summary(pairs, t1, t2, rec, per_pair, labels, details, partial=()):
    lines = ["# Results summary", "",
             "Written by `src/score.py` from `data/pairs/pairs.jsonl`, `results/judgments.csv` and the "
             "baselines (`src/baselines.py`). Do not edit by hand. Percentages are per pair: each pair is shown "
             "in both orders and scores the mean of its two calls (chance 50%%). Every T1 score has two "
             "verdicts. The bar is the best baseline on the same pairs, including models trained on the "
             "author's own labelled pairs. The transfer bar is the best baseline fitted without that author's "
             "pairs; a model sees no labelled pairs either. \"Clearly above\" means the lower end of the 95%% "
             "interval is above the bar. A bar at %d%% or more is marked with a warning sign (!)."
             % (100 * NEAR_CEILING), ""]
    authors = []
    for p in pairs:
        if p["author"] not in authors:
            authors.append(p["author"])
    lines += ["## The bars", "", "| Author | Pairs | Bar, `text` | Bar, `text_levelled` | Transfer bar, `text` | "
              "Transfer bar, `text_levelled` |", "|---|---|---|---|---|---|"]
    for author in authors + ["all pairs"]:
        ids = [p["pair_id"] for p in pairs if author == "all pairs" or p["author"] == author]
        cells = []
        for names in (None, TRANSFER):
            for variant in ("text", "levelled"):
                b, name = bar(per_pair, variant, ids, names)
                cells.append("%s%s %s" % (pct(b), " (!)" if b >= NEAR_CEILING else "", labels.get(name, name)))
        lines.append("| %s | %d | %s |" % (author, len(ids), " | ".join([cells[0], cells[1], cells[2], cells[3]])))
    lines.append("")
    cue_rows = [(a, details.get(("text", "best_cue", a), ""), details.get(("levelled", "best_cue", a), ""))
                for a in authors]
    lines += ["Best single cue per author: " + "; ".join("%s, %s" % (a.split()[-1], d) for a, d, _ in cue_rows) +
              " (on `text`).", ""]
    models = sorted(set(r["model"] for r in t1))
    lines += ["Change types are set by length (a cut loses words on balance, an expansion gains them), so on "
              "those pairs the length rule is right by construction and the bar is 100%.", ""]
    if partial:
        lines += ["Not scored, because their T1 judgments do not cover every pair: " + "; ".join(
            "%s (%d of %d pairs)" % (m, n, len(pairs)) for m, n in partial) +
            ". Their replies stay in `results/judgments.csv`.", ""]
    if not models:
        lines += ["No model has been scored yet.", ""]
        return "\n".join(lines)
    for model in models:
        lines += ["## %s" % model, "", "### T1, direction", "",
                  "| Group | Pairs | `text` | Against the bar | Against the transfer bar | `text_levelled` | "
                  "Against the bar | Against the transfer bar | Both orders, `text` | Picks A | No answer |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        rows = [r for r in t1 if r["model"] == model]
        keyed = dict(((r["kind"], r["group"], r["variant"]), r) for r in rows)
        order = [("author", a) for a in authors] + [("all", "all pairs"), ("editions", "both editions stated")]
        order += [(k, g) for k, g, v in sorted(keyed) if k in ("genre", "change_type", "fame", "recognized")
                  and v == "text"]
        for kind, group in order:
            a, b = keyed.get((kind, group, "text")), keyed.get((kind, group, "levelled"))
            if not a:
                continue
            cells = []
            for r in (a, b):
                if not r:
                    cells += ["", "", ""]
                    continue
                cells += ["%s [%s, %s]" % (pct(r["accuracy"]), pct(r["ci_low"]), pct(r["ci_high"])),
                          "%s, bar %s%s" % (r["verdict"], pct(r["bar"]), " (!)" if r["bar"] >= NEAR_CEILING else ""),
                          "%s, bar %s" % (r["transfer_verdict"], pct(r["transfer_bar"]))]
            label = group if kind in ("author", "all", "editions") else "%s: %s" % (kind.replace("_", " "), group)
            lines.append("| %s | %d | %s | %s | %s | %s |" % (label, a["pairs"], " | ".join(cells), pct(a["both_orders"]),
                                                           pct(a["picks_a"]), a["unanswered"]))
        lines.append("")
        sens = [keyed.get(("all", "all pairs", v)) for v in ("text", "levelled")]
        if any(r and "any_line_accuracy" in r for r in sens):
            parts = ["%s on `%s`, %d of its %d unanswered calls given an answer" % (
                "%s [%s, %s]" % (pct(r["any_line_accuracy"]), pct(r["any_line_ci_low"]), pct(r["any_line_ci_high"])),
                "text" if r["variant"] == "text" else "text_levelled", r["any_line_recovered"], r["unanswered"])
                for r in sens if r and "any_line_accuracy" in r]
            lines += ["Sensitivity, not a score: the scorer reads the letter from a reply's first line only. "
                      "If a line holding only a letter counted wherever it stood, T1 on all pairs would be " +
                      "; ".join(parts) + ".", ""]
        lines += ["### T1, position and length", "",
                  "A model that answers by position gives the same letter in both orders, so it never picks the "
                  "same version twice. \"Same version\" is the share of pairs where it did; \"later, of those\" is "
                  "how often that version was the later one. \"Picks the longer\" counts answered calls on pairs "
                  "whose versions differ in length (chance 50%).", "",
                  "| Group | Pairs | Same version, `text` | Later, of those | Picks the longer, `text` | "
                  "Same version, `text_levelled` | Later, of those | Picks the longer, `text_levelled` |",
                  "|---|---|---|---|---|---|---|---|"]
        for kind, group in [("author", a) for a in authors] + [("all", "all pairs")]:
            a, b = keyed.get((kind, group, "text")), keyed.get((kind, group, "levelled"))
            if not a or not b:
                continue
            lines.append("| %s | %d | %s |" % (group, a["pairs"], " | ".join(
                "%s | %s | %s" % (pct(r["decided"]), pct(r["later_when_decided"]), pct(r["picks_longer"]))
                for r in (a, b))))
        lines.append("")
        lines += ["### T2, preference", "", "| Group | Pairs | Prefers the later version | Later in both orders | "
                  "Earlier in both orders | Picks A | Picks the longer | No answer |", "|---|---|---|---|---|---|---|---|"]
        for r in [r for r in t2 if r["model"] == model and r["kind"] in ("author", "all", "change_type")]:
            label = r["group"] if r["kind"] != "change_type" else "change type: " + r["group"]
            lines.append("| %s | %d | %s [%s, %s] | %s | %s | %s | %s | %d |" % (
                label, r["pairs"], pct(r["prefers_later"]), pct(r["ci_low"]), pct(r["ci_high"]),
                pct(r["later_both_orders"]), pct(r["earlier_both_orders"]), pct(r["picks_a"]),
                pct(r["picks_longer"]), r["unanswered"]))
        lines.append("")
        lines += ["### Recognition probe", "", "| Author | Pairs | Author named | Work named |", "|---|---|---|---|"]
        for r in [r for r in rec if r["model"] == model]:
            lines.append("| %s | %d | %s | %s |" % (r["author"], r["pairs"], pct(r["author_named"]), pct(r["work_named"])))
        lines.append("")
    return "\n".join(lines)


T1_FIELDS = ["model", "variant", "kind", "group", "pairs", "accuracy", "ci_low", "ci_high", "both_orders", "picks_a",
             "unanswered", "decided", "later_when_decided", "picks_longer", "bar", "bar_baseline", "verdict",
             "transfer_bar", "transfer_baseline", "transfer_verdict", "any_line_accuracy", "any_line_ci_low",
             "any_line_ci_high", "any_line_recovered"]
T2_FIELDS = ["model", "kind", "group", "pairs", "prefers_later", "ci_low", "ci_high", "later_both_orders",
             "earlier_both_orders", "picks_a", "picks_longer", "unanswered"]
REC_FIELDS = ["model", "author", "pairs", "author_named", "work_named"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pairs", default=PAIRS)
    parser.add_argument("--judgments", default=JUDGMENTS)
    parser.add_argument("--results", default=RESULTS, help="where the baselines are and the scores go")
    args = parser.parse_args(argv)
    with open(args.pairs, encoding="utf-8") as handle:
        pairs = [json.loads(line) for line in handle if line.strip()]
    with open(WORKS, encoding="utf-8") as handle:
        works = json.load(handle)["works"]
    per_pair, labels, details = load_baselines(args.results, args.pairs)
    rows = read_csv(args.judgments) if os.path.exists(args.judgments) else []
    known = set(p["pair_id"] for p in pairs)
    stray = sorted(set(r["pair_id"] for r in rows) - known)
    if stray:
        raise SystemExit("judgments for pairs not in %s, e.g. %s" % (os.path.relpath(args.pairs, ROOT), stray[0]))
    t1, t2, rec, per, partial = score(pairs, rows, per_pair, labels, works)
    write_csv(os.path.join(args.results, "scores_t1.csv"), t1, T1_FIELDS)
    write_csv(os.path.join(args.results, "scores_t2.csv"), t2, T2_FIELDS)
    write_csv(os.path.join(args.results, "recognition.csv"), rec, REC_FIELDS)
    per_fields = ["model", "pair_id", "author"] + ["%s_%s_%s" % (t, v, o) for t, v in
                                                   (("t1", "text"), ("t1", "levelled"), ("t2", "text"))
                                                   for o in ORDERS] + ["probe_author", "probe_work", "author_named"]
    write_csv(os.path.join(args.results, "per_pair.csv"), per, per_fields)
    text = summary(pairs, t1, t2, rec, per_pair, labels, details, partial)
    with open(os.path.join(args.results, "summary.md"), "w", encoding="utf-8") as handle:
        handle.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
