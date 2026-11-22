#!/usr/bin/env python3
"""Build data/pairs/pairs.jsonl, the benchmark dataset, from the raw files.

Usage (from the project root):

    python3 -I src/build.py              # write pairs.jsonl
    python3 -I src/build.py --show ID    # also print one pair for reading

Reads the sample (data/pairs/sample.json), the candidate list
(data/pairs/candidates.jsonl), the hand checks (data/pairs/checks.json) and the
transcription check (data/pairs/transcription_check.json). Every pair is cut
again from the raw files by the aligner; if a pair no longer measures as its
candidate record says, the build stops, because the candidate list is stale.

Run in this order after any change to the sources or the code:
src/candidates.py, src/transcheck.py, src/sample.py, src/editioncheck.py,
src/build.py.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import candidates  # noqa: E402
import changes  # noqa: E402
import extract  # noqa: E402
import fame  # noqa: E402
import sample  # noqa: E402
import spelling  # noqa: E402
import transcheck  # noqa: E402

EDITION_CHECK = os.path.join(candidates.ROOT, "data", "pairs", "edition_check.json")

ROOT = candidates.ROOT
PAIRS = os.path.join(ROOT, "data", "pairs", "pairs.jsonl")
CHECKS = os.path.join(ROOT, "data", "pairs", "checks.json")

_SAME = ("words", "similarity", "tokens_changed", "tokens_changed_levelled", "eligible")


def load_checks(path=CHECKS):
    """Hand checks of pairs in the sample. Checks of pairs that later left the
    sample are kept in the file under "dropped" and not used."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)["pairs"]


def build_side(source, blocks, text, original, levelled, trans_report, check):
    item = source.meta
    raw_file = blocks[0].raw_file
    side = {
        "edition": item["edition"],
        "edition_stated": bool(item["edition_stated"]),
        "text": text,
        "text_original": original,
        "text_levelled": levelled,
        "source_url": extract.source_url(item, raw_file),
        "raw_file": "data/raw/" + raw_file,
        "raw_sha256": extract.raw_checksum(item, raw_file),
        "section": blocks[0].section,
    }
    side.update(candidates.where(blocks))
    how = []
    if transcheck.side_checked(trans_report, source.id, side.get("raw_lines")):
        how.append("compared word by word with %s" % trans_report[source.id]["second"])
    if check:
        how.append(check)
    side["transcription_check"] = "; ".join(how)
    return side


def load_edition_check(path=EDITION_CHECK):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def build_pair(aligned, record, leveller, trans_report, check, edition_check=None):
    work = aligned["work"]
    e_ids = list(range(record["early_blocks"][0], record["early_blocks"][1] + 1))
    l_ids = list(range(record["late_blocks"][0], record["late_blocks"][1] + 1))
    again, t = candidates.evaluate(aligned, e_ids, l_ids, leveller)
    for key in _SAME:
        if again[key] != record[key]:
            raise ValueError("%s: %s is %r now, %r in candidates.jsonl; rerun src/candidates.py"
                             % (record["candidate_id"], key, again[key], record[key]))
    eb = [aligned["e_blocks"][k] for k in e_ids]
    lb = [aligned["l_blocks"][k] for k in l_ids]
    early_scan = (check or {}).get("early_scan", "")
    if edition_check and edition_check.get("compared_with") == aligned["early"].id and \
            edition_check["pairs"].get(record["candidate_id"], {}).get("found"):
        early_scan = "; ".join(x for x in (early_scan, "compared word by word with the OCR of the 1877 Osgood "
                                           "scan (%s); every disagreement read" % edition_check["source"]) if x)
    early = build_side(aligned["early"], eb, t["early"], t["early_original"], t["early_levelled"],
                       trans_report, early_scan)
    late = build_side(aligned["late"], lb, t["late"], t["late_original"], t["late"],
                      trans_report, (check or {}).get("late_scan", ""))
    return {
        "pair_id": record["candidate_id"],
        "author": work["author"],
        "work": work["work"],
        "genre": work["genre"],
        "early": early,
        "late": late,
        "change_types": changes.change_types(t["early_levelled"], t["late"]),
        "word_counts": {"early": record["words"][0], "late": record["words"][1]},
        "fame": record["fame"],
        "fame_evidence": record["fame_evidence"],
        "normalized": True,
        "checked_by_hand": bool(check and check.get("checked_by_hand")),
        "transcription_checked": bool(early["transcription_check"] and late["transcription_check"]),
        "similarity": record["similarity"],
        "tokens_changed": record["tokens_changed"],
        "tokens_changed_levelled": record["tokens_changed_levelled"],
        "blocks": {"early": record["blocks"][0], "late": record["blocks"][1]},
        "note": (check or {}).get("note", ""),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--show", help="print this pair")
    args = parser.parse_args(argv)

    with open(sample.SAMPLE, encoding="utf-8") as handle:
        drawn = json.load(handle)
    with open(candidates.CANDIDATES, encoding="utf-8") as handle:
        records = dict((r["candidate_id"], r) for r in map(json.loads, handle))
    chosen = set(sample.selected(drawn))
    checks = load_checks()
    unknown = sorted(set(checks) - chosen)
    if unknown:
        raise ValueError("hand checks for pairs not in the sample: %s" % unknown)
    leveller = spelling.Leveller.from_table()
    trans_report = transcheck.load()
    edition_check = load_edition_check()

    pairs = []
    for work in candidates.load_works():
        ids = sorted(cid for cid in chosen if records[cid]["work"] == work["id"])
        if not ids:
            continue
        aligned = candidates.align_work(work)
        for cid in ids:
            if not records[cid]["eligible"]:
                raise ValueError("%s is in the sample but not eligible" % cid)
            pairs.append(build_pair(aligned, records[cid], leveller, trans_report, checks.get(cid), edition_check))

    with open(PAIRS, "w", encoding="utf-8") as handle:
        for pair in pairs:
            handle.write(json.dumps(pair, ensure_ascii=False) + "\n")

    by = {}
    for p in pairs:
        b = by.setdefault(p["author"], [0, 0, 0])
        b[0] += 1
        b[1] += p["checked_by_hand"]
        b[2] += p["transcription_checked"]
    for author, (n, hand, trans) in by.items():
        print("%-24s pairs %3d  checked by hand %3d  transcription checked %3d" % (author, n, hand, trans))
    print("%d pairs written to %s" % (len(pairs), os.path.relpath(PAIRS, ROOT)))
    if args.show:
        pair = next(p for p in pairs if p["pair_id"] == args.show)
        print(json.dumps(pair, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
