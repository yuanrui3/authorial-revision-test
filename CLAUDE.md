# Authorial revision test

A small benchmark. Given two versions of a literary passage, can a language model
tell which one is the author's own later revision, and which does it prefer?
The ground truth is the author's choice, not a crowd vote.

The owner wants a portfolio piece for roles that build and benchmark the humanities
side of AI. It has to be sound, cheap, and easy to show. It does not have to become
a paper.

Read `docs/spec.md` before doing anything. That file is the design. This file is
the rules.

## Hard rules

1. **No literary text from memory.** Every passage in the dataset is extracted by
   code from a downloaded file in `data/raw/`, with its source URL, edition, and
   retrieval date recorded. A passage that can't be traced to a file stays out.
2. **Public-domain sources only.** Before using a source, record its copyright
   status and the site's terms in `data/sources.md`. A transcription or scholarly
   edition can carry its own terms even when the underlying text is public domain.
   When unsure, leave the source out and say why.
3. **Keep spend low.** No GPU work. Short model outputs. Estimate the token cost of
   every model run before starting it and write the estimate in the run log. Ask
   before any run expected to cost more than a few dollars.
4. **Keys stay in `.env`.** Never commit them, print them, or copy them into logs.
5. **Everything reruns from files.** `data/pairs/pairs.jsonl` and
   `results/judgments.csv` go in; every table and figure comes out.

## Layout

| Path | Contents |
|---|---|
| `docs/spec.md` | Benchmark design, milestones, known weaknesses |
| `docs/first-prompt.md` | The kickoff prompt for milestone 1 |
| `docs/decisions.md` | Dated log of judgment calls |
| `docs/prior-art.md` | Prior-art check, closest existing work, verdict |
| `docs/milestone-1-report.md` | What milestone 1 found, and proposed spec changes |
| `docs/milestone-2-report.md` | What milestone 2 built and found, and proposed spec changes |
| `docs/milestone-3-report.md` | The harness, the baselines, cost estimates, and decisions for milestone 4 |
| `docs/milestone-4-report.md` | The runs of Haiku, Sonnet and Opus 5.5, what they cost, and what the replies show |
| `docs/methods.md` | The methods note: design, results, closest existing work, limitations |
| `data/sources.md` | Source registry with copyright status and terms |
| `data/raw/` | Downloaded source texts, kept out of git |
| `data/raw_manifest.json` | Every raw file: URL, checksum, retrieval date, edition, parser |
| `data/works.json` | Which sources make each work, and how to align them |
| `data/spelling_pairs.tsv` | Proposed spelling pairs, each decided by hand |
| `data/transcription_slips.tsv` | Known transcription slips; passages containing one are not used |
| `data/pairs/` | The dataset `pairs.jsonl`; `candidates.jsonl`, `sample.json`, `checks.json` and `transcription_check.json` behind it; the milestone 1 pilot, `pilot.jsonl`, built from `selection.json` |
| `src/` | Download, alignment, runner, scoring and results-page code |
| `tests/` | Tests; run with `.venv/bin/python -I -m pytest` |
| `results/` | Baselines, model judgments (`judgments.csv`), scores, reason themes (`reasons.csv`), `summary.md`, the run log; the reply cache `results/cache/` stays out of git |
| `site/` | The results page, `site/index.html`, built by `src/page.py`; one self-contained file |
| `.github/workflows/pages.yml` | Serves `site/` on GitHub Pages whenever it changes on `main` |

## Working style

- Make judgment calls and log each in `docs/decisions.md` with the date and the
  reason. Stop to ask only when a hard rule says so or a choice can't be undone.
- Be critical of the benchmark. If a model can win on a surface cue such as
  length, spelling, or punctuation, measure that and report it.
- Small verified steps first: 20 hand-checked pairs before 200 automatic ones.
- Plain Python, few dependencies, tests for the alignment and scoring code.
- Raw texts stay out of git. A download script with checksums recreates them.
- Commit at the end of each milestone with a message that says what changed.

## Status

Milestone 1 finished on 2026-11-14: sources checked, 20 hand-checked pairs (now
`data/pairs/pilot.jsonl`), a prior-art check (`docs/prior-art.md`), and ten spec
changes with the owner's decisions in `docs/decisions.md`. Whitman's 1891-92 text
moved to the Whitman Archive on 2026-11-21.

Milestone 2 finished on 2026-11-22 (`docs/milestone-2-report.md`). The aligner merges
and splits blocks, a hand-decided spelling table gives `text_levelled`, and fame is
set by Wikiquote. A seeded draw of 261 pairs, at most 75 per author, is in
`data/pairs/pairs.jsonl`. The hand check passed every pair it read (27 remain in the
sample), and all 75 Whitman pairs were checked against a second transcription. Whitman's 1855 text now
comes from the Whitman Archive. The Frankenstein Variorum is not a text source (its
licences conflict). No early text of *The American* that states its edition was
found.

The owner settled the report's proposals the same day (`docs/decisions.md`). Fame is
now famous or not famous (66 and 195 pairs). Punctuation is not levelled; each
author's baseline is reported beside the score.

The three follow-up checks are done (report section 10). Gutenberg #177 is not the
1877 first edition but probably a revised printing of 1879 or 1883. The Variorum and
Wikisource's 1798 Rime now serve as second transcriptions. 11 sampled pairs with a
slip or unresolved reading were replaced from the kept draw order. 156 of 261 pairs
are transcription-checked on both sides.

Milestone 3 finished on 2026-11-22 (`docs/milestone-3-report.md`).
- `src/prompts.py` holds the prompts and the reply parsers; `src/models.py` the model
  settings.
- `src/run.py` is the runner: cache, resume, batches, and a cost estimate in
  `results/run_log.md`. It refuses runs estimated above $2.00 unless given
  `--max-cost`.
- `src/baselines.py` fits eight surface baselines per author, the held-out n-gram
  classifier among them.
- `src/score.py` writes the scores and `results/summary.md`.

Within one author the surface baselines reach 96% (Whitman) and 89% (Coleridge,
James), so the summary also shows a transfer bar, fitted without the author's pairs.
No model has been called: there is no key in `.env`.

The owner settled the report's three questions the same day. Every T1 score gets a
verdict against both bars. Milestone 4 runs Haiku 5.5 and then Sonnet 5.5 by batch,
with thinking off, once the owner has put an API key in `.env`. Opus 5.5 at low
effort waits for the owner's approval of its measured estimate.

Milestone 4 finished on 2026-12-17 (`docs/milestone-4-report.md`). Three models ran on
every pair, for $6.28 in all; the owner set a $12 budget for Sonnet and Opus.

| T1, all pairs, `text` | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 (effort low) |
|---|---|---|---|
| Later version picked | 51% [48, 55] | 60% [56, 64] | 97% [96, 99] |
| T2, prefers the later version | 59% [54, 63] | 66% [62, 70] | 68% [63, 73] |

- **T1 measures recall for the larger models.** Sonnet and Opus name an edition or a
  year in more than 80% of their T1 reasons. Haiku names the author nearly as often,
  but rarely the edition, and it is at chance. On an unfamous replacement pair, Opus
  judged by style and fell back on position.
- **T2.** Every model prefers the later Shelley, Coleridge and Whitman, and none the
  later James. Opus prefers the earlier James in both orders for 49% of pairs.
- **Sonnet's first-line letters.** Sonnet gave no first-line letter in 81 calls. The
  first-line rule stays, and the summary shows a sensitivity line (65%).
- **Two slips removed.** The models' replies exposed two transcription slips:
  "Bested" in the 1834 Rime, and "you d" in the 1907 *American*. Both are in
  `data/transcription_slips.tsv`.
  - The dataset is now 260 pairs, with Coleridge at 35. 156 pairs are
    transcription-checked on both sides, and 65 are famous.
- **Reasons.** `src/reasons.py` counts the reason themes and splits T2 by whether a
  reply speaks of revision.

Milestone 5 finished on 2026-12-17.
- `src/page.py` builds `site/index.html` from the results files. The page is one
  self-contained file, with no fonts, scripts or images loaded from elsewhere.
  - The page leads with one figure: T1 and T2 side by side, by author, with both bars.
  - It has a worked James example chosen by a fixed rule, and the method, limits and
    cost.
  - Each claim in its prose is checked when it is built, and the build stops if the
    data no longer support one.
  - A test fails if the committed page differs from a fresh build.
- `docs/methods.md` is the methods note. It compares T2 with Chakrabarty, Laban and Wu
  (2025): there, untrained judges often preferred unedited text; here, the models side
  with the author's revision 59% to 68% of the time, except for James.
  - Within an author, a reply that speaks of a revision prefers the later version no
    more often than other replies.

All five milestones are done. Possible extensions are in `docs/spec.md`, section 10.

The repository is public at https://github.com/yuanrui3/authorial-revision-test (owner's
decision, 2026-12-17). The page is served at
https://yuanrui3.github.io/authorial-revision-test/ by `.github/workflows/pages.yml`.
After rebuilding the page, commit `site/index.html` and push to update it.

Rebuild order after any change: `src/candidates.py`, `src/transcheck.py`,
`src/sample.py`, `src/editioncheck.py`, `src/build.py`, then `src/surface.py` (with
and without `--levelled`), `src/baselines.py`, any model runs on new pairs,
`src/score.py`, `src/reasons.py` and `src/page.py`. After a model run, only
`src/score.py`, `src/reasons.py` and `src/page.py`.

Tests: run them with `.venv/bin/python -I -m pytest`. The virtual environment is
gitignored and built from the system `python3` with pytest pinned in
`requirements-dev.txt` (README). It replaced `~/opt/anaconda3/bin/python3` on
2026-11-28, when that Intel build stopped starting on this Mac.

Run scripts that read `data/raw/` with `python3 -I`.
