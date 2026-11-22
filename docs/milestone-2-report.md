# Milestone 2 report

Date: 2026-11-22.

Milestone 2 is done. An automatic aligner cut the four works into 3,399 candidate
passages, and 832 of them passed the rules of spec section 2.1. A random draw with
a fixed seed and a cap of 75 per author gave **261 pairs** in
`data/pairs/pairs.jsonl`. A random 10% of them (28 pairs) were read by hand against
the raw files, and all 28 passed. All 75 Whitman pairs were also compared word by
word with a second transcription. No model was run.

The main findings:

- Surface cues are still strong within each author and still useless across
  authors. Levelling spelling removes Coleridge's elision cue but leaves
  punctuation and wording cues. Whitman's later version is the one with more
  commas in 91% of pairs.
- The fame rule as written sorts by work, not by passage. Every James passage is
  "obscure" and no other passage is.

## 1. The two source tasks

**Frankenstein Variorum.** Its terms conflict:

- the website is CC BY-NC 4.0;
- its data repository is released under the Unlicense;
- the TEI files inside that repository say CC BY-SA 3.0;
- a CC BY 4.0 deposit of the collations exists.

It names no printed copy for its 1818 and 1831 texts, and its alignment is at the
level of word spans, not paragraphs. So it is not a source of passage text. It can
serve as a cross-check of our 1818 to 1831 alignment, or as a second transcription,
by publishing only agreement figures. That was not done in this milestone. The
Gutenberg files remain the source.

**An early text of *The American* that states its edition.** The bounded search
covered Wikisource and the Internet Archive, and nothing usable was found:

- Wikisource lists the 1877 and later book editions, but none of them has a
  transcription. The Atlantic Monthly scans of 1876-77 are not proofread.
- The Internet Archive holds a scan of the first edition, Boston, Osgood, 1877
  (`jamesamerican`, Public Domain Mark), but its OCR is too noisy to use as text.
  The Archive's terms page did not load for a script, so the scan was not used.
- Gutenberg #177 stays, flagged `edition_stated: false`. The 1877 scan could
  settle which edition #177 follows, once someone reads the Internet Archive's
  terms in a browser.

**Whitman's early text now comes from the Whitman Archive** (`ppp.00271`, the 1855
first edition, CC BY 4.0), in place of Wikisource. Both Whitman sides now share one
transcription project and one set of conventions. The Wikisource text became the
second transcription (section 6).

**Wikiquote was cleared for the fame rule.** Seven pages were fetched at fixed
revisions and are used only for matching.

## 2. The aligner

`src/align.py` and `src/candidates.py` align each work in four steps:

1. **Anchors.** Each block (a paragraph or a stanza) is matched with its most
   similar block in the other edition. Pairs that are each other's best match
   with a similarity of 0.6 or more are anchors.
2. **Windows.** The longest run of anchors that keeps the same order in both
   editions cuts the work into windows. For Whitman, whose poems were reordered,
   this is done separately within each early poem and the late poem it became.
3. **Units.** Inside a window the words are aligned. A unit ends where a paragraph
   or stanza boundary falls on the alignment path in both editions at once. Where
   an edition joined or split paragraphs, the boundaries don't meet, so the unit
   takes every block involved.
4. **Passages.** In prose, each unit is a passage. In verse, units are grouped
   until both sides reach 40 words.

| Work | Blocks early / late | Anchors | Units | Merging or splitting | Early only | Late only |
|---|---|---|---|---|---|---|
| *Frankenstein* | 808 / 803 | 690 | 740 | 28 | 3 | 5 |
| "Ancient Mariner" | 151 / 149 | 126 | 139 | 10 | 4 | 1 |
| *Leaves of Grass* | 644 / 2,072 | 559 | 584 | 48 | 11 | 4 |
| *The American* | 2,684 / 2,581 | 1,946 | 2,270 | 249 | 1 | 1 |

All twelve 1855 poems found their late poem. One of them, "Great are the myths",
kept only two lines in 1891-92, so it yields almost nothing. The New York Edition's
habit of running dialogue into the preceding paragraph accounts for most of
James's 249 merging units.

Four fixes came out of reading the alignment:

- When an inserted phrase starts with the same word as the next paragraph,
  difflib could place the insertion so that a paragraph boundary disappeared. The
  insertion is now slid onto the boundary when that is an equally good alignment.
- When two blocks tied as best match, the choice depended on Python's hash
  order, so one candidate in 3,399 changed between runs. Ties now go to the lower
  block number, and the outputs are identical under any hash seed.
- Wikisource's New York Edition pages begin with a stray chapter number ("V").
  It is now read as a heading.
- The 1831 Gutenberg text carries footnote marks and notes ("[2]"). They are now
  dropped as one-sided matter.

## 3. Normalization and levelling

**New normalization rules:**

- Spaced dot runs (". . . .") are closed up ("....").
- In the Whitman Archive files, a word broken at a printed line end with no markup
  ("explo-sion", "faith ful") is joined by a rule based on the file's own
  vocabulary.
- In both "Ancient Mariner" texts, quotation marks are dropped from the text shown
  to models (house-style rule `quotation_marks`). The 1798 printing repeats an
  opening quotation mark at the head of every line of a speech; the 1834 text, as
  printed in 1912, uses single marks.

**Spelling table.** Code proposed 1,068 spelling pairs from the aligned passages,
and each one was decided by hand:

| Work | Confirmed | Rejected |
|---|---|---|
| *Frankenstein* | 101 | 21 |
| "Ancient Mariner" | 113 | 9 |
| *Leaves of Grass* | 444 | 42 |
| *The American* | 191 | 147 |

Most rejections are different words or different word forms. Contractions are
also rejected: James's "you have" becoming "you've" is a change of wording, not
of spelling. Pairs that point both ways within one work ("to-morrow" and
"tomorrow") are rejected too.

**Levelling** changes an early word only where it lines up with the late word
spelled the other way. Applying a pair everywhere added differences instead of
removing them, because Whitman's 1891-92 text prints both "called" and "call'd".
In the sample, the levelled early text differs from the plain text in 124 of 261
pairs, including 33 of the 36 Coleridge pairs.

## 4. Eligibility

| Work | Candidates | Eligible | Sampled | Main reasons for exclusion |
|---|---|---|---|---|
| *Frankenstein* | 732 | 84 | 75 | Fewer than 3 words changed once spelling is levelled (395); length (243) |
| "Ancient Mariner" | 70 | 36 | 36 | Fewer than 3 words changed once spelling is levelled (30) |
| *Leaves of Grass* | 329 | 185 | 75 | Fewer than 3 words changed once spelling is levelled (121); known slip (7) |
| *The American* | 2,268 | 527 | 75 | Length (1,685); known slip (18) |

Seed 20261122, cap 75 per author. All 36 eligible Coleridge pairs are in the
sample. The 20 pilot pairs are kept apart in `data/pairs/pilot.jsonl`; the draw
selected 5 of the same passages.

## 5. The sample

| | Shelley | Coleridge | Whitman | James | All |
|---|---|---|---|---|---|
| Pairs | 75 | 36 | 75 | 75 | 261 |
| Substitution | 71 | 36 | 70 | 74 | 251 |
| Expansion | 17 | 5 | 6 | 19 | 47 |
| Cut | 7 | 2 | 19 | 1 | 29 |
| Reordering | 1 | 0 | 0 | 3 | 4 |
| Famous / moderate / obscure | 9 / 66 / 0 | 21 / 15 / 0 | 36 / 39 / 0 | 0 / 0 / 75 | 66 / 120 / 75 |
| Edition stated on both sides | 75 | 36 | 75 | 0 | 186 |

Versions run from 40 to 197 words. Mean length is 118 words for Shelley, 59 for
Coleridge, 79 for Whitman and 91 for James.

**Change types are set by rule** (`src/changes.py`):

- substitution: some words were replaced;
- cut or expansion: the passage lost or gained at least 4 words, and at least 8%
  of its length, on balance;
- reordering: a run of three removed words reappears elsewhere.

The thresholds were set on the 20 hand labels of milestone 1. The rule agrees with
them on 19 of 20 pairs for cut, expansion and substitution. That figure is
in-sample. 182 of the 261 pairs are substitution only.

**Fame is set by rule**, and the rule does not do what it was meant to:

- A passage is "famous" if eight words in a row appear on the Wikiquote page for
  its work or author. That gives 66 famous pairs, matched mostly on the *Leaves of
  Grass* page (36 pairs) and the Rime page (21).
- "Moderate" against "obscure" depends only on whether the work has its own page
  or section. *The American* has neither, so all 75 James pairs are obscure, and
  none of the other works can have an obscure pair. The tier is a stand-in for the
  work.

## 6. Checks

**Hand check.** 28 pairs, 10.7% of the sample, were drawn at random (seed
`hand-check:20261122`) and read against the raw file lines. For each, the blocks
before and after the passage were compared to confirm that the boundaries match.
All 28 passed, and none was removed.

**Scan check.** The 8 James late sides in the hand check were read against the
New York Edition scans (13 pages) and matched word for word. The house-style rule
joins "did n't" on purpose, and italics are not kept.

**Second transcription.** Every Whitman pair is checked both ways
(`src/transcheck.py`, `data/pairs/transcription_check.json`):

- **1855:** the Archive's text against Wikisource's, in all 12 poems. There are 35
  word disagreements in about 30,000 words. Nearly all are OCR slips on the
  Wikisource side ("cast" for east, "car" for ear, "1s" for is).
- **1891-92:** the Archive's text against Gutenberg #1322, in 360 poems, including
  the 12 used. In those 12 poems the disagreements are almost all errors in #1322.
  #1322 also has two lines ("Thruster holding me tight") that the Archive's
  1891-92 text does not. That is more evidence that #1322 is not a clean 1891-92
  text.
- Two scan pages of the 1855 edition were read. They confirm the Archive's "I must
  have passed that way". On page 49, however, the scan reads "And the night is for
  you", where the Archive has "And the day and night are for you". The Archive
  transcribed a different copy (Iowa), and copies of 1855 are known to differ, so
  this may be a press variant.

**Known slips.** 24 slips and unresolved readings are listed in
`data/transcription_slips.tsv`:

| Source | Slips | Unresolved |
|---|---|---|
| New York Edition (Wikisource, validated) | 18 | 0 |
| Whitman Archive 1855 | 2 | 2 |
| Whitman Archive 1891-92 | 1 | 2 |

Examples from the New York Edition are "Pare Monceau", "hap pened", "Don't you're
member", and dashes typed as hyphens. Any passage that contains one is ineligible:
7 Whitman and 18 James candidates were excluded this way.

**Coverage.** `transcription_checked` is true for all 75 Whitman pairs and for no
other pair. Of the James pairs, 8 have the late side checked against the scan, and
no early side can be checked. Frankenstein and Coleridge have no second witness in
the project yet.

## 7. Surface cues on the sample

From `python3 -I src/surface.py` and `--levelled`. Per-pair values are in
`results/surface_cues.csv` and `results/surface_cues_levelled.csv`.

| Author | Best single cue, `text` | Best single cue, `text_levelled` |
|---|---|---|
| Shelley | later has more words, 64% | the same, 64% |
| Coleridge | later has fewer elided "-'d", 89% | later has more characters, 86% |
| Whitman | later has more commas, 91% | the same, 91% |
| James | later has more contractions, 75% | the same, 75% |

A rule chosen on three authors and tested on the fourth averages 39% on `text`
and 38% on `text_levelled`, below chance, because the cues point opposite ways for
different authors. Always picking the longer version scores 52%.

Whitman's four-dot pauses are gone from the later version in 61 of the 75 pairs.
That punctuation is Whitman's own, so it is kept.

Among all eligible candidates, the later version is longer in:

| Work | Later longer | Later shorter |
|---|---|---|
| *Frankenstein* | 50% | 27% |
| "Ancient Mariner" | 42% | 19% |
| *The American* | 56% | 37% |
| *Leaves of Grass* | 26% | 64% |

**What this means for scoring.** The per-author baselines will be high: about 90%
for Whitman and Coleridge. A model can beat chance there by dating the
punctuation or by recognizing the author. The spec's rule that a model result only
counts if it beats the best per-author baseline matters most for these two authors.

## 8. Proposed changes before milestone 3

The owner settled these on 2026-11-22 (`docs/decisions.md`). Fame becomes famous
against not famous (1). Punctuation is not levelled, and each author's baseline is
reported beside the score (2, the first option). The Variorum check and a bounded
Rime search go ahead (3). The Internet Archive's terms are read first, then #177 is
compared with the 1877 scan if they allow it (4). The note on the 1855 copies is
already in the spec (5).

1. **Replace the moderate and obscure tiers.** Either rank fame within each work
   (by the number of Wikiquote runs matched, say) or report only famous against
   not famous, next to the recognition probe.
2. **Consider a third text variant with punctuation levelled**, or report Whitman
   and Coleridge with the warning that their baselines are near 90%. As things
   stand, Whitman T1 is close to a punctuation test.
3. **Extend the transcription check:** the Frankenstein Variorum as a second
   transcription of both Shelley texts (agreement figures only), and a second
   transcription of the 1798 *Lyrical Ballads*.
4. **Settle James's early edition:** compare #177 with the 1877 Osgood scan once
   the Internet Archive's terms have been read in a browser.
5. **Note the 1855 press variant** in the spec. The Whitman Archive and Wikisource
   transcribed different copies.

## 9. Cost

No benchmark model was called, so there is no run log entry. Two research
subagents did the source tasks. The downloads were one Whitman Archive file and
seven Wikiquote pages; 16 scan page images were viewed for checking and not kept.

## 10. Checks after the owner's decisions, 2026-11-22

The owner chose fame as famous or not famous, punctuation left as printed, and three
checks before milestone 3. All three were done the same day.

**Gutenberg #177 is not the 1877 first edition.**

- The Internet Archive's terms were read in a browser. They allow research use, so
  the OCR of the 1877 Osgood scan was fetched (with the owner's approval) and
  compared with #177 at every sampled James passage (`src/editioncheck.py`).
- Agreement is 97.6% word for word, and every disagreement was read. Most are OCR
  noise and running heads.
- One passage has two readings that 1877 lacks and the New York Edition has: "His
  scant ill-made coat", where 1877 has "little", and "even though", where 1877 has
  "though". So #177 probably follows a revised printing of 1879 or 1883, which
  cannot be named without scans of those.
- Two other spots are slips in #177, because 1877 and 1907 agree against it: "and
  begun to unpin", and "Bellegarde's adversary was not shot" (both editions: "no
  shot"). A third, "conversations", is unresolved.
- `edition_stated` stays false, and the edition text now says what was found.

**Frankenstein against the Frankenstein Variorum.**

- 766 of 808 paragraphs of 1818 and 782 of 803 of 1831 were compared. There are
  28 and 18 word disagreements in all.
- Eight fall inside sampled passages. None can be settled without a scan, so they
  are listed as unresolved.
- Only figures and our own words are written out, never the Variorum's readings,
  and a test checks that.

**The 1798 Rime against Wikisource.** Wikisource's scan-backed transcription is
validated on every page.

- Over the whole poem, Wikisource and Gutenberg #9622 disagree in three words. The
  1798 scan confirms #9622's "wither'd" and "dawn'd", so the validated Wikisource
  text is wrong at both.
- At the third, #9622 takes the reading of the 1798 printed errata.
- No second transcription of the 1834 text exists on Wikisource or Gutenberg.

**Effect on the sample.**

- The 11 sampled passages with a slip or unresolved reading (3 James, 8 Shelley)
  became ineligible. The sampler now keeps a drawn order, so each was replaced by
  the next in that order and the rest of the sample did not move. The 11
  replacements were read the same way, and they show no word disagreements.
- One hand-checked pair left with them, so the hand check covers 27 of 261 pairs
  (10.3%), all passed.
- Eligible candidates are now 821: 76, 36, 185 and 524.
- The surface cues barely moved. The best single cue per author still reaches 63%
  for Shelley, 89% for Coleridge, 91% for Whitman and 75% for James; a rule from the
  other authors averages 39%.

**Transcription coverage now:**

| | Early sides | Late sides | Both |
|---|---|---|---|
| Shelley | 74 | 75 | 74 |
| Coleridge | 36 | 0 | 0 |
| Whitman | 75 | 75 | 75 |
| James | 75 | 7 | 7 |
| All | 260 | 157 | 156 of 261 |

Coleridge's 1834 sides and 68 of James's New York Edition sides are what remains
unchecked. The New York Edition sides could be read against the Wikisource scans
page by page, at about 1.5 pages per passage.
