# Milestone 1 report

Date: 2026-11-14.

Milestone 1 is done. Four of the five candidate authors yielded a usable pair of
texts, two of them with a caveat about edition. There are 20 hand-checked pairs in
`data/pairs/pairs.jsonl`, five from each author, ten prose and ten poetry. No model
was run. The main finding is that surface cues are weak across authors and strong
within one, so the spec's baseline has to be computed per author.

## 1. Sources

| Author and work | Early text | Late text | Outcome |
|---|---|---|---|
| Shelley, *Frankenstein* | 1818, Gutenberg #41445 | 1831, Gutenberg #42324 | Used. Both files state their edition |
| Coleridge, "Ancient Mariner" | 1798 *Lyrical Ballads*, Gutenberg #9622 | 1834 text in the 1912 Oxford edition, Gutenberg #29091 | Used. Both files state their edition |
| Whitman, *Leaves of Grass* | 1855, Wikisource, from a scan | Gutenberg #1322 | Used, with a caveat. The late file names no edition. It contains the 1891 annex, so it follows the 1891-92 arrangement or a reprint |
| James, *The American* | Gutenberg #177 | New York Edition 1907, Wikisource, from a scan, validated | Used, with a caveat. The early file names no edition. It is dated 1877 and is clearly the earlier text, but which printing is unknown |
| Wordsworth, *The Prelude* | none cleared | 1850, Gutenberg #12383 | Dropped. The 1805 text is online only as raw OCR with no rights statement, or reprinted by permission |

Also dropped: the Whitman Archive (a bot check blocked every request, so its licence
could not be read; the check was not worked around); Gutenberg #84, #151 and #23979
(no edition stated); James's other works (no New York Edition transcription, or no
early text). Details and terms are in `data/sources.md`.

## 2. The 20 pairs

| | Shelley | Coleridge | Whitman | James | All |
|---|---|---|---|---|---|
| Genre | prose | poetry | poetry | prose | 10 and 10 |
| Substitution | 5 | 5 | 4 | 5 | 19 |
| Cut | 2 | 2 | 3 | 0 | 7 |
| Expansion | 2 | 2 | 0 | 1 | 5 |
| Reordering | 0 | 0 | 1 | 0 | 1 |
| Famous / moderate / obscure | 1 / 3 / 1 | 3 / 2 / 0 | 2 / 2 / 1 | 0 / 1 / 4 | 6 / 8 / 6 |

Most pairs carry more than one change type; eight are substitution only. Versions
run from 42 to 172 words, with a mean of 99 on each side. Every pair was read against
the lines of the raw file it came from and matched.

The pairs were picked by hand from the aligner's candidates, to spread change types
and fame. They are not a random sample.

## 3. Surface cues

Numbers come from `python3 -I src/surface.py`; per-pair values are in
`results/surface_cues.csv`. With 20 pairs these describe the selection.

**The transcription itself was the strongest cue.** The two files of a pair come from
different transcribers. Before normalization, curly quotation marks appear in only
one version in 17 of 20 pairs. Normalization removes this.

**No single cue works across authors.** After normalization the best one-feature rule
gets 65% on the 20 pairs. Chosen on three authors and tested on the fourth, such
rules average 38%, below chance, because the cues point opposite ways for different
authors.

**Within one author the cues are strong.**

| Author | What marks the later version | In the 5 pairs |
|---|---|---|
| Coleridge | Fewer elided past tenses ("kill'd" becomes "killed") | 5 of 5 |
| Coleridge | Archaic spelling gone ("ancyent", "cauld", "Ne") | 4 of 5 |
| Whitman | More elided past tenses ("looked" becomes "look'd"), the opposite of Coleridge | 4 of 5 |
| Whitman | More commas; the four-dot pauses of 1855 are gone | 5 of 5; 3 of 3 where present |
| Whitman | Fewer words | 5 of 5 |
| James | Fewer commas | 4 of 5 |
| James | British spelling ("honours", "apologise") | 3 of 5 |
| James | Dialogue run into the preceding paragraph | 3 of 5 |
| Shelley | More semicolons and colons | 3 of 5, the weakest |

**Length depends on the author.** Among all aligned candidates of 40 to 200 words:

| Work | Candidates | Later version longer | Shorter |
|---|---|---|---|
| *Frankenstein* | 43 | 74% | 23% |
| *The American* | 483 | 67% | 27% |
| *Leaves of Grass* | 95 | 18% | 63% |
| "Ancient Mariner", by stanza | 81 | 16% | 16% |

On the 20 chosen pairs, always picking the longer version scores 42%.

What this means for the benchmark: a model that can tell which author or period it
is reading can apply that author's cue. Recognizing Coleridge and knowing that old
spelling is early is enough for T1 on Coleridge. That is dating a text, not judging a
revision.

Not measured yet: spelling as a general feature, and memorization.

## 4. Proposed changes to the spec before milestone 2

Items 1 to 10 were applied to `docs/spec.md` on 2026-11-14, and so were the four
suggestions from the prior-art check listed after them. The owner confirmed the
rules chosen for items 2, 5 and 6 and chose to keep the two unstated sources,
flagged, while looking for replacements.

1. **Compute baselines per author.** "Beats the best surface baseline" should mean the
   best baseline for that author, and results should be reported per author before
   any pooled number.
2. **Decide what to do with authorial spelling.** The spec normalizes differences that
   come from editors and printers. Coleridge's archaic spelling is his own, and so is
   its removal, yet it makes T1 trivial. Proposal: run T1 twice, once on the text as
   printed and once with spelling-only differences levelled, and report both.
3. **Let a passage merge or split blocks.** The New York Edition runs dialogue into the
   preceding paragraph (52 of 2,684 early paragraphs), and Whitman re-divided stanzas.
   Aligning one block to one block mislabels these as expansions or cuts.
4. **Record whether the edition is stated.** Add a field for it, and either replace
   the two unstated sources (Gutenberg #1322 and #177) or report results with and
   without them.
5. **Sample at random within strata.** Milestone 2 should draw pairs by rule, with a
   cap per author. *The American* alone offers about 480 candidates against 43 for
   *Frankenstein*.
6. **Define fame by rule.** The labels here are one reader's judgment.
7. **Add a transcription check.** Three visible transcription slips were found while
   choosing pairs and those passages were left out. Reading a pair against its raw
   file cannot catch a transcriber's error. Spot-check a sample against scan images.
8. **Drop Wordsworth or reframe the claim.** No 1805 text clears, and neither text of
   *The Prelude* was published by the author.
9. **Say what happens to authorial additions with no counterpart.** Coleridge's
   marginal gloss was left out of the late passages; the spec should state the rule.
10. **Document the extra fields** added to each record: `text_original`, `raw_sha256`,
    `section`, `raw_lines` or `scan_pages`, `similarity`, `tokens_changed`, `note`.

From the prior-art check (`docs/prior-art.md`): add a trained n-gram baseline with one
author held out; treat dating as a named confound; compare T2 with published results
on edit preference; check the Frankenstein Variorum's terms before building that
alignment from scratch.

## 5. Cost

No benchmark model was called, so there is no run log entry. The source check and the
prior-art check used 42 web searches and 13 research subagents.

## Update, 2026-11-21

Whitman's late text now comes from the Walt Whitman Archive's 1891-92 edition, which
states its edition, in place of Gutenberg #1322. The five Whitman pairs were
re-extracted and re-checked. Their text is the same word for word after
normalization, so tables 1 and 2 of section 3 are unchanged. The quotation-mark count
changed: curly marks now appear in only one version in 15 of 20 pairs, not 17,
because the Archive's file uses straight marks throughout. Only James's early text
(Gutenberg #177) still has an unstated edition.

## Update, 2026-11-22

The 20 pairs of this milestone are now in `data/pairs/pilot.jsonl`; `pairs.jsonl` holds
the random sample of milestone 2. The numbers in section 3 are reproduced by
`python3 -I src/surface.py --pairs data/pairs/pilot.jsonl`, which writes
`results/surface_cues_pilot.csv`. The pilot is built by `src/extract.py` as before,
with milestone 1's normalization, so the milestone 2 rule that drops the "Ancient
Mariner" quotation marks does not apply to it. The milestone 2 draw selected 5 of
the same passages.
