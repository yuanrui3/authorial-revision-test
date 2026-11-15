# Prior-art check

Date: 2026-11-14. Done after the source check for milestone 1 and before any text was
downloaded.

**Question.** Does existing work already do what this benchmark does: use an author's
own published revision of a literary passage as ground truth, and ask a language model
(1) which version is the later one and (2) which it prefers?

**Short answer.** Nothing found does this. Each ingredient exists separately, in other
domains or with a different ground truth. The verdict is at the end.

## How the search was run

- 37 web-search queries in four batches, listed in the appendix. They used the
  vocabulary of five fields: NLP (text revision, version distinction, edit direction,
  LLM-as-judge), textual scholarship (authorial variants, collation, variorum, final
  intention), genetic criticism (drafts, manuscript genesis), stylometry
  (stylochronometry, dating versions), and experimental aesthetics (original against
  altered version). One query was in Chinese. Several named the candidate authors and
  works directly.
- Six papers were then read from their full text. The five closest are below; the
  sixth is listed after them.
- Everything else in this note is known only from a search result and is marked so.

## The five closest matches

### 1. Version distinction on wikiHow and Wikipedia edits

Bhat, Anthonio and Roth, "Towards Modeling Revision Requirements in wikiHow
Instructions", EMNLP 2020 ([ACL Anthology](https://aclanthology.org/2020.emnlp-main.675/)),
building on Anthonio et al., wikiHowToImprove, LREC 2020. Read: full paper text.
Older than the three-year window, but it is the direct ancestor of task T1.

| | |
|---|---|
| Measures | Whether a model can tell the older from the newer version of a sentence, trained as pairwise ranking |
| Ground truth | Order in the site's revision history. The edits are by the user community, not the original writer. The paper assumes edits are improvements |
| Data | 2.7 million wikiHow sentences with revision histories; 23 million English Wikipedia atomic edits. Sentences over 50 tokens and typo-only edits removed |
| Result | BERT 73.8% on wikiHow and 65.9% on Wikipedia. A Naive Bayes model on word n-grams gets 58.0% and 51.8% |
| Differs from this project | Instructional and encyclopedic sentences; edits by other people; supervised models trained on millions of pairs; no zero-shot LLM; no preference question; no literary text, so no memorization problem |

What to take from it: revision direction can be partly learned from shallow features
when there is training data. A hand-built surface classifier is therefore not a
strong enough baseline on its own (see "Suggested adjustments").

### 2. Edits as preference labels for writing quality

Chakrabarty, Laban and Wu, "AI-Slop to AI-Polish? Aligning Language Models through
Edit-Based Writing Rewards and Test-time Computation", 2025
([arXiv 2504.07532](https://arxiv.org/abs/2504.07532)), which uses the LAMP corpus
([arXiv 2409.14509](https://arxiv.org/abs/2409.14509)). Read: sections 1 to 8 in
full; the dataset appendix only as a summary.

| | |
|---|---|
| Measures | Which of two responses to a writing instruction has higher writing quality |
| Ground truth | In the LAMP subset (1,206 pairs): an AI-generated paragraph against the same paragraph edited by writers with MFA training, with the edited one taken as better. Other subsets use expert or crowd preferences |
| Data | 4,729 judgments from five datasets; 200 to 3,000 words; fiction, non-fiction, marketing; new text |
| Result | Zero-shot LLM judges sit near or below 50% (GPT-4o 40.9%, o3 64.3%). A trained reward model reaches 74.3% |
| Differs from this project | The editor is a third party and the original is machine text. The question is "better", never "later". No published editions. No length control |

What to take from it: the closest precedent for treating a human edit as a preference
label. Its result that untrained judges often side with the unedited text is the
natural comparison for T2.

### 3. LitBench

Fein, Russo, Xiang, Jolly, Rafailov and Haber, "LitBench: A Benchmark and Dataset
for Reliable Evaluation of Creative Writing", 2025
([arXiv 2507.00769](https://arxiv.org/abs/2507.00769)). Read: full text.

| | |
|---|---|
| Measures | Which of two short stories people prefer |
| Ground truth | Reddit upvotes on r/WritingPrompts |
| Data | 2,480 test pairs over 3,543 stories, about 550 words each, posted after January 2023; 43,827 training pairs |
| Result | Best zero-shot judge 73.1% (Claude 3.7 Sonnet); trained reward models about 78% |
| Controls | Length rebalanced (before that, the preferred story was the longer one 65% of the time); both orders averaged; test stories post-date model training |
| Differs from this project | Two different stories, not two versions of one passage; ground truth is a crowd vote; amateur contemporary fiction |

What to take from it: the authors list the weakness of upvotes as ground truth among
their limitations. An author's own choice is a different kind of label, which is this
project's point. Their length and order controls match the ones in the spec.

### 4. Canonical passages against degraded versions

Moëll, "What is Good? Extracting and Testing Implicit Theories of Literary Quality
from LLM Reasoning Traces", 2026
([arXiv 2607.20425](https://arxiv.org/abs/2607.20425)). Read: in full to section
4.4; later sections only as a summary.

| | |
|---|---|
| Measures | What a reasoning model treats as literary quality. One study scores five canonical passages against versions the researcher degraded one dimension at a time |
| Ground truth | Researcher-assigned quality tiers by source type; and the assumption that an original outscores its degraded versions |
| Data | 30 excerpts, 5 passages with 6 alterations each, 5 pastiches. One main model |
| Result | 80% tier accuracy. Damage to structure and voice costs more than simpler vocabulary. The model named the source in 6 of 30 cases, and canonical originals outscored pastiches |
| Differs from this project | The second version is made by the researcher and made to be worse. No authorial revision, no direction task, very small, modern texts |

What to take from it: the nearest design to "one literary passage, two versions". It
shows source recognition leaking into quality scores, which supports the recognition
probe and fame tiers in the spec.

### 5. Aligned editions of the same novels

Amalvy, Labatut, Bost and Huang, "Overcoming Copyright Barriers in Corpus
Distribution Through Non-Reversible Hashing", 2026
([arXiv 2604.23412](https://arxiv.org/abs/2604.23412)). Read: main text in full;
later appendices as a summary.

| | |
|---|---|
| Measures | Token alignment error when annotations are carried from one edition of a novel to another |
| Ground truth | None in this project's sense |
| Data | *Frankenstein* 1818, 1823 and 1831 from the Frankenstein Variorum's data files; *Moby-Dick*; *Pride and Prejudice* 1813, 1817 and 1894 |
| Result | 0.2% to 1.3% misaligned tokens for close editions, more for the 1831 *Frankenstein* |
| Differs from this project | No judgment task; no LLM is evaluated; code is released, not an aligned corpus |

What to take from it: the closest match on data. Chapter-by-chapter `difflib`
alignment works for close editions and degrades on the 1831 *Frankenstein*, whose
first chapter was expanded and split. Milestone 2 should expect that. The
Frankenstein Variorum is an existing scholarly collation of the same two editions and
is worth a terms check as an alternative source.

## Also read in full

Xia, Peng and others, "StoryAlign: Evaluating and Training Reward Models for Story
Generation", 2026 ([arXiv 2605.04831](https://arxiv.org/abs/2605.04831)). A model must
rank the chosen story above three rejected ones. The chosen story is picked by LLM
vote with human checks, or is the human-written one. No versions of one text, no
authorial revision. Less close than the five above.

## Nearby work seen only in search results

Not read; listed so the methods note can follow them up.

| Work | Relevance |
|---|---|
| Haverals and Martin, "Everyone prefers human writers, including AI", 2025 ([arXiv 2510.08831](https://arxiv.org/abs/2510.08831)) | Authorship labels shift literary style ratings by people and by 13 models. Supports keeping author and edition out of prompts; relevant to T3 |
| Panickssery et al., "LLM Evaluators Recognize and Favor Their Own Generations", 2024 ([arXiv 2404.13076](https://arxiv.org/abs/2404.13076)); a 2026 preprint finding self-preference weak in verifiable revision ([arXiv 2606.20093](https://arxiv.org/abs/2606.20093)) | The self-preference question behind T3 |
| "Evaluator Disagreement in AI-Assisted Manuscript Revision", NeurIPS 2026; "Supervisory Control Theory for LLM Revision" (ACM) | Scientific manuscripts. The authors' actual next version is the reference, and LLM judges rank methods almost opposite to closeness to it. The nearest use of an author's own revision as a reference, outside literature |
| IteraTeR, NewsEdits, CASIMIR, EarlySciRev | Revision corpora for Wikipedia, news and scientific papers |
| Forsyth, "Stylochronometry with Substrings, or: A Poet Young and Old", 1999 | Markers of early and late Yeats; one summary says they were applied to poems Yeats revised decades later. The oldest precedent found for reading revision direction from style |
| A Brigham Young University thesis comparing the 1805 and 1850 *Prelude* by topic modelling | Computational comparison of one of the spec's candidate pairs; no model judgment |
| Rdgai ([arXiv 2511.13801](https://arxiv.org/abs/2511.13801)) | An LLM classifies the type of change between manuscript readings. Relevant to the substance filter |
| "Temporal Text Classification with Large Language Models", 2026 ([arXiv 2603.11295](https://arxiv.org/abs/2603.11295)) | LLMs date historical texts well. A model could solve T1 by dating spelling, with no judgment of revision |
| LiteraryTaste, WritingPreferenceBench, CrEval, the TTCW tests | Human-preference benchmarks for creative writing |
| Aesthetic-sensitivity tests in psychology | A viewer chooses between an artwork and an altered copy, and the artist's version is the keyed answer. The same logic as this benchmark. No version for language models or literature was found |

## What exists and what does not

| Ingredient | Exists? | Where |
|---|---|---|
| "Which version is later" as a task | Yes | wikiHow and Wikipedia edits, supervised models, 2020 |
| A human edit used as a preference label | Yes | Expert edits of machine text (LAMP, WQRM) |
| Pairwise literary judgment with a ground truth | Yes | Crowd votes (LitBench), LLM and human ranking (StoryAlign) |
| One literary passage in an original and an altered form | Yes | Researcher-made degradations (Moëll) |
| Aligned early and late editions of a literary work | Yes | Frankenstein Variorum, novelshare; as data, with no judgment task |
| An author's own published revision as ground truth for a model's judgment | **Not found** | |
| Revision direction on literary text, asked of LLMs zero-shot | **Not found** | |
| Model preference between an author's early and late text | **Not found** | |
| The author's revision against a model-written revision (T3) | **Not found** | |

## Limits of this check

- It rests on one web search tool with a US index. Paywalled humanities journals,
  conference posters, theses and non-English work are thinly covered. One Chinese
  query is not a search of Chinese-language scholarship.
- Work in progress, private benchmarks and unindexed blog posts would not show up.
- Of the five closest papers, two were partly read through a summary, as marked.
- The table of nearby work is from search results and may misdescribe a paper.

A direct precedent, if one exists, is most likely in a digital-humanities venue or a
blog post. Three batches of queries aimed at those turned up nothing, which makes one
less likely but does not rule it out.

## Verdict: clear to proceed

No paper, preprint, dataset, leaderboard or blog post was found that uses authors'
own revisions of literary texts as ground truth for model judgment, in either the
direction form or the preference form. The closest work shares one ingredient each
and differs on the one that defines this project: whose choice the label records.
The angle in the spec stands as written.

This verdict was reached without weighing the work already done. That work is a
source check and nothing else, so little would have been lost either way.

What would change the verdict: a benchmark or study that pairs early and revised
texts by the same literary author and scores models on them. If one turns up, compare
its sources and controls with this project's before continuing.

### Suggested adjustments

These come out of the reading. None changes the angle. They go into the milestone 1
report as proposed spec changes and are not applied to the spec here.

1. **Add a trained surface baseline.** Shallow n-gram models reach 58% on wikiHow
   version distinction and BERT reaches 74%. A leave-one-author-out n-gram classifier
   costs nothing to run and is a fairer bar than hand-picked surface features alone.
2. **Treat dating as a confound.** Models date historical text well. Where the two
   editions are decades apart and spelling was modernized in between, a model can
   answer T1 by dating. Report T1 with and without normalized spelling.
3. **Compare T2 with the edit-preference results.** Untrained judges often preferred
   the unedited text in WQRM. Report whether the same holds for authors' revisions.
4. **Check the Frankenstein Variorum's terms** before building the 1818 to 1831
   alignment from scratch in milestone 2.

### To cite in the methods note

Bhat, Anthonio and Roth 2020 with Anthonio et al. 2020 for the task; Chakrabarty,
Laban and Wu 2025 for edits as preference labels; Fein et al. 2025 for pairwise
literary judgment and its ground-truth problem; Moëll 2026 for recognition as a
confound; Amalvy et al. 2026 and the Frankenstein Variorum for aligned editions.

## Appendix: queries

NLP and evaluation vocabulary:

1. benchmark language models identify author's own revised version of literary passage early edition versus later edition
2. authorial revisions as ground truth evaluating LLM literary judgment aesthetic preference original versus revised text
3. predict revision direction which version is the later draft language model text revision order prediction paper
4. LLM literary taste benchmark pairwise comparison human expert agreement creative writing quality 2025
5. LLM prefers its own rewrite over human author's original text self-preference bias literary editing experiment
6. can LLMs tell a first draft from the published final version fiction editing "before and after" evaluation
7. revision quality prediction "better than the original" human edits pairwise arXivEdits NewsEdits IteraTeR version order task
8. "version distinction" OR "revision detection" original versus revised sentence classification wikiHow Wikipedia edits LLM zero-shot which is the revised version
9. do LLM judges agree with professional editors human edited versus unedited text pairwise accuracy editor improvements benchmark fiction prose
10. LLM writing quality judgment benchmark "expert" "published" versus "rejected" OR "draft" literary magazine human preference ground truth 2026
11. "literary revision" OR "revision of literary texts" OR "writers' revisions" large language models evaluate OR benchmark OR detect arXiv 2025 2026
12. LLM evaluation "first draft" "final draft" human writers drafts dataset fiction OR essay which is the revised version accuracy humans vs models
13. "which is the earlier version" OR "which version is older" OR "which text was written first" language model prompt two versions literary text temporal order experiment
14. LLM judges rate author's actual revision lower than LLM rewrite "author revision" ground truth judge prefers more extensive revision bias study
15. LLM memorization canonical text variant readings prefers familiar version Shakespeare quarto folio OR "first edition" OR "revised edition" language model bias toward canonical wording

Textual scholarship and genetic criticism:

16. computational genetic criticism large language models writers' drafts manuscript variants 2024 2025
17. textual variants authorial variants machine learning LLM predict author's final reading collation variorum
18. digital humanities LLM evaluation benchmark literary scholarship tasks textual criticism editions 2025
19. "final authorial intention" OR "author's final version" OR "revealed preference" author benchmark aesthetic judgment language models taste ground truth without human raters
20. LLM classify textual variants substantive versus accidental collation automatic variant classification scholarly edition large language model
21. Computational Humanities Research 2024 2025 paper authors revise novels later edition revision style change language models measure revisions editions

Stylometry:

22. stylometry chronological ordering of drafts dating versions of a literary work earlier or later version classification
23. stylochronometry revised poems Yeats young old style markers revision "revised version" classifier Forsyth; Henry James revision style Hoover New York Edition stylometry early late

Experimental aesthetics:

24. poetry judgment test original stanza versus altered version aesthetic sensitivity large language models "Abbott-Trabue" OR "Meier Art Judgment" OR "aesthetic sensitivity test" LLM

Named authors, works and data:

25. Henry James New York Edition revisions OR "Leaves of Grass" editions OR "Frankenstein" 1818 1831 computational analysis language model revision
26. Wordsworth Prelude 1805 1850 OR Auden revisions OR Yeats revisions OR Whitman 1855 "language model" OR LLM OR GPT compare versions prefer
27. Emily Dickinson variant words OR Raymond Carver Gordon Lish edits OR "Trimalchio" Gatsby drafts language model choose which reading the author preferred
28. Darwin Origin of Species six editions variorum OR "Frankenstein Variorum" OR "collation" language model predict later edition revision direction classifier
29. dataset of poets' drafts and revisions poem revision history NLP dataset language model
30. aligned corpus multiple editions revised novels poems Project Gutenberg author revisions dataset NLP "editions" "revisions" literary style change
31. huggingface dataset literary revisions pairs early version late version author revised edition poems novels "revision" dataset card
32. LLM "authorial revision" OR "author's revisions" OR "authorial revisions" literary poetry fiction preference experiment GPT-4 Claude which version better

Blogs, leaderboards and other languages:

33. blog LLM "which version" did the author write original sentence vs edited classic prose test GPT Claude taste
34. asked ChatGPT OR Claude to compare two versions of a poem poet's revision earlier version later version which is better blog substack experiment
35. leaderboard LLM literary judgment taste eval "prose quality" OR "writing taste" pick the human author's sentence blind comparison benchmark github
36. Queneau "Exercises in Style" LLM study attribution bias human-made versus AI rewrite 13 models paper
37. 大语言模型 作家 修订 版本 初版 修订版 文学 评测 基准 判断 哪个版本 更好
