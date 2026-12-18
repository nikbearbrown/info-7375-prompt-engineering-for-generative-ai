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
#: --- the input ceiling, measured twice because the first model was wrong --
#:
#: MEASURED 2026-12-17 at num_ctx 8192, on this project's own evidence text,
#: by sending prompts of known length with a nonce in the FIRST line and
#: reading back the provider's own prompt_eval_count:
#:
#:     14,140 chars ->  6,225 tokens   read whole, head visible
#:     17,140 chars ->  7,554 tokens   read whole, head visible
#:     18,640 chars ->  8,188 tokens   read whole, head visible
#:     19,640 chars ->  4,098 tokens   COLLAPSED, head GONE
#:     21,140 chars ->  4,098 tokens   COLLAPSED, head GONE
#:     26,140 chars ->  4,098 tokens   COLLAPSED, head GONE
#:
#: THE RULE, and the earlier version of this comment had it wrong:
#:
#:   A prompt is read IN FULL while its token count stays at or below
#:   num_ctx. The moment it goes past num_ctx it does not degrade -- it
#:   COLLAPSES to the LAST num_ctx/2 tokens, and the head is discarded.
#:
#: num_ctx/2 is therefore what a prompt collapses TO, not the limit it has
#: to stay under. The previous constant here treated half the window as the
#: ceiling, which was safe but threw away half of a window this project is
#: short of (see eval/SELECTION-RULE.md 4b for what that cost).
#:
#: TWO CONSEQUENCES, both of which matter more than the extra room:
#:
#: 1. IT IS A CLIFF, NOT A SLOPE. 8,188 tokens is fine and 8,189 loses the
#:    entire instruction block. There is no partial degradation to notice in
#:    a reply that is merely a bit worse. That is why the budget below keeps
#:    a real margin rather than creeping up to the edge.
#:
#: 2. A COLLAPSED PROMPT REPORTS A *LOW* TOKEN COUNT. prompt_eval_count
#:    comes back as 4,098 -- well under any ceiling -- so a detector that
#:    asks "did the count reach the limit" calls the worst case clean. See
#:    `was_truncated`, which is written against the collapse signature
#:    instead, because the obvious detector here is exactly backwards.
#:
#: The head being what is discarded is also measured, not inferred: a nonce
#: on the first line disappears from the reply at the collapse point while a
#: nonce on the last line survives. That is why the five noop steps in
#: evidence/runs/dev-stale-cache-01-live-02/ happened -- the instruction
#: block telling the model to emit an action was the part thrown away.

#: What a prompt collapses to, as a fraction of num_ctx. Measured, exact.
COLLAPSE_FRACTION = 0.5

#: Tokens the generation needs, held back from the input so a long prompt
#: cannot crowd out the reply. num_predict from the config, not a constant.
DEFAULT_NUM_PREDICT_RESERVE = 1024

#: Density slices measured on this project's own prompts:
#:      4,000 chars ->  1,800 tokens  (2.22 chars/token)
#:     12,000 chars ->  5,239 tokens  (2.29)
#:     30,000 chars -> 13,226 tokens  (2.27)
#: and again in the sweep above at 2.27, 2.27 and 2.28. An earlier estimate
#: of 4 chars/token underestimated the token count by 42%, which is how a
#: prompt over the ceiling was first mistaken for a reasoning failure.
#: Prose runs much thinner -- the same sweep on filler text measured 4.5
#: chars/token -- so this figure is specific to the JSON evidence these
#: prompts carry and must not be reused for other text.
MEASURED_CHARS_PER_TOKEN = 2.26

#: What the BUDGET assumes, deliberately NOT the measured mean. Budgeting at
#: the mean means half of all prompts overrun it, and overrunning this
#: particular limit costs the instruction block.
BUDGET_CHARS_PER_TOKEN = 2.0

#: And then 85% of what is left after the generation reserve. With a cliff
#: rather than a slope on the other side, the margin is the whole defence.
DEFAULT_PROMPT_SAFETY = 0.85


def input_token_ceiling(config=None):
    """Input tokens a prompt may use before the window collapses on it.

    num_ctx less the room the reply needs. NOT num_ctx/2 -- that is the size
    a prompt is cut down to once it goes over, which is a different number
    with a different meaning, and confusing the two cost this project half
    its usable context (see the comment block above).

    Both evaluation arms derive their limit from THIS function so a change
    here moves both at once; tests/test_context.py asserts that, because two
    arms under silently different context limits are not a comparison.
    """
    config = config if config is not None else ollama_config()
    num_ctx = int(config["num_ctx"])
    reserve = int(config.get("num_predict") or DEFAULT_NUM_PREDICT_RESERVE)
    return max(num_ctx - reserve, int(num_ctx * COLLAPSE_FRACTION))


def collapse_token_count(config=None):
    """What prompt_eval_count reads when a prompt HAS been collapsed."""
    config = config if config is not None else ollama_config()
    return int(int(config["num_ctx"]) * COLLAPSE_FRACTION)


def prompt_char_budget(config=None, safety=DEFAULT_PROMPT_SAFETY):
    """Characters a prompt may use before it risks losing its head."""
    return int(input_token_ceiling(config) * BUDGET_CHARS_PER_TOKEN * float(safety))


def was_truncated(prompt_tokens, config=None, prompt_chars=None):
    """True / False / None. Written against the COLLAPSE SIGNATURE.

    The obvious detector -- "did prompt_eval_count reach the ceiling" -- is
    exactly wrong here, and quietly so. A collapsed prompt reports num_ctx/2
    tokens, which is comfortably UNDER the ceiling, so the obvious detector
    reports the worst case as clean. This project has already shipped one
    placeholder that wore a verdict's clothes (C-005); it is not shipping a
    truncation check that reads backwards.

    What is actually diagnostic is a provider count of almost exactly
    num_ctx/2 on a prompt whose own length implies far more than that. Both
    halves are needed: a short prompt that happens to tokenise to num_ctx/2
    is not truncated, and a long prompt counted in full is not either.

    None in, None out. "Nobody counted" is not "it was fine", and only the
    second licenses reporting a run as a result.
    """
    if prompt_tokens is None:
        return None
    prompt_tokens = int(prompt_tokens)
    collapse = collapse_token_count(config)
    # A couple of tokens of slack: the measured collapse count was 4098
    # against a nominal 4096, the difference being tokens the server adds.
    at_collapse = collapse <= prompt_tokens <= collapse + 8
    if prompt_chars is None:
        # Without the prompt's length the signature cannot be confirmed, so
        # fall back to the one thing that is unambiguous on its own.
        return prompt_tokens > collapse + 8
    # The physics: a prompt collapses if and only if its token count went
    # PAST num_ctx. So the second half of the signature is not "longer than
    # the collapse size" but "longer than the whole window", with a margin
    # for the density estimate being an estimate.
    num_ctx = int((config if config is not None else ollama_config())["num_ctx"])
    implied = float(prompt_chars) / MEASURED_CHARS_PER_TOKEN
    return bool(at_collapse and implied > num_ctx * 0.9)


#: A 7B model on CPU can take tens of seconds on a long prompt, so the
#: anthropic timeout is far too tight here. Generous, and configurable.
#:
#: 300s was generous at num_ctx 8192 and is not at 32768: the experiment-B
#: baseline arm lost a scenario to this deadline, and losing a scenario from
#: ONE arm of a matched comparison is worse than a slow run -- the two arms
#: then cover different scenarios and the comparison is void. The default
#: stays 300 so nothing silently changes for runs already measured; the arm
#: that needs longer asks for it.
OLLAMA_DEFAULT_TIMEOUT_S = 300.0
OLLAMA_TIMEOUT_ENV = "TRACECASE_OLLAMA_TIMEOUT_S"


def ollama_timeout(timeout=None):
    """The per-call wall-clock deadline actually in force.

    Explicit argument, then %s, then the default. A malformed value keeps the
    default rather than becoming some other number.
    """ % OLLAMA_TIMEOUT_ENV
    global LAST_ERROR
    if timeout is not None:
        return float(timeout)
    raw = os.environ.get(OLLAMA_TIMEOUT_ENV)
    if raw:
        try:
            value = float(raw)
        except (TypeError, ValueError):
            LAST_ERROR = "ignoring %s=%r: not a number" % (OLLAMA_TIMEOUT_ENV, raw)
        else:
            if value > 0:
                return value
            LAST_ERROR = "ignoring %s=%r: not positive" % (OLLAMA_TIMEOUT_ENV, raw)
    return OLLAMA_DEFAULT_TIMEOUT_S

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


#: How often a waiting caller re-checks its deadline.
_DEADLINE_POLL_S = 1.0


def elapsed_seconds(mono0, wall0):
    """Seconds since a baseline, by whichever clock has advanced more.

    BECAUSE time.monotonic() STOPS WHEN THE MACHINE SLEEPS, AND THIS IS NOT
    A HYPOTHETICAL.

    Measured on the build machine, 2026-12-17: uptime by wall clock
    4,836,754 s against time.monotonic() of 1,879,439 s. The monotonic clock
    is **821 hours behind**. On macOS it derives from mach_absolute_time(),
    which does not advance across system sleep, and Python enforces socket
    timeouts against exactly that clock.

    That is the real explanation for the 2904-second step in
    evidence/runs/dev-stale-cache-01-live-02/. The 300-second socket timeout
    did not fail: it was measured against a clock that was stopped. `pmset -g
    log` puts the Mac in Deep Idle on battery across that window, waking at
    19:42:19 -- and the step completed at 19:42:32, thirteen seconds later.
    Re-sent, that same prompt takes 45.8 s. About 46 seconds of compute and
    roughly 2,858 seconds of sleep.

    So a deadline that only consults the monotonic clock is not a deadline on
    a laptop that sleeps. Taking the larger of the two elapsed values catches
    sleep (wall advances, monotonic does not) while leaving the monotonic
    reading in charge if the wall clock is stepped backwards by NTP, which is
    the failure the monotonic clock exists to prevent. Neither clock is
    trusted alone.
    """
    return max(time.monotonic() - mono0, time.time() - wall0)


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

    mono0, wall0 = time.monotonic(), time.time()
    worker = threading.Thread(target=work, name="ollama-call", daemon=True)
    worker.start()
    # Polled rather than one join(deadline), and against BOTH clocks. See
    # elapsed_seconds below: a single join on this machine would have waited
    # out a 48-minute system sleep without noticing a second of it.
    while worker.is_alive():
        remaining = float(deadline_s) - elapsed_seconds(mono0, wall0)
        if remaining <= 0:
            break
        worker.join(min(remaining, _DEADLINE_POLL_S))
    if worker.is_alive():
        response = box.get("response")
        if response is not None:
            try:
                response.close()
            except Exception:  # noqa: BLE001 -- best effort; we are already late
                pass
        raise DeadlineExceeded(
            deadline_s, round(elapsed_seconds(mono0, wall0), 3)
        )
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
    timeout = ollama_timeout(timeout)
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
