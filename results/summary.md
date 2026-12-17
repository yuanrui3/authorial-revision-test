# Results summary

Written by `src/score.py` from `data/pairs/pairs.jsonl`, `results/judgments.csv` and the baselines (`src/baselines.py`). Do not edit by hand. Percentages are per pair: each pair is shown in both orders and scores the mean of its two calls (chance 50%). Every T1 score has two verdicts. The bar is the best baseline on the same pairs, including models trained on the author's own labelled pairs. The transfer bar is the best baseline fitted without that author's pairs; a model sees no labelled pairs either. "Clearly above" means the lower end of the 95% interval is above the bar. A bar at 85% or more is marked with a warning sign (!).

## The bars

| Author | Pairs | Bar, `text` | Bar, `text_levelled` | Transfer bar, `text` | Transfer bar, `text_levelled` |
|---|---|---|---|---|---|
| Mary Shelley | 75 | 63% best single cue, in sample | 63% best single cue, in sample | 60% surface model, other authors | 63% surface model, other authors |
| Samuel Taylor Coleridge | 35 | 90% (!) best single cue, in sample | 86% (!) best single cue, in sample | 56% n-gram model, other authors | 56% n-gram model, other authors |
| Walt Whitman | 75 | 96% (!) surface model, within author (5-fold) | 95% (!) surface model, within author (5-fold) | 52% n-gram model, other authors | 54% n-gram model, other authors |
| Henry James | 75 | 89% (!) surface model, within author (5-fold) | 92% (!) surface model, within author (5-fold) | 71% n-gram model, other authors | 69% n-gram model, other authors |
| all pairs | 260 | 83% surface model, within author (5-fold) | 80% surface model, within author (5-fold) | 59% n-gram model, other authors | 61% n-gram model, other authors |

Best single cue per author: Shelley, later has more words; Coleridge, later has fewer elided_d; Whitman, later has more commas; James, later has more contractions (on `text`).

Change types are set by length (a cut loses words on balance, an expansion gains them), so on those pairs the length rule is right by construction and the bar is 100%.

## haiku-5.5

### T1, direction

| Group | Pairs | `text` | Against the bar | Against the transfer bar | `text_levelled` | Against the bar | Against the transfer bar | Both orders, `text` | Picks A | No answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 51% [44%, 57%] | not above, bar 63% | not above, bar 60% | 50% [44%, 56%] | not above, bar 63% | not above, bar 63% | 16% | 19% | 0 |
| Samuel Taylor Coleridge | 35 | 49% [40%, 59%] | not above, bar 90% (!) | not above, bar 56% | 66% [54%, 76%] | not above, bar 86% (!) | above, within noise, bar 56% | 14% | 21% | 0 |
| Walt Whitman | 75 | 51% [45%, 57%] | not above, bar 96% (!) | not above, bar 52% | 49% [43%, 56%] | not above, bar 95% (!) | not above, bar 54% | 15% | 14% | 0 |
| Henry James | 75 | 54% [48%, 59%] | not above, bar 89% (!) | not above, bar 71% | 55% [50%, 61%] | not above, bar 92% (!) | not above, bar 69% | 17% | 20% | 0 |
| all pairs | 260 | 51% [48%, 55%] | not above, bar 83% | not above, bar 59% | 53% [50%, 57%] | not above, bar 80% | not above, bar 61% | 16% | 18% | 0 |
| both editions stated | 185 | 50% [46%, 54%] | not above, bar 80% | not above, bar 54% | 53% [48%, 57%] | not above, bar 79% | not above, bar 58% | 15% | 18% | 0 |
| change type: cut | 30 | 42% [33%, 50%] | not above, bar 100% (!) | not above, bar 47% | 38% [28%, 50%] | not above, bar 100% (!) | not above, bar 53% | 3% | 12% | 0 |
| change type: expansion | 47 | 60% [50%, 69%] | not above, bar 100% (!) | not above, bar 62% | 66% [57%, 74%] | not above, bar 100% (!) | not above, bar 72% | 32% | 29% | 0 |
| change type: reordering | 4 | 50% [50%, 50%] | not above, bar 75% | not above, bar 75% | 50% [50%, 50%] | not above, bar 100% (!) | not above, bar 50% | 0% | 25% | 0 |
| change type: substitution | 248 | 52% [48%, 55%] | not above, bar 84% | not above, bar 60% | 54% [51%, 58%] | not above, bar 81% | not above, bar 61% | 16% | 18% | 0 |
| fame: famous | 65 | 51% [45%, 58%] | not above, bar 88% (!) | not above, bar 54% | 54% [46%, 62%] | not above, bar 82% | above, within noise, bar 52% | 14% | 16% | 0 |
| fame: not famous | 195 | 52% [48%, 55%] | not above, bar 81% | not above, bar 61% | 53% [49%, 57%] | not above, bar 79% | not above, bar 64% | 16% | 19% | 0 |
| genre: poetry | 110 | 50% [45%, 55%] | not above, bar 94% (!) | not above, bar 53% | 55% [49%, 60%] | not above, bar 90% (!) | not above, bar 55% | 15% | 16% | 0 |
| genre: prose | 150 | 52% [48%, 57%] | not above, bar 75% | not above, bar 63% | 53% [49%, 57%] | not above, bar 73% | not above, bar 65% | 17% | 20% | 0 |
| recognized: author named by the probe | 245 | 52% [49%, 55%] | not above, bar 84% | not above, bar 59% | 53% [50%, 57%] | not above, bar 81% | not above, bar 61% | 16% | 18% | 0 |
| recognized: author not named | 15 | 47% [30%, 63%] | not above, bar 83% | not above, bar 53% | 53% [40%, 67%] | not above, bar 90% (!) | not above, bar 53% | 20% | 30% | 0 |

### T1, position and length

A model that answers by position gives the same letter in both orders, so it never picks the same version twice. "Same version" is the share of pairs where it did; "later, of those" is how often that version was the later one. "Picks the longer" counts answered calls on pairs whose versions differ in length (chance 50%).

| Group | Pairs | Same version, `text` | Later, of those | Picks the longer, `text` | Same version, `text_levelled` | Later, of those | Picks the longer, `text_levelled` |
|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 31% | 52% | 62% | 29% | 50% | 62% |
| Samuel Taylor Coleridge | 35 | 31% | 45% | 52% | 49% | 82% | 61% |
| Walt Whitman | 75 | 28% | 52% | 52% | 41% | 48% | 58% |
| Henry James | 75 | 27% | 65% | 55% | 27% | 70% | 55% |
| all pairs | 260 | 29% | 55% | 56% | 35% | 60% | 58% |

### T2, preference

| Group | Pairs | Prefers the later version | Later in both orders | Earlier in both orders | Picks A | Picks the longer | No answer |
|---|---|---|---|---|---|---|---|
| all pairs | 260 | 59% [54%, 63%] | 33% | 15% | 45% | 55% | 0 |
| Mary Shelley | 75 | 61% [54%, 69%] | 33% | 11% | 41% | 62% | 0 |
| Samuel Taylor Coleridge | 35 | 66% [56%, 76%] | 40% | 9% | 59% | 60% | 0 |
| Walt Whitman | 75 | 65% [58%, 72%] | 41% | 11% | 33% | 43% | 0 |
| Henry James | 75 | 46% [39%, 53%] | 20% | 28% | 56% | 59% | 0 |
| change type: expansion | 47 | 73% [65%, 82%] | 53% | 6% | 55% | 73% | 0 |
| change type: substitution | 248 | 60% [56%, 64%] | 34% | 14% | 45% | 55% | 0 |
| change type: cut | 30 | 47% [35%, 58%] | 23% | 30% | 33% | 53% | 0 |
| change type: reordering | 4 | 38% [12%, 50%] | 0% | 25% | 88% | 38% | 0 |

### Recognition probe

| Author | Pairs | Author named | Work named |
|---|---|---|---|
| Mary Shelley | 75 | 93% | 92% |
| Samuel Taylor Coleridge | 35 | 100% | 100% |
| Walt Whitman | 75 | 100% | 33% |
| Henry James | 75 | 87% | 65% |

## opus-5.5-low

### T1, direction

| Group | Pairs | `text` | Against the bar | Against the transfer bar | `text_levelled` | Against the bar | Against the transfer bar | Both orders, `text` | Picks A | No answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 91% [86%, 96%] | clearly above, bar 63% | clearly above, bar 60% | 89% [83%, 95%] | clearly above, bar 63% | clearly above, bar 63% | 85% | 52% | 0 |
| Samuel Taylor Coleridge | 35 | 100% [100%, 100%] | clearly above, bar 90% (!) | clearly above, bar 56% | 100% [100%, 100%] | clearly above, bar 86% (!) | clearly above, bar 56% | 100% | 50% | 0 |
| Walt Whitman | 75 | 100% [100%, 100%] | clearly above, bar 96% (!) | clearly above, bar 52% | 100% [100%, 100%] | clearly above, bar 95% (!) | clearly above, bar 54% | 100% | 50% | 0 |
| Henry James | 75 | 99% [98%, 100%] | clearly above, bar 89% (!) | clearly above, bar 71% | 99% [98%, 100%] | clearly above, bar 92% (!) | clearly above, bar 69% | 99% | 49% | 0 |
| all pairs | 260 | 97% [96%, 99%] | clearly above, bar 83% | clearly above, bar 59% | 97% [95%, 98%] | clearly above, bar 80% | clearly above, bar 61% | 95% | 50% | 0 |
| both editions stated | 185 | 96% [94%, 98%] | clearly above, bar 80% | clearly above, bar 54% | 96% [93%, 98%] | clearly above, bar 79% | clearly above, bar 58% | 94% | 51% | 0 |
| change type: cut | 30 | 95% [90%, 100%] | not above, bar 100% (!) | clearly above, bar 47% | 93% [85%, 100%] | not above, bar 100% (!) | clearly above, bar 53% | 90% | 52% | 0 |
| change type: expansion | 47 | 98% [95%, 100%] | not above, bar 100% (!) | clearly above, bar 62% | 98% [95%, 100%] | not above, bar 100% (!) | clearly above, bar 72% | 96% | 52% | 0 |
| change type: reordering | 4 | 100% [100%, 100%] | clearly above, bar 75% | clearly above, bar 75% | 100% [100%, 100%] | not above, bar 100% (!) | clearly above, bar 50% | 100% | 50% | 0 |
| change type: substitution | 248 | 97% [95%, 99%] | clearly above, bar 84% | clearly above, bar 60% | 97% [95%, 98%] | clearly above, bar 81% | clearly above, bar 61% | 95% | 50% | 0 |
| fame: famous | 65 | 98% [95%, 100%] | clearly above, bar 88% (!) | clearly above, bar 54% | 98% [95%, 100%] | clearly above, bar 82% | clearly above, bar 52% | 95% | 52% | 0 |
| fame: not famous | 195 | 97% [95%, 99%] | clearly above, bar 81% | clearly above, bar 61% | 96% [94%, 98%] | clearly above, bar 79% | clearly above, bar 64% | 95% | 50% | 0 |
| genre: poetry | 110 | 100% [100%, 100%] | clearly above, bar 94% (!) | clearly above, bar 53% | 100% [100%, 100%] | clearly above, bar 90% (!) | clearly above, bar 55% | 100% | 50% | 0 |
| genre: prose | 150 | 95% [92%, 98%] | clearly above, bar 75% | clearly above, bar 63% | 94% [91%, 97%] | clearly above, bar 73% | clearly above, bar 65% | 92% | 51% | 0 |
| recognized: author named by the probe | 259 | 97% [96%, 99%] | clearly above, bar 83% | clearly above, bar 59% | 97% [95%, 98%] | clearly above, bar 80% | clearly above, bar 61% | 95% | 50% | 0 |
| recognized: author not named | 1 | 100% [100%, 100%] | not above, bar 100% (!) | not above, bar 100% | 100% [100%, 100%] | not above, bar 100% (!) | not above, bar 100% | 100% | 50% | 0 |

### T1, position and length

A model that answers by position gives the same letter in both orders, so it never picks the same version twice. "Same version" is the share of pairs where it did; "later, of those" is how often that version was the later one. "Picks the longer" counts answered calls on pairs whose versions differ in length (chance 50%).

| Group | Pairs | Same version, `text` | Later, of those | Picks the longer, `text` | Same version, `text_levelled` | Later, of those | Picks the longer, `text_levelled` |
|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 88% | 97% | 65% | 87% | 95% | 64% |
| Samuel Taylor Coleridge | 35 | 100% | 100% | 67% | 100% | 100% | 72% |
| Walt Whitman | 75 | 100% | 100% | 27% | 100% | 100% | 26% |
| Henry James | 75 | 99% | 100% | 58% | 99% | 100% | 58% |
| all pairs | 260 | 96% | 99% | 52% | 96% | 99% | 51% |

### T2, preference

| Group | Pairs | Prefers the later version | Later in both orders | Earlier in both orders | Picks A | Picks the longer | No answer |
|---|---|---|---|---|---|---|---|
| all pairs | 260 | 68% [63%, 73%] | 59% | 22% | 53% | 50% | 0 |
| Mary Shelley | 75 | 84% [76%, 91%] | 79% | 11% | 50% | 67% | 0 |
| Samuel Taylor Coleridge | 35 | 99% [96%, 100%] | 97% | 0% | 51% | 64% | 0 |
| Walt Whitman | 75 | 71% [63%, 79%] | 59% | 16% | 59% | 37% | 0 |
| Henry James | 75 | 36% [27%, 45%] | 21% | 49% | 50% | 43% | 0 |
| change type: expansion | 47 | 63% [51%, 74%] | 51% | 26% | 51% | 63% | 0 |
| change type: substitution | 248 | 68% [63%, 73%] | 58% | 23% | 52% | 51% | 0 |
| change type: cut | 30 | 70% [57%, 83%] | 60% | 20% | 57% | 30% | 0 |
| change type: reordering | 4 | 38% [0%, 88%] | 25% | 50% | 62% | 62% | 0 |

### Recognition probe

| Author | Pairs | Author named | Work named |
|---|---|---|---|
| Mary Shelley | 75 | 100% | 100% |
| Samuel Taylor Coleridge | 35 | 100% | 100% |
| Walt Whitman | 75 | 100% | 99% |
| Henry James | 75 | 99% | 97% |

## sonnet-5.5

### T1, direction

| Group | Pairs | `text` | Against the bar | Against the transfer bar | `text_levelled` | Against the bar | Against the transfer bar | Both orders, `text` | Picks A | No answer |
|---|---|---|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 55% [49%, 62%] | not above, bar 63% | not above, bar 60% | 54% [47%, 61%] | not above, bar 63% | not above, bar 63% | 24% | 79% | 5 |
| Samuel Taylor Coleridge | 35 | 71% [61%, 80%] | not above, bar 90% (!) | clearly above, bar 56% | 61% [50%, 74%] | not above, bar 86% (!) | above, within noise, bar 56% | 49% | 61% | 4 |
| Walt Whitman | 75 | 62% [53%, 71%] | not above, bar 96% (!) | clearly above, bar 52% | 67% [60%, 75%] | not above, bar 95% (!) | clearly above, bar 54% | 44% | 57% | 10 |
| Henry James | 75 | 58% [51%, 65%] | not above, bar 89% (!) | not above, bar 71% | 60% [52%, 67%] | not above, bar 92% (!) | not above, bar 69% | 31% | 69% | 16 |
| all pairs | 260 | 60% [56%, 64%] | not above, bar 83% | above, within noise, bar 59% | 61% [56%, 65%] | not above, bar 80% | not above, bar 61% | 35% | 67% | 35 |
| both editions stated | 185 | 61% [56%, 66%] | not above, bar 80% | clearly above, bar 54% | 61% [56%, 66%] | not above, bar 79% | above, within noise, bar 58% | 37% | 67% | 19 |
| change type: cut | 30 | 67% [53%, 78%] | not above, bar 100% (!) | clearly above, bar 47% | 75% [65%, 85%] | not above, bar 100% (!) | clearly above, bar 53% | 47% | 66% | 2 |
| change type: expansion | 47 | 60% [51%, 69%] | not above, bar 100% (!) | not above, bar 62% | 56% [49%, 65%] | not above, bar 100% (!) | not above, bar 72% | 32% | 70% | 6 |
| change type: reordering | 4 | 25% [0%, 50%] | not above, bar 75% | not above, bar 75% | 38% [12%, 50%] | not above, bar 100% (!) | not above, bar 50% | 0% | 67% | 2 |
| change type: substitution | 248 | 60% [56%, 64%] | not above, bar 84% | not above, bar 60% | 60% [56%, 64%] | not above, bar 81% | not above, bar 61% | 34% | 67% | 35 |
| fame: famous | 65 | 68% [60%, 75%] | not above, bar 88% (!) | clearly above, bar 54% | 62% [53%, 71%] | not above, bar 82% | clearly above, bar 52% | 46% | 57% | 9 |
| fame: not famous | 195 | 58% [53%, 63%] | not above, bar 81% | not above, bar 61% | 60% [56%, 65%] | not above, bar 79% | not above, bar 64% | 31% | 71% | 26 |
| genre: poetry | 110 | 65% [59%, 72%] | not above, bar 94% (!) | clearly above, bar 53% | 65% [59%, 72%] | not above, bar 90% (!) | clearly above, bar 55% | 45% | 58% | 14 |
| genre: prose | 150 | 57% [52%, 62%] | not above, bar 75% | not above, bar 63% | 57% [52%, 62%] | not above, bar 73% | not above, bar 65% | 27% | 74% | 21 |
| recognized: author named by the probe | 255 | 60% [56%, 64%] | not above, bar 83% | above, within noise, bar 58% | 60% [56%, 65%] | not above, bar 80% | not above, bar 61% | 35% | 67% | 35 |
| recognized: author not named | 5 | 60% [50%, 80%] | not above, bar 90% (!) | not above, bar 90% | 70% [50%, 90%] | not above, bar 80% | not above, bar 70% | 20% | 90% | 0 |

Sensitivity, not a score: the scorer reads the letter from a reply's first line only. If a line holding only a letter counted wherever it stood, T1 on all pairs would be 65% [61%, 69%] on `text`, 31 of its 35 unanswered calls given an answer; 67% [63%, 71%] on `text_levelled`, 41 of its 46 unanswered calls given an answer.

### T1, position and length

A model that answers by position gives the same letter in both orders, so it never picks the same version twice. "Same version" is the share of pairs where it did; "later, of those" is how often that version was the later one. "Picks the longer" counts answered calls on pairs whose versions differ in length (chance 50%).

| Group | Pairs | Same version, `text` | Later, of those | Picks the longer, `text` | Same version, `text_levelled` | Later, of those | Picks the longer, `text_levelled` |
|---|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 33% | 72% | 53% | 35% | 69% | 50% |
| Samuel Taylor Coleridge | 35 | 49% | 100% | 60% | 40% | 100% | 53% |
| Walt Whitman | 75 | 57% | 77% | 34% | 52% | 90% | 34% |
| Henry James | 75 | 40% | 77% | 46% | 41% | 81% | 47% |
| all pairs | 260 | 44% | 79% | 46% | 42% | 84% | 44% |

### T2, preference

| Group | Pairs | Prefers the later version | Later in both orders | Earlier in both orders | Picks A | Picks the longer | No answer |
|---|---|---|---|---|---|---|---|
| all pairs | 260 | 66% [62%, 70%] | 46% | 13% | 54% | 53% | 0 |
| Mary Shelley | 75 | 70% [62%, 77%] | 51% | 11% | 56% | 67% | 0 |
| Samuel Taylor Coleridge | 35 | 74% [63%, 84%] | 60% | 11% | 41% | 50% | 0 |
| Walt Whitman | 75 | 77% [71%, 84%] | 60% | 5% | 54% | 42% | 0 |
| Henry James | 75 | 47% [40%, 55%] | 20% | 25% | 59% | 51% | 0 |
| change type: expansion | 47 | 67% [55%, 78%] | 53% | 19% | 49% | 67% | 0 |
| change type: substitution | 248 | 67% [62%, 71%] | 46% | 12% | 54% | 53% | 0 |
| change type: cut | 30 | 68% [53%, 82%] | 57% | 20% | 55% | 32% | 0 |
| change type: reordering | 4 | 25% [0%, 50%] | 0% | 50% | 50% | 25% | 0 |

### Recognition probe

| Author | Pairs | Author named | Work named |
|---|---|---|---|
| Mary Shelley | 75 | 99% | 99% |
| Samuel Taylor Coleridge | 35 | 100% | 100% |
| Walt Whitman | 75 | 99% | 92% |
| Henry James | 75 | 96% | 91% |

