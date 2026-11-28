# Run log

One entry per model run (CLAUDE.md, hard rule 3): the cost estimate written before anything is sent, then the tokens and cost measured. Written by src/run.py. Prices are in US dollars per million tokens.

## 2026-11-28 15:24 UTC: haiku-5.5, direct

- Model: `claude-haiku-5-5`, thinking off (allowed at the default effort, medium). max_tokens 300. Price $0.10 in, $0.50 out.
- Planned: 56 calls (48 distinct requests) for 8 pairs; tasks t1, t2, probe; prompts v1. Already cached: 0. To send: 48.
- Estimate before sending: 14,957 input and 3,240 output tokens, $0.00. Basis: an assumed 3.5 characters per input token; assumed output tokens per call for probe, t1, t2 (probe 25, t1 60, t2 100).
- Done 2026-11-28 15:25 UTC: 48 sent, 48 answered, 0 errors. Measured: 18,186 input and 4,610 output tokens, $0.00.

## 2026-11-28 15:26 UTC: haiku-5.5, batch

- Model: `claude-haiku-5-5`, thinking off (allowed at the default effort, medium). max_tokens 300. Price $0.10 in, $0.50 out, halved for a batch.
- Planned: 1827 calls (1549 distinct requests) for 261 pairs; tasks t1, t2, probe; prompts v1. Already cached: 48. To send: 1501.
- Estimate before sending: 672,987 input and 141,451 output tokens, $0.07. Basis: 2.88 characters per input token, measured on 48 replies; assumed output tokens per call for probe, t2 (probe 25, t2 100); measured output tokens for the other tasks.
- Submitted as batch msgbatch_01J9rLDcHu7dBBW94jcLuXrs.

## 2026-11-28 15:26 UTC: sonnet-5.5, direct

- Model: `claude-sonnet-5-5`, thinking off ('between_tools' with no tools; default effort, high). max_tokens 300. Price $2.00 in, $10.00 out.
- Planned: 56 calls (48 distinct requests) for 8 pairs; tasks t1, t2, probe; prompts v1. Already cached: 0. To send: 48.
- Estimate before sending: 14,957 input and 3,240 output tokens, $0.06. Basis: an assumed 3.5 characters per input token; assumed output tokens per call for probe, t1, t2 (probe 25, t1 60, t2 100).
- Done 2026-11-28 15:26 UTC: 48 sent, 48 answered, 0 errors. Measured: 18,186 input and 5,345 output tokens, $0.09.

## 2026-11-28 15:30 UTC: haiku-5.5, batch msgbatch_01J9rLDcHu7dBBW94jcLuXrs collected

- Done 2026-11-28 15:30 UTC: 1501 sent, 1501 answered, 0 errors. Measured: 652,546 input and 131,041 output tokens, $0.07.
