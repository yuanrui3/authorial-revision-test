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
| `docs/milestone-4-report.md` | The runs so far (Haiku 5.5), what they cost, and what the replies show |
| `data/sources.md` | Source registry with copyright status and terms |
| `data/raw/` | Downloaded source texts, kept out of git |
| `data/raw_manifest.json` | Every raw file: URL, checksum, retrieval date, edition, parser |
| `data/works.json` | Which sources make each work, and how to align them |
| `data/spelling_pairs.tsv` | Proposed spelling pairs, each decided by hand |
| `data/transcription_slips.tsv` | Known transcription slips; passages containing one are not used |
| `data/pairs/` | The dataset `pairs.jsonl`; `candidates.jsonl`, `sample.json`, `checks.json` and `transcription_check.json` behind it; the milestone 1 pilot, `pilot.jsonl`, built from `selection.json` |
| `src/` | Download, alignment, runner and scoring code |
| `tests/` | Tests; run with `.venv/bin/python -I -m pytest` |
| `results/` | Baselines, model judgments (`judgments.csv`), scores, reason themes (`reasons.csv`), `summary.md`, the run log; the reply cache `results/cache/` stays out of git |
| `site/` | Static results page |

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

Milestone 4 started on 2026-11-28 (`docs/milestone-4-report.md`).
- **Haiku 5.5** ran on all 261 pairs for $0.07.
  - T1 is at chance: 51% [48, 54] on `text`. It answers B in 81% of T1 calls. When it
    picks the same version in both orders, that version is the later one only 54% of
    the time.
  - T2 prefers the later version 59% [55, 63] of the time, except for James.
  - The probe names the author for 247 of 261 pairs.
- **Sonnet 5.5** ran only a smoke run of 8 pairs ($0.09). Its full batch is measured at
  $1.48, and about $0.79 of credit is left. The owner chose Haiku only for now; Sonnet
  waits for more credit.
- **The scorer** scores only models that cover every pair. It also measures
  same-version picks and the length cue. `src/reasons.py` counts the themes in the
  replies' reasons.

Next: Sonnet 5.5 once credit allows, then Opus 5.5 on approval, then milestone 5.

Rebuild order after any change: `src/candidates.py`, `src/transcheck.py`,
`src/sample.py`, `src/editioncheck.py`, `src/build.py`, then `src/baselines.py`,
`src/score.py` and `src/reasons.py`. After a model run, only `src/score.py` and
`src/reasons.py`.

Tests: run them with `.venv/bin/python -I -m pytest`. The virtual environment is
gitignored and built from the system `python3` with pytest pinned in
`requirements-dev.txt` (README). It replaced `~/opt/anaconda3/bin/python3` on
2026-11-28, when that Intel build stopped starting on this Mac.

Run scripts that read `data/raw/` with `python3 -I`.
