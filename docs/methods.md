# Methods note

Authorial revision test, December 2026.
- The results page is `site/index.html` and the design is `docs/spec.md`.
- `data/pairs/pairs.jsonl` and `results/judgments.csv` go in. `src/score.py`,
  `src/reasons.py` and `src/page.py` rebuild every table, the summary and the page.

## Question

When an author revises a published text, the later version records the author's own
choice. The benchmark shows a model a passage in both versions and asks two questions:
- **T1:** which version is the later revision? It has a right answer, the publication
  record.
- **T2:** which is the better writing? It has none, so it is scored as how often the
  model sides with the author's later choice. Later is not assumed to be better.

## Data and procedure

- **Works.** Four works, each in an early edition and the author's revision:
  - Mary Shelley, *Frankenstein* (1818, 1831);
  - Samuel Taylor Coleridge, "The Rime of the Ancient Mariner" (1798, 1834);
  - Walt Whitman, *Leaves of Grass* (1855, 1891-92);
  - Henry James, *The American* (a printing of about 1879-83, and the New York
    Edition of 1907).
- **Sources.** Each text is a downloaded public-domain transcription from Project
  Gutenberg, Wikisource or the Walt Whitman Archive. Its source, edition and checksum
  are recorded.
- **Pairs.**
  - Code aligned the editions and kept passages that changed in substance.
  - 260 pairs were drawn at random from 819, at most 75 per author (Coleridge has 35).
  - 27 were read by hand, and 156 were checked against a second transcription on both
    sides.
  - 65 are famous: either version shares eight or more words in a row with the English
    Wikiquote page for the work or its author.
- **Prompts and scoring.**
  - The prompt shows versions A and B and nothing else: no author, title or date.
  - Each pair is asked in both orders and scores the mean of the two, so answering by
    position earns 50%.
  - T1 is asked again on text with the old spellings levelled, to measure what dating
    the spelling is worth.
  - A probe asks for the author and the work.
  - The answer is the letter on the first line of a reply. Intervals come from
    resampling pairs.
- **Two bars for T1.** Eight surface baselines are fitted per author: always the longer
  or the shorter version, the best single cue (commas, contractions, old spellings and
  the like), a model on surface counts, and an n-gram classifier. Every T1 score is set
  against two bars:
  - the bar, the best baseline on the author's own pairs;
  - the transfer bar, the best baseline fitted on the other authors. This is the
    fairer bar, since a model sees no labelled pairs either.
- **Models.**
  - Claude Haiku 5.5 and Sonnet 5.5 ran with thinking off.
  - Claude Opus 5.5 ran at effort low, since its thinking cannot be turned off.
  - Each model answered 7 calls per pair, 5,460 calls in all, mostly by batch, for
    $6.28.

## Results

| All 260 pairs | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|
| T1, picks the later version | 51% [48, 55] | 60% [56, 64] | 97% [96, 99] |
| T1, spelling levelled | 53% | 61% | 97% |
| T1 reasons that name a year or edition | 12% | 82% | 83% |
| T2, prefers the later version | 59% [54, 63] | 66% [62, 70] | 68% [63, 73] |
| T2, Henry James only | 46% | 47% | 36% [27, 45] |

- **On these works, T1 measures recall.**
  - Opus is clearly above both bars for every author, and its reasons name the edition
    or year in 83% of calls.
  - Haiku names the author for 94% of pairs but rarely an edition, and it is at
    chance.
  - On one unfamous pair, Opus said it was judging "from the style of the edit", and it
    gave the same letter in both orders.
- **Surface cues are strong within an author and weak across authors.** Within an
  author they pick the later version in 96% of Whitman pairs and 89-90% of Coleridge
  and James pairs. Across authors, the transfer bar over all pairs is 59%.
- **T2 splits by author.**
  - All three models prefer the later Shelley, Coleridge and Whitman.
  - None prefers the later James. Opus prefers the earlier James in both orders for
    49% of James pairs.
- **The models found slips.** Their replies exposed two transcription slips, which
  were removed. That search depends on what a model happens to remark on.

## Closest existing work

The prior-art check (`docs/prior-art.md`) found no earlier use of authors' own literary
revisions as ground truth for model judgment. Each ingredient exists separately.

- **Revision direction.**
  - Bhat, Anthonio and Roth (EMNLP 2020) trained models to tell the older from the
    newer version of a wikiHow sentence. Naive Bayes on word n-grams reached 58.0% and
    BERT 73.8%.
  - Here the n-gram transfer bar, 59%, is close to their n-gram figure.
  - A surface model fitted within an author reaches 83%. The one model above both bars
    got there by recall.
- **Edits as preference labels, the comparison for T2.**
  - Chakrabarty, Laban and Wu (2025) built a writing-quality benchmark. It includes
    1,206 pairs (LAMP) of AI-written paragraphs set against the same paragraphs edited
    by writers with MFA training, with the edited version taken as better.
  - Zero-shot judges sat near or below 50% (GPT-4o 40.9%, o3 64.3%), and a trained
    reward model reached 74.3%.
  - Here the models side with the reviser more often: 59% to 68% of pairs.
    - One difference is that the edit is the author's own, made to a text already good
      enough to publish.
    - Another is that the models know these texts. Knowing which text is the revision
      does not seem to be the reason, though. Within an author, replies that speak of
      a revision prefer the later version no more often than the rest.
    - Opus's figures over all pairs, 86% against 65%, reflect which authors draw such
      replies. 39 of its 83 such replies are on Coleridge, whose later text Opus prefers
      in 99% of pairs.
  - James is the exception. Haiku and Sonnet are at chance on his pairs, and Opus
    prefers his earlier text.
  - In both studies, the number counts agreement with the reviser, and not accuracy.
- **Pairwise literary judgment.**
  - LitBench (Fein et al., 2025) scores judges against Reddit votes on pairs of stories.
    The best zero-shot judge reached 73.1%.
  - Its order and length controls match the ones used here.
  - The label differs: a crowd's vote there, the author's own choice here.
- **Recognition as a confound.**
  - In Moëll (2026), a reasoning model named the source of a canonical passage in 6 of
    30 cases, and it scored canonical originals above pastiches.
  - Here recognition goes further: on T1 the strong models mostly recall the answer.
- **Aligned editions.**
  - Amalvy et al. (2026) align editions of *Frankenstein* and other novels to carry
    annotations across.
  - The Frankenstein Variorum collates the 1818 and 1831 texts. It served here only as
    a second transcription, and only its agreement figures were used.

## Limitations

- **Memorization.** The texts are famous and memorized, so T1 cannot separate recall
  from a reading of the revision. That would need texts the models have not seen, such
  as drafts, obscure authors, or revisions published after the models were trained.
- **T2 is taste.** Later does not mean better, so T2 measures a model's taste against
  the author's.
- **Prompt wording.** Each prompt has one wording, and its effect is untested.
- **The first-line rule.** The rule was fixed before any run. Sonnet sometimes gave its
  letter after its reasoning: 35 of its 520 T1 calls on the original text. If a letter
  counted wherever it stood, its T1 score would be 65%, not 60%.
- **The models were not run alike.** Opus ran with thinking, and the other two
  without.
- **Scope.** Four English works of the nineteenth century, and only 35 Coleridge pairs.
- **Transcriptions.** A transcription can carry slips that no check of a pair against
  its own file can find. Coleridge's 1834 sides have no second witness.
- **Editions.** The early James source does not state its edition. Some differences
  between editions come from printers and editors, not authors.
