# Kickoff prompt

Paste this into Claude Code from the project folder.

```
Read CLAUDE.md and docs/spec.md, then do milestone 1 only.

1. Check each candidate source in the spec. For each, find downloadable text of both
   the early and the late version, and record copyright status, site terms, and your
   decision in data/sources.md. Drop any source you can't clear, and say why.
2. Write a download script and fetch the cleared texts into data/raw/, with
   checksums.
3. Write a small extraction script and use it to produce 20 revision pairs in
   data/pairs/pairs.jsonl: at least 5 from each of 3 authors, with both poetry and
   prose. Check all 20 by eye against the raw files and set checked_by_hand.
4. Report back:
   - which sources survived and which didn't;
   - the change types in the 20 pairs;
   - any surface cue that would let a model pick the later version without reading
     closely (length, spelling, punctuation);
   - what you would change in the spec before milestone 2.

Log your judgment calls in docs/decisions.md. Do not start milestone 2.
```
