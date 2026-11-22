#!/usr/bin/env python3
"""Fame by rule (docs/spec.md section 2.3).

Usage (from the project root):

    python3 -I src/fame.py          # summary of the Wikiquote pages per work

A passage is "famous" if either version shares a run of eight or more words with
the English Wikiquote page for its work or its author; "moderate" if not, but the
work has its own Wikiquote page or section; "obscure" otherwise. The pages are
the raw source wq_fame in data/raw_manifest.json, fetched at fixed revisions.
They are used only for matching. No Wikiquote text enters the dataset.

Words are compared as lower-case word tokens, so punctuation and capitals do
not matter.
"""

import argparse
import os
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import texts  # noqa: E402
from normalize import words  # noqa: E402

RUN = 8

_SKIP_CLASSES = {"reference", "mw-references-wrap", "references", "navbox", "toc", "mw-editsection",
                 "noprint", "metadata", "sistersitebox", "mbox-small"}


class _PageText(HTMLParser):
    """Visible text of a rendered wiki page, without notes and navigation."""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.parts = []
        self.skip = []              # stack of booleans, one per open element

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "img", "hr", "meta", "link", "input", "wbr"):
            return
        classes = set((dict(attrs).get("class") or "").split())
        hidden = tag in ("style", "script", "sup") or bool(classes & _SKIP_CLASSES)
        self.skip.append(hidden or (self.skip[-1] if self.skip else False))

    def handle_endtag(self, tag):
        if tag in ("br", "img", "hr", "meta", "link", "input", "wbr"):
            return
        if self.skip:
            self.skip.pop()

    def handle_data(self, data):
        if not (self.skip and self.skip[-1]):
            self.parts.append(data)


def page_text(html):
    parser = _PageText()
    parser.feed(html)
    return " ".join(parser.parts)


def ngrams(tokens, n=RUN):
    return set(tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1))


class Fame(object):
    """Word runs from the Wikiquote pages, by work."""

    def __init__(self, works):
        manifest = texts.read_manifest()
        item = next(i for i in manifest["items"] if i["id"] == "wq_fame")
        by_title = dict((p["title"], p) for p in item["pages"])
        self.runs = {}
        self.has_work = {}
        for work in works:
            runs = {}
            for title in work["wikiquote"]:
                page = by_title[title]
                html = texts._read(item["dest_dir"] + "/" + page["file"])
                for run in ngrams(words(page_text(html))):
                    runs.setdefault(run, title)
            self.runs[work["id"]] = runs
            self.has_work[work["id"]] = bool(work["wikiquote_has_work"])

    def label(self, work_id, early_text, late_text):
        """(fame, evidence): the label and, if famous, the page and the run matched."""
        runs = self.runs[work_id]
        for text in (early_text, late_text):
            for run in sorted(ngrams(words(text))):
                if run in runs:
                    return "famous", "%s: %s" % (runs[run], " ".join(run))
        return ("moderate" if self.has_work[work_id] else "obscure"), ""


def main(argv=None):
    import candidates

    argparse.ArgumentParser(description=__doc__.split("\n")[0]).parse_args(argv)
    works = candidates.load_works()
    fame = Fame(works)
    for work in works:
        print("%-26s pages %-55s runs %6d  own page or section: %s" % (
            work["id"], ", ".join(work["wikiquote"]), len(fame.runs[work["id"]]), work["wikiquote_has_work"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
