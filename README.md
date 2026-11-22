# Authorial revision test

Can a language model tell which of two versions of a literary passage is the
author's own later revision? And which version does it prefer?

Authors' revisions give literary judgment a rare kind of ground truth: the author
chose one version over the other. This benchmark uses public-domain texts that
survive in an early and a revised edition.

- `docs/spec.md` has the design.
- `CLAUDE.md` has the working rules for Claude Code.
- `docs/first-prompt.md` has the prompt that starts milestone 1.

Status: milestone 1 of 5 is done. There are 20 hand-checked pairs from four authors
(Shelley, Coleridge, Whitman, James). No model has been run yet.

## Run it

Python 3.8 or later, standard library only. `pytest` is needed for the tests.

```
python3 -I src/download.py     # fetch the raw texts into data/raw/ and verify checksums
python3 -I src/extract.py      # rebuild data/pairs/pairs.jsonl from the selection
python3 -I src/surface.py      # measure surface cues, write results/surface_cues.csv
python3 -m pytest              # tests
```

`src/align.py` finds candidate pairs between two editions and `src/pick.py` prints the
anchors for a chosen passage.

## Sources and licences

The texts are in the public domain. They were taken from Project Gutenberg, English
Wikisource and the Walt Whitman Archive; `data/sources.md` records each edition, its
copyright status and the site's terms. Passages transcribed on Wikisource are credited
there and may be reused under CC BY-SA 4.0. Whitman's 1891-92 text is the Walt Whitman
Archive's transcription (gen. ed. Matt Cohen, Ed Folsom and Kenneth M. Price), used
under CC BY 4.0; the full credit is in `data/sources.md`. Raw files are not stored in
this repository.

- `docs/milestone-1-report.md` has what milestone 1 found.
- `docs/prior-art.md` compares this benchmark with the closest existing work.
- `docs/decisions.md` logs the judgment calls.
