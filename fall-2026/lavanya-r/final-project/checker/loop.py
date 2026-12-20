"""The agent loop: observe, decide, act, record, stop.

Budget and stops are Lavanya R's (notes/2026-12-15-loop-and-gate-rules.md, items 1-3):
at most 20 steps, 40 Claude calls including retries, 10 minutes including Docker startup.
Stop early when a budget runs out, the container becomes unusable, or no remaining step
can run. After a fail or blocked step only independent steps continue. An invalid Claude
reply is retried once with the validation error; a second invalid reply makes the step
blocked, with the validation failure recorded.
The loop never stops because Claude says it is done: Claude is only asked to judge a
failed step, and every stop below is decided by the code.
"""
import subprocess
import time
from dataclasses import dataclass, field, asdict

from .judge import build_prompt as judge_prompt
from .sandbox import SandboxError
from .verdicts import ContractError, Policy, decide, not_run_after, parse_claude_reply, preflight

STEP_TIMEOUT_S = 300


@dataclass
class Limits:
    max_steps: int = 20
    max_calls: int = 40
    max_seconds: int = 600

    def to_dict(self):
        return asdict(self)


@dataclass
class LoopResult:
    rows: list
    stop_reason: str
    calls_used: int
    seconds: float
    trace: list = field(default_factory=list)


def _retry_prompt(prompt, error):
    return (prompt + "\n\nYour previous reply broke the required format: " + str(error) +
            "\nReply again with exactly one JSON object in the required form and nothing else.")


def judge_with_retry(step, receipt, readme_text, ask, state, limits, files=None):
    """At most two calls (Lavanya R's rule 3). Returns (reply or None, attempts)."""
    prompt, attempts = judge_prompt(step, receipt, readme_text, files=files), []
    for _ in range(2):
        if state["calls"] >= limits.max_calls:
            break
        state["calls"] += 1
        text = ask(prompt)
        try:
            if text is None:
                raise ContractError("no reply text (the Claude call failed)")
            reply = parse_claude_reply(text, step)
            attempts.append({"reply": text, "error": None})
            return reply, attempts
        except ContractError as e:
            attempts.append({"reply": text, "error": str(e)})
            prompt = _retry_prompt(judge_prompt(step, receipt, readme_text, files=files), e)
    return None, attempts


def run_loop(steps, readme_text, sandbox_factory, ask, limits, policy=None, clock=time.monotonic,
             fixture=None, calls_already=0):
    policy = policy or Policy()
    start = clock()
    state = {"calls": calls_already}
    rows, trace, stopped = [], [], {}
    stop_reason = None

    def log(event, **kw):
        trace.append({"event": event, "t": round(clock() - start, 2), **kw})

    def not_run(rest, why):
        for s in rest:
            rows.append({"step": s, "verdict": None, "status": "not run", "receipt": None,
                         "why": why, "attempts": [], "files": None})

    try:
        with sandbox_factory() as box:
            if fixture:
                box.copy_in(fixture)
            for i, s in enumerate(steps):
                rest = steps[i:]
                if i >= limits.max_steps:
                    stop_reason = f"step budget ({limits.max_steps}) reached"
                elif clock() - start >= limits.max_seconds:
                    stop_reason = f"time budget ({limits.max_seconds} s) reached"
                elif state["calls"] >= limits.max_calls:
                    stop_reason = f"Claude call budget ({limits.max_calls}) reached"
                if stop_reason:
                    not_run(rest, f"not run: {stop_reason}")
                    break
                if s.id in stopped:
                    not_run([s], f"stopped by step {stopped[s.id].stopped_by}")
                    continue

                log("observe", step=s.id, readme_line=s.readme_line, command=s.command)
                v, r, attempts, files = preflight(s, policy), None, [], None
                if v is None:
                    left = limits.max_seconds - (clock() - start)
                    log("act", step=s.id, command=s.command, timeout_s=int(min(STEP_TIMEOUT_S, left)))
                    try:
                        r = box.run(s.command, readme_line=s.readme_line,
                                    timeout_s=max(1, min(STEP_TIMEOUT_S, left)))
                    except SandboxError as e:
                        stop_reason = "container unusable"
                        log("error", step=s.id, error=str(e))
                        not_run(rest, f"not run: {stop_reason} ({e})")
                        break
                    reply = None
                    if r.exit_code != 0 or r.timed_out:
                        if hasattr(box, "list_files"):
                            try:
                                files = box.list_files()
                            except (SandboxError, subprocess.SubprocessError) as e:
                                log("error", step=s.id, error=f"file list not taken: {e}")
                        reply, attempts = judge_with_retry(s, r, readme_text, ask, state, limits, files=files)
                    v = decide(s, r, reply, files=files)
                    if attempts and reply is None:
                        v.reason = ("Claude's reply broke the contract twice; cause not judged: "
                                    + "; ".join(a["error"] for a in attempts))
                        v.evidence["contract_failures"] = [a["error"] for a in attempts]
                log("decide", step=s.id, label=v.label, reason=v.reason, claude_calls=len(attempts))
                rows.append({"step": s, "verdict": v, "receipt": r, "attempts": attempts, "files": files,
                             "status": "ran" if v.ran else "decided before running", "why": v.reason})
                log("record", step=s.id, label=v.label)
                if v.label in ("fail", "blocked"):
                    stopped.update(not_run_after(steps, s.id))
                    remaining = steps[i + 1:]
                    if remaining and all(x.id in stopped for x in remaining):
                        stop_reason = "no remaining step can run (all depend on a failed or blocked step)"
                        for x in remaining:
                            not_run([x], f"stopped by step {stopped[x.id].stopped_by}")
                        break
    except SandboxError as e:
        stop_reason = "container unusable"
        log("error", error=str(e))
        done = {row["step"].id for row in rows}
        not_run([s for s in steps if s.id not in done], f"not run: {stop_reason} ({e})")

    stop_reason = stop_reason or "all steps done"
    log("stop", reason=stop_reason, claude_calls=state["calls"])
    return LoopResult(rows, stop_reason, state["calls"], round(clock() - start, 2), trace)
