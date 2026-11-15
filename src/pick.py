#!/usr/bin/env python3
"""Print the anchors for a run of blocks, for pasting into data/pairs/selection.json.

Usage (from the project root):

    python3 -I src/pick.py pg41445 96            # one block
    python3 -I src/pick.py pg9622 0 3            # blocks 0 to 3 inclusive

Block numbers are the ones src/align.py prints. The start anchor is the shortest
run of opening words that occurs once in the source; the end anchor is the
shortest run of closing words that makes Source.locate() return exactly these
blocks. Anchors are locators, copied by code from the raw file. They are never
typed from memory.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from normalize import normalize  # noqa: E402
import texts  # noqa: E402


def anchors_for(source, first, last):
    """Return {"source", "section", "start", "end"} for content blocks first..last."""
    blocks = source.content_blocks()[first:last + 1]
    if not blocks:
        raise IndexError("no blocks %d..%d in %s" % (first, last, source.id))
    wanted = texts.SEPARATOR.join(normalize(b.text) for b in blocks)
    tokens = wanted.split(" ")
    section = None
    for scoped in (False, True):
        section = blocks[0].section if scoped else None
        for n_start in range(4, min(len(tokens), 30) + 1):
            start = " ".join(tokens[:n_start])
            for n_end in range(3, min(len(tokens), 30) + 1):
                end = " ".join(tokens[-n_end:])
                try:
                    found = source.locate(start, end, section=section)
                except LookupError as err:
                    if "start anchor" in str(err):
                        break          # a longer start anchor is needed
                    continue           # try a longer end anchor
                if found["text"] == wanted:
                    return {"source": source.id, "section": section, "start": start, "end": end}
    raise LookupError("no unique anchors for blocks %d..%d of %s" % (first, last, source.id))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("source")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int, nargs="?")
    args = parser.parse_args(argv)
    last = args.first if args.last is None else args.last
    source = texts.load_source(args.source)
    print(json.dumps(anchors_for(source, args.first, last), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
