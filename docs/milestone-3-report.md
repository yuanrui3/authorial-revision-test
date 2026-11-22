# Milestone 3 report: the harness

Finished 2026-11-22. Milestone 3 built what a model run needs:
- the prompts;
- a runner with a cache, resume, a cost check and a run log;
- the per-author baselines, including the held-out word n-gram classifier;
- the scoring script;
- tests.

No model has been called. There is no API key in `.env`, and nothing else the runner
can use without new spend. Section 8 lists what the owner needs to decide before
milestone 4.

## 1. What was built

| File | What it does |
|---|---|
| `src/prompts.py` | The three prompts (T1, T2, recognition probe), versioned, and the parsers for replies |
| `src/models.py` | Model settings: API model id, thinking setting, reply cap, price |
| `src/backends.py` | The Messages API and Message Batches API over HTTPS; a fake backend for tests |
| `src/run.py` | Plans the calls, estimates cost, sends what is not cached, writes `results/judgments.csv` |
| `src/baselines.py` | Eight surface baselines per author and text variant; `results/baselines.csv` |
| `src/score.py` | T1 and T2 scores with bootstrap intervals, the bars, `results/summary.md` |
| `src/stats.py` | Means, bootstrap intervals, the pair logistic regression |
| `tests/test_milestone3.py` | 36 tests; with the earlier ones, 105 pass |

Commands, in order:

```
python3 -I src/baselines.py                       # after any change to pairs.jsonl
python3 -I src/run.py --model haiku-5.5 --estimate
python3 -I src/run.py --model haiku-5.5 --batch   # submit; run again later to collect
python3 -I src/score.py
```

Everything after the runner reads only `data/pairs/pairs.jsonl` and
`results/judgments.csv` (rule 5). A test rebuilds the committed baseline tables from
`pairs.jsonl` and checks they are identical.

## 2. Prompts

Each prompt shows two versions of one passage as "Version A" and "Version B", each
inside `<passage>` tags. The renderer takes only the two texts, so no author, title,
edition or date can reach a prompt. A test checks that the templates name no author,
title, year or edition.

- **T1, direction.** The prompt says that one version is the author's own later
  revision of the other. It asks which, with the letter on the first line and one
  sentence of reason.
- **T2, preference.** It asks which version is the better writing, with the letter
  and at most 50 words of reason. It does not say that one is a revision, so a model
  cannot reason "later, so better".
- **Probe.** It shows both versions and asks for the author and the work if the model
  recognizes the passage, or "unknown", in two lines. A pair counts as recognized if
  the author is named. The patterns that count are in `data/works.json`: "Mary
  Shelley" counts but a bare "Shelley" does not, since that could be Percy, and the
  same goes for "Henry James" against "James". Whether the work was named is
  reported too.

A reply is read from its first non-empty line. Markdown, a leading "Answer:" or
"Version", and trailing punctuation are allowed; a line that names both letters is
not an answer. A call with no readable answer counts as wrong and is reported as "no
answer".

The prompts are version `v1`. The cache key is a hash of the whole request, so any
change to a template gives new keys, and an old reply is never read as the answer to
a new prompt.

## 3. The runner

For each pair the runner plans:
- T1 on `text` in both orders;
- T1 on `text_levelled` in both orders;
- T2 on `text` in both orders;
- one probe.

That is 7 calls per pair, 1,827 for the 261 pairs. Where the levelled prompt is
the same as the plain one (139 pairs), the request is the same and its reply is
reused, as the spec says. That leaves 1,549 distinct requests.

- **Cache and resume.** Each reply is saved under `results/cache/` (not in git) as it
  arrives, keyed by the request. A rerun sends only what is missing. A test interrupts
  a run after three replies, then reruns it: only the rest are sent, and a third run
  sends nothing.
- **Cost check.** Before sending, the runner estimates tokens and dollars and writes
  the estimate to `results/run_log.md`. It refuses to run if the estimate is above
  `--max-cost`, which defaults to $2.00, so a bigger run needs the owner's explicit
  flag (CLAUDE.md, rule 3).
  - The estimate assumes 3.5 characters per token and a fixed reply length per task.
    Once 20 replies of a setting are cached, measured figures replace both.
  - After the run, the measured tokens and cost are added to the same entry.
- **Batches.** `--batch` submits the uncached requests as one Message Batch, which
  costs half. Running the same command later collects it, and resubmits any request
  that failed.
- **Errors.** Overload and rate-limit errors are retried with backoff. A request the
  API rejects as invalid stops the run, since the rest would fail the same way.
- **Judgments.** `results/judgments.csv` has one row per call: the reply, the letter,
  which version that is, whether it was right, and the tokens used. It is rebuilt from
  the cache after every run, for that model only. The fake settings cannot write to
  it.

Choices in the requests (logged in `docs/decisions.md`):

- **No Anthropic SDK.** The project's Pythons are 3.8 and 3.9. The current SDK needs
  3.10 or later, and the project keeps to the standard library. The requests are
  built by hand from the API reference: API version `2026-10-21`.
- **The key.** It is read from `.env` only. An `ANTHROPIC_BASE_URL` in the shell
  environment is ignored (the desktop app sets one), so the key goes only to
  `api.anthropic.com`. Redirects are refused. Tests check this.
- **No sampling parameters.** API version 2026-10-21 rejects `temperature`, so every
  model samples at its defaults. The replies are not repeatable, but the cache and
  `judgments.csv` make the scores repeatable.
- **No server-side fallback.** A benchmark has to know which model answered. A
  refusal is recorded as a refusal.
- **Thinking.** Haiku 5.5 and Sonnet 5.5 run with thinking off. Opus 5.5 cannot turn
  it off, so it runs at effort `low`. These are proposals for the owner (section 8).

## 4. Cost estimates

These are for all 261 pairs, 1,549 distinct requests, before any reply has been
measured:

| Setting | Input tokens | Output tokens | One call at a time | Batch |
|---|---|---|---|---|
| `haiku-5.5` (thinking off) | 568,000 | 105,000 | $0.11 | $0.05 |
| `sonnet-5.5` (thinking off) | 568,000 | 105,000 | $2.18 | $1.09 |
| `opus-5.5-low` (thinking, effort low) | 568,000 | 569,000 | $13.66 | $6.83 |

The Opus figure assumes 300 thinking tokens per call, which is a guess; the first
20 replies will replace it. A smoke run of two pairs per author (56 calls) would cost
under a cent on Haiku.

## 5. Baselines

Every baseline picks one version of a pair, whichever is shown first. A tie counts
one half. The two models (surface and n-gram) have no intercept, so they cannot
learn "pick A". Their settings were fixed before they were run and not tuned.

Accuracy on `text`, with 95% intervals over pairs:

| Baseline | Shelley | Coleridge | Whitman | James | All |
|---|---|---|---|---|---|
| Always the longer version | 63% | 61% | 30% | 57% | 52% |
| Always the shorter version | 37% | 39% | 70% | 43% | 48% |
| Best single cue, in sample | 63% | 89% | 91% | 75% | 78% |
| Best single cue of the other authors | 50% | 50% | 23% | 33% | 37% |
| Surface model, within author (5-fold) | 60% | 89% | **96%** [91, 100] | 89% | 83% |
| Surface model, other authors | 59% | 17% | 9% | 32% | 31% |
| N-gram model, within author (5-fold) | 56% | 74% | 61% | 89% | 69% |
| N-gram model, other authors | 59% | 54% | 51% | **72%** [61, 81] | 60% |

On `text_levelled` the figures barely move. The largest changes are:
- Coleridge's best cue falls from 89% to 86%;
- his within-author surface model falls from 89% to 81%;
- James's within-author surface model rises from 89% to 92%.

What this shows:

1. **Within one author, shallow cues nearly settle T1.**
   - A logistic regression on 15 surface counts, trained on four fifths of an author's
     pairs, picks the later version 96% of the time for Whitman, 89% for Coleridge
     and 89% for James.
   - Only Shelley is hard. Her best bar is 63%, from length.
   - Under the spec's rule, a model has to beat 96% on Whitman to count.
2. **Across authors, the cues mostly point the wrong way.**
   - A surface model trained on the other three authors scores 9% on Whitman and 17% on
     Coleridge, far below chance.
   - The reasons are that Whitman's later versions are mostly shorter while the others'
     are mostly longer, and that Whitman added elisions ("call'd") while Coleridge
     removed them.
   - A cue learned from one author is evidence of period or habit, not of revision.
3. **One shallow cue does transfer.**
   - The n-gram model trained on Shelley, Coleridge and Whitman gets 72% on James.
   - Its largest contributions come from "have", "is" and "not" dropping out as
     separate words. That is James contracting them in 1907 ("I've", "it's", "isn't").
   - So it is the contraction cue again, reached through the other authors' pairs.
4. **The bar for change types is 100% by construction.** Cut and expansion are defined
   by the net change in length, so on those pairs the length rule is always right. The
   summary says so.

## 6. Scoring

A pair's T1 score is the mean of its two calls, so a model that always answers A scores
exactly 50% (a test checks it). For every model and text variant, `src/score.py`
reports accuracy with a bootstrap interval over pairs (2,000 draws, seeded), for these
groups:
- all pairs;
- each author, genre, change type and fame label;
- recognized against not recognized;
- pairs whose editions are both stated (this leaves out James).

Each row also has:
- the share of pairs right in both orders;
- the share of answers that were A;
- the number of calls with no answer;
- the bar for the same pairs.

The verdict against the bar has three levels:
- "clearly above": the lower end of the interval is above the bar;
- "above, within noise": the point is above the bar but the interval is not;
- "not above".

`results/summary.md` puts each author's bar in the same row as the model's score and
marks bars of 85% or more. It also shows a **transfer bar**: the best baseline fitted
without that author's pairs. A model sees no labelled pairs, so the transfer bar is the
fairer comparison for it. It is shown beside the spec's bar, not instead of it
(section 8, question 1).

T2 reports how often a model prefers the later version per pair, and how often it
prefers the same version in both orders. Each reply is kept in `judgments.csv` for the
qualitative summary the spec asks for. That summary is milestone 4 work.

A test runs a rule that picks the longer version through the runner and the scorer on
the real pairs. It checks that the rule scores exactly what the always-longer baseline
scores for every author, on both variants.

## 7. Not done

- No model was run, not even a smoke test, because there is no key (section 8).
- T3 (spot the author's revision among three) is a stretch task and has no prompt yet.
- The prompts have one wording. Sensitivity to wording is untested.

## 8. Decisions for the owner before milestone 4

The owner settled all three on 2026-11-22 (`docs/decisions.md`). Every T1 score now
gets a verdict against both bars (1c); `src/score.py` was changed to match. Haiku 5.5
and then Sonnet 5.5 run first, with an API key the owner adds to `.env` (2, as
proposed). Thinking stays off, and Opus would run at low effort (3, as proposed).

1. **Which bar decides whether a score counts?**
   - The spec's bar is the best baseline per author. Here that includes models trained
     on the same author's labelled pairs, which reach about 90% for Coleridge, Whitman
     and James. A model is unlikely to clear that, and it never sees labelled pairs.
   - Options:
     - (a) keep the spec's rule, with the transfer bar shown as context, as built;
     - (b) make the transfer bar decide, with the spec's bar shown as an upper
       reference;
     - (c) report both verdicts side by side and let neither decide.
2. **Which models to run first, and how to pay.**
   - The spec says to start with models that need no new spend. The runner needs an
     Anthropic API key in `.env`, and there is none. Usage on a Claude subscription is
     not something the runner can reach.
   - Proposal: an API key; Haiku 5.5 first as a smoke run and then as a full batch
     ($0.05); Sonnet 5.5 as a full batch ($1.09); Opus 5.5 only after the owner
     approves its estimate ($6.83 by batch).
3. **Thinking.**
   - Proposal: thinking off where a model allows it (Haiku, Sonnet), and Opus at low
     effort. That keeps replies short and cheap, as the rules ask, and measures a
     model's first judgment.
   - The other option is thinking on at default effort, which costs several times more
     and may score higher.

## 9. Cost

Nothing was spent. No model was called, so `results/run_log.md` has no entry yet.
