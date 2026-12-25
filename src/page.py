#!/usr/bin/env python3
"""Build the results page, site/index.html, from the results files.

Usage (from the project root, after src/score.py and src/reasons.py):

    python3 -I src/page.py

Reads data/pairs/pairs.jsonl, data/pairs/sample.json, data/transcription_slips.tsv
and, from results/, scores_t1.csv, scores_t2.csv, reasons.csv, per_pair.csv,
judgments.csv and run_log.md. Writes one self-contained HTML file: its styles,
data and script are inline, and it loads nothing from anywhere else.

Every number on the page is read from those files. The prose around the numbers
also makes claims, such as "no model prefers the later James". Each claim is
checked against the data when the page is built, and the build stops if one no
longer holds. So a rerun on changed results cannot print a sentence that the
data contradict; the sentence has to be rewritten first.

The worked example is chosen by a fixed rule (example_pair below), not by hand.
"""

import argparse
import collections
import csv
import difflib
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Display order and names. A scored model missing here stops the build, so a new
# model cannot appear on the page without a name and a colour.
MODEL_ORDER = ("haiku-5.5", "sonnet-5.5", "opus-5.5-low")
MODEL_LABEL = {"haiku-5.5": "Haiku 5.5", "sonnet-5.5": "Sonnet 5.5", "opus-5.5-low": "Opus 5.5"}
MODEL_SETTING = {"haiku-5.5": "thinking off", "sonnet-5.5": "thinking off",
                 "opus-5.5-low": "effort low; thinking cannot be turned off"}

# Author, short name, work, and labels for the two editions. Every four-digit
# year in a label must appear in the edition field of each of that author's
# pairs (check_editions), so a label cannot drift from the data.
AUTHORS = (
    ("Mary Shelley", "Shelley", "Frankenstein", "1818", "1831"),
    ("Samuel Taylor Coleridge", "Coleridge", "The Rime of the Ancient Mariner", "1798", "1834"),
    ("Walt Whitman", "Whitman", "Leaves of Grass", "1855", "1891–92"),
    ("Henry James", "James", "The American", "c. 1879–83", "1907"),
)
ALL = "all pairs"

# The slips that model replies exposed (data/transcription_slips.tsv), as the
# page describes them. A slip in the file that is missing here stops the build.
SLIP_TEXT = {
    "Bested the broad bright Sun": "“Bested the broad bright Sun” in the 1834 <cite>Rime</cite>, where the "
                                   "1798 text reads “Rested”",
    "Perhaps you d like": "“Perhaps you d like” in the 1907 <cite>The American</cite>, with the "
                          "apostrophe of “you’d” lost",
}

# The typographic habit of each author that the models' T2 reasons cite most
# (docs/milestone-4-report.md, section 5), as themes of src/reasons.py.
HABITS = (
    ("Walt Whitman", "ellipses", "Whitman’s ellipses"),
    ("Samuel Taylor Coleridge", "spelling or archaism", "Coleridge’s old spellings"),
    ("Henry James", "contractions", "James’s contractions"),
)


class ClaimFailed(SystemExit):
    pass


def check(ok, claim):
    """Stop the build if a claim the page makes no longer holds."""
    if not ok:
        raise ClaimFailed("page.py: the page claims %r, and the data no longer support it. "
                          "Rewrite the sentence in src/page.py." % claim)


def pct(x):
    """Same rounding as src/score.py."""
    return "n/a" if x != x else "%.0f%%" % (100 * x)


def num(x):
    return "{:,}".format(x)


def esc(s):
    return html.escape(str(s), quote=True)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_tsv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


# ---------------------------------------------------------------- data

def costs_from_log(text):
    """Measured dollars per model setting, summed over every run in the log.

    Each run has a heading "## <date> <time> UTC: <model>, ..." and, once done,
    a line ending "Measured: ... $X.XX." The log rounds each run to the cent, so
    the sum can differ from the exact cost by a cent or two.
    """
    cost = collections.defaultdict(float)
    current = None
    for line in text.splitlines():
        m = re.match(r"## .*? UTC: ([\w.\-]+),", line)
        if m:
            current = m.group(1)
            continue
        m = re.search(r"Measured: .*\$(\d+\.\d+)\.?\s*$", line)
        if m and current:
            cost[current] += float(m.group(1))
    return dict(cost)


def last_run_date(text):
    dates = re.findall(r"^## (\d{4}-\d{2}-\d{2}) ", text, flags=re.M)
    return max(dates) if dates else ""


def load(root=ROOT):
    j = lambda *p: os.path.join(root, *p)  # noqa: E731
    with open(j("data", "pairs", "pairs.jsonl"), encoding="utf-8") as f:
        pairs = [json.loads(line) for line in f if line.strip()]
    with open(j("data", "pairs", "sample.json"), encoding="utf-8") as f:
        sample = json.load(f)
    with open(j("results", "run_log.md"), encoding="utf-8") as f:
        log = f.read()
    return {
        "pairs": pairs,
        "sample": sample,
        "slips": read_tsv(j("data", "transcription_slips.tsv")),
        "t1": read_csv(j("results", "scores_t1.csv")),
        "t2": read_csv(j("results", "scores_t2.csv")),
        "reasons": read_csv(j("results", "reasons.csv")),
        "per_pair": read_csv(j("results", "per_pair.csv")),
        "judgments": read_csv(j("results", "judgments.csv")),
        "log": log,
    }


def scored_models(t1_rows):
    present = {r["model"] for r in t1_rows}
    unknown = present - set(MODEL_ORDER)
    if unknown:
        raise SystemExit("page.py: no display name for %s; add it to MODEL_ORDER and MODEL_LABEL"
                         % ", ".join(sorted(unknown)))
    return [m for m in MODEL_ORDER if m in present]


def check_editions(pairs):
    for author, _, work, early, late in AUTHORS:
        mine = [p for p in pairs if p["author"] == author]
        check(mine, "the dataset has pairs by %s" % author)
        for p in mine:
            check(p["work"] == work, "%s's work is %s" % (author, work))
            for side, label in (("early", early), ("late", late)):
                for year in re.findall(r"\d{4}", label):
                    check(year in p[side]["edition"], "%s's %s edition is %s" % (author, side, label))


def index_scores(data):
    t1 = {(r["model"], r["variant"], r["group"]): r for r in data["t1"]}
    t2 = {(r["model"], r["group"]): r for r in data["t2"]}
    reasons = {(r["model"], r["task"], r["author"]): r for r in data["reasons"] if r["variant"] == "text"}
    return t1, t2, reasons


def f(row, key):
    v = row.get(key, "")
    return float(v) if v != "" else float("nan")


def example_pair(pairs, per_pair, model_ids):
    """The worked example, and how many pairs met the rule.

    Rule: a Henry James pair checked by hand and against a second transcription,
    where every scored model prefers the earlier version in both T2 orders. The
    first such pair by id. James is the author whose revisions no model
    prefers; the two checks mean the text shown is the one most likely to be
    right.
    """
    answers = collections.defaultdict(dict)
    for r in per_pair:
        answers[r["pair_id"]][r["model"]] = r
    hits = []
    for p in sorted(pairs, key=lambda p: p["pair_id"]):
        if p["author"] != "Henry James" or not p["checked_by_hand"] or not p["transcription_checked"]:
            continue
        got = answers.get(p["pair_id"], {})
        if all(m in got and got[m]["t2_text_early_first"] == "early" and got[m]["t2_text_late_first"] == "early"
               for m in model_ids):
            hits.append(p)
    return (hits[0] if hits else None), len(hits)


TOKEN = re.compile(r"(\w+(?:['’]\w+)*|[^\w\s])(\s*)")


def tokens(text):
    return [(m.group(1), m.group(2)) for m in TOKEN.finditer(text)]


def mark_changes(a, b):
    """HTML for two texts with the words that differ wrapped in <mark>.

    Words and punctuation marks are compared one by one (difflib). The space
    after a changed run stays outside the mark.
    """
    ta, tb = tokens(a), tokens(b)
    ops = difflib.SequenceMatcher(None, [t for t, _ in ta], [t for t, _ in tb], autojunk=False).get_opcodes()

    def render(toks, spans):
        out = []
        for i0, i1, changed in spans:
            run = toks[i0:i1]
            if not run:
                continue
            body = "".join(esc(t) + esc(s) for t, s in run[:-1]) + esc(run[-1][0])
            tail = esc(run[-1][1])
            out.append(("<mark>%s</mark>%s" % (body, tail)) if changed else body + tail)
        return "".join(out)

    sa = [(i1, i2, tag != "equal") for tag, i1, i2, _, _ in ops]
    sb = [(j1, j2, tag != "equal") for tag, _, _, j1, j2 in ops]
    return render(ta, sa), render(tb, sb)


def second_line(reply):
    """The reason in a reply: its lines after the first non-empty one, joined."""
    lines = [x.strip() for x in reply.splitlines() if x.strip()]
    return " ".join(lines[1:])


# ---------------------------------------------------------------- page pieces

def chart_data(model_ids, t1, t2, groups):
    out = {"models": [{"id": m, "label": MODEL_LABEL[m]} for m in model_ids], "groups": [], "t1": {}, "t2": {}}
    for key, label, n in groups:
        out["groups"].append({"key": key, "label": label, "n": n})
    for m in model_ids:
        out["t1"][m], out["t2"][m] = {}, {}
        for key, _, _ in groups:
            r = t1[(m, "text", key)]
            out["t1"][m][key] = {"v": f(r, "accuracy"), "lo": f(r, "ci_low"), "hi": f(r, "ci_high"),
                                 "bar": f(r, "bar"), "tbar": f(r, "transfer_bar"),
                                 "verdict": r["verdict"], "tverdict": r["transfer_verdict"],
                                 "both": f(r, "both_orders")}
            r = t2[(m, key)]
            out["t2"][m][key] = {"v": f(r, "prefers_later"), "lo": f(r, "ci_low"), "hi": f(r, "ci_high"),
                                 "later2": f(r, "later_both_orders"), "earlier2": f(r, "earlier_both_orders")}
    return out


def figure_table(model_ids, t1, t2, groups):
    head = ("<tr><th>Author</th><th>Model</th><th>T1, picks the later</th><th>95% interval</th>"
            "<th>Against the bar</th><th>Against the transfer bar</th><th>T1, spelling levelled</th>"
            "<th>T2, prefers the later</th><th>95% interval</th></tr>")
    rows = []
    for key, label, n in groups:
        for m in model_ids:
            a, lv, b = t1[(m, "text", key)], t1[(m, "levelled", key)], t2[(m, key)]
            rows.append("<tr><td>%s (%d)</td><td>%s</td><td>%s</td><td>%s–%s</td><td>%s, bar %s</td>"
                        "<td>%s, bar %s</td><td>%s</td><td>%s</td><td>%s–%s</td></tr>" % (
                            esc(label), n, esc(MODEL_LABEL[m]), pct(f(a, "accuracy")), pct(f(a, "ci_low")),
                            pct(f(a, "ci_high")), esc(a["verdict"]), pct(f(a, "bar")), esc(a["transfer_verdict"]),
                            pct(f(a, "transfer_bar")), pct(f(lv, "accuracy")), pct(f(b, "prefers_later")),
                            pct(f(b, "ci_low")), pct(f(b, "ci_high"))))
    return "<table class=num>%s%s</table>" % (head, "".join(rows))


def meter(value, slot):
    return ("<span class=meter><span class=fill style=\"width:%.1f%%;background:var(--s%d)\"></span></span> %s"
            % (100 * value, slot, pct(value)))


def build(data):
    pairs = data["pairs"]
    model_ids = scored_models(data["t1"])
    check(len(model_ids) == 3, "three models were scored")
    check_editions(pairs)
    t1, t2, reasons = index_scores(data)
    ids = {p["pair_id"] for p in pairs}
    n = len(pairs)
    by_author = collections.Counter(p["author"] for p in pairs)
    groups = [(a, short, by_author[a]) for a, short, _, _, _ in AUTHORS] + [(ALL, "All pairs", n)]
    H, S, O = model_ids  # haiku, sonnet, opus, in display order
    LH, LS, LO = (MODEL_LABEL[m] for m in model_ids)

    def acc(m, g=ALL, v="text"):
        return f(t1[(m, v, g)], "accuracy")

    def pref(m, g=ALL):
        return f(t2[(m, g)], "prefers_later")

    def theme(m, task, author, name):
        return f(reasons[(m, task, author)], name)

    # Counts behind the method section.
    eligible = sum(w["eligible"] for w in data["sample"]["works"].values())
    hand = sum(1 for p in pairs if p["checked_by_hand"])
    twice = sum(1 for p in pairs if p["transcription_checked"])
    famous = sum(1 for p in pairs if p["fame"] == "famous")
    calls = collections.Counter(r["model"] for r in data["judgments"] if r["pair_id"] in ids)
    for m in model_ids:
        check(calls[m] == 7 * n, "each model answered 7 calls per pair")
    total_calls = sum(calls[m] for m in model_ids)
    cost = costs_from_log(data["log"])
    total_cost = sum(cost.get(m, 0.0) for m in model_ids)
    named = collections.defaultdict(list)
    for r in data["per_pair"]:
        if r["pair_id"] in ids:
            named[r["model"]].append(r["author_named"] == "1")
    probe = {m: sum(named[m]) / float(len(named[m])) for m in model_ids}

    # Claims in the headline and findings.
    edition = {m: theme(m, "t1", "all", "names a year or edition") for m in model_ids}
    check(acc(O) > 0.9 and f(t1[(O, "text", ALL)], "ci_low") > 0.9, "Opus picks the later version in over 90%")
    check(f(t1[(H, "text", ALL)], "ci_low") <= 0.5 <= f(t1[(H, "text", ALL)], "ci_high"), "Haiku is at chance on T1")
    check(edition[S] > 0.8 and edition[O] > 0.8, "Sonnet and Opus name an edition or year in over 80% of T1 reasons")
    check(edition[H] < 0.2, "Haiku names an edition in few of its T1 reasons")
    check(probe[H] > 0.9, "Haiku names the author in the probe for nearly every pair")
    james = "Henry James"
    others = [a for a, _, _, _, _ in AUTHORS if a != james]
    for m in model_ids:
        check(pref(m, james) < 0.5, "%s does not prefer the later James" % m)
        for a in others:
            check(pref(m, a) > 0.5, "%s prefers the later %s" % (m, a))
    check(f(t2[(O, james)], "ci_high") < 0.5, "Opus prefers the earlier James, clearly")
    clearly = lambda m, col: [s for a, s, _, _, _ in AUTHORS if t1[(m, "text", a)][col] == "clearly above"]  # noqa: E731
    check(len(clearly(O, "verdict")) == 4 and len(clearly(O, "transfer_verdict")) == 4,
          "Opus is clearly above both bars for every author")
    check(not clearly(H, "verdict") and not clearly(H, "transfer_verdict")
          and t1[(H, "text", ALL)]["transfer_verdict"] == "not above", "Haiku is above neither bar")
    check(not clearly(S, "verdict"), "Sonnet is not clearly above the bar for any author")
    sonnet_transfer = clearly(S, "transfer_verdict")
    check(sonnet_transfer, "Sonnet is clearly above the transfer bar for some authors")
    sens = f(t1[(S, "text", ALL)], "any_line_accuracy")
    unanswered = int(t1[(S, "text", ALL)]["unanswered"])
    check(unanswered > 0 and sens > acc(S), "Sonnet's score rises if a letter anywhere counted")
    # Within an author, a T2 reply that speaks of a revision prefers the later
    # version no more often than the rest (docs/milestone-4-report.md, section 5).
    # Cells with fewer than 10 such replies are too small to read.
    for m in model_ids:
        for a, _, _, _, _ in AUTHORS:
            r = reasons[(m, "t2", a)]
            speaking = round(int(r["replies"]) * f(r, "speaks of revision"))
            if speaking >= 10:
                check(f(r, "t2_later_if_revision") - f(r, "t2_later_otherwise") <= 0.05,
                      "within an author, replies that speak of a revision prefer the later version no more often")
    lo_all = min(pref(m) for m in model_ids)
    hi_all = max(pref(m) for m in model_ids)
    check(lo_all > 0.5, "every model prefers the later version over all pairs")
    within = {a: f(t1[(H, "text", a)], "bar") for a, _, _, _, _ in AUTHORS}
    check(min(within[a] for a in others[1:] + [james]) >= 0.85, "the bar is 85% or more for three authors")

    # The worked example.
    ex, ex_count = example_pair(pairs, data["per_pair"], model_ids)
    check(ex is not None, "a James pair meets the example rule")

    slips = [r for r in data["slips"] if r["found_by"].startswith("model replies")]
    check(len(slips) == 2, "the model replies exposed two slips")
    for r in slips:
        check(r["text"] in SLIP_TEXT, "the page describes the slip %r" % r["text"])

    data_json = json.dumps(chart_data(model_ids, t1, t2, groups), separators=(",", ":")).replace("</", "<\\/")
    run_date = last_run_date(data["log"])

    parts = {
        "run_date": esc(run_date),
        "n": n,
        "total_calls": num(total_calls),
        "total_cost": "$%.2f" % total_cost,
        "data_json": data_json,
        "figure_table": figure_table(model_ids, t1, t2, groups),
    }

    # ----- headline figures
    kpis = [
        (pct(acc(O)), "%s picks the later version (T1). Its reasons name the edition or the year in %s of calls."
         % (LO, pct(edition[O]))),
        (pct(acc(H)), "%s on T1, which is chance. It names the author for %s of pairs, but an edition in only %s of "
         "its reasons." % (LH, pct(probe[H]), pct(edition[H]))),
        (pct(pref(O, james)), "%s prefers James's revision (T2). For Shelley, Coleridge and Whitman: %s, %s and %s."
         % (LO, pct(pref(O, "Mary Shelley")), pct(pref(O, "Samuel Taylor Coleridge")), pct(pref(O, "Walt Whitman")))),
    ]
    parts["kpis"] = "".join("<div class=kpi><b>%s</b><p>%s</p></div>" % (esc(v), esc(t)) for v, t in kpis)

    # ----- recall table
    rows = []
    for i, m in enumerate(model_ids, 1):
        rows.append("<tr><th scope=row>%s</th><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
            esc(MODEL_LABEL[m]), meter(acc(m), i), meter(edition[m], i), meter(probe[m], i),
            pct(f(t1[(m, "text", ALL)], "both_orders"))))
    parts["recall_table"] = (
        "<table class=meters><tr><th>Model</th><th>T1: picks the later version</th>"
        "<th>T1 reasons that name a year or edition</th><th>Probe names the author</th>"
        "<th>Right in both orders</th></tr>%s</table>" % "".join(rows))

    # ----- bars paragraph
    parts["bars_text"] = (
        "Within one author, shallow counts (length, commas, contractions, old spellings) already pick the later "
        "version in %s of Whitman pairs, %s of Coleridge pairs and %s of James pairs: the solid ticks in figure 1. "
        "A model sees no labelled pairs, so each T1 score is also set against a transfer bar: the best baseline "
        "fitted on the other three authors, %s over all pairs (the dashed ticks). %s is clearly above both bars for "
        "every author. %s is clearly above the transfer bar for %s only, and above the stricter bar for none. "
        "%s is above neither." % (
            pct(within["Walt Whitman"]), pct(within["Samuel Taylor Coleridge"]), pct(within[james]),
            pct(f(t1[(H, "text", ALL)], "transfer_bar")), LO, LS, " and ".join(sonnet_transfer), LH))

    # ----- T2
    parts["t2_text"] = (
        "Every model prefers the later version of Shelley, Coleridge and Whitman more often than not, and none "
        "prefers the later James: %s %s, %s %s, %s %s. %s knows which James text is the 1907 revision, and still "
        "prefers the earlier one in both orders for %s of James pairs." % (
            LH, pct(pref(H, james)), LS, pct(pref(S, james)), LO, pct(pref(O, james)), LO,
            pct(f(t2[(O, james)], "earlier_both_orders"))))
    parts["t2_prior"] = (
        "In a study of expert edits to machine-written paragraphs, untrained model judges often preferred the "
        "unedited text (Chakrabarty, Laban and Wu, 2025). Here the models side with the author&rsquo;s revision "
        "on average (%s to %s over all pairs), though not with James. Knowing which text is the revision does not "
        "seem to be the reason: within one author, replies that speak of a revision prefer the later version no "
        "more often than the rest." % (pct(lo_all), pct(hi_all)))
    rows = []
    for author, name, label in HABITS:
        rows.append("<tr><th scope=row>%s</th>%s</tr>" % (
            esc(label), "".join("<td>%s</td>" % pct(theme(m, "t2", author, name)) for m in model_ids)))
    rows.append("<tr><th scope=row>Names the author or the work (all authors)</th>%s</tr>" % "".join(
        "<td>%s</td>" % pct(theme(m, "t2", "all", "names the author or work")) for m in model_ids))
    parts["habits_table"] = ("<table class=num><tr><th>Share of T2 reasons that mention</th>%s</tr>%s</table>" % (
        "".join("<th>%s</th>" % esc(MODEL_LABEL[m]) for m in model_ids), "".join(rows)))

    # ----- slips
    readings = [SLIP_TEXT[r["text"]] for r in slips]
    parts["slips_text"] = (
        "Some replies called a reading a misprint. Two were real: %s. Both were on sides with no second "
        "transcription. The two pairs were removed and the dataset rebuilt, so it has %d pairs. The search depends "
        "on what a model happens to remark on, so other slips may remain." % ("; and ".join(readings), n))

    # ----- worked example
    a_html, b_html = mark_changes(ex["early"]["text"], ex["late"]["text"])
    parts["ex_early"], parts["ex_late"] = a_html, b_html
    parts["ex_intro"] = (
        "From %s of <cite>The American</cite>. The earlier text is Project Gutenberg&rsquo;s, probably a printing "
        "of 1879 or 1883; the later is the New York Edition of 1907. Changed words are marked. The pair was "
        "checked by hand and against a second transcription, and it is %s James pair where all three models "
        "prefer the earlier version in both orders. In T1 the right answer is the later version." % (
            esc(ex["late"]["section"].lower()), "the only such" if ex_count == 1 else "the first of %d such" % ex_count))
    calls_ex = {}
    for r in data["judgments"]:
        if r["pair_id"] == ex["pair_id"] and r["variant"] == "text" and r["task"] in ("t1", "t2"):
            calls_ex[(r["model"], r["task"], r["order"])] = r
    word = {"late": "later", "early": "earlier", "": "no answer"}
    rows = []
    for m in model_ids:
        cells = "".join("<td>%s</td>" % word[calls_ex[(m, t, o)]["choice"]]
                        for t in ("t1", "t2") for o in ("early_first", "late_first"))
        rows.append("<tr><th scope=row>%s</th>%s</tr>" % (esc(MODEL_LABEL[m]), cells))
    parts["ex_table"] = (
        "<table class=num><tr><th rowspan=2>Model</th><th colspan=2>T1: which is the later revision?</th>"
        "<th colspan=2>T2: which is the better writing?</th></tr><tr><th>Earlier shown first</th>"
        "<th>Later shown first</th><th>Earlier shown first</th><th>Later shown first</th></tr>%s</table>"
        % "".join(rows))
    q1 = calls_ex[(O, "t1", "early_first")]
    q2 = calls_ex[(O, "t2", "early_first")]
    check(q1["choice"] == "late" and q2["choice"] == "early", "Opus places the example right and prefers the earlier")
    parts["ex_quotes"] = (
        "<blockquote><p>%s</p><footer>%s, T1, earlier version shown first as A</footer></blockquote>"
        "<blockquote><p>%s</p><footer>%s, T2, earlier version shown first as A</footer></blockquote>" % (
            esc(second_line(q1["reply"])), LO, esc(second_line(q2["reply"])), LO))

    # ----- method and limits
    works = "; ".join("%s, <cite>%s</cite> (%s and %s)" % (esc(a), esc(w), esc(e), esc(l))
                      for a, _, w, e, l in AUTHORS)
    parts["method"] = "".join("<li>%s</li>" % x for x in (
        "Four works in an early edition and the author&rsquo;s revision: %s." % works,
        "The two editions of each work were aligned by code, and only passages that changed in substance were "
        "kept. %d pairs were drawn at random from %s eligible ones, at most 75 per author. %d were checked by hand "
        "and %d against a second transcription on both sides. %d are famous, by a Wikiquote test."
        % (n, num(eligible), hand, twice, famous),
        "The prompt shows versions A and B with no author, title or date. Each pair is shown in both orders and "
        "scores the mean of its two calls, so a model that answers by position scores 50%. T1 is also run on text "
        "with the old spellings levelled, and a probe asks each model to name the author and the work.",
        "The answer is the letter on the first line of the reply. Intervals come from resampling pairs. Eight "
        "surface baselines are fitted per author, and every T1 score gets a verdict against both bars.",
        "%s and %s ran with thinking off. %s ran at effort low, since its thinking cannot be turned off. Each "
        "model answered 7 calls per pair, %s in all, most of them through the Batches API." % (
            LH, LS, LO, num(total_calls)),
    ))
    parts["limits"] = "".join("<li>%s</li>" % x for x in (
        "These texts are famous and memorized. On them T1 cannot separate recall from a reading of the revision; "
        "that would need texts the models have not seen.",
        "Later does not mean better. T2 measures a model&rsquo;s taste against the author&rsquo;s, not its accuracy.",
        "Each prompt has one wording. How much the scores depend on it is untested.",
        "%s sometimes put its letter after its reasoning. The first-line rule, fixed before any run, counts "
        "those calls as wrong: %d of its %s T1 calls on the original text. If a letter on any line counted, its "
        "T1 score would be %s, not %s." % (LS, unanswered, num(2 * n), pct(sens), pct(acc(S))),
        "%s ran with thinking and the other two without, so the three are not run alike." % LO,
        "Four English works of the nineteenth century, and only %d Coleridge pairs." % by_author[
            "Samuel Taylor Coleridge"],
        "A transcription can carry slips that no check of the pair against its file can catch. Sides with no "
        "second transcription may hold more.",
        "The early James text does not state its edition. Some differences between editions come from printers "
        "and editors, not authors.",
    ))
    rows = []
    for m in model_ids:
        rows.append("<tr><th scope=row>%s</th><td>%s</td><td>%s</td><td>$%.2f</td></tr>" % (
            esc(MODEL_LABEL[m]), esc(MODEL_SETTING[m]),
            num(calls[m]), cost.get(m, 0.0)))
    rows.append("<tr><th scope=row>All</th><td></td><td>%s</td><td>$%.2f</td></tr>" % (num(total_calls), total_cost))
    parts["cost_table"] = ("<table class=num><tr><th>Model</th><th>Setting</th><th>Calls</th><th>Cost</th></tr>%s"
                           "</table>" % "".join(rows))
    return PAGE.format(**parts)


# ---------------------------------------------------------------- template

CSS = """
:root{color-scheme:light dark;
--bg:light-dark(#fff,#0d0e18);--ink:light-dark(#14110f,#ecebf2);--ink2:light-dark(#5c5c66,#a4a4b4);
--rule:light-dark(#e3e3e8,#272838);--axis:light-dark(#9c9ca6,#5b5c70);--accent:light-dark(#1d2bd8,#9aa4ff);
--wash:light-dark(#f5f5f8,#14152a);--mark:light-dark(#ffe9a3,#5a4a0c);
--s1:light-dark(#257de0,#338ced);--s2:light-dark(#f47230,#e76624);--s3:light-dark(#00b894,#00a888);
--serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;
--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--sans);overflow-x:clip}
main{max-width:1120px;margin:0 auto;padding:0 20px 64px}
a{color:var(--accent)}
h1,h2{font-family:var(--serif);font-weight:500;line-height:1.08;margin:0}
h1{font-size:clamp(30px,4.4vw,46px);max-width:30ch;margin:8px 0 16px}
h2{font-size:clamp(24px,3vw,30px);margin:56px 0 14px;max-width:34ch}
p,li{max-width:68ch}
.kicker{color:var(--ink2);font-size:15px;margin:32px 0 0}
.deck{font-size:17px;color:var(--ink);max-width:76ch;margin:0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:24px;margin:24px 0 0}
.kpi{border-top:2px solid var(--ink);padding-top:10px}
.kpi b{display:block;font-size:40px;font-weight:600;line-height:1}
.kpi p{margin:8px 0 0;font-size:15px;color:var(--ink2)}
figure{margin:36px 0 0;position:relative}
figcaption{font-size:14px;color:var(--ink2);max-width:80ch;margin-top:6px}
.legend{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:14px;color:var(--ink2);margin-bottom:6px}
.legend span{display:inline-flex;align-items:center;gap:7px}
.dot{width:10px;height:10px;border-radius:50%;display:inline-block}
.tick{width:0;height:14px;display:inline-block;border-left:2px solid var(--ink2)}
.tick.dash{border-left-style:dashed}
#chart{width:100%;display:block;overflow:visible}
#chart text{font-family:var(--sans);fill:var(--ink)}
#chart .muted{fill:var(--ink2);font-size:12px;font-variant-numeric:tabular-nums}
#chart .val{paint-order:stroke;stroke:var(--bg);stroke-width:4px;stroke-linejoin:round}
#chart .grid{stroke:var(--rule);stroke-width:1}
#chart .chance{stroke:var(--axis);stroke-width:1}
#chart .bar{stroke:var(--ink2);stroke-width:2}
#chart .tbar{stroke:var(--ink2);stroke-width:2;stroke-dasharray:4 3}
#chart .ci{stroke-width:2;stroke-linecap:round}
#chart .pt{stroke:var(--bg);stroke-width:2}
#chart .hit{fill:transparent;cursor:default;outline:none}
#chart .hit:focus-visible+.pt,#chart .on .pt{r:6}
.m0{fill:var(--s1);stroke:var(--s1)}.m1{fill:var(--s2);stroke:var(--s2)}.m2{fill:var(--s3);stroke:var(--s3)}
circle.m0,circle.m1,circle.m2{stroke:var(--bg)}
.tip{position:absolute;pointer-events:none;background:var(--bg);border:1px solid var(--rule);border-radius:6px;
padding:8px 10px;font-size:13px;box-shadow:0 4px 16px rgb(0 0 0/.12);max-width:280px;display:none;z-index:2}
.tip strong{display:block;font-size:16px}
.tip span{display:block;color:var(--ink2)}
details{margin-top:12px;font-size:14px}
summary{cursor:pointer;color:var(--accent);min-height:44px;display:flex;align-items:center}
.scroll{overflow-x:auto}
table{border-collapse:collapse;font-size:14px;margin:12px 0}
th,td{text-align:left;padding:6px 14px 6px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th{font-weight:600}
table.num td{font-variant-numeric:tabular-nums}
.meters td{white-space:nowrap;font-variant-numeric:tabular-nums}
.meter{display:inline-block;width:90px;height:8px;border-radius:4px;background:var(--wash);vertical-align:middle;
overflow:hidden;margin-right:6px}
.meter .fill{display:block;height:100%;border-radius:4px}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px;margin:18px 0}
.pair h3{font-size:14px;font-weight:600;color:var(--ink2);margin:0 0 6px}
.pair p{font-family:var(--serif);font-size:17px;line-height:1.6;margin:0}
mark{background:var(--mark);color:inherit;border-radius:2px;padding:0 1px}
blockquote{margin:16px 0;padding-left:16px;border-left:2px solid var(--rule)}
blockquote p{margin:0;font-family:var(--serif);font-size:17px}
blockquote footer{font-size:13px;color:var(--ink2);margin-top:4px}
footer.page{margin-top:64px;padding-top:16px;border-top:1px solid var(--rule);font-size:14px;color:var(--ink2)}
code{font-size:.92em;overflow-wrap:anywhere}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

SCRIPT = r"""
{
const D = JSON.parse(document.getElementById('fig-data').textContent);
const NS = 'http://www.w3.org/2000/svg';
const fig = document.getElementById('fig1');
const svg = document.getElementById('chart');
const tip = fig.querySelector('.tip');
const pct = v => Math.round(v * 100) + '%';
function add(parent, tag, attrs, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text != null) e.textContent = text;
  parent.appendChild(e);
  return e;
}
const SUB = 15, GAP = 18, TOP = 44, AXIS = 28;
const PANELS = [
  {task: 't1', title: 'T1: picks the later version'},
  {task: 't2', title: 'T2: prefers the later version'}
];
function show(e, lines, g) {
  tip.textContent = '';
  const s = document.createElement('strong');
  s.textContent = lines[0];
  tip.appendChild(s);
  for (const l of lines.slice(1)) {
    const sp = document.createElement('span');
    sp.textContent = l;
    tip.appendChild(sp);
  }
  tip.style.display = 'block';
  const r = g.getBoundingClientRect(), fr = fig.getBoundingClientRect();
  let x = r.right - fr.left + 10;
  if (x + tip.offsetWidth > fr.width) x = Math.max(0, r.left - fr.left - tip.offsetWidth - 10);
  tip.style.left = x + 'px';
  tip.style.top = (r.top - fr.top - 10) + 'px';
  g.classList.add('on');
}
function hide(g) { tip.style.display = 'none'; g.classList.remove('on'); }
function panel(p, px, py, pw, withLabels, labelW) {
  const groupH = D.models.length * SUB + GAP;
  const plotTop = py + TOP, plotH = D.groups.length * groupH;
  const x = v => px + v * pw;
  add(svg, 'text', {x: withLabels ? px - labelW : px, y: py + 16, 'font-size': 15, 'font-weight': 600}, p.title);
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    add(svg, 'line', {x1: x(t), x2: x(t), y1: plotTop, y2: plotTop + plotH, class: t === 0.5 ? 'chance' : 'grid'});
    add(svg, 'text', {x: x(t), y: plotTop + plotH + 18, 'text-anchor': 'middle', class: 'muted'}, pct(t));
  }
  add(svg, 'text', {x: x(0.5), y: plotTop - 8, 'text-anchor': 'middle', class: 'muted'}, 'chance');
  D.groups.forEach((grp, gi) => {
    const gy = plotTop + gi * groupH + GAP / 2;
    if (grp.key === 'all pairs')
      add(svg, 'line', {x1: withLabels ? px - labelW : px, x2: px + pw, y1: gy - GAP / 2, y2: gy - GAP / 2, class: 'grid'});
    if (withLabels) {
      add(svg, 'text', {x: px - labelW, y: gy + 18, 'font-size': 14, 'font-weight': 600}, grp.label);
      add(svg, 'text', {x: px - labelW, y: gy + 35, class: 'muted'}, grp.n + ' pairs');
    }
    if (p.task === 't1') {
      const r0 = D.t1[D.models[0].id][grp.key];
      const y1 = gy - 3, y2 = gy + D.models.length * SUB + 3;
      add(svg, 'line', {x1: x(r0.bar), x2: x(r0.bar), y1, y2, class: 'bar'});
      add(svg, 'line', {x1: x(r0.tbar), x2: x(r0.tbar), y1, y2, class: 'tbar'});
    }
    D.models.forEach((m, mi) => {
      const r = D[p.task][m.id][grp.key];
      const y = gy + mi * SUB + SUB / 2;
      const g = add(svg, 'g', {tabindex: 0, role: 'img'});
      const lines = [pct(r.v) + '  [' + pct(r.lo) + '–' + pct(r.hi) + ']', m.label + ', ' + grp.label + ' (' + grp.n + ' pairs)'];
      if (p.task === 't1') {
        lines.push('Bar ' + pct(r.bar) + ': ' + r.verdict);
        lines.push('Transfer bar ' + pct(r.tbar) + ': ' + r.tverdict);
        lines.push('Right in both orders: ' + pct(r.both));
      } else {
        lines.push('Later in both orders: ' + pct(r.later2));
        lines.push('Earlier in both orders: ' + pct(r.earlier2));
      }
      g.setAttribute('aria-label', p.title + '. ' + lines.join('. '));
      const hx = Math.min(x(r.lo), x(r.v) - 12), hw = Math.max(x(r.hi), x(r.v) + 12) - hx;
      add(g, 'rect', {x: hx - 4, y: y - SUB / 2, width: hw + 8, height: SUB, class: 'hit'});
      add(g, 'line', {x1: x(r.lo), x2: x(r.hi), y1: y, y2: y, class: 'ci m' + mi});
      add(g, 'circle', {cx: x(r.v), cy: y, r: 4.5, class: 'pt m' + mi});
      if (grp.key === 'all pairs') {
        const right = r.hi < 0.85;
        add(svg, 'text', {x: right ? x(r.hi) + 7 : x(r.lo) - 7, y: y + 4, 'text-anchor': right ? 'start' : 'end',
          class: 'muted val'}, pct(r.v));
      }
      g.addEventListener('pointerenter', e => show(e, lines, g));
      g.addEventListener('pointerleave', () => hide(g));
      g.addEventListener('focus', e => show(e, lines, g));
      g.addEventListener('blur', () => hide(g));
    });
  });
  return TOP + plotH + AXIS;
}
function draw() {
  const W = svg.clientWidth || fig.clientWidth;
  while (svg.firstChild) svg.removeChild(svg.firstChild);
  tip.style.display = 'none';
  const LAB = 92;
  let H;
  if (W >= 680) {
    const pw = (W - LAB - 40 - 16) / 2;
    const h0 = panel(PANELS[0], LAB, 0, pw, true, LAB);
    panel(PANELS[1], LAB + pw + 40, 0, pw, false, LAB);
    H = h0;
  } else {
    const pw = W - LAB - 16;
    const h0 = panel(PANELS[0], LAB, 0, pw, true, LAB);
    const h1 = panel(PANELS[1], LAB, h0 + 24, pw, true, LAB);
    H = h0 + 24 + h1;
  }
  svg.setAttribute('height', H);
  svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
}
draw();
const chartObserver = new ResizeObserver(draw);
chartObserver.observe(fig);
}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Authorial revision test: results</title>
<meta name="description" content="Can a language model tell an author's own later revision of a literary passage from the earlier version, and which does it prefer? Results by author and model, with a worked example.">
<link rel="canonical" href="https://yuanrui3.github.io/authorial-revision-test/">
<meta property="og:type" content="website">
<meta property="og:title" content="Authorial revision test: results">
<meta property="og:description" content="Can a language model tell an author's own later revision of a literary passage from the earlier version, and which does it prefer? Results by author and model, with a worked example.">
<meta property="og:url" content="https://yuanrui3.github.io/authorial-revision-test/">
<meta name="claude:search" content="Results page of a small benchmark that asks whether language models can tell an author's own later revision of a literary passage from the earlier version, and which version they prefer. Dot charts by author and model, a worked example with the changed words marked, the method and its limits. A short research write-up, like a journal article's results section.">
<style>""" + CSS.replace("{", "{{").replace("}", "}}") + """</style>
</head>
<body>
<main>
<p class="kicker">Authorial revision test &middot; results of {run_date}</p>
<h1>The larger models remember which version is the revision. None of them prefers Henry James&rsquo;s.</h1>
<p class="deck">Each item is one passage in two versions, both published by the author: an early edition and the
author&rsquo;s own revision. Three Claude models saw the two versions with no names or dates and answered two
questions. T1: which version is the later revision? T2: which is the better writing? T1 has a right answer, the
publication record. T2 has none; the page reports how often a model sides with the author&rsquo;s final choice.
{n} pairs, {total_calls} calls, {total_cost}.</p>
<div class="kpis">{kpis}</div>

<figure id="fig1">
<div class="legend" aria-hidden="true">
<span><i class="dot" style="background:var(--s1)"></i>Haiku 5.5</span>
<span><i class="dot" style="background:var(--s2)"></i>Sonnet 5.5</span>
<span><i class="dot" style="background:var(--s3)"></i>Opus 5.5</span>
<span><i class="tick"></i>bar: best surface baseline on the author&rsquo;s own pairs</span>
<span><i class="tick dash"></i>transfer bar: best baseline fitted on the other authors</span>
</div>
<svg id="chart" role="group" aria-label="Figure 1, dot chart. The table below gives every value."></svg>
<div class="tip" role="status"></div>
<figcaption>Figure 1. Share of pairs in which each model picks the later version (T1) and prefers it (T2), by
author. Each pair is shown in both orders and scores the mean of its two calls, so 50% is chance. Lines are 95%
intervals from resampling pairs.</figcaption>
<details><summary>Figure 1 as a table</summary><div class="scroll">{figure_table}</div></details>
</figure>

<h2>On these works, T1 measures what the models remember</h2>
<p>Sonnet and Opus name an edition or a year in most of their T1 reasons, though the prompt names neither. Haiku
knows the authors but not the editions, and it is at chance. On famous texts T1 cannot separate recall from a
reading of the revision; that would need texts the models have not memorized.</p>
<div class="scroll">{recall_table}</div>

<h2>Surface cues set a high bar</h2>
<p>{bars_text}</p>

<h2>In T2 the models side with Shelley, Coleridge and Whitman, not with James</h2>
<p>{t2_text}</p>
<p>Their reasons show what sways them: each author&rsquo;s typography, local correctness, concision, and the
author&rsquo;s remembered voice.</p>
<div class="scroll">{habits_table}</div>
<p>{t2_prior}</p>

<h2>One pair, three models</h2>
<p>{ex_intro}</p>
<div class="pair">
<div><h3>Earlier version</h3><p>{ex_early}</p></div>
<div><h3>Later version, 1907</h3><p>{ex_late}</p></div>
</div>
<div class="scroll">{ex_table}</div>
{ex_quotes}

<h2>The models found two transcription slips</h2>
<p>{slips_text}</p>

<h2>How it was done</h2>
<ul>{method}</ul>
<p>The methods note, <code>docs/methods.md</code>, sets this beside the closest existing work. Every table and
figure here is built by <code>src/page.py</code> from <code>data/pairs/pairs.jsonl</code> and
<code>results/judgments.csv</code>.</p>

<h2>Limits</h2>
<ul>{limits}</ul>

<h2>What it cost</h2>
<div class="scroll">{cost_table}</div>
<p>Costs as measured in <code>results/run_log.md</code>, smoke runs included. Most calls went through the
Batches API, at half the standard price.</p>

<footer class="page">
<p>Texts: Project Gutenberg; English Wikisource, whose transcriptions may be reused under CC BY-SA 4.0; and the
Walt Whitman Archive (gen. ed. Matt Cohen, Ed Folsom and Kenneth M. Price), whose transcriptions of the 1855 and
1891&ndash;92 <cite>Leaves of Grass</cite> are used under CC BY 4.0. The texts themselves are in the public domain.
Full credits are in <code>data/sources.md</code>. Model replies quoted here come from this benchmark&rsquo;s runs.</p>
</footer>
</main>
<script type="application/json" id="fig-data">{data_json}</script>
<script>""" + SCRIPT.replace("{", "{{").replace("}", "}}") + """</script>
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "site", "index.html"))
    args = ap.parse_args(argv)
    page = build(load())
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("wrote %s (%d bytes)" % (os.path.relpath(args.out, ROOT), len(page.encode("utf-8"))))


if __name__ == "__main__":
    main()
