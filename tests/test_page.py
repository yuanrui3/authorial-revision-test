"""Tests for the results page builder, src/page.py. The small texts are invented;
the last tests build the page from the committed results files."""

import json
import os
import re

import pytest

import page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_mark_changes_marks_only_what_differs():
    a, b = page.mark_changes("He did not know what she said.", "He never knew what she said.")
    assert a == "He <mark>did not know</mark> what she said."
    assert b == "He <mark>never knew</mark> what she said."


def test_mark_changes_escapes_text_and_keeps_spacing():
    a, b = page.mark_changes("If a < b, then stop.", "If a > b, then go on.")
    assert a == "If a <mark>&lt;</mark> b, then <mark>stop</mark>."
    assert b == "If a <mark>&gt;</mark> b, then <mark>go on</mark>."
    a, b = page.mark_changes("the same", "the same")
    assert a == b == "the same" and "<mark>" not in a


def test_second_line_is_the_reason():
    assert page.second_line("B\n\nBecause it is tighter.\nAnd shorter.") == "Because it is tighter. And shorter."
    assert page.second_line("A") == ""


def test_costs_from_log_sums_measured_runs_per_model():
    log = """# Run log

## 2026-11-28 15:24 UTC: haiku-5.5, direct

- Estimate before sending: 14,957 input and 3,240 output tokens, $0.50.
- Done 2026-11-28 15:25 UTC: 48 sent. Measured: 18,186 input and 4,610 output tokens, $0.01.

## 2026-11-28 15:26 UTC: opus-5.5-low, batch

- Submitted as batch msgbatch_x.

## 2026-11-28 15:30 UTC: opus-5.5-low, batch msgbatch_x collected

- Done 2026-11-28 15:30 UTC: 1501 sent. Measured: 652,546 input and 131,041 output tokens, $4.32.

## 2026-12-17 23:17 UTC: haiku-5.5, direct

- Done 2026-12-17 23:17 UTC: 5 sent. Measured: 2,110 input and 361 output tokens, $0.06.
"""
    cost = page.costs_from_log(log)
    assert cost == pytest.approx({"haiku-5.5": 0.07, "opus-5.5-low": 4.32})
    assert page.last_run_date(log) == "2026-12-17"


def _pp(pid, model, early_first, late_first):
    return {"pair_id": pid, "model": model, "t2_text_early_first": early_first, "t2_text_late_first": late_first}


def test_example_pair_takes_the_first_checked_james_pair_all_models_prefer_early():
    def pair(pid, author="Henry James", hand=True, twice=True):
        return {"pair_id": pid, "author": author, "checked_by_hand": hand, "transcription_checked": twice}

    pairs = [pair("james-c3"), pair("james-c1", hand=False), pair("james-c2"), pair("shelley-c0", "Mary Shelley")]
    rows = []
    for pid in ("james-c1", "james-c2", "james-c3", "shelley-c0"):
        rows += [_pp(pid, "m1", "early", "early"), _pp(pid, "m2", "early", "early")]
    rows[2] = _pp("james-c2", "m1", "early", "late")  # m1 prefers the later version once
    ex, count = page.example_pair(pairs, rows, ["m1", "m2"])
    assert ex["pair_id"] == "james-c3" and count == 1
    ex, count = page.example_pair(pairs, rows, ["m1", "m2", "m3"])  # m3 never answered
    assert ex is None and count == 0


def test_a_claim_that_fails_stops_the_build():
    page.check(True, "fine")
    with pytest.raises(SystemExit, match="no longer support"):
        page.check(False, "no model prefers the later James")


def test_a_model_with_no_display_name_stops_the_build():
    with pytest.raises(SystemExit, match="no display name"):
        page.scored_models([{"model": "haiku-5.5"}, {"model": "new-model"}])
    assert page.scored_models([{"model": "opus-5.5-low"}, {"model": "haiku-5.5"}]) == ["haiku-5.5", "opus-5.5-low"]


@pytest.fixture(scope="module")
def built():
    return page.build(page.load(ROOT))


def test_page_is_self_contained(built):
    assert built.startswith("<!DOCTYPE html>")
    assert not re.search(r"<script[^>]+src=", built)
    assert not re.search(r"<link[^>]+stylesheet", built)
    assert not re.search(r"url\(\s*['\"]?https?:", built)
    assert "@import" not in built


def test_page_numbers_come_from_the_scores(built):
    data = page.load(ROOT)
    t1 = {(r["model"], r["variant"], r["group"]): r for r in data["t1"]}
    opus = float(t1[("opus-5.5-low", "text", "all pairs")]["accuracy"])
    assert "<b>%s</b>" % page.pct(opus) in built
    chart = json.loads(re.search(r'<script type="application/json" id="fig-data">(.*?)</script>', built, re.S)
                       .group(1).replace("<\\/", "</"))
    assert [m["label"] for m in chart["models"]] == ["Haiku 5.5", "Sonnet 5.5", "Opus 5.5"]
    assert [g["n"] for g in chart["groups"]][-1] == len(data["pairs"])
    assert chart["t1"]["opus-5.5-low"]["all pairs"]["v"] == opus


def test_committed_page_matches_the_results(built):
    """site/index.html is rebuilt whenever the results change."""
    with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as fh:
        assert fh.read() == built, "site/index.html is stale: run python3 -I src/page.py"
