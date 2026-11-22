#!/usr/bin/env python3
"""Fetch the raw source texts listed in data/raw_manifest.json into data/raw/.

Usage (run from the project root):

    python3 -I src/download.py            # fetch what is missing, verify checksums
    python3 -I src/download.py --record   # also write checksums of new files to the manifest
    python3 -I src/download.py --check    # verify files on disk, no network

Rules this script follows (see data/sources.md):

- Project Gutenberg files come from a mirror, never from www.gutenberg.org, one
  request at a time with a pause between requests.
- Wikisource and Wikiquote pages come through the MediaWiki API, in series,
  with maxlag set. A page with an `oldid` is fetched at that revision.
- The User-Agent names the script. It carries a contact only if FETCH_CONTACT is
  set in the environment.
- A file that is already on disk is never overwritten. If its checksum differs
  from the manifest the script says so and exits with status 1.

Wikisource pages can be edited after the retrieval date, so a later fetch may not
match the recorded checksum. The script reports that as a mismatch like any other.
"""

import argparse
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "data", "raw_manifest.json")
RAW_DIR = os.path.join(ROOT, "data", "raw")

PAUSE_SECONDS = {"file": 2.0, "mediawiki": 1.0, "files": 2.0}
TIMEOUT = 60
MAX_TRIES = 4


def user_agent():
    base = "revision-pairs-fetch/0.1 (research script; serial requests"
    contact = os.environ.get("FETCH_CONTACT", "").strip()
    if contact:
        base += "; " + contact
    return base + ")"


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def http_get(url):
    """GET a URL with retries. Returns the body as bytes."""
    last_error = None
    for attempt in range(MAX_TRIES):
        req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read()
        except urllib.error.HTTPError as err:
            last_error = err
            retry_after = err.headers.get("Retry-After") if err.headers else None
            if err.code in (429, 503) or retry_after:
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 5.0 * (attempt + 1)
                time.sleep(min(wait, 60.0))
                continue
            raise
        except (urllib.error.URLError, OSError) as err:
            last_error = err
            time.sleep(5.0 * (attempt + 1))
    raise RuntimeError("gave up on %s: %s" % (url, last_error))


def fetch_mediawiki(api, title, oldid=None):
    """Return the rendered HTML of a wiki page as bytes.

    With `oldid`, the page is rendered as it stood at that revision, so the
    checksum stays stable when the page is edited later.
    """
    params = {
        "action": "parse",
        "prop": "text",
        "format": "json",
        "formatversion": "2",
        "disablelimitreport": "1",
        "disableeditsection": "1",
        "disabletoc": "1",
        "maxlag": "5",
    }
    if oldid is not None:
        params["oldid"] = str(oldid)
    else:
        params["page"] = title
    url = api + "?" + urllib.parse.urlencode(params)
    for attempt in range(MAX_TRIES):
        payload = json.loads(http_get(url).decode("utf-8"))
        if "error" in payload:
            if payload["error"].get("code") == "maxlag":
                time.sleep(5.0 * (attempt + 1))
                continue
            raise RuntimeError("API error for %r: %s" % (title, payload["error"]))
        return payload["parse"]["text"].encode("utf-8")
    raise RuntimeError("API stayed lagged for %r" % title)


def expand(manifest):
    """Flatten the manifest into one record per file on disk.

    Each record is (entry, kind, dest, fetch_args) where entry is the dict in the
    manifest that holds sha256, bytes and retrieved for that file.
    """
    records = []
    for item in manifest["items"]:
        if item["kind"] == "file":
            records.append((item, "file", item["dest"], {"url": item["url"]}))
        elif item["kind"] == "files":
            # Several files under one base URL, each with its own checksum.
            for f in item["files"]:
                records.append((f, "files", item["dest_dir"] + "/" + f["file"],
                                {"url": item["base_url"] + f["file"]}))
        elif item["kind"] == "mediawiki":
            for page in item["pages"]:
                dest = item["dest_dir"] + "/" + page["file"]
                args = {"api": item["api"], "title": item["title_prefix"] + page["title"],
                        "oldid": page.get("oldid")}
                records.append((page, "mediawiki", dest, args))
        else:
            raise ValueError("unknown kind %r in manifest" % item["kind"])
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--record", action="store_true",
                        help="write checksums of newly fetched files to the manifest")
    parser.add_argument("--check", action="store_true",
                        help="verify files on disk against the manifest, no network")
    args = parser.parse_args(argv)

    with open(MANIFEST, encoding="utf-8") as handle:
        manifest = json.load(handle)

    state = {"problems": 0, "changed": False}
    try:
        run(manifest, args, state)
    finally:
        # Save what was recorded even if a later fetch fails.
        if state["changed"]:
            with open(MANIFEST, "w", encoding="utf-8") as handle:
                json.dump(manifest, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            print("manifest updated")

    if state["problems"]:
        print("%d problem(s)" % state["problems"])
        return 1
    print("all files present and verified")
    return 0


def run(manifest, args, state):
    today = datetime.date.today().isoformat()
    problems = 0
    changed = False
    last_fetch = {}

    for entry, kind, dest, fetch_args in expand(manifest):
        state["problems"], state["changed"] = problems, changed
        path = os.path.join(RAW_DIR, *dest.split("/"))
        expected = entry.get("sha256")

        if os.path.exists(path):
            with open(path, "rb") as handle:
                actual = sha256_bytes(handle.read())
            if expected is None and args.record:
                entry["sha256"] = actual
                entry["bytes"] = os.path.getsize(path)
                entry["retrieved"] = datetime.date.fromtimestamp(os.path.getmtime(path)).isoformat()
                changed = True
                print("recorded    %s (already on disk)" % dest)
            elif expected is None:
                print("UNRECORDED  %s (on disk, no checksum in manifest)" % dest)
                problems += 1
            elif actual == expected:
                print("ok          %s" % dest)
            else:
                print("MISMATCH    %s (on disk %s, manifest %s)" % (dest, actual[:12], expected[:12]))
                problems += 1
            continue

        if args.check:
            print("MISSING     %s" % dest)
            problems += 1
            continue

        wait = PAUSE_SECONDS[kind] - (time.time() - last_fetch.get(kind, 0.0))
        if wait > 0:
            time.sleep(wait)
        if kind in ("file", "files"):
            data = http_get(fetch_args["url"])
        else:
            data = fetch_mediawiki(fetch_args["api"], fetch_args["title"], fetch_args["oldid"])
        last_fetch[kind] = time.time()

        actual = sha256_bytes(data)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".part"
        with open(tmp, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)

        if expected is None:
            if args.record:
                entry["sha256"] = actual
                entry["bytes"] = len(data)
                entry["retrieved"] = today
                changed = True
                print("fetched     %s (%d bytes, recorded)" % (dest, len(data)))
            else:
                print("UNRECORDED  %s (%d bytes; rerun with --record)" % (dest, len(data)))
                problems += 1
        elif actual == expected:
            print("fetched     %s (%d bytes, checksum ok)" % (dest, len(data)))
        else:
            print("MISMATCH    %s (fetched %s, manifest %s; the source changed upstream)"
                  % (dest, actual[:12], expected[:12]))
            problems += 1

    state["problems"], state["changed"] = problems, changed


if __name__ == "__main__":
    sys.exit(main())
