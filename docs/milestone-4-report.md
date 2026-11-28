# Milestone 4 report: runs (part 1, Haiku 5.5)

Written 2026-11-28. Milestone 4 is not finished.
- **Haiku 5.5** has run on all 261 pairs.
- **Sonnet 5.5** has run on 8 pairs as a smoke run. Its full batch costs more than
  the credit on the account, so the owner chose to stop at Haiku for now
  (`docs/decisions.md`).
- **Opus 5.5** has not run.

Every number below comes from `results/judgments.csv` through `src/score.py` and
`src/reasons.py`. The headline tables are in `results/summary.md`.

## 1. What ran and what it cost

| Run | Requests | Estimate before sending | Measured |
|---|---|---|---|
| Haiku 5.5, smoke run, 2 pairs per author | 48 | $0.00 | $0.00 (18,186 in, 4,610 out) |
| Haiku 5.5, all pairs, batch | 1,501 | $0.07 | $0.07 (652,546 in, 131,041 out) |
| Sonnet 5.5, smoke run, 2 pairs per author | 48 | $0.06 | $0.09 (18,186 in, 5,345 out) |

That is about $0.16 in all. Every request was answered and none failed.

The first estimates were low, for two reasons:
- **Input.** The passages come to 2.88 characters per token, not the 3.5 assumed.
- **Output.** The T1 prompt asks for one sentence of reason. Haiku's sentence averages
  105 tokens and Sonnet's 145, against 60 assumed. Five of Haiku's 1,044 T1 replies
  reached the 300-token cap. All five had already given their letter on the first
  line.

Measured on its own smoke run, Sonnet's full batch would cost $1.48. About $0.79 of
the account's credit is left, so the batch was not submitted. The runner's own cap of
$2.00 would not have stopped it. The Opus estimate is still the assumed $6.83, since
no Opus reply exists. With the measured input and reply lengths it would be nearer
$8; most of that is the guess of 300 thinking tokens per call.

## 2. T1: Haiku cannot tell which version is later

| Group | Pairs | `text` | `text_levelled` | Bar, `text` | Transfer bar, `text` |
|---|---|---|---|---|---|
| Mary Shelley | 75 | 51% [44, 57] | 50% [44, 56] | 63% | 59% |
| Samuel Taylor Coleridge | 36 | 47% [38, 57] | 64% [53, 74] | 89% | 54% |
| Walt Whitman | 75 | 51% [45, 57] | 49% [43, 56] | 96% | 51% |
| Henry James | 75 | 54% [48, 59] | 55% [50, 61] | 89% | 72% |
| All pairs | 261 | 51% [48, 54] | 53% [50, 57] | 83% | 60% |

- **Verdicts.** On `text`, no group's score is above either bar. On `text_levelled`,
  three groups are "above, within noise" against the transfer bar:
  - Coleridge: 64% against 54%;
  - pairs labelled famous: 53% against 50%;
  - the 14 pairs whose author the probe did not name.
  None is "clearly above" either bar.
- **Position.** Haiku answered B in 841 of its 1,044 T1 calls. Each pair is shown in
  both orders, so a model that answers by position alone scores exactly 50%.
- **It is not only position.** Haiku picked the same version in both orders for 29%
  of pairs. When it did, that version was the later one 54% of the time. Where it
  commits, it is still near chance.
- **Length.** On pairs whose versions differ in length, it picked the longer version
  in 56% of answered calls.
- **It knows the texts.** The probe named the author for 247 of 261 pairs; the 14 it
  missed are 9 James and 5 Shelley pairs. Its T1 reasons name a year or an edition
  in 12% of replies: 36% for Coleridge and 22% for Whitman. So Haiku often knows the
  work, and that it was revised and when, and still does not place the two versions.
  One smoke-run reply (Whitman, `c0041`, late version first) answers A, argues that B
  is the later version, then corrects itself back to A.
- **Recognized against not recognized** tells nothing yet: 247 pairs against 14.

## 3. T2: Haiku mildly prefers the later version

| Group | Pairs | Prefers the later version | Later in both orders | Earlier in both orders | Picks the longer |
|---|---|---|---|---|---|
| Mary Shelley | 75 | 61% [54, 69] | 33% | 11% | 62% |
| Samuel Taylor Coleridge | 36 | 65% [56, 75] | 39% | 8% | 59% |
| Walt Whitman | 75 | 65% [58, 72] | 41% | 11% | 43% |
| Henry James | 75 | 46% [38, 53] | 20% | 28% | 59% |
| All pairs | 261 | 59% [55, 63] | 33% | 15% | 55% |

- **Length does not explain it.** Whitman's later versions are mostly the shorter
  ones. Haiku prefers his later version 65% of the time but the longer version only
  43% of the time.
- **James is the exception.** Haiku leans toward the earlier text, and it prefers the
  earlier version in both orders for 21 pairs against 15 for the later.
- **Against prior work.** The closest prior work on edits as preference labels is
  `docs/prior-art.md`, match 2. There, zero-shot judges choosing between machine text
  and an MFA writer's edit of it scored from 40.9% (GPT-4o) to 64.3% (o3). Haiku's 59%
  falls in that range. The setups differ in three ways:
  - here the editor is the author;
  - the texts are famous, and Haiku recognizes most of them;
  - neither study controls length.

## 4. What the reasons say

The spec asks for a short qualitative summary of the T2 reasons. It is based on a
reading of 24 replies:
- for each author, three pairs where Haiku preferred the later version in both
  orders, and three where it preferred the earlier one;
- the pairs were chosen by the hash of their pair id.

The theme counts below are plain word matches over all 522 T2 replies
(`src/reasons.py`, `results/reasons.csv`). The word list was written after that
reading, so the counts describe the replies and test nothing.

| Theme | Shelley | Coleridge | Whitman | James | All |
|---|---|---|---|---|---|
| Rhythm or cadence | 31% | 61% | 89% | 33% | 52% |
| Concision | 27% | 17% | 31% | 29% | 27% |
| Imagery | 22% | 32% | 17% | 29% | 24% |
| Punctuation | 19% | 19% | 47% | 8% | 24% |
| Spelling or archaism | 8% | 75% | 12% | 6% | 18% |
| Ellipses | 0% | 0% | 58% | 0% | 17% |
| Contractions | 0% | 6% | 1% | 16% | 6% |
| Names the author or work | 3% | 44% | 43% | 7% | 21% |

1. **Typography carries much of the judgment.**
   - Whitman's 1855 text uses runs of dots as punctuation, and 87 of his 150 T2
     replies mention them, often as a flaw. One reply calls them "stray ellipses" that
     make the rhythm choppy (`c0214`). 54 of those 87 replies preferred the later
     version.
   - For Coleridge, 75% of replies turn on spelling, and spelling is praised both
     ways:
     - modernized spelling as cleaner (`c0001`, `c0039`);
     - archaic forms as keeping the period voice (`c0050`).
2. **James's later contractions read as a loss.**
   - 16% of James replies mention contractions. Haiku's reasons treat them as
     loosening a formal register (`c1854`, `c0906`).
   - That fits its lean toward the earlier James. It is the same cue that lets the
     transfer n-gram baseline reach 72% on James T1.
3. **Shorter and longer both win, for opposite reasons.**
   - When the shorter version is chosen, it is praised as "tighter", without the
     padding. In `c2165` that is James's early text; in `c1393` his late one.
   - When the longer version is chosen, its extra stanza is praised for atmosphere and
     completeness. The extra stanza is in the early text in Coleridge's `c0021` and in
     the late text in his `c0022` and in Whitman's `c0170`.
   - The reasons follow whichever version was chosen. They do not show a fixed taste
     for either.
4. **Recognition shows in the reasons.**
   - The prompt names no one, but 21% of T2 replies name the author or work: 44% for
     Coleridge, 43% for Whitman.
   - They call a version Coleridge-style (`c0050`), Jamesian (`c1393`) or "Whitman-like"
     (`c0159`).
   - A model that knows the author may be judging which version sounds more like the
     author it remembers, rather than which reads better.

In this report, pair ids are shortened by dropping the work prefix: `c0214` is
`whitman-leaves-of-grass-c0214`. The quoted reasons are from the early-first order.

## 5. What changed in the code

- **Run log.** `src/run.py` now gives a collected batch its own heading in
  `results/run_log.md`. The first collection had been written under the Sonnet
  smoke run's entry, which started in between. That line was moved by hand to the
  new format.
- **Who is scored.** `src/score.py` scores only models whose T1 judgments cover every
  pair. A smoke run is named in the summary with its coverage and is not scored.
- **New measures.** For T1: the share of pairs where the model picks the same version
  in both orders, and how often that version is the later one. For T1 and T2: how
  often the model picks the longer version. The summary has a new table, "T1,
  position and length".
- **Reason themes.** `src/reasons.py` counts the themes in section 4.
- **Tests.** Two new tests, and two extended: the batch test checks the new log
  heading, and the verdict test checks partial runs and the length measure. 108
  pass; section 6 says how they were run.
- **One rule kept.** The scorer reads a reply's letter from its first line only.
  Sonnet put its letter below its reasoning in 2 of its 32 smoke-run T1 replies,
  and both letters were right. They count as no answer, as the rule says. Changing
  the rule after seeing the replies would fit the scorer to the model. Haiku had no
  such replies in 1,827 calls.

## 6. Problems

- **The test Python no longer starts (fixed).**
  - The Anaconda Python 3.8 that `CLAUDE.md` named for the tests is an Intel build.
    This Mac now refuses to start it ("bad CPU type"), because Rosetta is not
    installed. No other Python here had pytest.
  - At first the tests ran under a small stand-in for the pytest features they use,
    kept outside the project. It caught a wrong fixture in one of the new tests.
  - With the owner's approval, the tests now run in a virtual environment, `.venv`,
    built from the system Python 3.9.10. pytest 8.4.2 is pinned in
    `requirements-dev.txt`. Under real pytest the same 108 tests pass.
- **Whitman's "work named" understates recognition.**
  - Haiku names "Song of Myself" for most Whitman pairs, but the pattern in
    `data/works.json` counts only "Leaves of Grass". So the work-named figure for
    Whitman is 33%.
  - The pairs do not record which poem a passage is from, so this is left as it is.
  - It does not affect the recognized split, which depends on the author being named.

## 7. Next

1. **Sonnet 5.5.** It needs the credit to cover a measured $1.48. With about $0.79
   left, adding $1 gives some margin. The 8 pairs already run are reused.
2. **Opus 5.5.** It waits for the owner's approval of an estimate based on measured
   replies.
3. **Milestone 5.** The results page and the methods note.
