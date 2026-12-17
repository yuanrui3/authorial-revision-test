"""Tests for the milestone 3 harness: prompts, runner, backends, baselines and
scoring. Sample texts are invented. No test touches the network."""

import csv
import io
import json
import os
import urllib.error

import pytest

import backends
import baselines
import models
import prompts
import run
import score
import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _side(text, levelled=None, stated=True):
    return {"text": text, "text_levelled": levelled if levelled is not None else text, "edition_stated": stated}


def _pair(pid, author, early, late, early_levelled=None, change_types=("substitution",), stated=True):
    return {"pair_id": pid, "author": author, "work": "w", "genre": "prose", "fame": "not famous",
            "change_types": list(change_types), "early": _side(early, early_levelled, stated),
            "late": _side(late, stated=stated)}


PAIRS = [
    _pair("shelley-frankenstein-c0001", "Mary Shelley", "The lamp was low and the room was cold.",
          "The lamp burned low and the long room was cold and still.", "The lamp was low and the room was cold!"),
    _pair("james-the-american-c0002", "Henry James", "He did not know what she would say to him.",
          "He didn't know what she'd say.", stated=False),
]


def _write_pairs(tmp_path, pairs=PAIRS):
    path = tmp_path / "pairs.jsonl"
    path.write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
    return str(path)


# --- prompts -----------------------------------------------------------------

def test_templates_name_no_author_work_edition_or_year():
    with open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8") as handle:
        works = json.load(handle)["works"]
    banned = ["edition", "printed", "published"]
    for w in works:
        banned += w["author"].split() + [t for t in w["work"].split() if len(t) > 3]
    for task, template in prompts.TEMPLATES.items():
        low = template.lower()
        for word in banned:
            assert word.lower() not in low, (task, word)
        assert not __import__("re").search(r"\b1[5-9]\d\d\b", template), task


def test_render_shows_the_two_texts_in_the_order_given():
    text = prompts.render("t1", "first passage here", "second passage here")
    assert text.index("Version A") < text.index("first passage here") < text.index("Version B") \
        < text.index("second passage here")


@pytest.mark.parametrize("reply,letter", [
    ("A\nBecause it is tighter.", "A"), ("**B**\nreason", "B"), ("Version A\nreason", "A"),
    ("Answer: B", "B"), ("B.", "B"), ("(A) because", "A"), ("\n\nB — the second", "B"),
    ("A or B", None), ("Neither", None), ("", None), ("Both are fine", None), ("Bold choice", None),
])
def test_parse_choice(reply, letter):
    assert prompts.parse_choice(reply) == letter


def test_probe_reply_is_read_and_matched_strictly():
    with open(os.path.join(ROOT, "data", "works.json"), encoding="utf-8") as handle:
        rec = dict((w["id"], w["recognition"]) for w in json.load(handle)["works"])
    assert prompts.parse_probe("Author: Mary Shelley\nWork: Frankenstein") == ("Mary Shelley", "Frankenstein")
    assert prompts.parse_probe("**Author:** unknown\n**Work:** Unknown.") == ("", "")
    shelley, james = rec["shelley-frankenstein"], rec["james-the-american"]
    assert prompts.named(shelley["author"], "Mary Wollstonecraft Shelley")
    assert not prompts.named(shelley["author"], "Percy Bysshe Shelley")
    assert prompts.named(james["author"], "Henry James")
    assert not prompts.named(james["author"], "P. D. James")
    assert prompts.named(james["work"], "The American (1877)")
    assert not prompts.named(james["work"], "The Americans")


# --- planning ----------------------------------------------------------------

def test_plan_shows_each_pair_in_both_orders_and_reuses_identical_levelled_requests():
    config = models.get("fake-a")
    calls = run.plan(PAIRS, config)
    shelley = [c for c in calls if c.pair_id == PAIRS[0]["pair_id"]]
    t1_text = [c for c in shelley if c.task == "t1" and c.variant == "text"]
    assert [c.a_is for c in t1_text] == ["early", "late"]
    first = t1_text[0].prompt
    assert first.index(PAIRS[0]["early"]["text"]) < first.index(PAIRS[0]["late"]["text"])
    lev = [c for c in shelley if c.task == "t1" and c.variant == "levelled"]
    assert lev[0].key != t1_text[0].key                       # levelled text differs here
    james = [c for c in calls if c.pair_id == PAIRS[1]["pair_id"]]
    j_text = [c.key for c in james if c.task == "t1" and c.variant == "text"]
    j_lev = [c.key for c in james if c.task == "t1" and c.variant == "levelled"]
    assert j_text == j_lev                                    # identical prompts: the reply is reused
    assert len([c for c in shelley if c.task == "probe"]) == 1
    assert len([c for c in shelley if c.task == "t2"]) == 2
    assert len(run.unique(calls)) == len(calls) - 2


def test_request_body_never_sets_sampling_parameters():
    for name, config in models.MODELS.items():
        body = run.request_body(models.get(name), "hello")
        assert not set(body) & {"temperature", "top_p", "top_k", "fallbacks"}, name


# --- runner ------------------------------------------------------------------

class Counting(backends.FakeBackend):
    def __init__(self, rule="longer", fail_after=None):
        backends.FakeBackend.__init__(self, rule)
        self.fail_after = fail_after

    def create(self, body):
        if self.fail_after is not None and self.calls >= self.fail_after:
            self.calls += 1
            raise backends.APIError(529, "overloaded_error", "busy", True)
        return backends.FakeBackend.create(self, body)


def _argv(tmp_path, pairs_path, model="fake-longer", *extra):
    return ["--model", model, "--pairs", pairs_path, "--judgments", str(tmp_path / "judgments.csv"),
            "--cache", str(tmp_path / "cache"), "--run-log", str(tmp_path / "run_log.md"),
            "--workers", "1"] + list(extra)


def test_runner_caches_resumes_and_writes_judgments(tmp_path):
    pairs_path = _write_pairs(tmp_path)
    distinct = len(run.unique(run.plan(PAIRS, models.get("fake-longer"))))
    flaky = Counting(fail_after=3)
    run.main(_argv(tmp_path, pairs_path), backend=flaky, progress=lambda *a: None)
    good = Counting()
    run.main(_argv(tmp_path, pairs_path), backend=good, progress=lambda *a: None)
    assert good.calls == distinct - 3                          # only what the failed run left
    again = Counting()
    run.main(_argv(tmp_path, pairs_path), backend=again, progress=lambda *a: None)
    assert again.calls == 0                                    # a finished run costs nothing to repeat
    with open(str(tmp_path / "judgments.csv"), encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len(run.plan(PAIRS, models.get("fake-longer")))
    t1 = [r for r in rows if r["task"] == "t1" and r["pair_id"] == PAIRS[0]["pair_id"] and r["variant"] == "text"]
    # the late Shelley text is longer, so the rule picks it in both orders
    assert sorted((r["order"], r["answer"], r["choice"], r["correct"]) for r in t1) == [
        ("early_first", "B", "late", "1"), ("late_first", "A", "late", "1")]
    log = (tmp_path / "run_log.md").read_text(encoding="utf-8")
    assert "Estimate before sending" in log and "Done" in log and "529 overloaded_error" in log


def test_judgments_keep_other_models_rows(tmp_path):
    pairs_path = _write_pairs(tmp_path)
    run.main(_argv(tmp_path, pairs_path, "fake-a"), progress=lambda *a: None)
    run.main(_argv(tmp_path, pairs_path, "fake-longer"), progress=lambda *a: None)
    run.main(_argv(tmp_path, pairs_path, "fake-a"), progress=lambda *a: None)
    with open(str(tmp_path / "judgments.csv"), encoding="utf-8") as handle:
        models_seen = [r["model"] for r in csv.DictReader(handle)]
    assert models_seen.count("fake-a") == models_seen.count("fake-longer") > 0


def test_runner_refuses_a_run_above_the_cost_cap_before_reaching_the_api(tmp_path):
    pairs_path = _write_pairs(tmp_path)

    class Untouchable(object):
        def create(self, body):
            raise AssertionError("the API must not be called")

    with pytest.raises(SystemExit) as err:
        run.main(_argv(tmp_path, pairs_path, "haiku-5.5", "--max-cost", "0"), backend=Untouchable(),
                 progress=lambda *a: None)
    assert "approval" in str(err.value)
    assert not (tmp_path / "run_log.md").exists()


def test_fake_settings_never_write_the_real_judgments_file(tmp_path):
    with pytest.raises(SystemExit):
        run.main(["--model", "fake-a", "--estimate"], progress=lambda *a: None)


def test_estimate_uses_measured_replies_once_there_are_enough():
    config = models.get("haiku-5.5")
    calls = run.plan(PAIRS * 10, config, ["t1"])
    assumed = run.estimate(config, calls, [])
    record = {"response": {"usage": {"input_tokens": 100, "output_tokens": 7}}}
    measured = run.estimate(config, calls, [(c, record) for c in calls[:run.MIN_MEASURED]])
    assert "assumed" in assumed["basis"] and "measured" in measured["basis"]
    assert measured["output_tokens"] == 7 * len(calls)
    assert run.estimate(config, calls, [], batch=True)["cost"] == pytest.approx(assumed["cost"] / 2)


def test_reply_of_reads_text_blocks_only():
    response = {"content": [{"type": "thinking", "thinking": "B? no, A"}, {"type": "text", "text": "A\nreason"}],
                "stop_reason": "end_turn", "usage": {"input_tokens": 10, "output_tokens": 30}}
    assert run.reply_of(response) == ("A\nreason", "end_turn", 10, 30)
    assert run.reply_of({"content": [], "stop_reason": "refusal", "usage": {}})[:2] == ("", "refusal")


# --- the Anthropic backend, with the network replaced ---------------------------

class FakeHTTP(object):
    """Stands in for urllib's opener: replays (status, body, headers) in turn and
    records the requests."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, request, timeout=None):
        self.requests.append(request)
        status, body, headers = self.replies.pop(0)
        if status != 200:
            raise urllib.error.HTTPError(request.full_url, status, "error", headers, io.BytesIO(body.encode("utf-8")))
        return io.BytesIO(body.encode("utf-8"))


OK = (200, json.dumps({"content": [{"type": "text", "text": "A"}], "usage": {}}), {})


def test_backend_reads_the_key_from_dotenv_and_ignores_a_base_url_in_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://localhost:9999")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "from-environment")
    env = tmp_path / ".env"
    env.write_text("# keys\nexport ANTHROPIC_API_KEY='sk-test-123'\n", encoding="utf-8")
    http = FakeHTTP([OK])
    backend = backends.AnthropicBackend.from_env_file(str(env), opener=http, sleep=lambda s: None)
    backend.create({"model": "m", "max_tokens": 5, "messages": []})
    request = http.requests[0]
    assert request.full_url == "https://api.anthropic.com/v1/messages"
    assert request.get_header("X-api-key") == "sk-test-123"
    assert request.get_header("Anthropic-version") == backends.API_VERSION
    assert "sk-test" not in repr(backend)


def test_backend_without_a_key_stops(tmp_path):
    with pytest.raises(SystemExit):
        backends.AnthropicBackend.from_env_file(str(tmp_path / "missing.env"))


def test_backend_retries_overload_and_stops_on_a_bad_request():
    sleeps = []
    busy = (529, json.dumps({"error": {"type": "overloaded_error", "message": "busy"}}), {"retry-after": "3"})
    backend = backends.AnthropicBackend("k", opener=FakeHTTP([busy, OK]), sleep=sleeps.append)
    assert backend.create({})["content"][0]["text"] == "A"
    assert sleeps == [3.0]
    bad = (400, json.dumps({"error": {"type": "invalid_request_error", "message": "no"}}), {})
    backend = backends.AnthropicBackend("k", opener=FakeHTTP([bad]), sleep=sleeps.append)
    with pytest.raises(backends.APIError) as err:
        backend.create({})
    assert err.value.status == 400 and not err.value.retryable and "k" not in err.value.message


def test_backend_never_sends_the_key_to_another_host_or_follows_redirects():
    http = FakeHTTP([])
    backend = backends.AnthropicBackend("k", opener=http)
    with pytest.raises(backends.APIError):
        backend.batch_results("https://example.org/results")
    assert http.requests == []
    assert backends._NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.org") is None


def test_read_env_handles_quotes_comments_and_export(tmp_path):
    env = tmp_path / ".env"
    env.write_text('A=1\n# B=2\n\nexport C="three"\nD = \'four\'\nnoequals\n', encoding="utf-8")
    assert backends.read_env(str(env)) == {"A": "1", "C": "three", "D": "four"}


# --- batch mode ----------------------------------------------------------------

class FakeBatches(backends.FakeBackend):
    def __init__(self):
        backends.FakeBackend.__init__(self, "longer")
        self.submitted = []
        self.ended = False

    def submit_batch(self, requests):
        self.submitted = list(requests)
        return {"id": "msgbatch_test", "processing_status": "in_progress"}

    def batch(self, batch_id):
        if not self.ended:
            return {"processing_status": "in_progress", "request_counts": {"processing": len(self.submitted)}}
        return {"processing_status": "ended", "results_url": "https://api.anthropic.com/results"}

    def batch_results(self, url):
        out = [{"custom_id": cid, "result": {"type": "succeeded", "message": self.create(body)}}
               for cid, body in self.submitted[1:]]
        return out + [{"custom_id": self.submitted[0][0], "result": {"type": "errored"}}]


def test_batch_mode_submits_once_collects_later_and_resubmits_failures(tmp_path):
    pairs_path = _write_pairs(tmp_path)
    fake = FakeBatches()
    argv = _argv(tmp_path, pairs_path, "haiku-5.5", "--batch")
    run.main(argv, backend=fake, progress=lambda *a: None)
    distinct = len(run.unique(run.plan(PAIRS, models.get("haiku-5.5"))))
    assert len(fake.submitted) == distinct
    first = fake.submitted
    run.main(argv, backend=fake, progress=lambda *a: None)       # still running: nothing new submitted
    assert fake.submitted is first
    fake.ended = True
    run.main(argv, backend=fake, progress=lambda *a: None)       # collected; the one failure goes again
    assert len(fake.submitted) == 1
    log = (tmp_path / "run_log.md").read_text(encoding="utf-8")
    assert "msgbatch_test" in log and log.count("Estimate before sending") == 2
    # The collection gets its own heading, so it can't land under another run's entry.
    collected = log.split("haiku-5.5, batch msgbatch_test collected\n\n")
    assert len(collected) == 2 and collected[1].startswith("- Done ")
    with open(str(tmp_path / "judgments.csv"), encoding="utf-8") as handle:
        assert len(list(csv.DictReader(handle))) == len(run.plan(PAIRS, models.get("haiku-5.5"))) - 1


# --- statistics and baselines --------------------------------------------------

def test_pair_model_is_antisymmetric_and_learns_a_separable_cue():
    vectors = [{"x": 1.0, "noise": (-1.0) ** i} for i in range(20)]
    w = stats.fit_pairs(vectors)
    assert w["x"] > 0
    x = {"x": 0.5, "noise": 1.0}
    assert stats.dot(w, x) == pytest.approx(-stats.dot(w, dict((k, -v) for k, v in x.items())))


def test_bootstrap_is_seeded_and_brackets_the_mean():
    values = [1, 0, 1, 1, 0.5, 0, 1, 1]
    assert stats.bootstrap_ci(values, "x") == stats.bootstrap_ci(values, "x")
    lo, hi = stats.bootstrap_ci(values, "x")
    assert lo <= stats.mean(values) <= hi


def _cue_pairs():
    """Three authors whose later version adds the word 'zephyr', and one whose
    later version drops it."""
    pairs = []
    for a, author in enumerate(["Ann One", "Bea Two", "Cy Three", "Di Four"]):
        for i in range(10):
            base = "the river ran past mill number %d and the reeds were tall" % i
            with_cue, without = base + " zephyr", base
            early, late = (without, with_cue) if a < 3 else (with_cue, without)
            pairs.append(_pair("w%d-c%04d" % (a, i), author, early, late))
    return pairs


def test_held_out_ngram_model_never_sees_the_held_out_author():
    scores, _, _ = baselines.evaluate(_cue_pairs(), "text")
    four = [v for pid, v in scores["ngram_other_authors"].items() if pid.startswith("w3-")]
    within = [v for pid, v in scores["ngram_within"].items() if pid.startswith("w3-")]
    assert stats.mean(four) == 0.0           # trained on the others, the cue points the wrong way
    assert stats.mean(within) == 1.0         # cross-validated within the author, it is learned


def test_fake_longer_model_scores_exactly_the_longer_baseline(tmp_path):
    """End to end on the real pairs: a rule that picks the longer version, run
    through the runner and the scorer, must score what the baseline scores."""
    results = tmp_path / "results"
    results.mkdir()
    pairs_path = os.path.join(ROOT, "data", "pairs", "pairs.jsonl")
    baselines.main(["--pairs", pairs_path, "--out", str(results / "baselines.csv"),
                    "--out-pairs", str(results / "baseline_pairs.csv")])
    run.main(["--model", "fake-longer", "--tasks", "t1", "--judgments", str(tmp_path / "j.csv"),
              "--cache", str(tmp_path / "cache")], progress=lambda *a: None)
    score.main(["--judgments", str(tmp_path / "j.csv"), "--results", str(results)])
    with open(str(results / "baselines.csv"), encoding="utf-8") as handle:
        base = dict(((r["variant"], r["group"]), float(r["accuracy"])) for r in csv.DictReader(handle)
                    if r["baseline"] == "longer")
    with open(str(results / "scores_t1.csv"), encoding="utf-8") as handle:
        got = [r for r in csv.DictReader(handle) if r["kind"] in ("author", "all")]
    assert len(got) == 10
    for r in got:
        group = "all" if r["kind"] == "all" else r["group"]
        assert float(r["accuracy"]) == pytest.approx(base[(r["variant"], group)], abs=1e-4), r


def test_scoring_counts_unanswered_calls_as_wrong_and_both_orders():
    judged = {
        ("t1", "text", "p1", "early_first"): {"correct": "1", "answer": "B"},
        ("t1", "text", "p1", "late_first"): {"correct": "", "answer": ""},
        ("t1", "text", "p2", "early_first"): {"correct": "1", "answer": "B"},
        ("t1", "text", "p2", "late_first"): {"correct": "1", "answer": "A"},
        ("t1", "text", "p3", "early_first"): {"correct": "0", "answer": "A"},   # p3 lacks its second order
    }
    s = score.t1_summary(judged, "text", ["p1", "p2", "p3"], "t")
    assert s["pairs"] == 2 and s["accuracy"] == 0.75 and s["both_orders"] == 0.5 and s["unanswered"] == 1
    assert s["picks_a"] == pytest.approx(1 / 3.0)


def test_reason_themes_are_counted_per_author_and_overall():
    import reasons
    def row(author, reply, task="t2", answer="A", choice="late"):
        return {"model": "m", "task": task, "variant": "text", "author": author, "reply": reply, "answer": answer,
                "choice": choice}
    rows = [row("X", "A\nTighter rhythm."), row("X", "B\nMore vivid imagery."),
            row("Y", "A\nThe Whitman cadence."), row("Y", "A\nthe whitman line"),      # lower case: not a name
            row("Y", "B\nIgnored, no answer.", answer=""), row("Y", "A\nIgnored, probe.", task="probe")]
    got = dict((r["author"], r) for r in reasons.count(rows))
    assert got["X"]["replies"] == 2 and got["X"]["concision"] == 0.5 and got["X"]["imagery"] == 0.5
    assert got["Y"]["replies"] == 2 and got["Y"]["rhythm"] == 0.5 and got["Y"]["names the author or work"] == 0.5
    assert got["all"]["replies"] == 4 and got["all"]["rhythm"] == 0.5
    rows = [row("X", "A\nB is the revision."), row("X", "A\nThe original reads better.", choice="early"),
            row("X", "A\nTighter.", choice="early"), row("X", "A\nPlainer.", choice="early")]
    x = [r for r in reasons.count(rows) if r["author"] == "X"][0]
    assert x["t2_later_if_revision"] == 0.5 and x["t2_later_otherwise"] == 0.0


def test_any_line_reading_is_only_for_replies_without_a_first_line_answer():
    def row(reply, a_is="early", answer="", choice=""):
        return {"reply": reply, "a_is": a_is, "answer": answer, "choice": choice}
    assert score.any_line_choice(row("Reasoning first.\n\nB\n\nBecause.")) == "late"
    assert score.any_line_choice(row("Reasoning.\n**Version A**\nWhy.", a_is="late")) == "late"
    assert score.any_line_choice(row("Reasoning.\nAnswer: A")) == "early"
    assert score.any_line_choice(row("A\nNo, wait.\nB")) == ""              # both letters: still no answer
    assert score.any_line_choice(row("Version A is plainer than B.")) == ""   # a sentence, not a lone letter
    assert score.any_line_choice(row("B\nreason", answer="A", choice="early")) == "early"   # first line kept


def test_position_bound_answers_never_pick_the_same_version_twice():
    """Always B: half right, never the same version in both orders. Always the
    later version: the same version every time, and the longer one here."""
    def rows(early_first, late_first):
        return {("t1", "text", "p%d" % i, o): {"correct": str(int(c == "late")), "answer": "A" if c == shown_a else "B",
                                                "choice": c}
                for i in range(4) for o, c, shown_a in (("early_first", early_first, "early"),
                                                         ("late_first", late_first, "late"))}
    ids = ["p%d" % i for i in range(4)]
    longer = dict((("text", pid), "late") for pid in ids)
    always_b = score.t1_summary(rows("late", "early"), "text", ids, "t", longer)
    assert always_b["accuracy"] == 0.5 and always_b["decided"] == 0.0 and always_b["picks_a"] == 0.0
    assert always_b["later_when_decided"] != always_b["later_when_decided"]      # nan: nothing decided
    assert always_b["picks_longer"] == 0.5
    always_later = score.t1_summary(rows("late", "late"), "text", ids, "t", longer)
    assert always_later["decided"] == 1.0 and always_later["later_when_decided"] == 1.0
    assert always_later["picks_longer"] == 1.0


def test_score_refuses_baselines_built_from_other_pairs(tmp_path):
    pairs_path = _write_pairs(tmp_path)
    with open(str(tmp_path / "baselines.csv"), "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=baselines.BASE_FIELDS)
        writer.writeheader()
        writer.writerow(dict((f, "x") for f in baselines.BASE_FIELDS))
    (tmp_path / "baseline_pairs.csv").write_text("variant,baseline,pair_id,score\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        score.load_baselines(str(tmp_path), pairs_path)


def test_committed_baselines_reproduce_from_pairs(tmp_path):
    """Rule 5: the baseline tables come out of pairs.jsonl."""
    baselines.main(["--out", str(tmp_path / "b.csv"), "--out-pairs", str(tmp_path / "bp.csv")])
    for mine, theirs in (("b.csv", "baselines.csv"), ("bp.csv", "baseline_pairs.csv")):
        with open(str(tmp_path / mine), encoding="utf-8") as a, \
                open(os.path.join(ROOT, "results", theirs), encoding="utf-8") as b:
            assert a.read() == b.read(), theirs


def test_every_t1_score_gets_a_verdict_against_both_bars(tmp_path):
    assert score.verdict(0.80, 0.70, 0.65) == "clearly above"
    assert score.verdict(0.70, 0.60, 0.65) == "above, within noise"
    assert score.verdict(0.60, 0.50, 0.65) == "not above"
    results = tmp_path / "results"
    results.mkdir()
    baselines.main(["--out", str(results / "baselines.csv"), "--out-pairs", str(results / "baseline_pairs.csv")])
    for model, extra in (("fake-longer", []), ("fake-a", ["--per-author", "2"])):    # fake-a: a smoke run
        run.main(["--model", model, "--tasks", "t1", "--judgments", str(tmp_path / "j.csv"),
                  "--cache", str(tmp_path / "cache")] + extra, progress=lambda *a: None)
    score.main(["--judgments", str(tmp_path / "j.csv"), "--results", str(results)])
    with open(str(results / "scores_t1.csv"), encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows and all(r["verdict"] and r["transfer_verdict"] for r in rows)
    summary = (results / "summary.md").read_text(encoding="utf-8")
    assert "Against the transfer bar" in summary
    # A rule that picks the longer version picks it on every pair whose lengths differ.
    assert all(float(r["picks_longer"]) == 1.0 for r in rows if r["picks_longer"]), rows[0]
    # A model that covers only some pairs is named with its coverage, not scored.
    assert set(r["model"] for r in rows) == {"fake-longer"}
    with open(os.path.join(ROOT, "data", "pairs", "pairs.jsonl"), encoding="utf-8") as handle:
        n = sum(1 for line in handle if line.strip())
    assert "fake-a (8 of %d pairs)" % n in summary and "## fake-a" not in summary
