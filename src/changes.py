"""Change types by rule.

The two versions are compared word by word (lower-case word tokens) after
spelling is levelled, so a respelling is not a change. From the alignment:

- substitution: some words were replaced by others;
- cut: the passage lost words on balance, at least MIN_NET words and at least
  REL_NET of the longer version;
- expansion: it gained words on balance, by the same measure;
- reordering: a run of RUN or more words removed in one place appears among the
  words added in another.

The thresholds were set so that the rule agrees with the hand labels of the 20
milestone 1 pairs: it does on 19 of 20 for cut, expansion and substitution.
That agreement is measured on the pairs used to set it.
"""

import difflib

from normalize import words

RUN = 3
MIN_NET = 4
REL_NET = 0.08


def _runs(tokens, n):
    return set(tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1))


def counts(early, late):
    """Words substituted, removed outright and added outright, and the removed and
    added runs, from a word alignment of the two versions."""
    a, b = words(early), words(late)
    substituted = removed = added = 0
    out_runs, in_runs = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        n_out, n_in = i2 - i1, j2 - j1
        if op == "replace":
            substituted += min(n_out, n_in)
            removed += max(0, n_out - n_in)
            added += max(0, n_in - n_out)
        elif op == "delete":
            removed += n_out
        elif op == "insert":
            added += n_in
        if op in ("replace", "delete"):
            out_runs.append(a[i1:i2])
        if op in ("replace", "insert"):
            in_runs.append(b[j1:j2])
    return substituted, removed, added, out_runs, in_runs


def change_types(early, late, min_net=MIN_NET, rel_net=REL_NET, run=RUN):
    """The change types of a pair, in a fixed order."""
    substituted, removed, added, out_runs, in_runs = counts(early, late)
    threshold = max(min_net, rel_net * max(len(words(early)), len(words(late))))
    found = set()
    if substituted or (removed and added):
        found.add("substitution")
    if removed - added >= threshold:
        found.add("cut")
    if added - removed >= threshold:
        found.add("expansion")
    for out in out_runs:
        runs = _runs(out, run)
        if runs and any(runs & _runs(inn, run) for inn in in_runs):
            found.add("reordering")
            break
    if not found and words(early) != words(late):
        found.add("substitution")
    order = ["cut", "expansion", "substitution", "reordering"]
    return [t for t in order if t in found]
