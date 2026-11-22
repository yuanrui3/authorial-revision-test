"""Read the raw source files into blocks of text.

A block is one paragraph of prose or one stanza of verse, with the place it came
from: the line numbers in a raw text file, or the scan pages named in a Wikisource
page. Editorial matter that is not the author's text (Gutenberg headers, an
editor's line numbers and footnote marks, marginal glosses, page furniture) is
removed here. Nothing else is changed; typographic normalization is a separate
step (normalize.py).

Run anything that reads data/raw/ with `python3 -I`.
"""

import json
import os
import re
import xml.parsers.expat
from html.parser import HTMLParser

from normalize import normalize, words, original_span

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
MANIFEST = os.path.join(ROOT, "data", "raw_manifest.json")

SEPARATOR = "\n\n"


class Block(object):
    """One paragraph or stanza and where it came from."""

    def __init__(self, text, kind, section, raw_file, lines=None, pages=None):
        self.text = text            # as transcribed, after structural cleaning
        self.kind = kind            # "prose", "verse" or "heading"
        self.section = section      # chapter, part or poem
        self.raw_file = raw_file    # path relative to data/raw/
        self.lines = lines          # (first, last) 1-based line numbers, or None
        self.pages = pages or []    # scan page names, for Wikisource

    def __repr__(self):
        return "Block(%s, %r, %r)" % (self.kind, self.section, self.text[:40])


class Source(object):
    """All blocks of one source, with the joined text used for anchoring."""

    def __init__(self, source_id, meta, blocks):
        self.id = source_id
        self.meta = meta
        self.blocks = blocks
        self.original = SEPARATOR.join(b.text for b in blocks)
        self.normalized = SEPARATOR.join(normalize(b.text) for b in blocks)
        if words(self.original) != words(self.normalized):
            raise AssertionError("normalization changed the words of %s" % source_id)
        self._starts = []
        pos = 0
        for block in blocks:
            self._starts.append(pos)
            pos += len(normalize(block.text)) + len(SEPARATOR)

    def content_blocks(self):
        return [b for b in self.blocks if b.kind != "heading"]

    def blocks_in(self, start, end):
        """Blocks whose normalized text overlaps [start, end)."""
        found = []
        for block, block_start in zip(self.blocks, self._starts):
            block_end = block_start + len(normalize(block.text))
            if block_start < end and block_end > start:
                found.append(block)
        return found

    def locate(self, start_anchor, end_anchor, section=None, max_chars=3000):
        """Find the passage that begins with start_anchor and ends with end_anchor.

        Anchors are matched in normalized text. The start anchor must occur
        exactly once (within `section`, if one is given). Returns a dict with the
        normalized text, the text as transcribed, and the raw location.
        """
        text = self.normalized
        lo, hi = 0, len(text)
        if section is not None:
            lo, hi = self._section_range(section)
        hits = _find_all(text, start_anchor, lo, hi)
        if len(hits) != 1:
            raise LookupError("%s: start anchor %r found %d times%s" % (
                self.id, start_anchor, len(hits),
                " in section %r" % section if section else ""))
        start = hits[0]
        end_at = text.find(end_anchor, start, hi)
        if end_at < 0:
            raise LookupError("%s: end anchor %r not found after the start" % (self.id, end_anchor))
        end = end_at + len(end_anchor)
        if end - start > max_chars:
            raise LookupError("%s: passage is %d characters long; check the anchors" % (self.id, end - start))
        passage = text[start:end]
        before = len(words(text[:start]))
        inside = len(words(passage))
        o_start, o_end = original_span(self.original, before, inside)
        blocks = self.blocks_in(start, end)
        lines = [b.lines for b in blocks if b.lines]
        pages = []
        for block in blocks:
            for page in block.pages:
                if page not in pages:
                    pages.append(page)
        return {
            "text": passage,
            "text_original": self.original[o_start:o_end],
            "raw_file": blocks[0].raw_file,
            "raw_files": sorted(set(b.raw_file for b in blocks)),
            "section": blocks[0].section,
            "lines": [min(l[0] for l in lines), max(l[1] for l in lines)] if lines else None,
            "pages": pages,
            "kinds": sorted(set(b.kind for b in blocks)),
        }

    def _section_range(self, section):
        spans = []
        for block, block_start in zip(self.blocks, self._starts):
            if block.section == section:
                spans.append((block_start, block_start + len(normalize(block.text))))
        if not spans:
            raise LookupError("%s: no section named %r" % (self.id, section))
        return spans[0][0], spans[-1][1]


def _find_all(text, needle, lo, hi):
    hits = []
    at = text.find(needle, lo, hi)
    while at >= 0:
        hits.append(at)
        at = text.find(needle, at + 1, hi)
    return hits


# ---------------------------------------------------------------------------
# Project Gutenberg plain text
# ---------------------------------------------------------------------------

def gutenberg_body(raw_lines):
    """Return (first, last) 0-based indexes of the lines between the Gutenberg
    START and END markers, markers excluded."""
    start = end = None
    for i, line in enumerate(raw_lines):
        if start is None and line.startswith("*** START OF"):
            start = i + 1
        elif line.startswith("*** END OF"):
            end = i
            break
    if start is None or end is None:
        raise ValueError("Gutenberg START/END markers not found")
    return start, end


def _paragraphs(raw_lines, first, last):
    """Yield (first_index, last_index, lines) for runs of non-blank lines."""
    run = []
    for i in range(first, last):
        if raw_lines[i].strip():
            run.append(i)
        elif run:
            yield run[0], run[-1], [raw_lines[j] for j in run]
            run = []
    if run:
        yield run[0], run[-1], [raw_lines[j] for j in run]


_PROSE_HEADING = re.compile(r"^(CHAPTER|LETTER) [IVXLC]+\.?$")
_FRONT_HEADING = re.compile(r"^(PREFACE|INTRODUCTION)\.?$")
_VOLUME_END = re.compile(r"^END OF VOL\. [IVX]+\.$")
_FOOTNOTE = re.compile(r"^\[Footnote \d+:")
_FOOTNOTE_MARK = re.compile(r"\[\d+\]")


def parse_gutenberg_prose(raw_lines, raw_file):
    """Paragraph blocks for a novel. Sections are chapters or letters; where the
    file marks the end of volumes, the volume number is part of the section.
    Footnotes and the marks that point to them are dropped."""
    first, last = gutenberg_body(raw_lines)
    has_volumes = any(_VOLUME_END.match(l.strip()) for l in raw_lines[first:last])
    volume = 1
    section = "front matter"
    blocks = []
    for a, b, lines in _paragraphs(raw_lines, first, last):
        text = " ".join(l.strip() for l in lines)
        if _VOLUME_END.match(text):
            volume += 1
            section = "front matter"
            continue
        if _FOOTNOTE.match(text):
            continue                     # a note, which only one edition has
        text = _FOOTNOTE_MARK.sub("", text)
        if _PROSE_HEADING.match(text) or _FRONT_HEADING.match(text):
            parts = text.rstrip(".").split(" ", 1)
            label = parts[0].title() + (" " + parts[1] if len(parts) > 1 else "")
            if has_volumes and _PROSE_HEADING.match(text):
                label = "Vol. %d, %s" % (volume, label)
            section = label
            blocks.append(Block(text, "heading", section, raw_file, (a + 1, b + 1)))
            continue
        blocks.append(Block(text, "prose", section, raw_file, (a + 1, b + 1)))
    return blocks


_LINE_NUMBER = re.compile(r"\s{2,}\d{1,4}\s*$")
_NOTE_MARK = re.compile(r"\[\d+:\d+\]")


def _clean_verse_line(line):
    line = _NOTE_MARK.sub("", line)
    line = _LINE_NUMBER.sub("", line)
    return line.strip()


def parse_gutenberg_verse(raw_lines, raw_file, start_re, end_re, part_re, skip_until_part=True):
    """Stanza blocks for one poem inside a larger file.

    start_re matches the poem's heading line and end_re the first line after the
    poem. part_re matches the headings of its parts. Marginal glosses printed as
    "[Sidenote: ...]" paragraphs, an editor's line numbers and footnote marks are
    dropped. Paragraphs before the first part heading (motto, argument) are
    skipped when skip_until_part is true.
    """
    first, last = gutenberg_body(raw_lines)
    start = next(i for i in range(first, last) if re.match(start_re, raw_lines[i].strip()))
    end = next(i for i in range(start + 1, last) if re.match(end_re, raw_lines[i].strip()))
    section = None
    blocks = []
    for a, b, lines in _paragraphs(raw_lines, start + 1, end):
        head = lines[0].strip()
        if len(lines) == 1 and re.match(part_re, head):
            section = "Part " + re.search(r"([IVX]+)\.?$", head).group(1)
            blocks.append(Block(head, "heading", section, raw_file, (a + 1, b + 1)))
            continue
        if section is None and skip_until_part:
            continue
        if head.startswith("[Sidenote:"):
            continue
        cleaned = [_clean_verse_line(l) for l in lines]
        cleaned = [l for l in cleaned if l]
        if cleaned:
            blocks.append(Block("\n".join(cleaned), "verse", section, raw_file, (a + 1, b + 1)))
    return blocks


def parse_gutenberg_whitman(raw_lines, raw_file):
    """Stanza blocks for the Gutenberg Leaves of Grass.

    Layout of that file: poem titles and BOOK headings start at column 0, verse
    lines are indented two spaces, the wrapped remainder of a long verse line is
    indented six, and section numbers stand alone on a line.
    """
    first, last = gutenberg_body(raw_lines)
    section = "front matter"
    title = None
    blocks = []
    for a, b, lines in _paragraphs(raw_lines, first, last):
        head = lines[0]
        if not head.startswith(" "):
            text = " ".join(l.strip() for l in lines)
            if not text.startswith("BOOK"):
                title = text
                section = title
            blocks.append(Block(text, "heading", section, raw_file, (a + 1, b + 1)))
            continue
        verse = []
        for line in lines:
            stripped = line.strip()
            indent = len(line) - len(line.lstrip(" "))
            if stripped.isdigit():
                section = "%s, section %s" % (title, stripped)
                continue
            if indent >= 6 and verse:
                verse[-1] = verse[-1] + " " + stripped
            else:
                verse.append(stripped)
        if verse:
            blocks.append(Block("\n".join(verse), "verse", section, raw_file, (a + 1, b + 1)))
    return blocks


# ---------------------------------------------------------------------------
# Walt Whitman Archive TEI
# ---------------------------------------------------------------------------

# Elements whose content is not the author's verse: the header, notes (the
# Archive's metadata and Whitman's own prose notes), work relations, and
# footnote references.
_TEI_SKIP = {"teiHeader", "note", "relations", "work", "ref", "fw", "figure"}
_SMALL_WORDS = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on",
                "or", "the", "to", "with", "my"}
_LB = "\x00"
_BREAK_HYPHEN = "\x01"     # "explo-" | "sion": a line-end hyphen with no <choice>
_BREAK_SPACE = "\x02"      # "faith" | "ful": a line break with no hyphen


def _title_case(text):
    """'SONG OF MYSELF.' -> 'Song of Myself'. Mixed-case text is left as it is."""
    text = re.sub(r"\s+", " ", text).strip().rstrip(".,;:")
    if not text.isupper():
        return text
    out = []
    for i, word in enumerate(text.lower().split(" ")):
        out.append(word if i and word in _SMALL_WORDS else word[:1].upper() + word[1:])
    return " ".join(out)


def _resolve_choice(orig, reg):
    """Pick the text for a <choice>: the printed form (orig), except that a
    word the printer broke at a line end is joined when the editor's form (reg)
    is that joined word, or begins with it ("shoul-|der" with reg "shoulder-side",
    where "-side" follows the choice). A spelling the editor modernized is not
    taken."""
    joined = re.sub(r"-\s*" + _LB + r"\s*", "", orig).replace(_LB, " ")
    reg = reg.strip()
    if joined == reg or (reg.startswith(joined) and not reg[len(joined)].isalpha()):
        return joined
    # A real compound broken at a line end, or a spelling the editor changed:
    # keep the printed form, hyphen included, and close the line break.
    return re.sub(r"-\s*" + _LB + r"\s*", "-", orig).replace(_LB, " ")


class _TeiVerse(object):
    """Expat handlers that turn TEI verse into stanza blocks."""

    def __init__(self, raw_file, parser):
        self.raw_file = raw_file
        self.parser = parser
        self.blocks = []
        self.stack = []            # (tag, attrs) of open elements
        self.skip = 0
        self.title = None
        self.section_n = None
        self.page = None
        self.stanza = []           # (text, line number)
        self.stanza_pages = []
        self.line = None           # parts of the current <l>
        self.line_start = None
        self.choice = None         # {"orig": [...], "reg": [...], "in": None}
        self.head = None           # parts of the current <head>
        self.head_parent = None
        self.head_type = None
        self.poem_no = 0           # ordinal of the current poem in the file, 0 outside poems
        self.block_poems = []      # poem_no of each block, parallel to self.blocks

    # -- helpers --------------------------------------------------------
    def _smallcaps(self):
        return any(t == "hi" and a.get("rend") == "smallcaps" for t, a in self.stack)

    def _emit(self, text):
        if self._smallcaps():
            text = text.lower()
        if self.choice is not None and self.choice["in"]:
            self.choice[self.choice["in"]].append(text)
        elif self.line is not None:
            self.line.append(text)
        elif self.head is not None:
            self.head.append(text)

    def _line_break(self):
        """A printed line ends inside a verse line, with no <choice> to say how
        to join it. Mark it; parse_tei_whitman() decides once the whole file is
        read."""
        text = "".join(self.line)
        stripped = text.rstrip()
        if stripped.endswith("-"):
            self.line = [stripped, _BREAK_HYPHEN]
        elif stripped and stripped[-1].isalpha():
            self.line = [stripped, _BREAK_SPACE]
        else:
            self.line = [stripped, " "]

    def _section_label(self):
        if self.title and self.section_n:
            return "%s, section %s" % (self.title, self.section_n)
        return self.title or "front matter"

    def _flush(self):
        if self.stanza:
            text = "\n".join(t for t, _ in self.stanza)
            lines = (self.stanza[0][1], self.stanza[-1][1])
            self.blocks.append(Block(text, "verse", self._section_label(), self.raw_file,
                                     lines, list(self.stanza_pages)))
            self.block_poems.append(self.poem_no)
        self.stanza = []
        self.stanza_pages = [self.page] if self.page else []

    # -- expat callbacks ------------------------------------------------
    def start(self, tag, attrs):
        if self.skip or tag in _TEI_SKIP:
            self.skip += 1
            self.stack.append((tag, attrs))
            return
        parent = self.stack[-1] if self.stack else (None, {})
        self.stack.append((tag, attrs))
        if tag == "pb":
            if self.choice is not None and self.choice["in"]:
                self.choice[self.choice["in"]].append(_LB)     # a page turns inside a word
            elif self.line is not None:
                self._line_break()
            label = attrs.get("facs", "")
            if attrs.get("n"):
                label += " (page %s)" % attrs["n"]
            self.page = label
            if self.stanza and label not in self.stanza_pages:
                self.stanza_pages.append(label)
        elif tag == "lg":
            self._flush()
            if attrs.get("type") == "poem":
                self.poem_no += 1
                self.title = None
                self.section_n = None
            elif attrs.get("type") == "section":
                self.section_n = attrs.get("n")
        elif tag == "head":
            self.head = []
            self.head_parent = parent
            self.head_type = attrs.get("type")
        elif tag == "l":
            self.line = []
            self.line_start = self.parser.CurrentLineNumber
            if not self.stanza:
                self.stanza_pages = [self.page] if self.page else []
        elif tag == "choice":
            self.choice = {"orig": [], "reg": [], "in": None}
        elif tag in ("orig", "reg") and self.choice is not None:
            self.choice["in"] = tag
        elif tag == "lb":
            if self.choice is not None and self.choice["in"]:
                self.choice[self.choice["in"]].append(_LB)
            elif self.line is not None:
                self._line_break()

    def end(self, tag):
        self.stack.pop()
        if self.skip:
            self.skip -= 1
            return
        if tag == "lg":
            self._flush()
        elif tag == "head" and self.head is not None:
            text = re.sub(r"\s+", " ", "".join(self.head)).strip()
            ptype = self.head_parent[1].get("type") if self.head_parent else None
            if ptype == "poem" and self.head_type != "sub":
                self.title = _title_case(text)       # a subtitle such as "(1854.)" is not the title
            elif ptype == "section":
                self.section_n = text.rstrip(".")
            if text:
                self.blocks.append(Block(text, "heading", self._section_label(), self.raw_file,
                                         (self.parser.CurrentLineNumber,) * 2))
                self.block_poems.append(self.poem_no)
            self.head = None
        elif tag in ("orig", "reg") and self.choice is not None:
            self.choice["in"] = None
        elif tag == "choice" and self.choice is not None:
            text = _resolve_choice("".join(self.choice["orig"]), "".join(self.choice["reg"]))
            self.choice = None
            self._emit(text)
        elif tag == "l" and self.line is not None:
            text = "".join(self.line)
            # A hyphen at the end of a line of the XML file, with no <lb/>.
            text = re.sub(r"(\w)-[ \t]*\n\s*(?=\w)", "\\1-" + _BREAK_HYPHEN, text)
            text = re.sub(r"\s+", " ", text).strip()
            text = re.sub(r" *([" + _BREAK_HYPHEN + _BREAK_SPACE + r"]) *", "\\1", text)
            self.line = None
            if text:
                self.stanza.append((text, self.line_start))

    def data(self, text):
        if not self.skip:
            self._emit(text)


def parse_tei_whitman(raw, raw_file):
    """Stanza blocks for a Walt Whitman Archive TEI edition of Leaves of Grass.

    Blocks are <lg type="linegroup"> stanzas. Sections are poem titles, with the
    section number where the poem has numbered sections. Each block records the
    XML line numbers of its first and last verse line, and the page images it
    sits on. Choices take the printed form; small capitals are lowercased;
    a line break inside a verse line becomes a space.
    """
    if re.search(r"<!(DOCTYPE|ENTITY)", raw):
        raise ValueError("refusing a TEI file with DOCTYPE or ENTITY declarations")
    parser = xml.parsers.expat.ParserCreate()
    handler = _TeiVerse(raw_file, parser)
    parser.StartElementHandler = handler.start
    parser.EndElementHandler = handler.end
    parser.CharacterDataHandler = handler.data
    parser.Parse(raw, True)
    handler._flush()
    _label_poems(handler.blocks, handler.block_poems)
    _close_breaks(handler.blocks)
    return handler.blocks


_COMPOUND = re.compile(r"\w+(?:[-']\w+)*", re.UNICODE)
_OPEN_BREAK = re.compile(r"(\w+)(-?)([" + _BREAK_HYPHEN + _BREAK_SPACE + r"])(\w+)", re.UNICODE)


def _close_breaks(blocks):
    """Decide each line break the markup left open, from the file's own words.

    "explo-" | "sion" is joined as "explosion" unless "explo-sion" occurs elsewhere
    in the file, provided "explosion" occurs elsewhere or neither piece is a word
    of the file on its own; otherwise the hyphen stays ("sharp-eyed").
    "faith" | "ful" is joined if "faithful" occurs elsewhere and one of the two
    pieces never occurs on its own; otherwise it is two words.
    """
    plain = " ".join(_OPEN_BREAK.sub(" ", b.text) for b in blocks)
    vocab = set(w.lower() for w in _COMPOUND.findall(plain))

    def decide(match):
        left, hyphen, mark, right = match.groups()
        joined = (left + right).lower()
        if mark == _BREAK_HYPHEN:
            if (left + "-" + right).lower() not in vocab and (
                    joined in vocab or (left.lower() not in vocab and right.lower() not in vocab)):
                return left + right
            return left + "-" + right
        if joined in vocab and (left.lower() not in vocab or right.lower() not in vocab):
            return left + right
        return left + " " + right

    for block in blocks:
        if _BREAK_HYPHEN in block.text or _BREAK_SPACE in block.text:
            block.text = _OPEN_BREAK.sub(decide, block.text)
            block.text = block.text.replace(_BREAK_HYPHEN, "").replace(_BREAK_SPACE, " ")


_SECTION_SUFFIX = re.compile(r", section [^,]+$")


def poem_of(section):
    """The poem part of a section label: 'Song of Myself, section 3' -> 'Song of Myself'."""
    return _SECTION_SUFFIX.sub("", section)


def _label_poems(blocks, poems):
    """Give every poem a label of its own.

    The 1855 edition heads eleven of its twelve poems "Leaves of Grass" and the
    other not at all. Where a heading is shared or missing, the label becomes
    "<heading>, poem N" or "Poem N", N being the poem's place in the file.
    """
    titles = {}
    for block, poem in zip(blocks, poems):
        if poem:
            titles.setdefault(poem_of(block.section), set()).add(poem)
    for block, poem in zip(blocks, poems):
        if not poem:
            continue
        title = poem_of(block.section)
        suffix = block.section[len(title):]
        if title == "front matter":
            block.section = "Poem %d%s" % (poem, suffix)
        elif len(titles[title]) > 1:
            block.section = "%s, poem %d%s" % (title, poem, suffix)


# ---------------------------------------------------------------------------
# Wikisource rendered HTML
# ---------------------------------------------------------------------------

_SKIP_CLASSES = {"ws-noexport", "wst-header-structure", "wst-header", "ws-header",
                 "headertemplate", "noprint", "searchaux", "licenseContainer",
                 "reference", "mw-references-wrap"}
_VOID = {"br", "hr", "img", "link", "meta", "input", "wbr"}
_BLOCK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "li", "blockquote", "table", "tr"}


class _WikisourceText(HTMLParser):
    """Collect visible text, paragraph breaks and scan-page marks."""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.parts = []
        self.length = 0
        self.page_marks = []      # (offset in collected text, page name)
        self.skip_depth = 0

    def _emit(self, text):
        self.parts.append(text)
        self.length += len(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if self.skip_depth:
            if tag not in _VOID:
                self.skip_depth += 1
            return
        if "pagenum" in classes and attrs.get("data-page-name"):
            self.page_marks.append((self.length, attrs["data-page-name"]))
        if tag in ("style", "script") or classes & _SKIP_CLASSES:
            if tag not in _VOID:
                self.skip_depth = 1
            return
        if tag == "br":
            self._emit("\n")
        elif tag in _BLOCK_TAGS:
            self._emit("\n\n")

    def handle_endtag(self, tag):
        if self.skip_depth:
            if tag not in _VOID:
                self.skip_depth -= 1
            return
        if tag in _BLOCK_TAGS:
            self._emit("\n\n")

    def handle_data(self, data):
        if not self.skip_depth:
            self._emit(data.replace("\n", " "))


def parse_wikisource_html(html, raw_file, kind, section):
    """Blocks for one rendered Wikisource page: paragraphs for prose, stanzas for
    verse. Each block lists the scan pages it was transcribed from."""
    parser = _WikisourceText()
    parser.feed(html)
    parser.close()
    text = "".join(parser.parts)
    marks = parser.page_marks
    blocks = []
    current_page = None
    mark_i = 0
    for match in re.finditer(r"(?:[^\n]|\n(?!\s*\n))+", text):
        chunk = match.group(0)
        pages = []
        # the page this chunk starts on, and any page that begins inside it
        while mark_i < len(marks) and marks[mark_i][0] <= match.start():
            current_page = marks[mark_i][1]
            mark_i += 1
        if current_page:
            pages.append(current_page)
        j = mark_i
        while j < len(marks) and marks[j][0] < match.end():
            pages.append(marks[j][1])
            j += 1
        if kind == "verse":
            lines = [re.sub(r"\s+", " ", l).strip() for l in chunk.split("\n")]
            cleaned = "\n".join(l for l in lines if l)
        else:
            cleaned = re.sub(r"\s+", " ", chunk).strip()
        if cleaned.replace("​", "").strip():
            block_kind = kind
            if kind == "prose" and _is_display_heading(cleaned):
                block_kind = "heading"
            blocks.append(Block(cleaned, block_kind, section, raw_file, None, pages))
    return blocks


def _is_display_heading(text):
    """A chapter number or title set as its own paragraph: 'IV', 'THE AMERICAN'."""
    return len(text.split()) <= 4 and not re.search(r"[a-z]", text) and bool(re.search(r"[A-Z]", text))


# ---------------------------------------------------------------------------
# Loading by source id
# ---------------------------------------------------------------------------

def read_manifest():
    with open(MANIFEST, encoding="utf-8") as handle:
        return json.load(handle)


def _read(rel):
    with open(os.path.join(RAW_DIR, *rel.split("/")), encoding="utf-8-sig") as handle:
        return handle.read()


def load_source(source_id):
    """Parse one source named in the manifest into a Source."""
    manifest = read_manifest()
    item = next((i for i in manifest["items"] if i["id"] == source_id), None)
    if item is None:
        raise KeyError("no source %r in the manifest" % source_id)
    parser = item.get("parser")
    if item["kind"] == "file":
        raw_lines = _read(item["dest"]).split("\n")
        if parser == "gutenberg_prose":
            blocks = parse_gutenberg_prose(raw_lines, item["dest"])
        elif parser == "rime_1798":
            blocks = parse_gutenberg_verse(
                raw_lines, item["dest"],
                start_re=r"^THE RIME OF THE ANCYENT MARINERE,$",
                end_re=r"^THE FOSTER-MOTHER.S TALE",
                part_re=r"^[IVX]+\.$")
        elif parser == "rime_1834":
            blocks = parse_gutenberg_verse(
                raw_lines, item["dest"],
                start_re=r"^THE RIME OF THE ANCIENT MARINER\[",
                end_re=r"^FOOTNOTES:$",
                part_re=r"^PART [IVX]+$")
        elif parser == "gutenberg_whitman":
            blocks = parse_gutenberg_whitman(raw_lines, item["dest"])
        elif parser == "tei_whitman":
            blocks = parse_tei_whitman(_read(item["dest"]), item["dest"])
        else:
            raise ValueError("no parser %r for %s" % (parser, source_id))
    else:
        kind = "verse" if parser == "wikisource_verse" else "prose"
        blocks = []
        for page in item["pages"]:
            rel = item["dest_dir"] + "/" + page["file"]
            blocks.extend(parse_wikisource_html(_read(rel), rel, kind, page["title"]))
    return Source(source_id, item, blocks)
