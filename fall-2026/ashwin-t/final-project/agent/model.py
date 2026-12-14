"""The model seam (CONTRACT.md 3.1).

    complete(prompt, *, adapter, max_tokens=1024) -> {"text", "adapter", "calls"}

Two adapters, and only two -- "adding a third is a contract change":

  replay     reads a recorded transcript from evidence/transcripts/.
             The offline default. No sockets, no key, no clock.
  anthropic  live HTTPS to the Messages API. Needs ANTHROPIC_API_KEY.

Non-negotiable 1: a missing key degrades to `replay` and never crashes. This
module therefore has ONE promise above all others: `complete()` never raises
and never blocks indefinitely. Every failure -- missing key, missing
transcript, exhausted transcript, DNS failure, timeout, HTTP 500, unparseable
body -- turns into a normal return whose `adapter` field says what actually
happened, so the manifest records the truth rather than an intention.

TRANSCRIPT FORMAT (defined here; the contract fixes the folder, not the shape):

    {
      "transcript_id": "stale-cache-01",
      "scenario_id":   "stale-cache-01",
      "recorded_at":   "2026-12-14T18:30:00Z",
      "note":          "hand-written; not a recording of a live run",
      "turns": [ {"text": "..."}, {"text": "..."} ]
    }

A turn may also be a bare string. Turns are served in order, one per
`complete()` call, tracked per resolved transcript path in `_CURSORS`. Call
`reset_replay()` between runs -- agent/loop.py does this at the top of a run so
that two runs in one process cannot share a cursor.
"""

from __future__ import annotations

import json
import os
import threading

#: Where the contract says recorded transcripts live.
DEFAULT_TRANSCRIPT_DIR = os.path.join("evidence", "transcripts")

#: Live endpoint and the timeout that keeps "never hang" true.
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_TIMEOUT_S = 30.0
DEFAULT_MODEL = "claude-sonnet-4-5"

#: Only these two names are adapters (CONTRACT.md 3.1).
ADAPTERS = ("replay", "anthropic")

#: Why the last call degraded, for operators. Diagnostics only: it is never
#: written into a manifest, because CONTRACT.md 2.5 fixes the manifest keys.
LAST_ERROR = None

# Replay is stateful (turn 1, then turn 2, ...). The cursor is keyed by the
# resolved transcript path and guarded by a lock so that a future concurrent
# caller cannot interleave two runs' turns.
_CURSORS = {}
_LOCK = threading.Lock()


def reset_replay(transcript=None):
    """Rewind the replay cursor: one transcript, or all of them."""
    with _LOCK:
        if transcript is None:
            _CURSORS.clear()
        else:
            _CURSORS.pop(os.path.abspath(transcript), None)


def resolve_adapter(adapter):
    """Decide which adapter will actually run, and say why.

    Returns (name, reason). `reason` is None when the request was honoured.
    This is pure and has no side effects, so the loop can call it once up front
    to stamp `model_adapter` in the manifest before the first call.
    """
    if adapter not in ADAPTERS:
        # An unknown adapter name is a configuration mistake, not a licence to
        # go to the network. Degrade to the offline default.
        return "replay", "unknown adapter %r; adapters are %s" % (adapter, ADAPTERS)
    if adapter == "anthropic" and not os.environ.get("ANTHROPIC_API_KEY"):
        return "replay", "ANTHROPIC_API_KEY is not set"
    return adapter, None


def complete(
    prompt,
    *,
    adapter="replay",
    max_tokens=1024,
    transcript=None,
    transcript_dir=None,
    model=None,
    timeout=DEFAULT_TIMEOUT_S,
):
    """Return {"text": str, "adapter": str, "calls": int}. Never raises.

    `adapter` is the adapter that was REQUESTED; the returned "adapter" is the
    one that actually produced the text. When they differ, something degraded
    and LAST_ERROR says what.

    "calls" counts LIVE model calls, which is what CONTRACT.md 2.5 records as
    `runtime_model_calls`. Replay returns 0: replaying a recorded turn is not a
    model call, and counting it as one would let an offline run claim model
    usage it never had.

    The extra keyword arguments after `max_tokens` are optional and all have
    defaults, so every call written against the contract's exact signature
    still works. They exist because the replay adapter has to be told which
    transcript to read.
    """
    global LAST_ERROR
    LAST_ERROR = None

    chosen, reason = resolve_adapter(adapter)
    if reason:
        LAST_ERROR = reason

    if chosen == "anthropic":
        text, error = _call_anthropic(
            prompt, max_tokens=max_tokens, model=model, timeout=timeout
        )
        if error is None:
            return {"text": text, "adapter": "anthropic", "calls": 1}
        # Live call failed. Degrade rather than crash the run, and say so.
        LAST_ERROR = error

    text = _replay(prompt, transcript=transcript, transcript_dir=transcript_dir)
    return {"text": text, "adapter": "replay", "calls": 0}


# --------------------------------------------------------------------------
# replay
# --------------------------------------------------------------------------

def load_transcript(path):
    """Read a transcript file and return its list of turn strings.

    Raises on a bad file: this is the inner helper. `complete()` catches.
    """
    with open(path, "r", encoding="utf-8") as handle:
        doc = json.load(handle)
    turns = doc.get("turns") if isinstance(doc, dict) else doc
    if not isinstance(turns, list):
        raise ValueError("transcript %s has no 'turns' list" % path)
    out = []
    for turn in turns:
        if isinstance(turn, str):
            out.append(turn)
        elif isinstance(turn, dict):
            out.append(str(turn.get("text", "")))
        else:
            raise ValueError("transcript turn must be a string or an object")
    return out


def resolve_transcript_path(transcript=None, transcript_dir=None):
    """Find the transcript file to replay.

    Order of preference, most explicit first:
      1. `transcript` as a path that exists
      2. `transcript` as a bare name, resolved inside the transcript dir
      3. $TRACECASE_TRANSCRIPT, by the same two rules
      4. the only .json file in the transcript dir, if there is exactly one

    Step 4 deliberately refuses to pick when there are several: guessing which
    recording to replay is exactly the kind of silent choice that makes a run
    unreproducible.
    """
    directory = transcript_dir or os.environ.get(
        "TRACECASE_TRANSCRIPT_DIR", DEFAULT_TRANSCRIPT_DIR
    )
    candidates = [transcript, os.environ.get("TRACECASE_TRANSCRIPT")]
    for candidate in candidates:
        if not candidate:
            continue
        if os.path.isfile(candidate):
            return os.path.abspath(candidate)
        name = candidate if candidate.endswith(".json") else candidate + ".json"
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            return os.path.abspath(path)
        raise FileNotFoundError("transcript not found: %s" % candidate)
    if os.path.isdir(directory):
        found = sorted(n for n in os.listdir(directory) if n.endswith(".json"))
        if len(found) == 1:
            return os.path.abspath(os.path.join(directory, found[0]))
        raise FileNotFoundError(
            "%d transcripts in %s; name one explicitly" % (len(found), directory)
        )
    raise FileNotFoundError("transcript directory not found: %s" % directory)


def _replay(prompt, transcript=None, transcript_dir=None):
    """Serve the next recorded turn. Never raises.

    `prompt` is accepted and ignored on purpose: a replay is a recording, so
    it must not vary with what the agent happens to ask. That is what makes
    the offline tests deterministic (non-negotiable 5).
    """
    global LAST_ERROR
    try:
        path = resolve_transcript_path(transcript, transcript_dir)
        turns = load_transcript(path)
    except Exception as exc:  # noqa: BLE001 -- complete() must never raise
        LAST_ERROR = "replay unavailable: %s" % exc
        return _note(LAST_ERROR)

    with _LOCK:
        cursor = _CURSORS.get(path, 0)
        if cursor >= len(turns):
            LAST_ERROR = "transcript %s exhausted after %d turns" % (path, len(turns))
            return _note(LAST_ERROR)
        _CURSORS[path] = cursor + 1
        return turns[cursor]


def _note(message):
    """A well-formed but action-free reply.

    The loop parses model output as JSON; handing it a JSON object with no
    action means "this step produced nothing", which costs a step and lets the
    budget end the run honestly instead of an exception ending it abruptly.
    """
    return json.dumps({"note": message})


# --------------------------------------------------------------------------
# anthropic (live)
# --------------------------------------------------------------------------

def _call_anthropic(prompt, max_tokens=1024, model=None, timeout=DEFAULT_TIMEOUT_S):
    """One live Messages API call. Returns (text, error); never raises.

    Imports urllib lazily so that an offline run never even loads the HTTP
    stack, and so that it is obvious from the import list at the top of this
    file that nothing in the default path opens a socket.
    """
    import urllib.error
    import urllib.request

    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None, "ANTHROPIC_API_KEY is not set"

    body = json.dumps(
        {
            "model": model or os.environ.get("TRACECASE_MODEL", DEFAULT_MODEL),
            "max_tokens": int(max_tokens),
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        ANTHROPIC_URL,
        data=body,
        method="POST",
        headers={
            "content-type": "application/json",
            "anthropic-version": ANTHROPIC_VERSION,
            "x-api-key": key,
        },
    )
    try:
        # An explicit timeout is what makes "never hang" true; urlopen's
        # default is to wait forever.
        with urllib.request.urlopen(request, timeout=float(timeout)) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 -- includes URLError, timeout, JSON
        return None, "anthropic call failed: %s: %s" % (type(exc).__name__, exc)

    blocks = payload.get("content") or []
    text = "".join(
        b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"
    )
    if not text:
        return None, "anthropic returned no text block"
    return text, None
