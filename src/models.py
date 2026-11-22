"""Model settings for the runner (src/run.py).

Each entry is one way of running one model. Its name is what results/judgments.csv
records, so two settings of one model (say, two effort levels) are two names.

- backend: "anthropic" (the Messages API over HTTPS) or "fake" (no model; a fixed
  rule, for tests and dry runs).
- model: the API model id.
- params: request fields sent on every call besides model, max_tokens and the
  message. Nothing here may set temperature, top_p or top_k: API version
  2026-10-21 rejects them, so every model samples at its own defaults.
- max_tokens: the cap on the reply. Thinking tokens count against it.
- price: US dollars per million input and output tokens, standard rate. The
  Batches API charges half.
- thinking_tokens: an allowance per call for the cost estimate, used until replies
  of this setting have been measured. 0 when thinking is off.

Prices are from Anthropic's model table as of 2026-11-03. Check them before a run
that matters; the run log records the prices it used.

No setting asks for a server-side fallback model. A benchmark has to know which
model answered, so a refused call is recorded as a refusal.
"""

MODELS = {
    "haiku-5.5": {
        "backend": "anthropic",
        "model": "claude-haiku-5-5",
        "params": {"thinking": {"type": "disabled"}},
        "max_tokens": 300,
        "price": (0.10, 0.50),
        "thinking_tokens": 0,
        "note": "thinking off (allowed at the default effort, medium)",
    },
    "sonnet-5.5": {
        "backend": "anthropic",
        "model": "claude-sonnet-5-5",
        "params": {"thinking": {"type": "between_tools"}},
        "max_tokens": 300,
        "price": (2.00, 10.00),
        "thinking_tokens": 0,
        "note": "thinking off ('between_tools' with no tools; default effort, high)",
    },
    "opus-5.5-low": {
        "backend": "anthropic",
        "model": "claude-opus-5-5",
        "params": {"output_config": {"effort": "low"}},
        "max_tokens": 2000,
        "price": (4.00, 20.00),
        "thinking_tokens": 300,
        "note": "thinking cannot be turned off on this model; effort low keeps it short",
    },
    # Rules standing in for a model, for tests and dry runs. They cost nothing and
    # never touch the network.
    "fake-longer": {"backend": "fake", "rule": "longer", "price": (0.0, 0.0), "thinking_tokens": 0},
    "fake-a": {"backend": "fake", "rule": "a", "price": (0.0, 0.0), "thinking_tokens": 0},
}


def get(name):
    if name not in MODELS:
        raise SystemExit("unknown model setting %r; known: %s" % (name, ", ".join(sorted(MODELS))))
    return dict(MODELS[name], name=name)
