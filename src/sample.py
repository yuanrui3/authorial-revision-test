#!/usr/bin/env python3
"""Draw the benchmark pairs at random from the eligible candidates.

Usage (from the project root):

    python3 -I src/sample.py

Reads data/pairs/candidates.jsonl and writes data/pairs/sample.json. For each
author, the eligible candidates are put in a random order with a fixed seed, and
the first CAP of them that are still eligible and that a hand check has not
removed are the sample (docs/spec.md section 7). Removals are kept in
sample.json under "removed", each with its reason. No pair is added by hand.

The first draw is a function of the seed and the list of eligible candidates.
Once drawn, the order is kept: a candidate that later becomes ineligible (a
transcription slip found in it, say) is listed under "skipped" and the next one
in the order takes its place, and a candidate that becomes eligible later is
added at the end in an order drawn with the same seed. So a correction replaces
one pair instead of reshuffling the sample.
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
    """The ids in the sample, in order: per work, the first CAP that are neither
    removed by a hand check nor skipped as no longer eligible."""
    out = []
    removed = sample.get("removed", {})
    skipped = sample.get("skipped", {})
    for work_id, entry in sample["works"].items():
        kept = [cid for cid in entry["order"] if cid not in removed and cid not in skipped]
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
                "random order, kept once drawn; the sample is the first 'cap' of each order that are in neither "
                "'removed' nor 'skipped'. 'skipped' lists candidates no longer eligible, with the reason. Rebuilt by "
                "src/sample.py; 'removed' is edited by hand after a hand check, with the reason.",
        "seed": SEED,
        "cap": CAP,
        "drawn": old.get("drawn", datetime.date.today().isoformat()),
        "candidates_sha256": hashlib.sha256(raw).hexdigest(),
        "works": {},
        "removed": old.get("removed", {}),
        "skipped": {},
    }
    reasons = dict((r["candidate_id"], r["reason"]) for r in records)
    for work in candidates.load_works():
        eligible = [r["candidate_id"] for r in records if r["work"] == work["id"] and r["eligible"]]
        eligible_set = set(eligible)
        previous = old.get("works", {}).get(work["id"], {}).get("order")
        if previous:
            seen = set(previous)
            added = [cid for cid in eligible if cid not in seen]
            order = previous + draw(added, SEED, work["id"] + ":added")
        else:
            order = draw(eligible, SEED, work["id"])
        for cid in order:
            if cid not in eligible_set:
                sample["skipped"][cid] = reasons.get(cid, "no longer a candidate")
        sample["works"][work["id"]] = {"author": work["author"], "eligible": len(eligible), "order": order}
    with open(SAMPLE, "w", encoding="utf-8") as handle:
        json.dump(sample, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    chosen = selected(sample)
    for work_id, entry in sample["works"].items():
        n = sum(1 for cid in chosen if cid.startswith(work_id + "-"))
        print("%-26s eligible %4d  drawn %3d" % (work_id, entry["eligible"], n))
    print("%d pairs in the sample, %d removed by hand check, %d skipped as no longer eligible; written to %s" % (
        len(chosen), len(sample["removed"]), len(sample["skipped"]), os.path.relpath(SAMPLE, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
