# Spec: authorial revision test

Revised 2026-11-14 after milestone 1. The reasons for each change are in
`docs/milestone-1-report.md` and `docs/prior-art.md`. The owner's decisions on the
open points are logged in `docs/decisions.md`. Updated 2026-11-22 to match what
milestones 2 and 3 built (`docs/milestone-2-report.md`, `docs/milestone-3-report.md`).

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
  "pair_id": "author-work-c0001",
  "author": "",
  "work": "",
  "genre": "poetry | prose",
  "early": {
    "edition": "",
    "edition_stated": true,
    "text": "",
    "text_original": "",
    "text_levelled": "",
    "source_url": "",
    "raw_file": "",
    "raw_sha256": "",
    "section": "",
    "raw_lines": [0, 0],
    "scan_pages": [],
    "transcription_check": ""
  },
  "late": {"same fields as early": ""},
  "change_types": ["cut", "expansion", "substitution", "reordering"],
  "word_counts": {"early": 0, "late": 0},
  "fame": "famous | not famous",
  "fame_evidence": "",
  "normalized": true,
  "checked_by_hand": false,
  "transcription_checked": false,
  "similarity": 0.0,
  "tokens_changed": 0,
  "tokens_changed_levelled": 0,
  "blocks": {"early": 1, "late": 1},
  "note": ""
}
```

| Field | Meaning |
|---|---|
| `edition` | The printed edition the text follows, in words |
| `edition_stated` | True if the raw file or its source page names that edition. False if the edition was inferred from the file's contents |
| `text` | The passage as shown to models, normalized as in section 2.2 |
| `text_original` | The passage as transcribed |
| `pair_id` | The candidate id: work and the passage's number in the aligned work (`data/pairs/candidates.jsonl`) |
| `text_levelled` | `text` with spelling-only differences levelled (section 2.2). On the late side it equals `text` |
| `raw_file`, `raw_sha256` | The file in `data/raw/` the passage was cut from, and its checksum |
| `section` | Chapter, part or poem |
| `raw_lines`, `scan_pages` | Where the passage sits: line numbers in a text or XML file, the scan pages or page images it was transcribed from, or both |
| `checked_by_hand` | The extracted text of both versions was read against the raw file |
| `transcription_check` | On each side: how that side was compared with a scan image or a second transcription, or empty |
| `transcription_checked` | Both sides were compared with a scan image or a second transcription (section 5) |
| `similarity` | Share of word tokens the two versions have in common, in order |
| `tokens_changed` | Word tokens removed plus word tokens added |
| `tokens_changed_levelled` | The same, between `text_levelled` of the two sides. The substance filter uses it |
| `fame_evidence` | For a famous pair, the Wikiquote page and the eight-word run matched |
| `blocks` | How many paragraphs or stanzas each side takes |
| `note` | Anything a reader of the pair should know |

### 2.1 Rules for a valid pair

- The two versions are the same passage, aligned by code and traceable to raw files.
- A passage is a run of one or more whole blocks on each side, where a block is a
  paragraph of prose or a stanza of verse. The two sides need not have the same
  number of blocks. Where one edition merges or splits paragraphs, or divides
  stanzas differently, the passage takes every block involved. In verse, consecutive
  stanzas are grouped until the passage reaches 40 words.
- The change is substantive. Pairs that differ only in punctuation, spelling, or
  capitalization are dropped. The test is made on the levelled text.
- The change is small enough that the versions are still recognizably one passage.
- Matter that only one version has, as a separate element, is left out of both
  passages: a marginal gloss, a preface, notes, an epigraph. Lines or sentences
  added inside the passage stay in. That is an expansion.

### 2.2 Normalization

The two versions of a pair differ in three ways that are not revision of the
wording, and each is treated differently.

| Kind of difference | Example | Treatment |
|---|---|---|
| The transcription | Curly or straight quotation marks; a dash typed as `--` or as an em dash; italics markers; odd spaces | Removed in `text`, always |
| A printer's or publisher's convention | The spaced contractions of the New York Edition ("did n't") | Removed in `text` by a rule named in `data/raw_manifest.json` and logged in `docs/decisions.md` |
| The author's spelling and its revision | Coleridge's "ancyent" and "kill'd" against "ancient" and "killed"; Whitman's "looked" against "look'd"; American against British spelling in James | Kept in `text`. Levelled in `text_levelled` |

`text_original` keeps everything as transcribed.

Levelling works on spelling pairs. Two aligned tokens are a spelling pair if they
are the same word spelled differently. Spelling pairs are proposed by code from the
alignment, confirmed by hand, and listed in `data/spelling_pairs.tsv`. In
`text_levelled` the early version takes the later spelling wherever an early word is
aligned with the late word spelled the other way; the late version is unchanged.
Capital letters in mid-sentence are levelled the same way. A pair is not applied
where it is not aligned, because a late text is not always consistent (Whitman's
1891-92 text prints both "called" and "call'd").

Printers' conventions removed so far: the New York Edition's spaced contractions
(`spaced_contractions`), and the quotation marks of both "Ancient Mariner" texts
(`quotation_marks`). Known transcription slips are listed in
`data/transcription_slips.tsv`; a passage containing one is not used.

Levelling exists because of dating. A model can pick the later version by
estimating when each text was written, with no judgment of the revision, and period
spelling is the easiest clue to a date.

### 2.3 Fame

Fame is set by rule, and it has two values.

- **famous**: either version shares a run of eight or more words with a quotation on
  the English Wikiquote page for the work or its author.
- **not famous**: everything else.

Whether a model remembers a passage that is not quoted is measured by the
recognition probe (section 5), passage by passage.

The Wikiquote pages are raw sources like any other. They are cleared in
`data/sources.md`, downloaded with checksums, and used only for matching.

Changed on 2026-11-22 (owner's decision). The first rule had three tiers, with
"moderate" for a passage whose work has its own Wikiquote page or section and
"obscure" for the rest. Applied in milestone 2, it sorted by work: *The American* has
no page or section, so every James passage was obscure and no other passage could
be. The 20 pilot pairs keep the labels assigned by judgment in milestone 1.

## 3. Sources

Milestone 1 checked the candidates. `data/sources.md` has the editions, copyright
status and site terms.

| Author | Work | Early text | Late text | Genre | Editions stated |
|---|---|---|---|---|---|
| Mary Shelley | *Frankenstein* | 1818 | 1831 | Prose | Both |
| Samuel Taylor Coleridge | "The Rime of the Ancient Mariner" | 1798 | 1834 | Poetry | Both |
| Walt Whitman | *Leaves of Grass* | 1855 (Whitman Archive) | 1891-92 (Whitman Archive) | Poetry | Both |
| Henry James | *The American* | A text of 1877 to 1883, not the 1877 first edition | New York Edition, 1907 | Prose | Late only |

Rules for sources:

- A source whose edition is not stated may be used only if the file's contents show
  which text is earlier. Its pairs carry `edition_stated: false`. Results are
  reported with and without such sources. Replace the source when one that states
  its edition clears. Milestone 2 made a bounded search and found none (section 8).
- Wordsworth's *Prelude* is out. No 1805 text clears on copyright and terms. If one
  does, the pair needs its own label: the 1805 text is a manuscript version first
  printed in 1926, and the 1850 text was published after the author's death, so it
  is a weaker case of an author choosing between two printed versions.
- Coleridge's later texts reduce the archaic spelling of 1798. Section 2.2 covers it.
- Add other authors if they clear the same checks. Aim for at least three authors
  and a mix of poetry and prose.

## 4. Tasks

**T1. Direction (scored).** The model sees both versions in random order, with no
author, title, or edition. Prompt: one of these is the author's later revision of
the other; which is later? Answer A or B, then one sentence of reasoning. Every pair
is shown in both orders, in separate calls. Chance is 50%.

T1 is run twice: once on `text` and once on `text_levelled`. Where the two are
identical for a pair, the second run reuses the first.

**T2. Preference (described, not scored).** Same display, in both orders. Prompt:
which is the better writing, A or B, and why, in at most 50 words. The prompt does
not say that one version is a revision. Report how often the model prefers the later
text, by author and by change type.

The prompts are in `src/prompts.py`. Each shows the two versions as "Version A" and
"Version B" and nothing else about them. A reply is read from its first line; a call
with no readable answer counts as wrong and is reported.

**T3. Spot the author (stretch).** Three options: the early text, the author's
revision, and a model-written revision of the early text. Can the model pick the
author's revision, and does it favor revisions written by its own model family?

## 5. Controls

A model can look good here without any literary judgment. Each control below closes
one such route.

| Risk | Control |
|---|---|
| The passage is memorized | A recognition probe per passage (name the author and work if you recognize it). It shows both versions; a pair counts as recognized if the author is named, by the patterns in `data/works.json`. Report T1 separately for recognized and unrecognized passages, and for famous against not famous. |
| Answer depends on position | Show both orders. Report accuracy that is correct in both. |
| Length gives it away | Baselines that always pick the longer, or the shorter, version, per author. Report how often the later version is longer among all candidates of each work, not only the sampled pairs. |
| Spelling or punctuation gives it away | Normalize as in section 2.2. Add a simple classifier on surface features (length, punctuation counts, elisions, capitals) as a baseline. |
| The model dates the text instead of judging the revision | Dating is a named confound. Run T1 on `text` and on `text_levelled` and report both; the gap is the part of the score that period spelling explains. Levelling does not remove vocabulary or syntax as clues to date (section 9). |
| A cue works for one author only | Fit and report every surface baseline per author. Also report a rule fitted on the other authors and tested on the one held out. |
| Hand-picked features understate what shallow cues can do | A word n-gram classifier trained on the other authors and tested on the one held out, beside the hand-built rules. Earlier work on telling older from newer versions reached 58% to 74% with such models (`docs/prior-art.md`). |
| Trivial pairs inflate scores | The substance filter in section 2.1. |
| The prompt leaks the answer | No author, title, or edition in any prompt. |
| The transcription has errors | Compare a sample of passages with the scan images named in `scan_pages`, or with a second transcription, and set `transcription_checked`. A passage with a known slip is dropped. Second transcriptions: Wikisource and Gutenberg #1322 for Whitman; the Frankenstein Variorum for Shelley, publishing agreement figures only; for Coleridge, whatever a bounded search finds (section 8). |
| The edition of a source is not stated | Report results with and without sources marked `edition_stated: false`. |

A model result is judged against the best surface baseline for that author, the
n-gram classifier included, and against the transfer bar described below; it gets a
verdict against each (owner's decision, 2026-11-22).
Surface cues were weak across authors and strong within one in the pilot, so a
pooled baseline would set the bar too low. In the milestone 2 sample the best single
cue already reaches about 90% for Whitman (commas) and Coleridge, after levelling.
Punctuation is the author's and is not levelled; instead each author's bar is shown
beside the model's score wherever that score appears (owner's decision, 2026-11-22).

The baselines are in `src/baselines.py`: always the longer or the shorter version; the
best single cue, chosen on the author's own pairs or on the other authors'; a
logistic regression on the surface counts and one on word unigrams and bigrams, each
cross-validated within the author and trained on the other authors. The bar is the
best of these on the same pairs. Built in milestone 3, the within-author models reach
96% for Whitman and 89% for Coleridge and James. So there is also a **transfer bar**:
the best baseline fitted without the author's own pairs, since a model sees no
labelled pairs either (`docs/milestone-3-report.md`, section 5). Every T1 score gets
two verdicts, one against each bar: "clearly above" (the lower end of its interval is
above the bar), "above, within noise", or "not above". Neither replaces the other.
Beating the bar means beating every shallow cue measured here; beating the transfer
bar means beating the cues a model could use without labelled pairs.

## 6. Scoring and reporting

- Report per author first. Pooled numbers come second.
- A pair's T1 score is the mean of its two calls (1 for the later version, 0 for the
  earlier one or no answer), so position bias alone cannot lift it above 50%.
  Accuracy is the mean over pairs. A score is "clearly above" a bar when the lower
  end of its interval is above it.
- T1 accuracy with bootstrap confidence intervals: per author, per genre, per change
  type, overall, and split by recognized against unrecognized.
- T1 on `text` beside T1 on `text_levelled`.
- T1 against every baseline in section 5, per author. The headline table carries
  each author's best baseline in the same row as the model's score, with a warning
  where that baseline is near 90%.
- Every headline number with and without sources marked `edition_stated: false`.
- T2 rate of preferring the later version, with the same splits, plus a short
  qualitative summary of the reasons models give. Set this rate beside published
  results on edit preference, where untrained model judges often preferred the
  unedited text (`docs/prior-art.md`, match 2).
- A per-pair table so that individual items can be inspected.

## 7. Scale, cost and model access

- Pilot: 150 to 300 pairs across at least three authors.
- Pairs are drawn by rule. For each work, every candidate that passes section 2.1 is
  eligible. Pairs are sampled uniformly at random with a fixed seed, up to 75 per
  author. The seed and the list of eligible candidates are saved beside the dataset.
- No pair is added by hand. A hand check may remove a pair, with the reason logged.
- The 20 pairs of milestone 1 were chosen by hand. They are scored only if the
  random draw selects them.
- Each call is short: two passages in, at most about 50 words out. With both orders,
  two tasks, T1 on two text variants, and the recognition probe, that is 7 calls per
  pair: 1,827 for the 261 pairs, of which 1,549 are distinct requests (for 139 pairs
  the levelled text is the plain text, and the reply is reused).
- Before a run, `src/run.py` writes its cost estimate to `results/run_log.md` and
  refuses a run estimated above `--max-cost` (default $2.00). The Batches API halves
  the price.
- Start with models that need no new spend. API keys in `.env` are optional and
  only for adding other vendors' models later.
- Cache every model response on disk, keyed by a hash of the whole request, so a
  rerun costs nothing and an interrupted run resumes. The cache is not in git;
  `results/judgments.csv`, rebuilt from it, is.

## 8. Milestones

1. **Sources and first pairs.** Done on 2026-11-14. Sources verified,
   `data/sources.md` filled, cleared texts downloaded, 20 hand-checked pairs. See
   `docs/milestone-1-report.md`.
2. **Alignment pipeline.** Done on 2026-11-22. Automatic alignment that merges and
   splits blocks and groups stanzas, the spelling table and `text_levelled`, the
   substance filter, the fame rule, and a random draw of 261 pairs. 28 of them were
   checked by hand, and every Whitman pair was compared with a second
   transcription. The Frankenstein Variorum is not a source of text (its licences
   conflict); no early text of *The American* that states its edition was found.
   See `docs/milestone-2-report.md`.

   Three checks followed, on the owner's decisions of 2026-11-22. All three were
   done the same day (`docs/milestone-2-report.md`, section 10):
   - Compare both Frankenstein texts word by word with the Frankenstein Variorum's
     transcriptions. Publish agreement figures only; none of its text enters the
     dataset.
   - Make a bounded search, on Wikisource and Project Gutenberg, for a second
     transcription of the 1798 and the 1834 "Ancient Mariner".
   - Read the Internet Archive's terms in a browser. If they allow it, download the
     OCR text of its 1877 Osgood scan (`jamesamerican`) and compare it with
     Gutenberg #177 at the sampled James passages. If #177 follows that edition, its
     `edition` field says so and says how this was established; `edition_stated`
     stays false, because the file itself still names no edition.
3. **Harness.** Done on 2026-11-22. Prompts, a runner with caching, resume, batches
   and a cost check, the per-author baselines with the held-out n-gram classifier,
   the scoring script, and tests. No model was called: there is no API key. See
   `docs/milestone-3-report.md`.
4. **Runs.** The owner's plan (2026-11-22): an Anthropic API key in `.env`; a smoke
   run of Haiku 5.5 on two pairs per author; then all pairs by batch for Haiku 5.5
   (about $0.05) and Sonnet 5.5 (about $1.09), both with thinking off. Opus 5.5 runs
   at effort `low`, and only after the owner approves an estimate based on the
   measured replies (about $6.83 by batch before measurement). Then a qualitative
   summary of the T2 reasons.
   - Done on 2026-12-17 (`docs/milestone-4-report.md`). Haiku 5.5, Sonnet 5.5 and
     Opus 5.5 (effort low) ran on all pairs for $6.28 in all, within the owner's $12
     budget. The T2 reasons are summarized for all three.
   - Two transcription slips found through the replies were removed. The dataset
     is now 260 pairs.
5. **Results page and methods note.** A static page in `site/` and a one-page
   methods note with limitations. The methods note cites the closest existing work
   listed in `docs/prior-art.md` and compares the T2 result with it.
   - Done on 2026-12-17. `src/page.py` builds `site/index.html` from the results
     files, and `docs/methods.md` is the methods note.

## 9. Known weaknesses

- Famous passages are memorized. In milestone 4, Sonnet and Opus named an edition or
  year in more than 80% of their T1 reasons, and Opus placed 97% of pairs. On these
  works T1 measures recall for strong models. The recognition probe names the author
  for nearly every pair, so it cannot split the results.
- Later does not mean better, so T2 measures a model's taste, not its accuracy.
- Some differences between editions come from editors and printers, not authors.
  Whether a spelling is the author's or the printer's is not always known.
- Alignment can mis-pair passages. Hand checks catch only a sample; the 28 checked in
  milestone 2 were all right.
- A raw file is a transcription. Reading a pair against it cannot catch an error
  the transcriber made. Two such slips were found only because models remarked on
  them (milestone 4). Others may remain on sides with no second witness.
- One source does not state its edition: James's early text, Gutenberg #177. A comparison
  with the 1877 first edition shows it is a later printing, probably 1879 or 1883, which
  already has a few of the readings James kept in 1907.
- Copies of one edition can differ. The Whitman Archive and Wikisource transcribed
  different copies of the 1855 edition, and they differ in at least one line.
- Not every side has a second witness. Both sides are checked for all Whitman pairs
  and for 74 of 75 Shelley pairs. James's early sides are checked against the OCR of
  the 1877 scan, and seven late sides against the 1907 scans. Coleridge's 1798 sides are
  checked against Wikisource and the scan, but his 1834 sides have no second witness.
- Punctuation and wording cues stay after levelling: in the sample, the later
  Whitman version has more commas in 91% of pairs, and the later James version has
  more contractions in 75%.
- No James passage is famous (*The American* is not quoted on Wikiquote), so in James's
  results fame cannot be separated from author; the recognition probe has to do that.
- Surface cues are strong within one author. A model that recognizes the author or
  the period can use them. Fitted within an author, a surface-count model picks the
  later version in 96% of Whitman pairs and 89% of Coleridge and James pairs.
- Each prompt has one wording. How much scores depend on the wording is untested.
- A model can pick the later text by dating it. Levelling the spelling removes one
  clue to date. Vocabulary and syntax remain.
- The pilot is all English and all older texts.

## 10. Possible extensions

- A Chinese-language version, if public-domain revision material exists.
- A small human baseline on T1.
- Other vendors' models and open-weight models as test subjects.
