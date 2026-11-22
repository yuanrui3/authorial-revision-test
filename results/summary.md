# Results summary

Written by `src/score.py` from `data/pairs/pairs.jsonl`, `results/judgments.csv` and the baselines (`src/baselines.py`). Do not edit by hand. Percentages are per pair: each pair is shown in both orders and scores the mean of its two calls (chance 50%). Every T1 score has two verdicts. The bar is the best baseline on the same pairs, including models trained on the author's own labelled pairs. The transfer bar is the best baseline fitted without that author's pairs; a model sees no labelled pairs either. "Clearly above" means the lower end of the 95% interval is above the bar. A bar at 85% or more is marked with a warning sign (!).

## The bars

| Author | Pairs | Bar, `text` | Bar, `text_levelled` | Transfer bar, `text` | Transfer bar, `text_levelled` |
|---|---|---|---|---|---|
| Mary Shelley | 75 | 63% best single cue, in sample | 63% best single cue, in sample | 59% n-gram model, other authors | 63% surface model, other authors |
| Samuel Taylor Coleridge | 36 | 89% (!) best single cue, in sample | 86% (!) best single cue, in sample | 54% n-gram model, other authors | 54% n-gram model, other authors |
| Walt Whitman | 75 | 96% (!) surface model, within author (5-fold) | 95% (!) surface model, within author (5-fold) | 51% n-gram model, other authors | 54% n-gram model, other authors |
| Henry James | 75 | 89% (!) n-gram model, within author (5-fold) | 92% (!) surface model, within author (5-fold) | 72% n-gram model, other authors | 71% n-gram model, other authors |
| all pairs | 261 | 83% surface model, within author (5-fold) | 80% surface model, within author (5-fold) | 60% n-gram model, other authors | 60% n-gram model, other authors |

Best single cue per author: Shelley, later has more words; Coleridge, later has fewer elided_d; Whitman, later has more commas; James, later has more contractions (on `text`).

Change types are set by length (a cut loses words on balance, an expansion gains them), so on those pairs the length rule is right by construction and the bar is 100%.

No model has been run yet.

