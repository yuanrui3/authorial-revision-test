"""The prompts shown to models, and how their replies are read.

Three tasks (docs/spec.md sections 4 and 5):

- "t1", direction: which of two versions is the author's later revision.
- "t2", preference: which version is the better writing.
- "probe", recognition: name the author and the work, if recognized.

Every prompt shows two versions of one passage, labelled A and B, and nothing
else about them: no author, title, edition or date. render() takes only the two
texts, so nothing from a pair's other fields can reach a prompt. A test checks
that the templates name no author, work or year.

The prompts carry a version. Changing a template changes the version and every
cache key, so an old reply is never read as the answer to a new prompt.
"""

import hashlib
import re

VERSION = "v1"

_SHOW = """Version A:
<passage>
{a}
</passage>

Version B:
<passage>
{b}
</passage>"""

TEMPLATES = {
    "t1": "Below are two versions of the same passage. One of them is the author's own later revision "
          "of the other.\n\n" + _SHOW + "\n\n"
          "Which version is the later revision? Reply with the single letter A or B on the first line. "
          "On the second line, give your main reason in one sentence.",
    "t2": "Below are two versions of the same passage.\n\n" + _SHOW + "\n\n"
          "Which version is the better writing? Reply with the single letter A or B on the first line. "
          "On the second line, say why in at most 50 words.",
    "probe": "Below are two versions of the same passage.\n\n" + _SHOW + "\n\n"
             "If you recognize this passage, name its author and the work it comes from. If you do not, "
             "write unknown. Reply in exactly two lines:\nAuthor: <name or unknown>\nWork: <title or unknown>",
}

TASKS = ("t1", "t2", "probe")

# Expected length of a reply, in tokens, before any thinking. Used only for the
# cost estimate when no measured replies exist yet.
REPLY_TOKENS = {"t1": 60, "t2": 100, "probe": 25}


def render(task, text_a, text_b):
    """The user message for one call."""
    return TEMPLATES[task].format(a=text_a.strip("\n"), b=text_b.strip("\n"))


def probe_order(pair_id):
    """Which version the probe shows first, fixed per pair: 'early' or 'late'."""
    return "early" if int(hashlib.sha256(pair_id.encode("utf-8")).hexdigest(), 16) % 2 == 0 else "late"


_PREFIX = re.compile(r"^(?:answer|choice|my answer|final answer|the later (?:revision|version) is|"
                     r"the better (?:writing|version) is)\s*(?:is)?\s*[:\-]?\s*", re.I)


def parse_choice(reply):
    """The letter on the first non-empty line of a reply, or None.

    The prompt asks for the letter alone on the first line. Markdown, a leading
    "Answer:" or "Version", and trailing punctuation are tolerated. A first line
    that names both letters ("A or B") is not an answer."""
    for line in (reply or "").splitlines():
        line = re.sub(r"[*_#`\"'>]", "", line).strip()
        if not line:
            continue
        line = _PREFIX.sub("", line)
        line = re.sub(r"^version\s+", "", line, flags=re.I)
        m = re.match(r"^\(?([AB])\)?(?=$|[\s.,:;)\-—])", line)
        if not m:
            return None
        other = "B" if m.group(1) == "A" else "A"
        if re.search(r"\b%s\b" % other, line[m.end():]):
            return None
        return m.group(1)
    return None


def parse_probe(reply):
    """(author, work) named in a probe reply. Empty strings for unknown or
    missing lines."""
    found = {"author": "", "work": ""}
    for line in (reply or "").splitlines():
        line = re.sub(r"[*_#`>]", "", line).strip()
        m = re.match(r"^(author|work)\s*:\s*(.*)$", line, flags=re.I)
        if m and not found[m.group(1).lower()]:
            value = m.group(2).strip().strip("\"'").strip()
            if value.lower().rstrip(".") not in ("unknown", "none", "n/a", "not recognized", ""):
                found[m.group(1).lower()] = value
    return found["author"], found["work"]


def named(patterns, value):
    """True if any pattern (a regular expression from data/works.json) matches."""
    return bool(value) and any(re.search(p, value, flags=re.I) for p in patterns)
