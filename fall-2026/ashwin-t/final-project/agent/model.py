"""The model seam (CONTRACT.md 3.1).

    complete(prompt, *, adapter, max_tokens=1024) -> {"text", "adapter", "calls"}

Three adapters:

  replay     reads a recorded transcript from evidence/transcripts/.
             The offline default. No sockets, no key, no clock.
  anthropic  live HTTPS to the Messages API. Needs ANTHROPIC_API_KEY.
  ollama     live HTTP to a local ollama server. No key; needs the daemon.

!! CONTRACT CHANGE, NOT YET RECORDED !!
CONTRACT.md 3.1 says "Adding a third [adapter] is a contract change", and
section 0 of the contract says such a change is "proposed to the supervisor
and recorded in docs/CONTRACT-CHANGES.md with the reason -- never changed
silently". `ollama` is that third adapter. This module does not own
docs/CONTRACT-CHANGES.md, so the entry (C-004) still has to be written by
whoever does. Flagged here so it cannot be lost: the code and the contract
disagree until that happens.

Non-negotiable 1: a missing key degrades to `replay` and never crashes. This
module therefore has ONE promise above all others: `complete()` never raises
and never blocks indefinitely. Every failure -- missing key, missing
transcript, exhausted transcript, DNS failure, timeout, HTTP 500, unparseable
body -- turns into a normal return whose `adapter` field says what actually
happened, so the manifest records the truth rather than an intention.

THE ONE EXCEPTION: `strict=True`. During an evaluation a silent degrade to
`replay` is not a graceful fallback, it is fabricated data -- the run would
look like a model run and score like one, while actually replaying a
hand-written transcript. Under `strict=True` any degradation from the
requested adapter raises `ModelUnavailable` instead, naming the reason.
Strict is opt-in, so the default path keeps the contract's never-raise
guarantee exactly as written.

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
import time

#: Where the contract says recorded transcripts live.
DEFAULT_TRANSCRIPT_DIR = os.path.join("evidence", "transcripts")

#: Live endpoint and the timeout that keeps "never hang" true.
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_TIMEOUT_S = 30.0
DEFAULT_MODEL = "claude-sonnet-4-5"

# --- ollama -----------------------------------------------------------------
#: Defaults chosen to work on the machine this project is evaluated on, and
#: every one of them overridable (argument first, then environment, then this).
OLLAMA_DEFAULTS = {
    "host": "http://localhost:11434",
    "path": "/api/generate",
    "model": "qwen2.5:7b",
    # Determinism for evaluation: greedy decoding, fixed seed. Both are
    # RECORDED in the result, because a number nobody can reproduce is not a
    # result (CONTRACT.md 0.3).
    "temperature": 0.0,
    "seed": 0,
    # Ollama's own default num_ctx is 2048, which silently TRUNCATES a prompt
    # carrying a dozen evidence records -- the agent would look stupid for a
    # reason nothing in the transcript would show. 8192 fits the prompts this
    # loop builds with room to spare.
    "num_ctx": 8192,
    "num_predict": 1024,
}
#: --- the input ceiling, measured rather than assumed --------------------
#:
#: MEASURED, at a fixed num_ctx of 8192, by sending prompts of known length
#: and reading back the provider's own prompt_eval_count:
#:
#:      2,006 chars ->   885 tokens   read whole
#:      8,113 chars -> 3,490 tokens   read whole
#:     20,400 chars -> 4,098 tokens   CAPPED
#:     65,437 chars -> 4,098 tokens   CAPPED
#:
#: So ollama reads a prompt IN FULL up to a ceiling at num_ctx/2 input
#: tokens and silently caps there. It does not error, it does not warn, and
#: nothing in the reply says the prompt was cut. An earlier note in this
#: project claimed ollama "truncates at half the window" generally; that was
#: wrong, inferred from three points at one prompt size, and is corrected
#: here: the half-window figure is a CEILING, not a ratio applied to every
#: prompt. See docs/CONTRACT-CHANGES.md C-007 and C-009.
INPUT_CEILING_FRACTION = 0.5

#: Density slices measured on this project's own prompts:
#:      4,000 chars ->  1,800 tokens  (2.22 chars/token)
#:     12,000 chars ->  5,239 tokens  (2.29)
#:     30,000 chars -> 13,226 tokens  (2.27)
#: An earlier 4-chars-per-token estimate underestimated the token count by
#: 42%, which is how a prompt five times over the ceiling was mistaken for a
#: reasoning failure.
MEASURED_CHARS_PER_TOKEN = 2.26

#: What the BUDGET assumes, which is deliberately NOT the measured mean.
#: Budgeting at the mean means half of all prompts overrun it. These prompts
#: carry JSON, which is denser in tokens (fewer chars per token) than the
#: prose the mean is dominated by, so the budget assumes a denser prompt than
#: was measured and buys itself the difference.
BUDGET_CHARS_PER_TOKEN = 2.0

#: And then 80% of that, because being under the ceiling is the whole point
#: and the cost of being under it by a margin is a few evidence records.
DEFAULT_PROMPT_SAFETY = 0.80


def input_token_ceiling(config=None):
    """Input tokens this configuration will actually read. Above it, silence.

    The number every caller must budget against. Both evaluation arms derive
    their limit from THIS function so that a change to the ceiling moves both
    at once -- tests/test_context.py asserts exactly that, because two arms
    with silently different context limits are not a comparison.
    """
    config = config if config is not None else ollama_config()
    return int(int(config["num_ctx"]) * INPUT_CEILING_FRACTION)


def prompt_char_budget(config=None, safety=DEFAULT_PROMPT_SAFETY):
    """Characters a prompt may use before it risks being silently capped."""
    return int(input_token_ceiling(config) * BUDGET_CHARS_PER_TOKEN * float(safety))


def was_truncated(prompt_tokens, config=None):
    """True when the provider's own input count reached the ceiling.

    None in, None out: "nobody counted" is not "it was fine", and a run that
    cannot tell the difference must not report either.
    """
    if prompt_tokens is None:
        return None
    return int(prompt_tokens) >= input_token_ceiling(config)


#: A 7B model on CPU can take tens of seconds on a long prompt, so the
#: anthropic timeout is far too tight here. Generous, and configurable.
OLLAMA_DEFAULT_TIMEOUT_S = 300.0

#: Environment overrides, one per config key.
OLLAMA_ENV = {
    "host": "TRACECASE_OLLAMA_HOST",
    "path": "TRACECASE_OLLAMA_PATH",
    "model": "TRACECASE_OLLAMA_MODEL",
    "temperature": "TRACECASE_OLLAMA_TEMPERATURE",
    "seed": "TRACECASE_OLLAMA_SEED",
    "num_ctx": "TRACECASE_OLLAMA_NUM_CTX",
    "num_predict": "TRACECASE_OLLAMA_NUM_PREDICT",
}
_OLLAMA_NUMERIC = {"temperature": float, "seed": int, "num_ctx": int, "num_predict": int}

#: Adapter names (CONTRACT.md 3.1, plus ollama -- see the module docstring).
ADAPTERS = ("replay", "anthropic", "ollama")

#: Adapters that reach the network. Used to decide what `strict` governs.
LIVE_ADAPTERS = ("anthropic", "ollama")

#: Why the last call degraded, for operators. Diagnostics only: it is never
#: written into a manifest, because CONTRACT.md 2.5 fixes the manifest keys.
LAST_ERROR = None

#: The last failure as STRUCTURED data, for callers that must persist it
#: (requirement: "failures are data"). Same shape as ModelUnavailable.as_dict.
#: Set even when the call degraded quietly instead of raising.
LAST_FAILURE = None


class ModelUnavailable(RuntimeError):
    """A live adapter could not serve the call.

    Raised only under `strict=True`. Carries structured fields so the caller
    can persist the failure rather than re-parse a message string.
    """

    def __init__(self, adapter, kind, reason, detail=None, runtime_s=None):
        self.adapter = adapter
        self.kind = kind          # connection_refused | timeout | http_error |
                                  # bad_json | empty_response | not_configured
        self.reason = reason
        self.detail = detail
        self.runtime_s = runtime_s
        super().__init__("%s adapter unavailable (%s): %s" % (adapter, kind, reason))

    def as_dict(self):
        return {
            "adapter": self.adapter,
            "kind": self.kind,
            "reason": self.reason,
            "detail": self.detail,
            "runtime_s": self.runtime_s,
        }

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
    timeout=None,
    strict=False,
    ollama_options=None,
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
    global LAST_ERROR, LAST_FAILURE
    LAST_ERROR = None
    LAST_FAILURE = None

    chosen, reason = resolve_adapter(adapter)
    if reason:
        LAST_ERROR = reason
        if strict and adapter in LIVE_ADAPTERS:
            # Requirement: never silently fall back during an evaluation.
            LAST_FAILURE = {
                "adapter": adapter,
                "kind": "not_configured",
                "reason": reason,
                "detail": None,
                "runtime_s": None,
            }
            raise ModelUnavailable(adapter, "not_configured", reason)

    if chosen == "ollama":
        config = ollama_config(model=model, **(ollama_options or {}))
        result, failure = call_ollama(prompt, config=config, timeout=timeout)
        if failure is None:
            return result
        LAST_FAILURE = failure
        LAST_ERROR = "%s: %s" % (failure["kind"], failure["reason"])
        if strict:
            raise ModelUnavailable(
                "ollama",
                failure["kind"],
                failure["reason"],
                detail=failure["detail"],
                runtime_s=failure["runtime_s"],
            )

    elif chosen == "anthropic":
        text, error = _call_anthropic(
            prompt,
            max_tokens=max_tokens,
            model=model,
            timeout=DEFAULT_TIMEOUT_S if timeout is None else timeout,
        )
        if error is None:
            return {"text": text, "adapter": "anthropic", "calls": 1}
        # Live call failed. Degrade rather than crash the run, and say so.
        LAST_ERROR = error
        LAST_FAILURE = {
            "adapter": "anthropic",
            "kind": "http_error",
            "reason": error,
            "detail": None,
            "runtime_s": None,
        }
        if strict:
            raise ModelUnavailable("anthropic", "http_error", error)

    text = _replay(prompt, transcript=transcript, transcript_dir=transcript_dir)
    # "adapter" is always the adapter that ACTUALLY served the call. A caller
    # that asked for ollama and reads "replay" here knows the run is replayed
    # data, which is the whole point of reporting it this way.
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
        # The operator-facing reason keeps the transcript PATH; the
        # model-facing note must not. Transcript files are named after the
        # scenario (stale-cache-01.json), so returning this detail to the loop
        # would leak the answer family into the journal and then into the next
        # prompt. See agent/loop.scrub for the same problem on the tool side.
        LAST_ERROR = "replay unavailable: %s" % exc
        return _note("no recorded model output is available for this step")

    with _LOCK:
        cursor = _CURSORS.get(path, 0)
        if cursor >= len(turns):
            # Same split as above: path stays in LAST_ERROR, never in the note.
            LAST_ERROR = "transcript %s exhausted after %d turns" % (path, len(turns))
            return _note("there is no further recorded model output")
        _CURSORS[path] = cursor + 1
        return turns[cursor]


def _note(message):
    """A well-formed but action-free reply.

    The loop parses model output as JSON; handing it a JSON object with no
    action means "this step produced nothing", which costs a step and lets the
    budget end the run honestly instead of an exception ending it abruptly.

    `message` is MODEL-FACING and must stay free of paths, filenames and
    anything naming the scenario. Diagnostic detail belongs in LAST_ERROR.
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


# --------------------------------------------------------------------------
# ollama (live, local)
# --------------------------------------------------------------------------

#: Duration fields ollama reports, in nanoseconds.
OLLAMA_DURATION_FIELDS = (
    "load_duration",
    "prompt_eval_duration",
    "eval_duration",
    "total_duration",
)


def _ns_to_seconds(payload):
    """Derived convenience view of the provider's nanosecond durations.

    A field the provider omitted stays None rather than becoming 0.0 -- "not
    reported" and "took no time" are different facts, and a 0.0 would make a
    cold load look instantaneous.
    """
    out = {}
    for field in OLLAMA_DURATION_FIELDS:
        value = payload.get(field)
        out[field] = round(value / 1e9, 6) if isinstance(value, (int, float)) else None
    return out


def ollama_config(**overrides):
    """Resolve the ollama configuration and return exactly what will be used.

    Precedence, most explicit first: keyword argument, environment variable,
    OLLAMA_DEFAULTS. Returning the resolved dict rather than reading the
    environment deep inside the request builder is the whole point -- the
    evaluation has to record the parameters that were ACTUALLY sent, and the
    only way to be sure of that is to compute them once, send those, and
    report the same object back.

    `None` overrides are ignored so a caller can pass through optional
    arguments without having to filter them first.
    """
    config = dict(OLLAMA_DEFAULTS)
    for key, variable in OLLAMA_ENV.items():
        raw = os.environ.get(variable)
        if raw is None or raw == "":
            continue
        caster = _OLLAMA_NUMERIC.get(key)
        if caster is None:
            config[key] = raw
            continue
        try:
            config[key] = caster(raw)
        except (TypeError, ValueError):
            # A malformed environment value must not silently become a
            # different number; keep the default and say so.
            global LAST_ERROR
            LAST_ERROR = "ignoring %s=%r: not a %s" % (variable, raw, caster.__name__)
    for key, value in overrides.items():
        if value is not None and key in config:
            config[key] = value
    return config


def ollama_url(config):
    return config["host"].rstrip("/") + "/" + config["path"].lstrip("/")


def ollama_request_body(prompt, config):
    """The exact JSON body sent to /api/generate.

    Built as its own function so a test can assert that what is recorded as
    "the parameters used" is the same object that was put on the wire, rather
    than a second description of it that could drift.
    """
    return {
        "model": config["model"],
        "prompt": prompt,
        # Non-streaming: one request, one JSON object, no partial-chunk
        # assembly to get wrong.
        "stream": False,
        "options": {
            "temperature": config["temperature"],
            "seed": config["seed"],
            "num_ctx": config["num_ctx"],
            "num_predict": config["num_predict"],
        },
    }


def _classify_transport_error(exc):
    """Map an exception from urlopen onto a stable `kind` string.

    Stable because the evaluation persists these and will group by them; a
    kind that changes spelling between Python versions would split one failure
    mode into two in the results.
    """
    import socket
    import urllib.error

    # Our own wall-clock deadline, which is a different fact from a socket
    # that went quiet; both are reported as "timeout" because for a caller
    # deciding whether to keep going they mean the same thing, and the reason
    # string says which one happened.
    if isinstance(exc, DeadlineExceeded):
        return "timeout", str(exc)
    if isinstance(exc, urllib.error.HTTPError):
        return "http_error", "HTTP %s from the ollama server" % exc.code
    if isinstance(exc, socket.timeout):
        return "timeout", "the ollama server did not answer in time"
    # 3.10+ aliases socket.timeout to TimeoutError; 3.9 does not.
    if isinstance(exc, TimeoutError):
        return "timeout", "the ollama server did not answer in time"
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", None)
        if isinstance(reason, (socket.timeout, TimeoutError)):
            return "timeout", "the ollama server did not answer in time"
        if isinstance(reason, ConnectionRefusedError):
            return "connection_refused", "nothing is listening on the ollama host"
        return "connection_refused", "cannot reach the ollama host: %s" % (reason,)
    if isinstance(exc, ConnectionRefusedError):
        return "connection_refused", "nothing is listening on the ollama host"
    return "connection_refused", "%s: %s" % (type(exc).__name__, exc)


class DeadlineExceeded(Exception):
    """A call ran past its WALL-CLOCK deadline.

    Distinct from socket.timeout on purpose: a socket timeout means no byte
    arrived for N seconds, which is a different claim from "this call took
    longer than N seconds in total". The second is the one the time budget
    needs, and the first does not imply it.
    """

    def __init__(self, deadline_s, waited_s=None):
        self.deadline_s = deadline_s
        self.waited_s = waited_s
        super().__init__(
            "the call exceeded its %.1fs wall-clock deadline" % float(deadline_s)
        )


#: thread ident -> a dict the live response object is parked in, so that a
#: caller which has given up waiting can close the socket. A registry rather
#: than a fourth parameter because every test in this project stubs
#: `_http_post_json` with a three-argument function, and a transport seam
#: that only works when nobody has stubbed it is not a seam.
_INFLIGHT = {}


def _http_post_json(url, body, timeout):
    """POST JSON, return the decoded body text. Imported lazily, like anthropic.

    Split out so tests can stub the transport without a running daemon and
    without monkeypatching urllib itself.

    While it runs it parks the live response in `_INFLIGHT` under its own
    thread id, so that `_post_json_within_deadline` can close the socket if it
    stops waiting. A stub that does not do this simply leaves nothing to
    close, which is correct: there is no socket.
    """
    import threading
    import urllib.request

    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={"content-type": "application/json"},
    )
    # A socket timeout, which is necessary and NOT sufficient -- see
    # _post_json_within_deadline below for why this line alone let a single
    # call run for 2904 seconds under a 300-second setting.
    with urllib.request.urlopen(request, timeout=float(timeout)) as response:
        box = _INFLIGHT.get(threading.get_ident())
        if box is not None:
            box["response"] = response
        return response.read().decode("utf-8")


def _post_json_within_deadline(url, body, deadline_s):
    """POST JSON and give up after `deadline_s` seconds of WALL CLOCK.

    WHY THIS EXISTS, and it is not a nicety.

    agent/model.py passed its timeout to urlopen and believed the call was
    bounded. It was not. A socket timeout bounds each individual blocking
    socket operation -- connect, and every recv -- and NOT the total duration
    of the request. A server that sends its response headers promptly and
    then thinks for an hour before sending the body resets that clock, and
    urlopen waits. In the live run preserved at
    evidence/runs/dev-stale-cache-01-live-02/ one step took 2904 seconds with
    OLLAMA_DEFAULT_TIMEOUT_S set to 300, and the manifest's
    runtime_model_calls of 12 for 12 steps proves no retry was involved. One
    call. Ten times its own timeout. No error.

    A time budget that only gets looked at between steps cannot catch that:
    the loop checks the budget, starts a step, and the step outlasts the whole
    budget while the check sits at the top of the next iteration that never
    comes. So the deadline is enforced HERE, around the blocking call.

    The worker is a daemon thread. If it overruns we stop waiting for it and
    close the response out from under it; we do not pretend we can kill it,
    and we do not let it hold up interpreter exit. The generation may well
    continue to burn CPU on the ollama side after we have walked away -- that
    is a real cost and it is written down rather than hidden.
    """
    import threading

    box = {}

    def work():
        _INFLIGHT[threading.get_ident()] = box
        try:
            box["raw"] = _http_post_json(url, body, deadline_s)
        except BaseException as exc:  # noqa: BLE001 -- re-raised on the caller's thread
            box["exc"] = exc
        finally:
            _INFLIGHT.pop(threading.get_ident(), None)

    started = time.monotonic()
    worker = threading.Thread(target=work, name="ollama-call", daemon=True)
    worker.start()
    worker.join(float(deadline_s))
    if worker.is_alive():
        response = box.get("response")
        if response is not None:
            try:
                response.close()
            except Exception:  # noqa: BLE001 -- best effort; we are already late
                pass
        raise DeadlineExceeded(deadline_s, round(time.monotonic() - started, 3))
    if "exc" in box:
        raise box["exc"]
    return box["raw"]


def call_ollama(prompt, config=None, timeout=None):
    """One live ollama call. Returns (result_dict, failure_dict). Never raises.

    Exactly one of the two is None. The caller decides whether a failure is
    fatal (strict) or a reason to degrade (default) -- this function does not
    decide policy, it only reports facts.
    """
    config = config if config is not None else ollama_config()
    timeout = OLLAMA_DEFAULT_TIMEOUT_S if timeout is None else float(timeout)
    url = ollama_url(config)
    body = ollama_request_body(prompt, config)

    def failure(kind, reason, detail=None, started=None):
        return {
            "adapter": "ollama",
            "kind": kind,
            "reason": reason,
            "detail": detail,
            "runtime_s": None if started is None else round(time.monotonic() - started, 3),
        }

    started = time.monotonic()
    try:
        raw = _post_json_within_deadline(url, body, timeout)
    except Exception as exc:  # noqa: BLE001 -- classified just below
        kind, reason = _classify_transport_error(exc)
        return None, failure(kind, reason, "%s: %s" % (type(exc).__name__, exc), started)
    runtime_s = round(time.monotonic() - started, 3)

    try:
        payload = json.loads(raw)
    except ValueError as exc:
        # Truncated so a megabyte of HTML error page does not end up in a
        # results file, but kept, because the body IS the evidence here.
        return None, failure("bad_json", "the ollama server did not return JSON",
                             "%s | body[:500]=%r" % (exc, raw[:500]), started)
    if not isinstance(payload, dict):
        return None, failure("bad_json", "the ollama response was not a JSON object",
                             "type=%s" % type(payload).__name__, started)

    text = payload.get("response")
    if not isinstance(text, str) or not text.strip():
        # An empty generation is a real failure mode (num_predict 0, a stop
        # token hit immediately, a model that refused) and must be recorded as
        # one, not passed on as a valid empty answer.
        return None, failure("empty_response", "the model returned no text",
                             "done_reason=%r" % payload.get("done_reason"), started)

    return {
        "text": text,  # RAW and unmodified: not stripped, not reformatted.
        "adapter": "ollama",
        "calls": 1,
        "model_requested": config["model"],
        # What the provider says it actually ran, which is not always what was
        # asked for (a missing tag resolves to :latest, for instance).
        "model_reported": payload.get("model"),
        "params": body["options"],
        "request": {"url": url, "model": body["model"], "stream": body["stream"]},
        # Wall clock measured by US, around the whole request. Differs from
        # total_duration because it includes connect and transfer.
        "runtime_s": runtime_s,
        "usage": {
            "prompt_tokens": payload.get("prompt_eval_count"),
            "completion_tokens": payload.get("eval_count"),
            # Every duration ollama reports, unmodified, in the provider's
            # own nanoseconds and under the provider's own name.
            #
            # load_duration is the one that matters for reading a timing. The
            # same call measured 55.1 s loading the model from disk and 7.0 s
            # with it page-cached -- an eightfold difference in a number that
            # has nothing to do with the agent. A single "cold start" figure
            # is therefore meaningless; separating load from prompt
            # evaluation from generation is what lets a reader tell which
            # case they are looking at.
            "load_duration_ns": payload.get("load_duration"),
            "prompt_eval_duration_ns": payload.get("prompt_eval_duration"),
            "eval_duration_ns": payload.get("eval_duration"),
            "total_duration_ns": payload.get("total_duration"),
        },
        # The same four, in seconds. DERIVED, not reported: the provider's
        # values above are the record; these exist so a reader does not have
        # to divide by a billion in their head to see what happened.
        "timings_s": _ns_to_seconds(payload),
        "finished_reason": payload.get("done_reason"),
        "created_at": payload.get("created_at"),
    }, None
