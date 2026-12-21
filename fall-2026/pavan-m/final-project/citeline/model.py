"""Calling the model: Claude Code in print mode, tools off (policy.model_command). One call = one answer."""
import json
import subprocess
import time

from .policy import model_command


class ModelError(RuntimeError):
    """The model call itself failed (not a bad answer: a failed call)."""


def call_claude(prompt: str, timeout: float = 180, run=subprocess.run) -> tuple:
    """Return (answer_text, envelope). The envelope is Claude Code's JSON metadata, kept as evidence."""
    t0 = time.monotonic()
    try:
        p = run(model_command(prompt), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ModelError(f"model call timed out after {timeout} s")
    try:
        env = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise ModelError(f"claude exited {p.returncode} without JSON: {(p.stderr or p.stdout)[:300]}")
    if p.returncode != 0 or env.get("is_error"):
        raise ModelError(f"claude reported an error: {env.get('subtype')} {str(env.get('result'))[:300]}")
    keep = {k: env.get(k) for k in ("num_turns", "duration_ms", "total_cost_usd", "permission_denials", "session_id")}
    keep["wall_s"] = round(time.monotonic() - t0, 2)
    keep["models"] = list((env.get("modelUsage") or {}).keys())
    return env.get("result", ""), keep
