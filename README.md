# Authorial revision test

Can a language model tell which of two versions of a literary passage is the
author's own later revision? And which version does it prefer?

Authors' revisions give literary judgment a rare kind of ground truth: the author
chose one version over the other. This benchmark uses public-domain texts that
survive in an early and a revised edition.

- `docs/spec.md` has the design.
- `CLAUDE.md` has the working rules for Claude Code.
- `docs/first-prompt.md` has the prompt that starts milestone 1.

Status: all five milestones are done.
- The results page is `site/index.html`, online at
  https://yuanrui3.github.io/authorial-revision-test/. It is one self-contained file,
  so it also opens straight from disk.
- The methods note is `docs/methods.md`.
- The dataset has 260 pairs from four authors (Shelley, Coleridge, Whitman, James),
  drawn at random from 819 eligible aligned passages.
- 27 pairs were checked by hand, and 156 against a second transcription on both
  sides.
- The harness is built: prompts, a cached runner, surface baselines and scoring.
- Within one author, shallow surface cues already pick the later version in 89% to
  96% of pairs for three of the four authors.
- Three models have run on every pair, for $6.28 in all:

  | | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
  |---|---|---|---|
  | T1: picks the later version | 51% [48, 55] | 60% [56, 64] | 97% [96, 99] |
  | T2: prefers the later version | 59% [54, 63] | 66% [62, 70] | 68% [63, 73] |

  - Opus's T1 score is recall: its reasons name the edition or year in 83% of calls.
  - No model prefers the later James.
  - See `results/summary.md` and `docs/milestone-4-report.md`.

## Run it

Python 3.8 or later, standard library only. The tests need pytest, pinned in
`requirements-dev.txt`; install it once into a virtual environment:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

```
python3 -I src/download.py     # fetch the raw texts into data/raw/ and verify checksums
python3 -I src/candidates.py   # align the editions, write data/pairs/candidates.jsonl
python3 -I src/transcheck.py   # compare with second transcriptions (Whitman, Shelley, 1798 Rime)
python3 -I src/sample.py       # random draw, write data/pairs/sample.json
python3 -I src/editioncheck.py # compare James's early text with the 1877 scan's OCR
python3 -I src/build.py        # build data/pairs/pairs.jsonl from the raw files
python3 -I src/surface.py      # surface cues on the sample (add --levelled)
python3 -I src/extract.py      # rebuild the 20 milestone 1 pairs, data/pairs/pilot.jsonl
python3 -I src/baselines.py    # surface baselines, results/baselines.csv
python3 -I src/run.py --model haiku-5.5 --estimate   # cost of a model run; send nothing
python3 -I src/run.py --model haiku-5.5 --batch      # submit, then rerun to collect
python3 -I src/score.py        # scores and results/summary.md
python3 -I src/reasons.py      # themes in the models' reasons, results/reasons.csv
python3 -I src/page.py         # the results page, site/index.html
.venv/bin/python -I -m pytest  # tests
```

Model runs need an Anthropic API key in `.env` (`ANTHROPIC_API_KEY=...`), which is
never committed. The runner caches every reply under `results/cache/`, writes its
cost estimate to `results/run_log.md` before sending anything, and refuses a run
estimated above $2.00 unless given a higher `--max-cost`.

The hand-made inputs are `data/works.json` (which sources make a work),
`data/spelling_pairs.tsv` (each proposed spelling pair, decided by hand),
`data/transcription_slips.tsv` (known slips), `data/pairs/checks.json` (hand checks)
and the `removed` list in `data/pairs/sample.json`. Everything else is derived.

## Sources and licences

The texts are in the public domain. They were taken from Project Gutenberg, English
Wikisource and the Walt Whitman Archive; `data/sources.md` records each edition, its
copyright status and the site's terms. Passages transcribed on Wikisource are credited
there and may be reused under CC BY-SA 4.0. Whitman's texts, 1855 and 1891-92, are the
Walt Whitman Archive's transcriptions (gen. ed. Matt Cohen, Ed Folsom and Kenneth M.
Price), used under CC BY 4.0; the full credits are in `data/sources.md`. English
Wikiquote pages are used only to decide which passages are famous, and the Frankenstein
Variorum, Wikisource's 1798 *Lyrical Ballads* and the Internet Archive's 1877 scan of
*The American* only to check transcriptions; none of their text is in the dataset. Raw files are not stored in this repository.

- `docs/milestone-1-report.md` to `docs/milestone-4-report.md` have what each
  milestone found.
- `docs/methods.md` is the methods note.
- `docs/prior-art.md` compares this benchmark with the closest existing work.
- `docs/decisions.md` logs the judgment calls.
