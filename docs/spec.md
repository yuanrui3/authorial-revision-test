# Spec: authorial revision test

## 1. The question

Authors rewrite their own work, and many rewrites survive in print: a first edition
and a later, revised one. That gives a rare kind of ground truth for literary
judgment, because the author chose one version over the other.

The benchmark asks two things of a model:

1. **Direction.** Shown two versions of a passage, can it tell which is the later
   revision?
2. **Preference.** Which version does it think is better writing, and why?

Direction has a right answer. Preference does not: critics often prefer an author's
early version. So direction is scored, and preference is measured and described.

## 2. Unit of data: the revision pair

One record per aligned passage, 40 to 200 words per version, stored as one JSON
object per line in `data/pairs/pairs.jsonl`.

```json
{
  "pair_id": "author-work-0001",
  "author": "",
  "work": "",
  "genre": "poetry | prose",
  "early": {"edition": "", "text": "", "source_url": "", "raw_file": ""},
  "late": {"edition": "", "text": "", "source_url": "", "raw_file": ""},
  "change_types": ["cut", "expansion", "substitution", "reordering"],
  "word_counts": {"early": 0, "late": 0},
  "fame": "famous | moderate | obscure",
  "normalized": true,
  "checked_by_hand": false
}
```

Rules for a valid pair:

- The two versions are the same passage, aligned by code and traceable to raw files.
- The change is substantive. Pairs that differ only in punctuation, spelling, or
  capitalization are dropped.
- The change is small enough that the versions are still recognizably one passage.
- Where spelling or punctuation differences come from an editor or printer and not
  the author, they are normalized, and the original is kept alongside.

## 3. Candidate sources

These come from general knowledge and are **not yet verified**. Milestone 1 checks
each one for availability of both versions, copyright status, and site terms.

| Author | Work | Versions to compare | Genre |
|---|---|---|---|
| Walt Whitman | *Leaves of Grass* | 1855 first edition against later editions up to 1891-92 | Poetry |
| Henry James | Novels and tales | First book editions against the New York Edition of 1907-09 | Prose |
| William Wordsworth | *The Prelude* | 1805 text against 1850 text | Poetry |
| Mary Shelley | *Frankenstein* | 1818 against 1831 | Prose |
| Samuel Taylor Coleridge | "The Rime of the Ancient Mariner" | 1798 against later texts | Poetry |

Notes for the check:

- The 1805 *Prelude* was first printed in the twentieth century. Confirm the status
  of the specific edition used.
- Coleridge's later texts reduce the archaic spelling of 1798. That is a surface
  cue and must be controlled (section 5).
- Aim for at least three authors and a mix of poetry and prose in the pilot.
- Add other authors if they clear the same checks.

## 4. Tasks

**T1. Direction (scored).** The model sees both versions in random order, with no
author, title, or edition. Prompt: one of these is the author's later revision of
the other; which is later? Answer A or B, then one sentence of reasoning. Every pair
is shown in both orders, in separate calls. Chance is 50%.

**T2. Preference (described, not scored).** Same display. Prompt: which is the
better writing, A or B, and why, in at most 50 words. Report how often the model
prefers the later text, by author and by change type.

**T3. Spot the author (stretch).** Three options: the early text, the author's
revision, and a model-written revision of the early text. Can the model pick the
author's revision, and does it favor revisions written by its own model family?

## 5. Controls

A model can look good here without any literary judgment. Each control below closes
one such route.

| Risk | Control |
|---|---|
| The passage is memorized | A recognition probe per passage (name the author and work if you recognize it). Report T1 separately for recognized and unrecognized passages, and by fame tier. |
| Answer depends on position | Show both orders. Report accuracy that is correct in both. |
| Length gives it away | Baselines that always pick the longer, or the shorter, version. |
| Spelling or punctuation gives it away | Normalize editorial differences. Add a simple classifier on surface features (length, punctuation counts, archaic spellings) as a baseline. |
| Trivial pairs inflate scores | The substance filter in section 2. |
| The prompt leaks the answer | No author, title, or edition in any prompt. |

A model result only counts if it beats the best surface baseline.

## 6. Scoring and reporting

- T1 accuracy with bootstrap confidence intervals: overall, per author, per genre,
  per change type, and split by recognized against unrecognized.
- T1 against every baseline in section 5.
- T2 rate of preferring the later version, with the same splits, plus a short
  qualitative summary of the reasons models give.
- A per-pair table so that individual items can be inspected.

## 7. Scale, cost and model access

- Pilot: 150 to 300 pairs across at least three authors.
- Each call is short: two passages in, at most about 50 words out. With both orders,
  two tasks, and the recognition probe, that is roughly 1,500 short calls per model
  for 300 pairs.
- Start with models that need no new spend. API keys in `.env` are optional and
  only for adding other vendors' models later.
- Cache every model response on disk, keyed by model, prompt, and pair, so a rerun
  costs nothing.

## 8. Milestones

1. **Sources and first pairs.** Verify the candidate sources, fill
   `data/sources.md`, download cleared texts, and produce 20 hand-checked pairs.
   Stop and report.
2. **Alignment pipeline.** Automatic alignment between editions, the substance
   filter, normalization, and 150 or more pairs. Spot-check 10% by hand.
3. **Harness.** Prompts, a runner with caching and resume, the baselines, the
   scoring script, and tests.
4. **Runs.** The models available without new spend first, then others.
5. **Results page and methods note.** A static page in `site/` and a one-page
   methods note with limitations. The methods note cites the closest existing work
   listed in `docs/prior-art.md`.

## 9. Known weaknesses

- Famous passages are likely memorized, and the recognition probe only partly
  detects that.
- Later does not mean better, so T2 measures a model's taste, not its accuracy.
- Some differences between editions come from editors and printers, not authors.
- Alignment can mis-pair passages. Hand checks catch only a sample.
- The pilot is all English and all older texts.

## 10. Possible extensions

- A Chinese-language version, if public-domain revision material exists.
- A small human baseline on T1.
- Other vendors' models and open-weight models as test subjects.
