#!/usr/bin/env python3
"""Run a model on the benchmark pairs, with a cache, resume and a cost check.

Usage (from the project root):

    python3 -I src/run.py --model haiku-5.5 --estimate         # print the estimate; send nothing
    python3 -I src/run.py --model haiku-5.5 --per-author 2     # a small smoke run
    python3 -I src/run.py --model haiku-5.5                    # every pair, one call at a time
    python3 -I src/run.py --model haiku-5.5 --batch            # submit a Message Batch (half price),
                                                               # or collect one submitted earlier

Model settings are in src/models.py. For each pair the runner plans:

- t1 on `text`, in both orders (A = early, then A = late);
- t1 on `text_levelled`, in both orders; where the levelled prompt is the same
  as the plain one, the request is the same and its reply is reused;
- t2 on `text`, in both orders;
- the recognition probe on `text`, once, in an order fixed per pair.

Every reply is cached on disk under results/cache/ (not in git), keyed by a
hash of the request, as soon as it arrives. A rerun sends only what is not
cached, so an interrupted run resumes and a finished one costs nothing to
repeat.

Before anything is sent, the cost is estimated and written to the run log,
results/run_log.md, and the run stops if the estimate is above --max-cost
(default $2.00): CLAUDE.md asks for the owner's approval before a run of more
than a few dollars. After the run the measured tokens and cost are added.

At the end, results/judgments.csv is rewritten for this model setting from the
cache: one row per planned call that has a reply, with the answer read from it.
Scoring (src/score.py) reads that file, not the cache.
"""

import argparse
import collections
import concurrent.futures
import csv
import datetime
import hashlib
import json
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import backends  # noqa: E402
import models  # noqa: E402
import prompts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = os.path.join(ROOT, "data", "pairs", "pairs.jsonl")
JUDGMENTS = os.path.join(ROOT, "results", "judgments.csv")
CACHE = os.path.join(ROOT, "results", "cache")
RUN_LOG = os.path.join(ROOT, "results", "run_log.md")
ENV = os.path.join(ROOT, ".env")

CHARS_PER_TOKEN = 3.5      # assumed for the estimate until replies have been measured
MIN_MEASURED = 20          # replies of a task needed before measured figures replace assumed ones
DEFAULT_MAX_COST = 2.00    # dollars; above this a run needs --max-cost from the owner

VARIANTS = {"t1": [("text", "text"), ("levelled", "text_levelled")], "t2": [("text", "text")],
            "probe": [("text", "text")]}

Call = collections.namedtuple("Call", "task variant pair_id author order a_is prompt body key")

FIELDS = ["model", "model_id", "task", "variant", "pair_id", "author", "order", "a_is", "answer", "choice",
          "correct", "named_author", "named_work", "reply", "stop_reason", "input_tokens", "output_tokens",
          "prompt_version", "cache_key"]


def load_pairs(path=PAIRS):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def request_body(config, prompt):
    body = {"model": config.get("model", config["name"]), "max_tokens": config.get("max_tokens", 300)}
    body.update(config.get("params", {}))
    body["messages"] = [{"role": "user", "content": prompt}]
    return body


def cache_key(config, body):
    canonical = json.dumps({"backend": config["backend"], "body": body}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def plan(pairs, config, tasks=prompts.TASKS):
    """Every call for these pairs and tasks, in a fixed order."""
    calls = []
    for pair in pairs:
        for task in tasks:
            for variant, field in VARIANTS[task]:
                firsts = ["early", "late"] if task != "probe" else [prompts.probe_order(pair["pair_id"])]
                for first in firsts:
                    second = "late" if first == "early" else "early"
                    prompt = prompts.render(task, pair[first][field], pair[second][field])
                    body = request_body(config, prompt)
                    calls.append(Call(task, variant, pair["pair_id"], pair["author"], first + "_first", first,
                                      prompt, body, cache_key(config, body)))
    return calls


def _path(cache_dir, key):
    return os.path.join(cache_dir, key[:2], key + ".json")


def load_cached(cache_dir, key):
    path = _path(cache_dir, key)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_cached(cache_dir, key, record):
    path = _path(cache_dir, key)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.%d.tmp" % (path, os.getpid(), threading.get_ident())
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False)
    os.replace(tmp, path)


def reply_of(response):
    """(text, stop_reason, input tokens, output tokens) of a Messages API response."""
    text = "".join(b.get("text", "") for b in response.get("content", []) if b.get("type") == "text")
    usage = response.get("usage") or {}
    tokens_in = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                 "cache_read_input_tokens"))
    return text, response.get("stop_reason", ""), tokens_in, usage.get("output_tokens") or 0


def unique(calls):
    seen, out = set(), []
    for call in calls:
        if call.key not in seen:
            seen.add(call.key)
            out.append(call)
    return out


def cost(config, tokens_in, tokens_out, batch=False):
    p_in, p_out = config["price"]
    return (tokens_in * p_in + tokens_out * p_out) / 1e6 * (0.5 if batch else 1.0)


def estimate(config, todo, done_records, batch=False):
    """Tokens and dollars for the requests in todo. Uses figures measured on
    replies already cached for this setting where there are enough of them."""
    by_task = collections.defaultdict(list)
    for call, record in done_records:
        _, _, tokens_in, tokens_out = reply_of(record["response"])
        by_task[call.task].append((len(call.prompt), tokens_in, tokens_out))
    measured_all = [m for ms in by_task.values() for m in ms]
    chars_per_token = CHARS_PER_TOKEN
    basis = []
    if len(measured_all) >= MIN_MEASURED:
        chars_per_token = sum(m[0] for m in measured_all) / float(sum(m[1] for m in measured_all))
        basis.append("%.2f characters per input token, measured on %d replies" % (chars_per_token, len(measured_all)))
    else:
        basis.append("an assumed %.1f characters per input token" % CHARS_PER_TOKEN)
    tokens_in = tokens_out = 0
    assumed = set()
    for call in todo:
        tokens_in += len(call.prompt) / chars_per_token
        ms = by_task.get(call.task, [])
        if len(ms) >= MIN_MEASURED:
            tokens_out += sum(m[2] for m in ms) / float(len(ms))
        else:
            tokens_out += prompts.REPLY_TOKENS[call.task] + config.get("thinking_tokens", 0)
            assumed.add(call.task)
    if assumed:
        basis.append("assumed output tokens per call for %s (%s%s)" % (
            ", ".join(sorted(assumed)), ", ".join("%s %d" % (t, prompts.REPLY_TOKENS[t]) for t in sorted(assumed)),
            " plus %d for thinking" % config["thinking_tokens"] if config.get("thinking_tokens") else ""))
    if len(assumed) < len(set(c.task for c in todo)):
        basis.append("measured output tokens for the other tasks")
    tokens_in, tokens_out = int(round(tokens_in)), int(round(tokens_out))
    return {"requests": len(todo), "input_tokens": tokens_in, "output_tokens": tokens_out,
            "cost": cost(config, tokens_in, tokens_out, batch), "basis": "; ".join(basis), "batch": batch}


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def log(path, text):
    if path is None:
        return
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        if new:
            handle.write("# Run log\n\nOne entry per model run (CLAUDE.md, hard rule 3): the cost estimate written "
                         "before anything is sent, then the tokens and cost measured. Written by src/run.py. "
                         "Prices are in US dollars per million tokens.\n")
        handle.write(text)


def log_start(path, config, mode, pairs, tasks, calls, todo, est):
    lines = ["", "## %s: %s, %s" % (_now(), config["name"], mode), ""]
    if config.get("model"):
        lines.append("- Model: `%s`, %s. max_tokens %d. Price $%.2f in, $%.2f out%s." % (
            config["model"], config.get("note", ""), config.get("max_tokens", 0), config["price"][0],
            config["price"][1], ", halved for a batch" if est["batch"] else ""))
    lines.append("- Planned: %d calls (%d distinct requests) for %d pairs; tasks %s; prompts %s. "
                 "Already cached: %d. To send: %d." % (
                     len(calls), len(unique(calls)), len(set(c.pair_id for c in calls)), ", ".join(tasks),
                     prompts.VERSION, len(unique(calls)) - len(todo), len(todo)))
    lines.append("- Estimate before sending: %s input and %s output tokens, $%.2f. Basis: %s." % (
        format(est["input_tokens"], ","), format(est["output_tokens"], ","), est["cost"], est["basis"]))
    log(path, "\n".join(lines) + "\n")


def log_end(path, config, sent, answered, errors, tokens_in, tokens_out, batch, note=""):
    kinds = collections.Counter("%s %s" % (e.status or "connection", e.kind) for e in errors)
    lines = ["- Done %s: %d sent, %d answered, %d errors%s. Measured: %s input and %s output tokens, $%.2f.%s" % (
        _now(), sent, answered, len(errors),
        " (%s)" % ", ".join("%s x%d" % kv for kv in sorted(kinds.items())) if kinds else "",
        format(tokens_in, ","), format(tokens_out, ","), cost(config, tokens_in, tokens_out, batch),
        " " + note if note else "")]
    log(path, "\n".join(lines) + "\n")


def make_backend(config, env_path=ENV):
    if config["backend"] == "fake":
        return backends.FakeBackend(config["rule"])
    return backends.AnthropicBackend.from_env_file(env_path)


def run_direct(config, backend, todo, cache_dir, workers=4, progress=print):
    """Send each request once; cache each reply as it arrives. Returns
    (answered records, errors). A request the API rejects as invalid (400, 401,
    403, 404) stops the run, since every other request would fail the same way."""
    answered, errors = [], []
    stop = threading.Event()
    lock = threading.Lock()

    def one(call):
        if stop.is_set():
            return
        try:
            response = backend.create(call.body)
        except backends.APIError as err:
            with lock:
                errors.append(err)
            if err.status in (400, 401, 403, 404) or err.kind == "refused":
                stop.set()
            return
        record = {"key": call.key, "backend": config["backend"], "request": call.body, "response": response,
                  "received": _now(), "via": "messages"}
        save_cached(cache_dir, call.key, record)
        with lock:
            answered.append(record)
            if len(answered) % 200 == 0:
                progress("  %d of %d answered" % (len(answered), len(todo)))

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(one, todo))
    if stop.is_set() and errors:
        progress("stopped: %s" % errors[0])
    return answered, errors


def _batches_path(cache_dir):
    return os.path.join(cache_dir, "batches.json")


def load_batches(cache_dir):
    path = _batches_path(cache_dir)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_batches(cache_dir, batches):
    os.makedirs(cache_dir, exist_ok=True)
    with open(_batches_path(cache_dir), "w", encoding="utf-8") as handle:
        json.dump(batches, handle, indent=1)


def run_batch(config, backend, calls, todo, cache_dir, run_log, est_args, progress=print):
    """Collect this setting's submitted batches if they have ended; otherwise
    submit the requests not cached as one new batch. Returns True when every
    planned request has a reply."""
    batches = load_batches(cache_dir)
    pending = [b for b in batches if b["model"] == config["name"] and not b.get("collected")]
    bodies = dict((c.key, c.body) for c in calls)
    for entry in pending:
        info = backend.batch(entry["id"])
        counts = info.get("request_counts", {})
        if info.get("processing_status") != "ended":
            progress("batch %s: %s, %s" % (entry["id"], info.get("processing_status"),
                                           ", ".join("%s %s" % kv for kv in sorted(counts.items()))))
            continue
        answered, failed, tokens_in, tokens_out = 0, collections.Counter(), 0, 0
        for line in backend.batch_results(info["results_url"]):
            result = line.get("result", {})
            if result.get("type") != "succeeded":
                failed[result.get("type", "unknown")] += 1
                continue
            key = line["custom_id"]
            response = result["message"]
            save_cached(cache_dir, key, {"key": key, "backend": config["backend"], "request": bodies.get(key),
                                         "response": response, "received": _now(), "via": "batch",
                                         "batch_id": entry["id"]})
            _, _, t_in, t_out = reply_of(response)
            answered, tokens_in, tokens_out = answered + 1, tokens_in + t_in, tokens_out + t_out
        entry["collected"] = _now()
        entry["answered"] = answered
        entry["failed"] = dict(failed)
        save_batches(cache_dir, batches)
        errors = [backends.APIError("batch", kind, "", False) for kind, n in failed.items() for _ in range(n)]
        # Its own heading: other runs may have been logged since the batch was submitted.
        log(run_log, "\n## %s: %s, batch %s collected\n\n" % (_now(), config["name"], entry["id"]))
        log_end(run_log, config, len(entry["keys"]), answered, errors, tokens_in, tokens_out, True)
        progress("batch %s collected: %d answered, %d not" % (entry["id"], answered, sum(failed.values())))
    if any(not b.get("collected") for b in batches if b["model"] == config["name"]):
        return False
    todo = [c for c in todo if load_cached(cache_dir, c.key) is None]
    if not todo:
        return True
    est = estimate(config, todo, est_args["done"], batch=True)
    check_cost(est, est_args["max_cost"])
    log_start(run_log, config, "batch", est_args["pairs"], est_args["tasks"], calls, todo, est)
    info = backend.submit_batch([(c.key, c.body) for c in todo])
    batches.append({"id": info["id"], "model": config["name"], "submitted": _now(), "keys": [c.key for c in todo]})
    save_batches(cache_dir, batches)
    log(run_log, "- Submitted as batch %s.\n" % info["id"])
    progress("submitted batch %s with %d requests; run the same command later to collect it" % (info["id"], len(todo)))
    return False


def check_cost(est, max_cost):
    if est["cost"] > max_cost:
        raise SystemExit("Estimated cost $%.2f is above --max-cost $%.2f. A run of more than a few dollars needs "
                         "the owner's approval (CLAUDE.md, hard rule 3); rerun with a higher --max-cost once given."
                         % (est["cost"], max_cost))


def judgment_rows(config, calls, cache_dir):
    rows = []
    for call in calls:
        record = load_cached(cache_dir, call.key)
        if record is None:
            continue
        text, stop, tokens_in, tokens_out = reply_of(record["response"])
        row = dict((f, "") for f in FIELDS)
        row.update({"model": config["name"], "model_id": record["response"].get("model", ""), "task": call.task,
                    "variant": call.variant, "pair_id": call.pair_id, "author": call.author, "order": call.order,
                    "a_is": call.a_is, "reply": text.strip(), "stop_reason": stop or "",
                    "input_tokens": tokens_in, "output_tokens": tokens_out, "prompt_version": prompts.VERSION,
                    "cache_key": call.key})
        if call.task == "probe":
            author, work = prompts.parse_probe(text)
            row["named_author"], row["named_work"] = author, work
        else:
            letter = prompts.parse_choice(text)
            if letter:
                b_is = "late" if call.a_is == "early" else "early"
                row["answer"] = letter
                row["choice"] = call.a_is if letter == "A" else b_is
                if call.task == "t1":
                    row["correct"] = int(row["choice"] == "late")
        rows.append(row)
    return rows


def write_judgments(path, name, rows):
    """Replace this setting's rows in the judgments file, keeping other models'."""
    kept = []
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as handle:
            kept = [r for r in csv.DictReader(handle) if r["model"] != name]
    allrows = kept + rows
    allrows.sort(key=lambda r: (r["model"], r["task"], r["variant"], r["pair_id"], r["order"]))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in allrows:
            writer.writerow(row)


def _shown(path):
    rel = os.path.relpath(path, ROOT)
    return path if rel.startswith("..") else rel


def select_pairs(pairs, per_author):
    if not per_author:
        return pairs
    count = collections.Counter()
    out = []
    for pair in pairs:
        if count[pair["author"]] < per_author:
            out.append(pair)
            count[pair["author"]] += 1
    return out


def main(argv=None, backend=None, progress=print):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--model", required=True, help="a setting in src/models.py")
    parser.add_argument("--tasks", default=",".join(prompts.TASKS), help="comma-separated: t1, t2, probe")
    parser.add_argument("--per-author", type=int, default=0, help="only the first N pairs of each author")
    parser.add_argument("--estimate", action="store_true", help="print the cost estimate and stop")
    parser.add_argument("--batch", action="store_true", help="use the Message Batches API (half price)")
    parser.add_argument("--max-cost", type=float, default=DEFAULT_MAX_COST, help="dollars; default %(default).2f")
    parser.add_argument("--workers", type=int, default=4, help="parallel requests (direct mode)")
    parser.add_argument("--pairs", default=PAIRS)
    parser.add_argument("--judgments", default=None, help="default results/judgments.csv")
    parser.add_argument("--cache", default=CACHE)
    parser.add_argument("--run-log", default=None, help="default results/run_log.md")
    parser.add_argument("--env", default=ENV)
    args = parser.parse_args(argv)

    config = models.get(args.model)
    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    for task in tasks:
        if task not in prompts.TASKS:
            raise SystemExit("unknown task %r" % task)
    fake = config["backend"] == "fake"
    if fake and args.judgments is None:
        raise SystemExit("a fake setting needs --judgments, so it never writes into results/judgments.csv")
    judgments = args.judgments or JUDGMENTS
    run_log = args.run_log or (None if fake else RUN_LOG)

    pairs = select_pairs(load_pairs(args.pairs), args.per_author)
    calls = plan(pairs, config, tasks)
    distinct = unique(calls)
    done = [(c, load_cached(args.cache, c.key)) for c in distinct]
    todo = [c for c, r in done if r is None]
    done = [(c, r) for c, r in done if r is not None]
    est = estimate(config, todo, done, batch=args.batch)
    progress("%s: %d calls planned for %d pairs (%d distinct requests); %d cached; %d to send" % (
        config["name"], len(calls), len(pairs), len(distinct), len(done), len(todo)))
    progress("estimate: %s input, %s output tokens, $%.2f%s (%s)" % (
        format(est["input_tokens"], ","), format(est["output_tokens"], ","), est["cost"],
        " at batch price" if args.batch else "", est["basis"]))
    if args.estimate:
        return 0

    if args.batch:
        if fake:
            raise SystemExit("fake settings have no batch mode")
        backend = backend or make_backend(config, args.env)
        run_batch(config, backend, calls, todo, args.cache, run_log,
                  {"done": done, "max_cost": args.max_cost, "pairs": pairs, "tasks": tasks}, progress)
    elif todo:
        check_cost(est, args.max_cost)
        backend = backend or make_backend(config, args.env)
        log_start(run_log, config, "direct", pairs, tasks, calls, todo, est)
        answered, errors = run_direct(config, backend, todo, args.cache, args.workers, progress)
        tokens = [reply_of(r["response"]) for r in answered]
        log_end(run_log, config, len(answered) + len(errors), len(answered), errors,
                sum(t[2] for t in tokens), sum(t[3] for t in tokens), False)
        progress("%d answered, %d errors" % (len(answered), len(errors)))

    # Rebuild this setting's judgments from everything cached for every pair and task.
    all_calls = plan(load_pairs(args.pairs), config, prompts.TASKS)
    rows = judgment_rows(config, all_calls, args.cache)
    write_judgments(judgments, config["name"], rows)
    invalid = sum(1 for r in rows if r["task"] != "probe" and not r["answer"])
    progress("%d judgments for %s written to %s (%d without a readable answer)" % (
        len(rows), config["name"], _shown(judgments), invalid))
    return 0


if __name__ == "__main__":
    sys.exit(main())
