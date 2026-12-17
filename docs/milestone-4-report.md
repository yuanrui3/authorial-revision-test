# Milestone 4 report: runs

Finished 2026-12-17. Three models have run on every pair:
- **Haiku 5.5**, thinking off, on 2026-11-28;
- **Sonnet 5.5**, thinking off, on 2026-12-17;
- **Opus 5.5** at effort low, on 2026-12-17. Opus cannot turn thinking off.

Every number below comes from `results/judgments.csv` through `src/score.py` and
`src/reasons.py`. The headline tables are in `results/summary.md`.

**The dataset now has 260 pairs, not 261** (section 6). The models' replies exposed two
transcription slips; both pairs were dropped under the existing rule, and one was
replaced from the draw order. All three models have run on the replacement.

In short:
- **Opus places almost every pair.** T1 is 97% on `text`.
- **Haiku cannot place them.** T1 is 51%.
- **Sonnet is in between, at 60%.**
- **The difference is recall.** Sonnet and Opus name an edition or a year in more than
  80% of their T1 reasons. On these four famous works, T1 is a recall test for the
  larger models.
- **T2 is different.** All three models prefer the later version for Shelley,
  Coleridge and Whitman. None prefers late James. Opus prefers the earlier James more
  often than the later, although it knows which text is later.

## 1. What ran and what it cost

| Run | Requests | Estimate before sending | Measured |
|---|---|---|---|
| Haiku 5.5, smoke run, 2 pairs per author | 48 | $0.00 | $0.00 (18,186 in, 4,610 out) |
| Haiku 5.5, all pairs, batch | 1,501 | $0.07 | $0.07 (652,546 in, 131,041 out) |
| Sonnet 5.5, smoke run | 48 | $0.06 | $0.09 (18,186 in, 5,345 out) |
| Sonnet 5.5, all pairs, batch | 1,501 | $1.48 | $1.49 (652,546 in, 167,220 out) |
| Opus 5.5, smoke run | 48 | $0.41 | $0.27 (18,282 in, 9,640 out) |
| Opus 5.5, all pairs, batch | 1,501 | $5.83 | $4.32 (655,548 in, 300,573 out) |
| All three, the replacement pair | 5 each | $0.04 | $0.04 |

- **Total.** $6.28 in all, of which $6.12 came from the owner's $12 budget of
  2026-12-17.
- **No failures.** Every request was answered. No reply was a refusal.
- **Estimates made before any reply was measured were off in both directions.**
  - The passages come to 2.88 characters per token, not the 3.5 assumed.
  - Haiku's and Sonnet's T1 reasons ran longer than assumed: 105 and 145 tokens, not 60.
  - Opus thought less than the 300 tokens per call assumed. With its thinking included,
    it averaged about 200 output tokens per call.
- **Estimates after the smoke runs.** Sonnet's batch estimate was close. Opus's was
  high, because T2 and the probe were still priced at the assumed lengths.
- **Budget control.** Each run had its own `--max-cost` cap (`docs/decisions.md`).

## 2. T1: which version is the later one?

Accuracy on `text`, with 95% intervals over pairs (chance 50%):

| Group | Pairs | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | Bar | Transfer bar |
|---|---|---|---|---|---|---|
| Mary Shelley | 75 | 51% [44, 57] | 55% [49, 62] | 91% [86, 96] | 63% | 60% |
| Samuel Taylor Coleridge | 35 | 49% [40, 59] | 71% [61, 80] | 100% | 90% | 56% |
| Walt Whitman | 75 | 51% [45, 57] | 62% [53, 71] | 100% | 96% | 52% |
| Henry James | 75 | 54% [48, 59] | 58% [51, 65] | 99% [98, 100] | 89% | 71% |
| All pairs | 260 | 51% [48, 55] | 60% [56, 64] | 97% [96, 99] | 83% | 59% |
| Both editions stated | 185 | 50% [46, 54] | 61% [56, 66] | 96% [94, 98] | 80% | 54% |

On `text_levelled` the scores change little: Haiku 53%, Sonnet 61%, Opus 97% on all
pairs.

**Verdicts.** By the owner's decision of 2026-11-22, each score gets two verdicts and
neither decides alone.
- **Opus** is "clearly above" both bars for every author, on both text variants. It
  clears even the within-author bar of 96% for Whitman.
- **Sonnet**
  - On `text`, it is "clearly above" the transfer bar for Coleridge and Whitman, and
    for the pairs whose editions are both stated. On all pairs it is "above, within
    noise".
  - On `text_levelled`, all pairs score 61% against a transfer bar of 61%, which is
    "not above".
  - It is not above the within-author bar for any author.
- **Haiku** is not above either bar on `text` for any group. On `text_levelled`,
  Coleridge is "above, within noise" against the transfer bar.

**Position and commitment.** Each pair is shown in both orders, so answering by
position alone scores exactly 50%.

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| Calls answered A | 18% | 67% | 50% |
| Pairs where it picked the same version in both orders | 29% | 44% | 96% |
| Of those, the later version | 55% | 79% | 99% |
| Calls that picked the longer version | 56% | 46% | 52% |

- **Haiku** leans hard toward B and, where it commits, is near chance.
- **Sonnet** leans toward A. When it commits, it is right four times in five.
- **Opus** has no position lean and almost always commits.
- **Length.** None of the three follows it much.

**Sonnet's missing answers.**
- Sonnet gave no letter on the first line in 81 of its 1,820 calls, all of them T1.
- The usual pattern: it recalls the editions first and gives the letter lower down. In
  Coleridge `c0006`, it opens with "the 1798 version had archaic spellings… while the
  1817 Sibylline Leaves revision modernized…", and only then gives "A" on a line of its
  own.
- 16 of the 81 hit the 300-token cap.
- The scoring rule, set before any run, reads only the first line. So these 81 calls
  count as wrong.
- **Sensitivity check, not a score.** If a line holding only a letter counted wherever
  it stood, Sonnet's T1 on all pairs would be 65% [61, 69] on `text`, not 60%.
  `results/summary.md` prints both figures.

## 3. Why the larger models win: recall

| | Haiku | Sonnet | Opus |
|---|---|---|---|
| Probe names the author | 245 of 260 | 255 of 260 | 259 of 260 |
| Probe names the work | 178 | 246 | 257 |
| T1 reasons that name a year or edition | 12% | 82% | 83% |
| T1 reasons that name the author or work | 20% | 84% | 88% |

- **In T1, Sonnet and Opus place the passage rather than judge the writing.**
  - The prompt names no author, work or date.
  - A typical Opus reason: "Version B matches Coleridge's revised text (1817/1834)…
    whereas A preserves the 1798 Lyrical Ballads readings" (`c0001`, `text_levelled`).
- **Where Opus's recall runs out, it is at chance.**
  - 13 of its 14 wrong T1 calls on `text` are Shelley's. The 1818 and 1831
    *Frankenstein* are the least famous pair of editions here.
  - Some are confident misattributions. In `c0067` it calls the version the 1818 file
    gives the 1831 revision.
  - Others fall back on style. In `c0175`: "reads like a deliberate polish… rather than
    on a firm recollection".
  - The 14th wrong call is the replacement James pair, `c2069`. It is not famous, and
    its whole change is "Mrs. Bread" for "she" and "farther" for "further". Opus says
    its call is "a judgement from the style of the edit, not from knowing which printing
    each version comes from". It then answers B in both orders: when it cannot recall,
    it falls back on position, as Haiku does.
- **The recognized split cannot be measured.** The spec asks for T1 split by
  recognized against unrecognized. Each model leaves only 1 to 15 pairs unrecognized,
  so the split means nothing here.
- **What this means for the benchmark.**
  - For a model that has memorized these editions, T1 measures recall, not a sense of
    how authors revise.
  - Haiku names the author nearly as often, but it rarely knows the editions, and it is
    at chance.
  - The models differ in how well they know the texts. This benchmark cannot show that
    any of them reads revision from the writing itself.
  - Spec section 9 listed memorization as a known weakness. It is now measured.

## 4. T2: which version is better?

How often each model prefers the later version, per pair, with 95% intervals:

| Group | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|
| Mary Shelley | 61% [54, 69] | 70% [62, 77] | 84% [76, 91] |
| Samuel Taylor Coleridge | 66% [56, 76] | 74% [63, 84] | 99% [96, 100] |
| Walt Whitman | 65% [58, 72] | 77% [71, 84] | 71% [63, 79] |
| Henry James | 46% [39, 53] | 47% [40, 55] | 36% [27, 45] |
| All pairs | 59% [54, 63] | 66% [62, 70] | 68% [63, 73] |

Every model gave an answer on every T2 call.

- **Stronger models hold their preference in both orders more often.** The share of
  pairs where the same version wins in both orders is 48% for Haiku, 59% for Sonnet and
  81% for Opus.
- **James is the exception for every model.**
  - Opus prefers the earlier James in both orders for 49% of pairs and the later for
    21%.
  - Opus places 74 of the 75 James pairs in T1. It knows which text is the 1907
    revision and prefers the earlier one anyway.
  - Its reasons say the 1907 additions "pad the emotional climax" (`c1854`). They call
    the early text "tighter and more coherent" (`c0164`).
- **Length does not explain the preference.**
  - Each model picks the longer version in 50% to 55% of T2 calls.
  - Whitman's later versions are usually the shorter ones, and every model still
    prefers them.
- **Recall does not change the choice within an author.**
  - The T2 prompt never says that one version is a revision. Still, Opus's T2 reasons
    speak of revision in 16% of replies, and in 56% of Coleridge's. One example: "Both
    are Coleridge's, A from 1798 and B the later revision" (`c0039`).
  - Across all pairs, Opus prefers the later version in 86% of the replies that speak of
    revision and in 65% of those that don't.
  - Within an author the gap nearly disappears:
    - Coleridge: 100% against 97%;
    - Whitman: 72% against 71%;
    - Shelley: it reverses, 76% against 85%.
  - So the overall gap comes from which authors get talked about this way.
  - Haiku's and Sonnet's gaps run slightly the other way: 56% against 59%, and 64%
    against 67%.
- **Against prior work** (`docs/prior-art.md`, match 2).
  - There, zero-shot judges preferred an MFA writer's edit of machine text 40.9%
    (GPT-4o) to 64.3% (o3) of the time.
  - Here, these models prefer an author's own revision 59% to 68% of the time.
  - The setups differ: there, the editor is a third party and the original is machine
    text. Here, the editor is the author, and the texts are famous ones the models
    recognize.

## 5. What the reasons say

The spec asks for a short qualitative summary of the T2 reasons. It rests on these
reads:
- **Haiku:** 24 replies, three per author and direction, from pairs where its
  preference held in both orders.
- **Sonnet and Opus:** 16 replies each, two per author and direction, chosen the same
  way, plus a few more of Opus's James replies.

The pairs were picked by the hash of their pair id.

The counts are plain word matches over all 520 T2 replies per model
(`src/reasons.py`, `results/reasons.csv`). The word list was written after reading
Haiku's replies, and "speaks of revision" was added after Opus's smoke run. The counts
describe the replies and test nothing.

| Theme, share of T2 replies | Haiku | Sonnet | Opus |
|---|---|---|---|
| Rhythm or cadence | 52% | 44% | 29% |
| Concision | 27% | 28% | 29% |
| Imagery | 24% | 22% | 21% |
| Punctuation | 24% | 35% | 41% |
| Spelling or archaism | 18% | 18% | 20% |
| Ellipses (Whitman only) | 17% | 21% | 20% |
| Contractions | 5% | 8% | 7% |
| Names the author or work | 22% | 40% | 20% |
| Speaks of revision | 15% | 18% | 16% |

1. **Typography carries much of the judgment, for every model.**
   - **Whitman.** His 1855 text uses runs of dots as punctuation, and 58% to 71% of
     Whitman T2 replies mention them.
     - Usually they count against the early text. Haiku calls them "stray ellipses"
       that make the rhythm choppy (`c0214`).
     - Opus sometimes defends them, as enacting "the unruly openness the poem
       celebrates" (`c0075`).
   - **Coleridge.** 74% to 80% of the replies turn on his spelling. Modernized forms are
     praised as cleaner (`c0001`). Archaic ones are praised for the ballad's "antique
     voice" (Sonnet, `c0033`).
2. **Local correctness wins for Shelley.**
   - The changes are small, and the reasons are a copy editor's.
   - Sonnet and Opus both prefer 1831's "anguish" for avoiding a second "agony"
     (`c0680`). Opus adds that after "feel", "congeal" is the correct form, where
     "congealed" "reads awkwardly".
3. **James's 1907 changes read as a loss.**
   - Sonnet and Opus fault the New York Edition's additions as padding the scene or
     muddling it (`c1854`, `c0092`).
   - Haiku faults its contractions as loosening a formal register (`c1854`, `c0906`).
     Opus says the early text's "fuller forms" suit a formal speaker (`c1854`).
   - Sonnet calls the early text the one that "reads as authentic James" (`c2165`),
     though both are his.
   - Contractions are the cue that lets the transfer n-gram baseline reach 71% on James
     T1. Here the models notice it, and they prefer the version without it.
4. **Shorter and longer both win, for opposite reasons.**
   - A shorter version is "tighter", without the padding (`c2165`, `c1393`).
   - A longer one adds "emotional depth" or "psychological depth" (Whitman `c0170`,
     Coleridge `c0022`).
   - The reasons follow the choice. They show no fixed taste for length.
5. **Recognition shows even in T2.**
   - Replies call a version Coleridge-style (`c0050`), Jamesian (`c1393`) or
     "Whitman-like" (`c0159`).
   - Sonnet names the author or work in 40% of T2 replies.
   - A model that knows the author may be judging which version sounds more like the
     author it remembers.

In this report, pair ids are shortened by dropping the work prefix: `c0214` is
`whitman-leaves-of-grass-c0214`. The quoted reasons are from the early-first order.

## 6. The models as proofreaders: two slips found and removed

Some replies call a reading a typo or a corruption. A search of all T1 and T2 replies
for such words found 14 pairs. Each reading was checked against the raw files:

| Pair | Reading | Verdict |
|---|---|---|
| Coleridge `c0019` | "Bested the broad bright Sun" in the 1834 text (Gutenberg #29091, line 13580) | **Slip.** The 1798 text reads "Rested". Opus and Sonnet both said so. No second transcription of the 1834 text exists to check it against. |
| James `c1998` | "Perhaps you d like" in the 1907 text (Wikisource, chapter 22) | **Slip.** The apostrophe of "you'd" is lost. Opus called it a typo. A scan of all 261 pairs for contractions without their apostrophe found no other. |
| Shelley `c0196` | "Mont Blânc" in the 1818 text | **Kept.** Gutenberg and the Frankenstein Variorum agree on it. |
| Whitman `c0214` | "wetweather" in the 1855 text | **Kept.** The Whitman Archive and Wikisource agree on it. |

The other 10 pairs, all Whitman or Coleridge, name no misreading that could be checked.
- Most replies call one version's typography a "polish", or Whitman's ellipses a
  "gap".
- One Haiku reply says a version "corrects the typos", in readings that both witnesses
  agree on.

**What was done.**
- Both slips went into `data/transcription_slips.tsv`. Under the existing rule
  (`CLAUDE.md`), a passage containing a slip is not used.
- The rebuild kept the other 259 pairs byte for byte, because the draw order is kept.
- James's place went to the next pair in the order, `c2069`.
- Coleridge has no spare pair, since every eligible one was already drawn. So
  Coleridge now has 35 pairs and the dataset 260.
- The three models were run on `c2069` for $0.04 in all, and the baselines were
  refitted.
- All figures in this report are on the 260 pairs.

**The slip was moving T2.**
- Opus and Sonnet preferred the early version of `c0019` because of the slip: "the
  error outweighs it", Opus wrote.
- With the pair gone, Opus's Coleridge T2 rose from 96% to 99%.

**What remains.**
- Both slips sat on sides that no second transcription covers. 104 of the 260 pairs
  have such a side.
- The search finds only slips that a model happened to remark on. A slip no model
  mentioned is still possible.

## 7. What changed in the code and data

- **Run log.** `src/run.py` gives a collected batch its own heading in
  `results/run_log.md`. The first collection had landed under another run's entry and
  was moved by hand.
- **Scoring** (`src/score.py`):
  - scores only models whose T1 judgments cover every pair, and names a smoke run with
    its coverage;
  - adds the measures in section 2: same version in both orders, later of those, picks
    the longer;
  - adds the sensitivity line for models with unanswered T1 calls.
- **Reasons.** `src/reasons.py` counts the themes in section 5. It also splits T2
  preference by whether a reply speaks of revision.
- **Data.** Two rows in `data/transcription_slips.tsv`, and the rebuilt
  `data/pairs/`.
- **Tests.** 109 pass, under pytest in `.venv`. New or extended tests cover:
  - the run-log heading;
  - partial runs;
  - the length measure;
  - the lone-letter reading;
  - the reason counts.
- **One rule kept.** The letter is read from a reply's first line only, as set before
  any run. Loosening the rule after seeing Sonnet's replies would fit the scorer to the
  model, so the looser reading is reported only as a sensitivity check.

## 8. Problems

- **The test Python no longer started (fixed).**
  - The Anaconda Python named for the tests is an Intel build that this Mac no longer
    runs.
  - With the owner's approval, the tests now run in `.venv`, with pytest 8.4.2 pinned
    in `requirements-dev.txt`.
- **Whitman's "work named" undercounts for Haiku.**
  - Haiku mostly answers "Song of Myself", a poem in *Leaves of Grass*. The pattern
    counts only "Leaves of Grass", so Haiku scores 33%.
  - Sonnet and Opus name *Leaves of Grass* (92% and 99%).
  - The split by recognition uses the author, so it is not affected.

## 9. For milestone 5

The results page and methods note should lead with what the runs show:
1. **T1 on these works measures recall.**
   - Opus's 97% comes with an edition named in 83% of its reasons.
   - The note should say plainly that, on famous texts, T1 cannot separate recall
     from a reading of revision. Separating them would need texts the models have not
     memorized.
2. **Haiku is the useful contrast.**
   - It knows the authors but not the editions, and it is at chance.
   - Its result is the closest this benchmark comes to a test without recall. It shows
     that the surface of the text alone did not let it place the versions. On a pair
     it could not recall, Opus fared no better.
3. **T2 is the more interesting result.**
   - Models that know which version is later still disagree with James.
   - What sways them can be named:
     - typography: Whitman's ellipses, Coleridge's spellings, James's contractions;
     - local correctness;
     - concision;
     - the author's remembered voice.
4. **The models are useful proofreaders of the dataset.** The methods note should say
   how the two slips were found, and that the search depends on what a model happens
   to remark on.
