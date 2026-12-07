"""Step S6 (PLAN.md section 1): Claude's reading of a shortlisted posting, as five claims with quotes.

This is the generator. Nothing it says is remembered as a fact until a check against the source passes it (S7).
Claude reads only the posting text, never the structured fields, so that its reading and the checks stay different.
A prompt that was asked before (same sha256) is never sent again: its stored answer is reused (stops R6 and R7).
"""
import json
import subprocess
import tempfile

from agent import rule

from . import common

FIELDS = ("location", "remote", "sponsorship", "work_authorization", "pay")
VALUES = {"remote": {"remote", "hybrid", "on-site", "not stated"},
          "sponsorship": {"offered", "not offered", "not stated"},
          "work_authorization": {"required", "not stated"}}
PERIODS = {"year", "hour", "month"}


class InvalidReply(Exception):
    """Claude's answer is not the fixed shape. Saved and reported; never repaired, never re-asked (stop R6)."""


def template():
    return (common.PROMPTS / "claims-v1.txt").read_text(encoding="utf-8")


def build_prompt(job, tmpl=None):
    tmpl = tmpl or template()
    description = " ".join(rule.description_text(job).split())
    return (tmpl.replace("{title}", (job.get("title") or "").strip())
            .replace("{location}", (job.get("location") or {}).get("name") or "")
            .replace("{description}", description))


def claude_command():
    return common.load_config("claude")["command"]


def call_claude(prompt, timeout):
    """One real Claude Code call, from an empty folder, with no tools. Returns the CLI's JSON envelope unchanged."""
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(claude_command(), input=prompt, capture_output=True, text=True, timeout=timeout, cwd=empty)
    if done.returncode != 0:
        raise RuntimeError(f"claude exited {done.returncode}: {(done.stderr or done.stdout).strip()[:300]}")
    return done.stdout


def _result_text(envelope_text):
    try:
        envelope = json.loads(envelope_text)
    except ValueError as e:
        raise InvalidReply(f"the CLI output is not JSON: {e}") from e
    text = (envelope.get("result") or "").strip()
    if text.startswith("```"):  # a fenced answer is still not the agreed shape: report it, do not strip it
        raise InvalidReply("the answer is wrapped in a code fence, not JSON only")
    return text


def parse(envelope_text):
    """The CLI envelope -> {field: {"value", "quote"}}. Raises InvalidReply for anything outside the fixed shape."""
    text = _result_text(envelope_text)
    try:
        reply = json.loads(text)
    except ValueError as e:
        raise InvalidReply(f"the answer is not JSON only: {text[:80]!r}") from e
    if not isinstance(reply, dict) or set(reply) != set(FIELDS):
        raise InvalidReply(f"the answer must have exactly {', '.join(FIELDS)}")
    out = {}
    for name in FIELDS:
        item = reply[name]
        if not isinstance(item, dict) or set(item) != {"value", "quote"} or not isinstance(item["quote"], str):
            raise InvalidReply(f"{name} must be an object with exactly value and quote")
        value = item["value"]
        if name in VALUES and value not in VALUES[name]:
            raise InvalidReply(f"{name} value {value!r} is not one of {sorted(VALUES[name])}")
        if name == "location" and not isinstance(value, str):
            raise InvalidReply("location value must be text")
        if name == "pay" and value != "not stated":
            if (not isinstance(value, dict) or set(value) != {"min", "max", "currency", "period"}
                    or not all(isinstance(value[k], (int, float)) for k in ("min", "max"))
                    or value["period"] not in PERIODS):
                raise InvalidReply(f"pay must be 'not stated' or min, max, currency and period: {value!r}")
        out[name] = {"value": value, "quote": item["quote"]}
    return out


def ask(job, run_dir, key, pol, budget, caller=call_claude, stored=None, now=None):
    """Claims for one posting. Returns a dict with the claims and how they were got.

    stored: the posting's claims already in memory. Same prompt hash and asked before: reused, no call. Same hash and
    failed before: not asked again. budget: an object with take_claude() -> bool and claude_timeout.
    """
    prompt = build_prompt(job)
    digest = common.sha256_text(prompt)
    if stored and stored.get("prompt_sha256") == digest:
        if stored.get("result") == "asked":
            return {**stored, "reused": True}
        return {**stored, "reused": True, "skipped": "this prompt failed before; not asked again (stop R6)"}
    if not budget.take_claude():
        return {"prompt_sha256": digest, "result": "not asked", "reason": "Claude call budget or deadline reached (stop R5)",
                "fields": {}, "reused": False}
    asked_at = common.now_iso(now)
    safe = key.replace(":", "_")
    pol.write_text(run_dir / "claude" / f"{safe}.prompt.txt", prompt)
    try:
        envelope = caller(prompt, budget.claude_timeout)
    except Exception as e:  # timeout, CLI error, signed out: stop R6
        return {"prompt_sha256": digest, "result": "failed", "reason": f"{type(e).__name__}: {e}"[:300],
                "asked_at": asked_at, "fields": {}, "reused": False}
    pol.write_text(run_dir / "claude" / f"{safe}.envelope.json", envelope)
    try:
        fields = parse(envelope)
    except InvalidReply as e:
        return {"prompt_sha256": digest, "result": "failed", "reason": f"invalid reply: {e}", "asked_at": asked_at,
                "fields": {}, "reused": False, "envelope": f"claude/{safe}.envelope.json"}
    return {"prompt_sha256": digest, "result": "asked", "asked_at": asked_at, "fields": fields, "reused": False,
            "envelope": f"claude/{safe}.envelope.json"}
