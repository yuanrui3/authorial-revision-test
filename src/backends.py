"""How the runner reaches a model.

AnthropicBackend sends requests to Anthropic's Messages API and Message Batches
API over HTTPS with the standard library. The project's Pythons are 3.8 and 3.9,
which the current Anthropic SDK does not support, and the project keeps to the
standard library (CLAUDE.md), so the requests are built by hand from the API
reference (docs/decisions.md, 2026-11-22).

The API key is read from .env only (CLAUDE.md, hard rule 4), never from the
process environment, and never printed or logged. The base URL is
https://api.anthropic.com unless .env sets ANTHROPIC_BASE_URL; an
ANTHROPIC_BASE_URL in the process environment is ignored, so a proxy set for
another program never receives the key. Redirects are refused for the same
reason.

FakeBackend answers by a fixed rule and never touches the network. Tests and dry
runs use it.
"""

import json
import os
import random
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

from normalize import word_count

API_URL = "https://api.anthropic.com"
API_VERSION = "2026-10-21"
USER_AGENT = "authorial-revision-test-runner/1"


def read_env(path):
    """KEY=VALUE pairs from a .env file. Blank lines and comments are skipped;
    surrounding quotes are removed. Values are never printed."""
    values = {}
    if not os.path.exists(path):
        return values
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            key, sep, value = line.partition("=")
            if not sep:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key.strip()] = value
    return values


class APIError(Exception):
    """An error the API returned, or a connection that failed after retries."""

    def __init__(self, status, kind, message, retryable):
        Exception.__init__(self, "%s %s: %s" % (status or "connection", kind, message))
        self.status = status
        self.kind = kind
        self.message = message
        self.retryable = retryable


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _opener():
    return urllib.request.build_opener(_NoRedirect()).open


class AnthropicBackend:
    kind = "anthropic"

    def __init__(self, api_key, base_url=API_URL, opener=None, sleep=time.sleep, timeout=120, max_tries=6):
        if not api_key:
            raise SystemExit("No ANTHROPIC_API_KEY in .env. Add one there to run Anthropic models.")
        self._key = api_key
        self.base_url = base_url.rstrip("/")
        self._open = opener or _opener()
        self._sleep = sleep
        self.timeout = timeout
        self.max_tries = max_tries

    def __repr__(self):
        return "AnthropicBackend(%s)" % self.base_url

    @classmethod
    def from_env_file(cls, path, **kwargs):
        env = read_env(path)
        return cls(env.get("ANTHROPIC_API_KEY", ""), env.get("ANTHROPIC_BASE_URL", API_URL), **kwargs)

    def _send(self, method, url, body=None):
        if urllib.parse.urlsplit(url).netloc != urllib.parse.urlsplit(self.base_url).netloc:
            raise APIError(None, "refused", "not sending the key to another host: %s" % url, False)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"x-api-key": self._key, "anthropic-version": API_VERSION,
                   "content-type": "application/json", "user-agent": USER_AGENT}
        for attempt in range(self.max_tries):
            last = attempt == self.max_tries - 1
            request = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with self._open(request, timeout=self.timeout) as response:
                    return response.read()
            except urllib.error.HTTPError as err:
                try:
                    detail = json.loads(err.read().decode("utf-8", "replace")).get("error", {})
                except (ValueError, AttributeError):
                    detail = {}
                retryable = err.code in (408, 409, 429) or err.code >= 500
                if (err.headers or {}).get("x-should-retry") == "false":
                    retryable = False
                if not retryable or last:
                    raise APIError(err.code, detail.get("type", "http_error"), detail.get("message", str(err.reason)),
                                   retryable)
                wait = (err.headers or {}).get("retry-after")
                delay = float(wait) if wait and re.match(r"^\d+(\.\d+)?$", wait) else min(60.0, 2 ** attempt + random.random())
            except (urllib.error.URLError, socket.timeout, ConnectionError) as err:
                if last:
                    raise APIError(None, "connection", str(getattr(err, "reason", err)), True)
                delay = min(60.0, 2 ** attempt + random.random())
            self._sleep(delay)
        raise AssertionError("unreachable")

    def create(self, body):
        """One Messages API call. Returns the response as a dict."""
        return json.loads(self._send("POST", self.base_url + "/v1/messages", body).decode("utf-8"))

    def submit_batch(self, requests):
        """Submit [(custom_id, body), ...] as one Message Batch. Returns the batch."""
        payload = {"requests": [{"custom_id": cid, "params": body} for cid, body in requests]}
        return json.loads(self._send("POST", self.base_url + "/v1/messages/batches", payload).decode("utf-8"))

    def batch(self, batch_id):
        return json.loads(self._send("GET", self.base_url + "/v1/messages/batches/" + batch_id).decode("utf-8"))

    def batch_results(self, results_url):
        """The result lines of an ended batch, as dicts."""
        raw = self._send("GET", results_url).decode("utf-8")
        return [json.loads(line) for line in raw.splitlines() if line.strip()]


_PASSAGE = re.compile(r"<passage>\n(.*?)\n</passage>", re.S)


class FakeBackend:
    """Answers by rule, for tests and dry runs. "longer": the version with more
    words, counted as src/surface.py counts them (A on a tie); "a": always A.
    The probe is always answered unknown."""

    kind = "fake"

    def __init__(self, rule):
        self.rule = rule
        self.calls = 0

    def create(self, body):
        self.calls += 1
        prompt = body["messages"][0]["content"]
        a, b = _PASSAGE.findall(prompt)
        if "If you recognize this passage" in prompt:
            reply = "Author: unknown\nWork: unknown"
        else:
            if self.rule == "longer":
                letter = "B" if word_count(b) > word_count(a) else "A"
            else:
                letter = "A"
            reply = "%s\nBy rule %s." % (letter, self.rule)
        return {"type": "message", "model": body["model"], "role": "assistant",
                "content": [{"type": "text", "text": reply}], "stop_reason": "end_turn",
                "usage": {"input_tokens": len(prompt) // 4, "output_tokens": len(reply) // 4}}
