# Authorial revision test

Can a language model tell which of two versions of a literary passage is the
author's own later revision? And which version does it prefer?

Authors' revisions give literary judgment a rare kind of ground truth: the author
chose one version over the other. This benchmark uses public-domain texts that
survive in an early and a revised edition.

- `docs/spec.md` has the design.
- `CLAUDE.md` has the working rules for Claude Code.
- `docs/first-prompt.md` has the prompt that starts milestone 1.

Status: milestone 2 of 5 is done. The dataset has 261 pairs from four authors
(Shelley, Coleridge, Whitman, James), drawn at random from 832 eligible aligned
passages; 28 were checked by hand. No model has been run yet.

## Run it

Python 3.8 or later, standard library only. `pytest` is needed for the tests.

```
python3 -I src/download.py     # fetch the raw texts into data/raw/ and verify checksums
python3 -I src/candidates.py   # align the editions, write data/pairs/candidates.jsonl
python3 -I src/transcheck.py   # compare Whitman with a second transcription
python3 -I src/sample.py       # random draw, write data/pairs/sample.json
python3 -I src/build.py        # build data/pairs/pairs.jsonl from the raw files
python3 -I src/surface.py      # surface cues on the sample (add --levelled)
python3 -I src/extract.py      # rebuild the 20 milestone 1 pairs, data/pairs/pilot.jsonl
python3 -m pytest              # tests
```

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
Wikiquote pages are used only to decide which passages are famous; none of their text
is in the dataset. Raw files are not stored in this repository.

- `docs/milestone-1-report.md` and `docs/milestone-2-report.md` have what each
  milestone found.
- `docs/prior-art.md` compares this benchmark with the closest existing work.
- `docs/decisions.md` logs the judgment calls.
