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
| `data/sources.md` | Source registry with copyright status and terms |
| `data/raw/` | Downloaded source texts, kept out of git |
| `data/raw_manifest.json` | Every raw file: URL, checksum, retrieval date, edition, parser |
| `data/pairs/` | The dataset, `pairs.jsonl`, and `selection.json`, the hand-made list it is built from |
| `src/` | Download, alignment, runner and scoring code |
| `tests/` | Tests; run with `python3 -m pytest` |
| `results/` | Model judgments and score tables |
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

Milestone 1 finished on 2026-11-14: sources checked, six Gutenberg files and 38
Wikisource pages downloaded, 20 hand-checked pairs in `data/pairs/pairs.jsonl` (five
each from Shelley, Coleridge, Whitman and James). A prior-art check found no existing
benchmark of this kind (`docs/prior-art.md`).

The spec was revised on 2026-11-14 with the ten changes from that report: baselines
per author, a spelling-levelled text variant, passages that merge or split blocks,
an `edition_stated` flag, random sampling with a cap per author, fame by rule, and a
transcription check.

The owner settled the open points the same day (`docs/decisions.md`): fame by
Wikiquote overlap, T1 on both text variants, random sampling capped at 75 per
author, the two unstated sources kept and flagged, and the four prior-art
suggestions added to the spec.

On 2026-11-21 the Whitman Archive cleared (`data/sources.md`) and its 1891-92 *Leaves
of Grass* replaced Gutenberg #1322 as Whitman's late text. It states its edition and
is CC BY 4.0. The five Whitman pairs were re-extracted from it and re-checked; their
text did not change.

Next is milestone 2 in `docs/spec.md`. Its remaining source tasks: the terms of the
Frankenstein Variorum, and a bounded search for a James early text that states its
edition, to replace Gutenberg #177.

Run scripts that read `data/raw/` with `python3 -I`.
