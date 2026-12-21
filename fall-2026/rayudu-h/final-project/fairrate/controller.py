"""The controller loop (packet/plan.md): one step at a time, with budgets, exits and records.

Budgets are Hemanth's D6: 2 redrafts, 4 model calls, 60 seconds per bill (time at the gates not
counted), and the step cap that follows (13). The model never ends a run; only these exits do:
done, already_basic, cant_verify, out_of_scope, deferred, refused, over_budget, policy_violation,
and stopped (the person closed the window or pressed Ctrl-C; added Dec 20).
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import ROOT, checks, explain, model, rates, reader
from .gates import Approval, Decision, defer, fingerprint, gate2_view
from .policy import Policy, Refused

RUNS = ROOT / "runs"
MAX_CALLS, MAX_REDRAFTS, MAX_SECONDS, MAX_STEPS, REREAD_CAP = 4, 2, 60.0, 13, 1
FIXED_AT_GATE2 = "(fixed by the person at Gate 2)"


class OverBudget(Exception):
    pass


@dataclass
class Result:
    run_id: str
    outcome: str
    detail: str = ""
    claims: dict = field(default_factory=dict)
    answer: str = ""
    steps: list = field(default_factory=list)
    calls: int = 0
    seconds: float = 0.0
    cost_usd: str = "0"
    flagged: list = field(default_factory=list)


class Run:
    def __init__(self, bill: Path, client_factory: Callable[[Policy], object], gate1: Callable, gate2: Callable,
                 eval_mode: bool = False, runs_root: Path = RUNS, run_id: str | None = None,
                 clock: Callable[[], float] = time.monotonic, keep_bill: bool = False):
        self.run_id = run_id or dt.datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.dir = Path(runs_root) / self.run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.src = Path(bill)
        self.policy = Policy(self.dir, inputs=(self.src,), eval_mode=eval_mode)
        self.client = client_factory(self.policy)
        self.gate1, self.gate2 = gate1, gate2
        self.clock, self.t0, self.gate_time = clock, clock(), 0.0
        self.calls = self.redrafts = self.rereads = 0
        self.steps: list[dict] = []
        self.cost = 0.0
        self.keep_bill = keep_bill
        self.where = ""                       # "Gate 1" / "Gate 2" while a gate waits for the person
        self.state = {"run_id": self.run_id, "bill_sha256": reader.sha256_file(self.src), "status": "running",
                      "started": dt.datetime.now().isoformat(timespec="seconds"), "eval_mode": eval_mode}

    # ---- records ----
    def _write(self, name: str, data) -> None:
        p = self.policy.check_write(self.dir / name)
        p.write_text(data if isinstance(data, str) else json.dumps(data, indent=1, default=str))

    def _append(self, name: str, row: dict) -> None:
        p = self.policy.check_write(self.dir / name)
        with open(p, "a") as f:
            f.write(json.dumps(row, default=str) + "\n")

    def _step(self, name: str, **info) -> None:
        self.steps.append({"step": name, **info})
        self._append("tool_results.jsonl", {"step": name, "at": dt.datetime.now().isoformat(timespec="seconds"), **info})
        if len(self.steps) > MAX_STEPS:
            raise OverBudget(f"steps: more than {MAX_STEPS}")
        if self.elapsed() > MAX_SECONDS:
            raise OverBudget(f"time: more than {MAX_SECONDS:.0f} seconds (gates not counted)")

    def elapsed(self) -> float:
        return self.clock() - self.t0 - self.gate_time

    def _gate(self, fn, *args):
        t = self.clock()
        self.where = "Gate 1" if fn is self.gate1 else "Gate 2"
        try:
            d = fn(*args)
        except (EOFError, OSError) as e:    # the gate cannot read an answer: the window is gone
            raise KeyboardInterrupt(f"input gone: {type(e).__name__}") from e
        finally:
            self.gate_time += self.clock() - t
        self.where = ""
        return d

    def _ask(self, kind: str, system: str, user: str, schema: dict) -> dict:
        if self.calls >= MAX_CALLS:
            raise OverBudget(f"model calls: {MAX_CALLS} used")
        r = self.client.call(kind, system, user, schema)
        self.calls += 1                                   # counted only once a reply exists
        self.cost += float(r.cost_usd)
        self._append("model_calls.jsonl", {"kind": kind, "model": r.model, "key": r.key, "from_replay": r.from_replay,
                                            "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                                            "cost_usd": r.cost_usd, "stop_reason": r.stop_reason, "reply": r.text})
        if r.stop_reason not in ("end_turn", "stop_sequence"):
            return {}
        try:
            return json.loads(r.text)
        except json.JSONDecodeError:
            return {}

    # ---- the run ----
    def execute(self) -> Result:
        outcome, detail, claims, answer, flagged = "cant_verify", "", {}, "", []
        try:
            outcome, detail, claims, answer, flagged = self._steps()
        except OverBudget as e:
            outcome, detail = "over_budget", str(e)
        except Refused as e:
            outcome, detail = "policy_violation", str(e)
        except model.NoReplay as e:
            outcome, detail = "cant_verify", f"no saved model answer: {e}"
        except model.OverCap as e:
            outcome, detail = "over_budget", str(e)
        except model.NoKey as e:
            outcome, detail = "cant_verify", f"Claude API error: {e}"
        except KeyboardInterrupt:  # Ctrl-C, or the window closed (cli.py turns its hang-up into this)
            outcome = "stopped"
            detail = f"stopped at {self.where or 'a step outside the gates'} (window closed or Ctrl-C)"
            self._append("tool_results.jsonl", {"step": "stopped", "at": dt.datetime.now().isoformat(timespec="seconds"),
                                                "where": self.where or "outside the gates"})
        except Exception as e:  # anthropic.AnthropicError and network errors: the call failed, nothing decided
            if type(e).__module__.split(".")[0] != "anthropic":
                raise
            outcome, detail = "cant_verify", f"Claude API error: {type(e).__name__}: {str(e)[:160]}"
        if outcome != "deferred":
            self.state.update(status=outcome, detail=detail, finished=dt.datetime.now().isoformat(timespec="seconds"))
            self._write("state.json", self.state)
            if not self.keep_bill:
                for p in self.dir.glob("bill.*"):
                    p.unlink()                       # S9: the bill is deleted after the answer (D8)
        return Result(self.run_id, outcome, detail, claims, answer, self.steps, self.calls,
                      round(self.elapsed(), 2), f"{self.cost:.4f}", flagged)

    def _steps(self):
        # S1: read the bill (a copy inside runs/<id>/, so deleting it never touches the original)
        self.policy.check_read(self.src)
        copy = self.policy.check_write(self.dir / f"bill{self.src.suffix.lower()}")
        if copy != self.src.resolve():          # resuming a deferred run reads its own saved copy
            shutil.copyfile(self.src, copy)
        text, method = reader.extract_text(copy)
        if not text.strip():
            self._step("read_bill", method=method, chars=0)
            return "cant_verify", "no text could be read from the bill", {}, "", []
        masked, applied = reader.mask(text)
        self._step("read_bill", method=method, chars=len(text), masked=applied)

        # G1: nothing leaves the computer without approval of this exact text
        fp1 = fingerprint(masked)
        d1 = self._gate(self.gate1, masked, fp1, self.policy)
        a1 = Approval("gate1", fp1, d1)
        self._append("approvals.jsonl", a1.record())
        self._step("gate1", choice=d1.choice, fingerprint=fp1[:12])
        if d1.choice == "refuse":
            return "refused", "refused at Gate 1: nothing was sent", {}, "", []
        if d1.choice == "defer":
            self.state.update(deferred_at_gate="gate1", masked_text=masked)
            defer(self.dir, self.state)
            return "deferred", "deferred at Gate 1", {}, "", []

        fields = {}
        while True:
            # S2: fill the form (only the approved text may be sent)
            a1.require(fingerprint(masked), self.policy)
            hint = "" if not fields else "\nA previous reading failed these checks; read again carefully: " + ", ".join(self._last_failed)
            fields = self._ask("form", model.FORM_SYSTEM, f"<bill_text>\n{masked}\n</bill_text>{hint}", model.FORM_SCHEMA)
            if not fields:
                self._step("extract_fields", ok=False)
                self._last_failed = ["1_quote_not_in_text"]
                failed, quote_fields = self._last_failed, []
            else:
                # S3: the six checks
                parsed, failed = checks.run_checks(fields, text)
                quote_fields = parsed.problems.get("quotes", [])
                self._last_failed = failed
                self._step("check_fields", failed=failed, problems=parsed.problems)
            # C1: Hemanth's fixed rules
            action, flagged = checks.decide(failed, self.rereads, REREAD_CAP, quote_fields)
            self._step("rules_c1", action=action, flagged=flagged)
            if action == "reread":
                self.rereads += 1
                continue
            break
        if not fields:
            return "cant_verify", "the model's reply could not be read, even after a re-read", {}, "", []
        if action == "out_of_scope":
            return "out_of_scope", "not a Massachusetts utility covered by Fair Rate (National Grid, Eversource, Unitil)", {}, "", []
        if action == "cant_verify":
            why = parsed.problems.get("utility") or f"missing field(s): {', '.join(parsed.problems.get('missing', []))}"
            return "cant_verify", why, {}, "", []
        if action == "already_basic":
            return "already_basic", "you're already on basic service, so there is no supplier markup on this bill", {}, \
                "You're already on basic service: this bill has no competitive supplier charge to compare.", []

        # G2: the person checks the numbers against the bill image; any change cancels the approval
        while True:
            view = gate2_view(fields, flagged)
            fp2 = fingerprint(view)
            d2 = self._gate(self.gate2, view, fp2, copy, self.policy)
            a2 = Approval("gate2", fp2, d2)
            self._append("approvals.jsonl", a2.record())
            self._step("gate2", choice=d2.choice, fingerprint=fp2[:12], flagged=flagged)
            if d2.choice == "fix":
                if d2.field not in view["fields"]:   # review #4: a name not on the form changes nothing
                    self._step("fix_ignored", field=d2.field, why="not a field on this form")
                    continue
                fields[d2.field] = {"value": d2.value, "quote": FIXED_AT_GATE2}
                parsed, failed = checks.run_checks({k: v for k, v in fields.items()}, text + "\n" + d2.value)
                # review #4: only the fields the person fixed lose their quote failure; the others stay flagged
                quote_fields = [n for n in parsed.problems.get("quotes", []) if fields[n]["quote"] != FIXED_AT_GATE2]
                if not quote_fields:
                    failed = [f for f in failed if f != "1_quote_not_in_text"]
                _, flagged = checks.decide(failed, REREAD_CAP, REREAD_CAP, quote_fields)
                self._step("recheck_after_fix", failed=failed)
                continue
            break
        if d2.choice == "refuse":
            why = "a flagged field could not be confirmed" if flagged else "refused at Gate 2"
            return "cant_verify" if flagged else "refused", why, {}, "", flagged
        if d2.choice == "defer":
            self.state.update(deferred_at_gate="gate2", fields=fields)
            defer(self.dir, self.state)
            return "deferred", "deferred at Gate 2", {}, "", flagged

        # S4-S5: prices and math, only with the approved fields
        a2.require(fingerprint(gate2_view(fields, flagged)), self.policy)
        parsed, failed = checks.run_checks(fields, text + "\n" + "\n".join(v["value"] for v in fields.values()))
        if parsed.start is None or parsed.end is None or "3_date_problem" in failed:
            return "cant_verify", f"dates: {parsed.problems.get('dates', 'unreadable')}", {}, "", flagged
        try:
            basic, lines = rates.basic_cost(rates.load(), parsed.zone, parsed.start, parsed.end, parsed.kwh)
        except rates.NoPrice as e:
            return "cant_verify", str(e), {}, "", flagged
        supplier = parsed.charge
        claims = {"zone": parsed.zone, "start": parsed.start.isoformat(), "end": parsed.end.isoformat(),
                  "days": (parsed.end - parsed.start).days, "kwh": str(parsed.kwh), "supplier_price": str(parsed.price),
                  "supplier_cost": str(supplier), "basic_cost": str(basic), "difference": str(supplier - basic),
                  "price_lines": lines}
        self._write("claims.json", claims)
        self._step("compare", supplier=str(supplier), basic=str(basic))

        # S6-S7 / C2: wording, verified against the calculator; redraft, then the template
        words, bad = "", ["(not drafted)"]
        numbers = explain.words_input(claims)
        while self.calls < MAX_CALLS:
            extra = f"\nYour last draft used numbers not in the input: {', '.join(bad)}. Use only the given numbers." \
                if words else ""
            out = self._ask("words", model.WORDS_SYSTEM, json.dumps(numbers) + extra, model.WORDS_SCHEMA)
            words = out.get("explanation", "")
            bad = explain.verify_numbers(words, claims) if words else ["(empty)"]
            self._step("verify_numbers", bad=bad)
            if not bad:
                break
            self.redrafts += 1
            if self.redrafts > MAX_REDRAFTS:
                break
        if bad:
            words = explain.template(claims)
            self._step("template", reason="redrafts or model calls used up")
        if supplier > basic:   # switching back only helps when the supplier charged more
            steps = explain.switch_back(parsed.zone, fields.get("supplier_name", {}).get("value", ""),
                                        fields.get("supplier_phone", {}).get("value", ""))
            answer = words + "\n\nHow to switch back:\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
        else:
            answer = words + "\n\n" + explain.no_switch_needed()
        self._write("answer.md", answer + "\n")
        self._step("answer", chars=len(answer))
        return "done", "", claims, answer, flagged
