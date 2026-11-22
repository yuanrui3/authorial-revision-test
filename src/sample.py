#!/usr/bin/env python3
"""Draw the benchmark pairs at random from the eligible candidates.

Usage (from the project root):

    python3 -I src/sample.py

Reads data/pairs/candidates.jsonl and writes data/pairs/sample.json. For each
author, the eligible candidates are put in a random order with a fixed seed, and
the first CAP of them that a hand check has not removed are the sample
(docs/spec.md section 7). Removals are kept in sample.json under "removed", each
with its reason, and survive a rerun. No pair is added by hand.

The order is a function of the seed and the list of eligible candidates only, so
the same inputs always give the same sample.
"""

import datetime
import hashlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import candidates  # noqa: E402

ROOT = candidates.ROOT
SAMPLE = os.path.join(ROOT, "data", "pairs", "sample.json")
SEED = 20261122
CAP = 75


def draw(eligible_ids, seed=SEED, salt=""):
    """A random order of the eligible ids, fixed by the seed."""
    ids = sorted(eligible_ids)
    rng = random.Random("%d:%s" % (seed, salt))
    rng.shuffle(ids)
    return ids


def selected(sample):
    """The ids in the sample, in order: per work, the first CAP not removed."""
    out = []
    removed = sample.get("removed", {})
    for work_id, entry in sample["works"].items():
        kept = [cid for cid in entry["order"] if cid not in removed]
        out.extend(kept[:sample["cap"]])
    return out


def main():
    with open(candidates.CANDIDATES, "rb") as handle:
        raw = handle.read()
    records = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    old = {}
    if os.path.exists(SAMPLE):
        with open(SAMPLE, encoding="utf-8") as handle:
            old = json.load(handle)
    sample = {
        "note": "Random draw of pairs per author (docs/spec.md section 7). 'order' is every eligible candidate in "
                "random order; the sample is the first 'cap' of each order that are not in 'removed'. Rebuilt by "
                "src/sample.py; 'removed' is edited by hand after a hand check, with the reason.",
        "seed": SEED,
        "cap": CAP,
        "drawn": old.get("drawn", datetime.date.today().isoformat()),
        "candidates_sha256": hashlib.sha256(raw).hexdigest(),
        "works": {},
        "removed": old.get("removed", {}),
    }
    for work in candidates.load_works():
        eligible = [r["candidate_id"] for r in records if r["work"] == work["id"] and r["eligible"]]
        sample["works"][work["id"]] = {"author": work["author"], "eligible": len(eligible),
                                       "order": draw(eligible, SEED, work["id"])}
    if old and old.get("candidates_sha256") != sample["candidates_sha256"]:
        print("note: candidates.jsonl changed since the last draw; the order is redrawn from it")
    with open(SAMPLE, "w", encoding="utf-8") as handle:
        json.dump(sample, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    chosen = selected(sample)
    for work_id, entry in sample["works"].items():
        n = sum(1 for cid in chosen if cid.startswith(work_id + "-"))
        print("%-26s eligible %4d  drawn %3d" % (work_id, entry["eligible"], n))
    print("%d pairs in the sample, %d removed by hand check; written to %s" % (
        len(chosen), len(sample["removed"]), os.path.relpath(SAMPLE, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
