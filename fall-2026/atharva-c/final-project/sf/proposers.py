"""Proposers: the "decide" step of the loop (CONTRACT.md > The loop).

  heuristic  rule-based, no model: one test per column from the dev profile (the baseline Claude must beat)
  claude     `claude -p` with --tools "" (the model gets no tools); every prompt and response saved, dated
  replay     the saved responses of an earlier claude run, in order (reproduces that run, not the model)

Every proposer returns a list of raw specs. The loop validates them; nothing a proposer
returns is executed or trusted before sf.spec.validate.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from sf import spec as SP


class ModelOutputError(ValueError):
    pass


class ProposerError(RuntimeError):
    pass


def parse_model_output(text: str) -> list:
    """The tests list from a model reply: a ```json fenced block, else the first {...} span."""
    if not isinstance(text, str):
        raise ModelOutputError("reply is not text")
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    body = m.group(1) if m else None
    if body is None:
        i, j = text.find("{"), text.rfind("}")
        if i < 0 or j <= i:
            raise ModelOutputError("no JSON object in the reply")
        body = text[i:j + 1]
    try:
        data = json.loads(body)
    except json.JSONDecodeError as e:
        raise ModelOutputError(f"reply JSON does not parse: {e}") from None
    tests = data.get("tests") if isinstance(data, dict) else data
    if not isinstance(tests, list):
        raise ModelOutputError("reply has no 'tests' list")
    return tests


# ---- heuristic ---------------------------------------------------------------------------------

def _num(v: str, typ: str):
    f = float(v)
    return int(f) if typ.upper() in ("INTEGER", "BIGINT", "SMALLINT", "TINYINT", "HUGEINT") else f


def _ts(v: str) -> str:
    return v[:19]


class Heuristic:
    """Copies what the dev profile shows: no nulls -> not_null; few values -> accepted_values (observed);
    otherwise range (observed min..max); plus unique_rows and row_count +-10%.
    Builds the whole list once and hands it over max_new at a time (v1: v0 returned everything at
    iteration 1, the loop kept the first 12 and the rest were never tried)."""
    name, uses_model = "heuristic", False

    def __init__(self, max_new: int = 12):
        self.max_new, self.queue = max_new, None

    def propose(self, ctx: dict) -> list:
        if self.queue is None:
            self.queue = self.all_tests(ctx["profile"])
        batch, self.queue = self.queue[:self.max_new], self.queue[self.max_new:]
        return batch

    def all_tests(self, prof: dict) -> list:
        out = []
        for c, p in prof["columns"].items():
            typ, slug = p["type"], re.sub(r"[^a-z0-9_]", "_", c.lower())[:30]
            numeric = any(typ.upper().startswith(n) for n in SP.NUMERIC)
            ts = typ.upper().startswith("TIMESTAMP")
            if p["nulls"] == 0:
                out.append({"id": f"{slug}_not_null", "type": "not_null", "column": c,
                            "rationale": "no nulls in the dev profile"})
            if "values" in p and not ts:
                vals = [_num(v, typ) if numeric else v for v, _ in p["values"]]
                if numeric or all(SP.STR_RE.match(v) for v in vals):
                    out.append({"id": f"{slug}_values", "type": "accepted_values", "column": c, "values": vals,
                                "rationale": f"{len(vals)} distinct values in the dev profile"})
                    continue
            if (numeric or ts) and p["min"] is not None:
                lo, hi = (_ts(p["min"]), _ts(p["max"])) if ts else (_num(p["min"], typ), _num(p["max"], typ))
                out.append({"id": f"{slug}_range", "type": "range", "column": c, "min": lo, "max": hi,
                            "rationale": "observed min and max in the dev profile"})
        n = prof["rows"]
        out.append({"id": "no_duplicate_rows", "type": "unique_rows", "rationale": "dev has no duplicate rows"})
        out.append({"id": "row_count_band", "type": "row_count", "min": int(n * 0.9), "max": int(n * 1.1),
                    "rationale": "dev row count +-10%"})
        return out


# ---- claude ------------------------------------------------------------------------------------

PROMPT = """You are the proposer step of a data-quality agent. You write tests for ONE table and get no tools.
Reply with ONE JSON object and nothing else: {{"tests": [ ... ]}}, at most {max_new} tests.

Each test is an object with "id" ([a-z0-9_]{{1,48}}, new), "type", its fields, optional "error_if"
(int >= 0, the test fails when MORE than this many rows fail), and "rationale" (<= 300 chars). Types:
  not_null {{column}} | unique_rows {{columns?}} | accepted_values {{column, values}} |
  range {{column, min?, max?}} (timestamps as "YYYY-MM-DD HH:MM:SS") |
  expression {{expr}} (columns, numbers, + - * / ( ) < > <= >= = <> !=, and or not is null, abs coalesce epoch;
  no quotes, no strings, no SQL keywords; a row fails when expr is false) | row_count {{min?, max?}}

A test that fails on the clean table is rejected as noisy. A test that catches nothing new is dropped.
Prefer rules that would still hold on next week's data (documented domain limits) over the exact
extremes of this sample. You do not decide when the work is done; the loop does.

TABLE PROFILE (clean dev slice, {rows} rows):
{profile}

CURRENT SUITE ({n_suite} tests) and failing-row counts (clean, then each planted fault):
{suite}

PLANTED FAULTS NOT YET CAUGHT (id, kind, column):
{uncaught}

REJECTED LAST ITERATION:
{rejected}
"""


def render_prompt(ctx: dict, max_new: int) -> str:
    return PROMPT.format(
        max_new=max_new, rows=ctx["profile"]["rows"],
        profile=json.dumps(ctx["profile"]["columns"], indent=None, default=str),
        n_suite=len(ctx["suite"]),
        suite=json.dumps([{"test": t, "counts": ctx["scorecard"].get(t["id"])} for t in ctx["suite"]], default=str),
        uncaught=json.dumps(ctx["uncaught"]) if ctx["uncaught"] else "none",
        rejected=json.dumps(ctx["rejected_last"]) if ctx["rejected_last"] else "none")


class ClaudeCLI:
    name, uses_model = "claude", True

    def __init__(self, save, model: str = "sonnet", timeout: int = 180, max_new: int = 12, cli: str = "claude"):
        self.save, self.model, self.timeout, self.max_new, self.cli = save, model, timeout, max_new, cli

    def propose(self, ctx: dict) -> list:
        prompt = render_prompt(ctx, self.max_new)
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        t0 = time.monotonic()
        try:
            cp = subprocess.run([self.cli, "-p", "--output-format", "json", "--tools", "", "--no-session-persistence",
                                 "--model", self.model], input=prompt, capture_output=True, text=True,
                                timeout=self.timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise ProposerError(f"claude CLI did not run: {e}") from None
        rec = {"iteration": ctx["iteration"], "at": at, "model_requested": self.model,
               "seconds": round(time.monotonic() - t0, 1), "exit_code": cp.returncode,
               "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "prompt": prompt,
               "stdout": cp.stdout[-200000:], "stderr": cp.stderr[-4000:]}
        try:
            env = json.loads(cp.stdout)
        except json.JSONDecodeError:
            env = {}
        rec["result_text"] = env.get("result")
        rec["models_used"] = list((env.get("modelUsage") or {}).keys())
        rec["is_error"] = bool(env.get("is_error")) or cp.returncode != 0 or env.get("terminal_reason") == "api_error"
        self.save(f"model/iter{ctx['iteration']:02d}.json", json.dumps(rec, indent=2, ensure_ascii=False))
        if rec["is_error"] or not rec["result_text"]:
            raise ProposerError(f"claude CLI error: {(rec['result_text'] or cp.stderr or cp.stdout)[:300]}")
        return parse_model_output(rec["result_text"])


class Replay:
    """Feeds back the saved replies of an earlier claude run (out/<run>/model/iterNN.json), in order."""
    name, uses_model = "replay", False

    def __init__(self, run_dir: Path | str):
        self.files = sorted(Path(run_dir, "model").glob("iter*.json"))
        if not self.files:
            raise ProposerError(f"no saved model replies in {run_dir}/model")
        self.source = str(run_dir)

    def propose(self, ctx: dict) -> list:
        i = ctx["iteration"] - 1
        if i >= len(self.files):
            return []
        rec = json.loads(self.files[i].read_text())
        if rec.get("is_error") or not rec.get("result_text"):
            raise ProposerError(f"saved reply {self.files[i].name} was an error")
        return parse_model_output(rec["result_text"])


class TextReplay:
    """For failure cases: replies given as plain strings."""
    name, uses_model = "text-replay", False

    def __init__(self, texts):
        self.texts = list(texts)

    def propose(self, ctx: dict) -> list:
        i = ctx["iteration"] - 1
        return parse_model_output(self.texts[i]) if i < len(self.texts) else []
