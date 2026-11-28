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

Not scored, because their T1 judgments do not cover every pair: sonnet-5.5 (8 of 261 pairs). Their replies stay in `results/judgments.csv`.

## haiku-5.5

### T1, direction

| Group | Pairs | `text` | Against the bar | Against the transfer bar | `text_levelled` | Against the bar | Against the transfer bar | Both orders, `text` | Picks A | No answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 51% [44%, 57%] | not above, bar 63% | not above, bar 59% | 50% [44%, 56%] | not above, bar 63% | not above, bar 63% | 16% | 19% | 0 |
| Samuel Taylor Coleridge | 36 | 47% [38%, 57%] | not above, bar 89% (!) | not above, bar 54% | 64% [53%, 74%] | not above, bar 86% (!) | above, within noise, bar 54% | 14% | 22% | 0 |
| Walt Whitman | 75 | 51% [45%, 57%] | not above, bar 96% (!) | not above, bar 51% | 49% [43%, 56%] | not above, bar 95% (!) | not above, bar 54% | 15% | 14% | 0 |
| Henry James | 75 | 54% [48%, 59%] | not above, bar 89% (!) | not above, bar 72% | 55% [50%, 61%] | not above, bar 92% (!) | not above, bar 71% | 17% | 20% | 0 |
| all pairs | 261 | 51% [48%, 54%] | not above, bar 83% | not above, bar 60% | 53% [50%, 57%] | not above, bar 80% | not above, bar 60% | 16% | 18% | 0 |
| both editions stated | 186 | 50% [46%, 54%] | not above, bar 80% | not above, bar 55% | 52% [48%, 57%] | not above, bar 79% | not above, bar 56% | 15% | 18% | 0 |
| change type: cut | 30 | 42% [33%, 50%] | not above, bar 100% (!) | not above, bar 47% | 38% [28%, 50%] | not above, bar 100% (!) | not above, bar 47% | 3% | 12% | 0 |
| change type: expansion | 47 | 60% [50%, 69%] | not above, bar 100% (!) | not above, bar 60% | 66% [57%, 74%] | not above, bar 100% (!) | not above, bar 72% | 32% | 29% | 0 |
| change type: reordering | 4 | 50% [50%, 50%] | not above, bar 75% | not above, bar 75% | 50% [50%, 50%] | not above, bar 100% (!) | not above, bar 75% | 0% | 25% | 0 |
| change type: substitution | 249 | 51% [48%, 55%] | not above, bar 84% | not above, bar 61% | 54% [51%, 58%] | not above, bar 82% | not above, bar 61% | 16% | 18% | 0 |
| fame: famous | 66 | 50% [44%, 56%] | not above, bar 88% (!) | not above, bar 53% | 53% [45%, 61%] | not above, bar 82% | above, within noise, bar 50% | 14% | 17% | 0 |
| fame: not famous | 195 | 52% [48%, 55%] | not above, bar 81% | not above, bar 62% | 53% [49%, 57%] | not above, bar 80% | not above, bar 64% | 16% | 19% | 0 |
| genre: poetry | 111 | 50% [45%, 55%] | not above, bar 94% (!) | not above, bar 52% | 54% [48%, 60%] | not above, bar 90% (!) | not above, bar 54% | 14% | 17% | 0 |
| genre: prose | 150 | 52% [48%, 57%] | not above, bar 75% | not above, bar 66% | 53% [49%, 57%] | not above, bar 73% | not above, bar 65% | 17% | 20% | 0 |
| recognized: author named by the probe | 247 | 51% [48%, 55%] | not above, bar 84% | not above, bar 60% | 53% [49%, 57%] | not above, bar 81% | not above, bar 61% | 15% | 18% | 0 |
| recognized: author not named | 14 | 46% [29%, 64%] | not above, bar 82% | not above, bar 54% | 54% [39%, 68%] | not above, bar 89% (!) | above, within noise, bar 46% | 21% | 32% | 0 |

### T1, position and length

A model that answers by position gives the same letter in both orders, so it never picks the same version twice. "Same version" is the share of pairs where it did; "later, of those" is how often that version was the later one. "Picks the longer" counts answered calls on pairs whose versions differ in length (chance 50%).

| Group | Pairs | Same version, `text` | Later, of those | Picks the longer, `text` | Same version, `text_levelled` | Later, of those | Picks the longer, `text_levelled` |
|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 31% | 52% | 62% | 29% | 50% | 62% |
| Samuel Taylor Coleridge | 36 | 33% | 42% | 50% | 50% | 78% | 58% |
| Walt Whitman | 75 | 28% | 52% | 52% | 41% | 48% | 58% |
| Henry James | 75 | 27% | 65% | 55% | 27% | 70% | 55% |
| all pairs | 261 | 29% | 54% | 56% | 35% | 59% | 58% |

### T2, preference

| Group | Pairs | Prefers the later version | Later in both orders | Earlier in both orders | Picks A | Picks the longer | No answer |
|---|---|---|---|---|---|---|---|
| all pairs | 261 | 59% [55%, 63%] | 33% | 15% | 45% | 55% | 0 |
| Mary Shelley | 75 | 61% [54%, 69%] | 33% | 11% | 41% | 62% | 0 |
| Samuel Taylor Coleridge | 36 | 65% [56%, 75%] | 39% | 8% | 57% | 59% | 0 |
| Walt Whitman | 75 | 65% [58%, 72%] | 41% | 11% | 33% | 43% | 0 |
| Henry James | 75 | 46% [38%, 53%] | 20% | 28% | 56% | 59% | 0 |
| change type: expansion | 47 | 73% [65%, 82%] | 53% | 6% | 55% | 73% | 0 |
| change type: substitution | 249 | 60% [56%, 64%] | 34% | 14% | 45% | 55% | 0 |
| change type: cut | 30 | 47% [35%, 58%] | 23% | 30% | 33% | 53% | 0 |
| change type: reordering | 4 | 38% [12%, 50%] | 0% | 25% | 88% | 38% | 0 |

### Recognition probe

| Author | Pairs | Author named | Work named |
|---|---|---|---|
| Mary Shelley | 75 | 93% | 92% |
| Samuel Taylor Coleridge | 36 | 100% | 100% |
| Walt Whitman | 75 | 100% | 33% |
| Henry James | 75 | 88% | 65% |

