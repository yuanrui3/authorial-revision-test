#!/usr/bin/env python3
"""Spelling pairs and the spelling-levelled text (docs/spec.md section 2.2).

Usage (from the project root):

    python3 -I src/spelling.py propose     # add new proposals to data/spelling_pairs.tsv
    python3 -I src/spelling.py show        # print the table by work and decision

Two aligned words are a spelling pair if they are the same word spelled
differently: "kill'd" and "killed", "honor" and "honour", "to-day" and "today",
"any one" and "anyone". Code proposes pairs from the aligned passages of every
work. A person confirms each one by setting its decision to "yes" or "no" in
data/spelling_pairs.tsv. Only confirmed pairs are used.

In the levelled text the early version takes the later spelling of a confirmed
pair wherever the early word is aligned with the late word spelled the other
way, and the later capitalization of a word that differs only in case in the
middle of a sentence. The late version is not changed.
"""

import argparse
import collections
import csv
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "data", "spelling_pairs.tsv")
FIELDS = ["work", "early", "late", "count", "decision", "note", "example"]

_TOKEN = re.compile(r"[^\s—]+")      # words; an em dash separates like a space
_CORE = re.compile(r"^([^\w]*)(.*?)([^\w]*)$", re.UNICODE)
_SENTENCE_END = re.compile(r"[.!?][\"')\]]*$")


def core(token):
    """A whitespace token without the punctuation around it: '"Kill'd,' -> Kill'd."""
    match = _CORE.match(token)
    return match.group(2) if match else token


def letters(form):
    return re.sub(r"[^\w]|_", "", form.lower())


def looks_like_spelling(early, late):
    """Could these two forms be one word spelled two ways? A proposal only."""
    if early == late:
        return False
    if letters(early) == letters(late):
        return True                                 # hyphen, apostrophe or space
    if " " in early or " " in late:
        return False
    a, b = letters(early), letters(late)
    if len(a) < 3 or len(b) < 3 or a[0] != b[0]:
        return False
    ratio = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    if ("'" in early) != ("'" in late):
        return ratio >= 0.6                         # an elision: "try'd" and "tried"
    return ratio >= 0.75


def aligned_forms(early_text, late_text):
    """Yield (early form, late form) for replaced runs that may be spellings."""
    e = [c.lower() for c in map(core, _TOKEN.findall(early_text)) if c]
    l = [c.lower() for c in map(core, _TOKEN.findall(late_text)) if c]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, e, l, autojunk=False).get_opcodes():
        if op != "replace":
            continue
        a, b = e[i1:i2], l[j1:j2]
        if letters("".join(a)) == letters("".join(b)):
            yield " ".join(a), " ".join(b)
            continue
        if len(a) == len(b):
            for x, y in zip(a, b):
                if looks_like_spelling(x, y):
                    yield x, y


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------

def read_table(path=TABLE):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write_table(rows, path=TABLE):
    rows = sorted(rows, key=lambda r: (r["work"], r["decision"] != "yes", -int(r["count"]), r["early"]))
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(dict((k, row.get(k, "")) for k in FIELDS))


def propose():
    import candidates

    old = dict(((r["work"], r["early"], r["late"]), r) for r in read_table())
    counts = collections.Counter()
    examples = {}
    for work in candidates.load_works():
        aligned = candidates.align_work(work)
        for e_ids, l_ids, _ in aligned["passages"]:
            eb = [aligned["e_blocks"][k] for k in e_ids]
            lb = [aligned["l_blocks"][k] for k in l_ids]
            e_text, _ = candidates.side_text(aligned["early"], eb)
            l_text, _ = candidates.side_text(aligned["late"], lb)
            for pair in aligned_forms(e_text, l_text):
                k = (work["id"],) + pair
                counts[k] += 1
                examples.setdefault(k, eb[0].section)
    rows = []
    for k, n in counts.items():
        row = dict(old.get(k, {}))
        row.update({"work": k[0], "early": k[1], "late": k[2], "count": str(n),
                    "example": examples[k]})
        row.setdefault("decision", "?")
        row.setdefault("note", "")
        rows.append(row)
    for k, row in old.items():
        if k not in counts and row["decision"] != "?":
            row["count"] = "0"          # kept: a decision once made is not thrown away
            rows.append(row)
    write_table(rows)
    new = sum(1 for k in counts if k not in old)
    print("%d proposals, %d new, written to %s" % (len(counts), new, os.path.relpath(TABLE, ROOT)))


# ---------------------------------------------------------------------------
# Levelling
# ---------------------------------------------------------------------------

def _match_case(model, form):
    if model.isupper() and len(model) > 1:
        return form.upper()
    if model[:1].isupper():
        return form[:1].upper() + form[1:]
    return form


def _sentence_start(tokens, k):
    """True if token k starts a line or follows the end of a sentence."""
    start, text, sep_before = tokens[k]
    if k == 0 or "\n" in sep_before:
        return True
    return bool(_SENTENCE_END.search(tokens[k - 1][1]))


def _tokens_with_separators(text):
    out, pos = [], 0
    for m in _TOKEN.finditer(text):
        out.append((m.start(), m.group(0), text[pos:m.start()]))
        pos = m.end()
    return out


class Leveller(object):
    """Apply the confirmed spelling pairs of each work to an early text."""

    def __init__(self, rows):
        maps = collections.defaultdict(dict)
        clashes = collections.defaultdict(set)
        for row in rows:
            if row["decision"] != "yes":
                continue
            table = maps[row["work"]]
            early = tuple(row["early"].split(" "))
            if early in table and table[early] != row["late"]:
                clashes[row["work"]].add(early)
            table[early] = row["late"]
        for work, keys in clashes.items():
            for early in keys:
                del maps[work][early]
        self.maps = dict(maps)
        self.clashes = dict((w, sorted(k)) for w, k in clashes.items())

    @classmethod
    def from_table(cls, path=TABLE):
        return cls(read_table(path))

    def __call__(self, work, early_text, late_text):
        text = self.spell(work, early_text, late_text)
        return self.capitalize(text, late_text)

    def spell(self, work, early_text, late_text):
        """Give each early word the late spelling where the two are aligned.

        A confirmed pair is applied only where the early word lines up with the
        late word spelled the other way. A late text is not always consistent
        (Whitman's 1891-92 text prints both "called" and "call'd"), so a pair
        applied everywhere could add differences that are not there.
        """
        table = self.maps.get(work)
        if not table:
            return early_text
        longest = max(len(k) for k in table)
        e_tokens = _tokens_with_separators(early_text)
        l_tokens = _tokens_with_separators(late_text)
        e_cores = [core(t[1]) for t in e_tokens]
        l_low = [core(t[1]).lower() for t in l_tokens]
        # Align the words that have a core; punctuation-only tokens are skipped.
        e_idx = [k for k, c in enumerate(e_cores) if c]
        l_idx = [k for k, c in enumerate(l_low) if c]
        matcher = difflib.SequenceMatcher(None, [e_cores[k].lower() for k in e_idx],
                                          [l_low[k] for k in l_idx], autojunk=False)
        replace = {}                       # first early token -> (n tokens, new core)
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            if op != "replace":
                continue
            cursor, i = j1, i1
            while i < i2:
                done = False
                for n in range(min(longest, i2 - i), 0, -1):
                    key = tuple(e_cores[e_idx[x]].lower() for x in range(i, i + n))
                    if key not in table:
                        continue
                    target = table[key].split(" ")
                    for j in range(cursor, j2 - len(target) + 1):
                        if [l_low[l_idx[y]] for y in range(j, j + len(target))] == target:
                            replace[e_idx[i]] = (e_idx[i + n - 1], table[key])
                            cursor, i, done = j + len(target), i + n, True
                            break
                    if done:
                        break
                if not done:
                    i += 1
        if not replace:
            return early_text
        out, k = [], 0
        while k < len(e_tokens):
            if k in replace:
                last, form = replace[k]
                lead = _CORE.match(e_tokens[k][1]).group(1)
                trail = _CORE.match(e_tokens[last][1]).group(3)
                out.append(e_tokens[k][2] + lead + _match_case(e_cores[k], form) + trail)
                k = last + 1
            else:
                out.append(e_tokens[k][2] + e_tokens[k][1])
                k += 1
        tail = early_text[e_tokens[-1][0] + len(e_tokens[-1][1]):]
        return "".join(out) + tail

    def capitalize(self, early_text, late_text):
        e_tokens = _tokens_with_separators(early_text)
        l_tokens = _tokens_with_separators(late_text)
        e_cores = [core(t[1]) for t in e_tokens]
        l_cores = [core(t[1]) for t in l_tokens]
        changes = {}
        matcher = difflib.SequenceMatcher(None, [c.lower() for c in e_cores], [c.lower() for c in l_cores],
                                          autojunk=False)
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            if op != "equal":
                continue
            for i, j in zip(range(i1, i2), range(j1, j2)):
                if e_cores[i] != l_cores[j] and e_cores[i] and \
                        not _sentence_start(e_tokens, i) and not _sentence_start(l_tokens, j):
                    changes[i] = l_cores[j]
        if not changes:
            return early_text
        out = []
        for i, (start, token, sep) in enumerate(e_tokens):
            if i in changes:
                m = _CORE.match(token)
                token = m.group(1) + changes[i] + m.group(3)
            out.append(sep + token)
        tail = early_text[e_tokens[-1][0] + len(e_tokens[-1][1]):]
        return "".join(out) + tail


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["propose", "show"])
    args = parser.parse_args(argv)
    if args.command == "propose":
        propose()
        return 0
    rows = read_table()
    by = collections.Counter((r["work"], r["decision"]) for r in rows)
    for (work, decision), n in sorted(by.items()):
        print("%-26s %-3s %4d" % (work, decision, n))
    clashes = Leveller(rows).clashes
    for work, keys in clashes.items():
        print("clash in %s: %s" % (work, keys))
    return 0


if __name__ == "__main__":
    sys.exit(main())
