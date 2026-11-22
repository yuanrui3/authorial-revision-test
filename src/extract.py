#!/usr/bin/env python3
"""Build data/pairs/pilot.jsonl, the 20 milestone 1 pairs, from data/pairs/selection.json.

Usage (from the project root):

    python3 -I src/extract.py            # write pilot.jsonl
    python3 -I src/extract.py --show     # also print every pair for reading

selection.json says where each passage starts and ends (two short anchors per
side) and carries the judgments made by hand: genre, fame, change types, and
whether the pair was checked against the raw file. Every word of passage text in
pilot.jsonl is cut from a file in data/raw/ by this script.

A pair is refused, and nothing is written, if a version is outside 40 to 200
words, if the two versions have the same words once case and punctuation are set
aside, or if they share too little to be one passage.
"""

import argparse
import difflib
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from normalize import words, word_count  # noqa: E402
import texts  # noqa: E402

ROOT = texts.ROOT
SELECTION = os.path.join(ROOT, "data", "pairs", "selection.json")
PAIRS = os.path.join(ROOT, "data", "pairs", "pilot.jsonl")

MIN_WORDS, MAX_WORDS = 40, 200
MIN_SIMILARITY = 0.30
MIN_CHANGED_TOKENS = 3

CHANGE_TYPES = {"cut", "expansion", "substitution", "reordering"}
FAME = {"famous", "moderate", "obscure"}
GENRES = {"poetry", "prose"}

_SPACED_CONTRACTION = re.compile(r"(?<=\w) (?=(?:n't|'d|'ve|'s|'ll|'re|'m)\b)")


def apply_house_style(text, rules):
    """Undo a printer's convention that the other edition does not share."""
    if "spaced_contractions" in rules:
        # The New York Edition prints "did n't", "she 'd". Join them.
        text = _SPACED_CONTRACTION.sub("", text)
    return text


def token_changes(early, late):
    """Number of word tokens removed plus added between the two versions."""
    a, b = words(early), words(late)
    changed = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            changed += (i2 - i1) + (j2 - j1)
    return changed


def similarity(early, late):
    return difflib.SequenceMatcher(None, words(early), words(late), autojunk=False).ratio()


def source_url(item, raw_file):
    """Public page for the file a passage came from."""
    if item["kind"] == "file":
        return item["landing"]
    page = next(p for p in item["pages"] if raw_file.endswith("/" + p["file"]))
    title = (item["title_prefix"] + page["title"]).replace(" ", "_")
    return "https://en.wikisource.org/wiki/" + urllib.parse.quote(title, safe="/:()',!")


def raw_checksum(item, raw_file):
    if item["kind"] == "file":
        return item["sha256"]
    page = next(p for p in item["pages"] if raw_file.endswith("/" + p["file"]))
    return page["sha256"]


def build_side(spec, sources):
    source = sources[spec["source"]]
    found = source.locate(spec["start"], spec["end"], section=spec.get("section"))
    if len(found["raw_files"]) != 1:
        raise ValueError("passage spans more than one raw file: %s" % found["raw_files"])
    item = source.meta
    side = {
        "edition": item["edition"],
        "edition_stated": bool(item["edition_stated"]),
        "text": apply_house_style(found["text"], item.get("house_style", [])),
        "text_original": found["text_original"],
        "source_url": source_url(item, found["raw_file"]),
        "raw_file": "data/raw/" + found["raw_file"],
        "raw_sha256": raw_checksum(item, found["raw_file"]),
        "section": found["section"],
    }
    if found["lines"]:
        side["raw_lines"] = found["lines"]
    if found["pages"]:
        side["scan_pages"] = found["pages"]
    return side, found["kinds"]


def build_pair(entry, sources):
    for key, allowed in (("genre", GENRES), ("fame", FAME)):
        if entry[key] not in allowed:
            raise ValueError("%s: %s must be one of %s" % (entry["pair_id"], key, sorted(allowed)))
    if not entry["change_types"] or not set(entry["change_types"]) <= CHANGE_TYPES:
        raise ValueError("%s: change_types must be drawn from %s" % (entry["pair_id"], sorted(CHANGE_TYPES)))
    early, early_kinds = build_side(entry["early"], sources)
    late, late_kinds = build_side(entry["late"], sources)
    wanted_kind = "verse" if entry["genre"] == "poetry" else "prose"
    if early_kinds != [wanted_kind] or late_kinds != [wanted_kind]:
        raise ValueError("%s: genre %s but blocks are %s / %s" % (entry["pair_id"], entry["genre"], early_kinds, late_kinds))
    counts = {"early": word_count(early["text"]), "late": word_count(late["text"])}
    for side, n in counts.items():
        if not MIN_WORDS <= n <= MAX_WORDS:
            raise ValueError("%s: %s version has %d words, outside %d to %d" % (entry["pair_id"], side, n, MIN_WORDS, MAX_WORDS))
    changed = token_changes(early["text"], late["text"])
    if changed < MIN_CHANGED_TOKENS:
        raise ValueError("%s: only %d word tokens differ; not a substantive change" % (entry["pair_id"], changed))
    ratio = similarity(early["text"], late["text"])
    if ratio < MIN_SIMILARITY:
        raise ValueError("%s: similarity %.2f; not recognizably one passage" % (entry["pair_id"], ratio))
    return {
        "pair_id": entry["pair_id"],
        "author": entry["author"],
        "work": entry["work"],
        "genre": entry["genre"],
        "early": early,
        "late": late,
        "change_types": entry["change_types"],
        "word_counts": counts,
        "fame": entry["fame"],
        "normalized": True,
        "checked_by_hand": bool(entry.get("checked_by_hand", False)),
        "transcription_checked": bool(entry.get("transcription_checked", False)),
        "similarity": round(ratio, 3),
        "tokens_changed": changed,
        "note": entry.get("note", ""),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--show", action="store_true", help="print each pair for reading")
    args = parser.parse_args(argv)

    with open(SELECTION, encoding="utf-8") as handle:
        selection = json.load(handle)
    needed = sorted(set(e[side]["source"] for e in selection["pairs"] for side in ("early", "late")))
    sources = dict((sid, texts.load_source(sid)) for sid in needed)

    seen = set()
    pairs = []
    for entry in selection["pairs"]:
        if entry["pair_id"] in seen:
            raise ValueError("duplicate pair_id %s" % entry["pair_id"])
        seen.add(entry["pair_id"])
        pairs.append(build_pair(entry, sources))

    with open(PAIRS, "w", encoding="utf-8") as handle:
        for pair in pairs:
            handle.write(json.dumps(pair, ensure_ascii=False, sort_keys=False) + "\n")

    for pair in pairs:
        print("%-28s %-6s words %3d/%3d  sim %.2f  changed %3d  %s%s" % (
            pair["pair_id"], pair["genre"], pair["word_counts"]["early"], pair["word_counts"]["late"],
            pair["similarity"], pair["tokens_changed"], ",".join(pair["change_types"]),
            "" if pair["checked_by_hand"] else "  [not hand-checked]"))
        if args.show:
            for side in ("early", "late"):
                where = pair[side].get("raw_lines") or pair[side].get("scan_pages")
                print("  %s  %s  %s" % (side.upper(), pair[side]["raw_file"], where))
                print("    " + pair[side]["text"].replace("\n", "\n    "))
            print()
    print("%d pairs written to %s" % (len(pairs), os.path.relpath(PAIRS, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
