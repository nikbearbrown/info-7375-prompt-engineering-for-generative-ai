"""The agent loop (CONTRACT.md section 5).

Each turn: observe the state, decide the next action, act through a tool, record the
step in the trace, and check whether to stop. `decide` looks only at the agent's own
state; the loop ends when `decide` has nothing left to do (`done`), or a budget, the
policy or a gate stops it. A model is never asked whether the work is finished.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import claude, gate
from .errors import BudgetExhausted, GateBlocked, PolicyRefused
from .index import Index, build_index
from .policy import Policy
from .scan import Reference, scan
from .driver import MAX_REFUSED, RuleDriver
from .suggest import suggest_rule, verify_fix

VERSION = "1.0"
DEFAULT_BUDGET = Path(__file__).resolve().parents[1] / "config" / "budget.json"


@dataclass
class Budget:
    tool_calls: int
    scripts: int
    model_calls: int
    seconds: float
    driver_calls: int = 30

    @classmethod
    def load(cls, path: Path = DEFAULT_BUDGET) -> "Budget":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(data["tool_calls"], data["scripts"], data["model_calls"], data["seconds"],
                   data.get("driver_calls", 30))


SKIP_WHY = {
    "skipped_unknown_receiver": "receiver type unknown; not guessed",
    "skipped_variable": "argument is a variable or a constant from another file; "
                        "its value is not read",
}


@dataclass
class State:
    scripts: list[Path] | None = None
    definitions: list[Path] = field(default_factory=list)
    index: Index | None = None
    queue: list[Path] = field(default_factory=list)
    pending_refs: list[tuple[str, Reference]] = field(default_factory=list)
    needs_fix: list[dict] = field(default_factory=list)
    for_model: list[dict] = field(default_factory=list)
    model_asked: bool = False
    findings: list[dict] = field(default_factory=list)
    skipped: list[dict] = field(default_factory=list)
    scripts_checked: list[str] = field(default_factory=list)
    report_written: bool = False
    used: dict = field(default_factory=lambda: {"tool_calls": 0, "scripts": 0,
                                                "model_calls": 0, "driver_calls": 0})
    refused_choices: int = 0
    exit: str | None = None
    exit_detail: str = ""


class Agent:
    def __init__(self, project: Path, out: Path, suggester: str = "rule",
                 budget: Budget | None = None, replay: dict | None = None,
                 clock=time.monotonic, driver=None):
        self.project = Path(project).resolve()
        self.out = Path(out).resolve()
        self.policy = Policy(self.project, self.out)
        self.suggester = suggester
        self.replay = replay or {}
        self.budget = budget or Budget.load()
        self.clock = clock
        self.driver = driver or RuleDriver()
        self.started = None
        self.state = State()
        self.trace: list[dict] = []
        self.tools = {
            "list_files": self.tool_list_files,
            "build_index": self.tool_build_index,
            "read_script": self.tool_read_script,
            "check_name": self.tool_check_name,
            "suggest_rule": self.tool_suggest_rule,
            "suggest_model": self.tool_suggest_model,
            "write_report": self.tool_write_report,
        }

    # ---- decide ---------------------------------------------------------

    def decide(self) -> tuple[str, dict] | None:
        s = self.state
        if s.scripts is None:
            return "list_files", {}
        if s.index is None:
            return "build_index", {}
        if s.pending_refs:
            return "check_name", {"ref": s.pending_refs[0]}
        if s.needs_fix and self.suggester == "rule":
            return "suggest_rule", {"item": s.needs_fix[0]}
        moves = self.legal_moves()
        if moves == [{"tool": "stop"}]:
            return None                       # complete by the agent's own state
        return self.ask_driver(moves)

    def legal_moves(self) -> list[dict]:
        """Every move the driver may choose now, built by code from the state."""
        s = self.state
        moves = [{"tool": "read_script", "path": p.relative_to(self.project).as_posix()}
                 for p in s.queue]
        if not s.queue and s.needs_fix and not s.model_asked:
            moves.append({"tool": "suggest_model"})
        if not s.queue and not (s.needs_fix and not s.model_asked) and not s.report_written:
            moves.append({"tool": "write_report"})
        moves.append({"tool": "stop"})
        return moves

    def observation(self) -> dict:
        s = self.state
        return {"scripts_unread": len(s.queue), "scripts_read": len(s.scripts_checked),
                "names_not_defined_so_far": sum(f["verdict"] == "error" for f in s.findings),
                "names_waiting_for_a_suggestion": len(s.needs_fix),
                "report_written": s.report_written,
                "budget_left": {k: getattr(self.budget, k) - v for k, v in s.used.items()}}

    def ask_driver(self, moves: list[dict]) -> tuple[str, dict]:
        s = self.state
        while True:
            if not isinstance(self.driver, RuleDriver):
                if s.used["driver_calls"] >= self.budget.driver_calls:
                    raise BudgetExhausted(f"driver-call limit of {self.budget.driver_calls}"
                                          " reached")
                s.used["driver_calls"] += 1
            pick, why, raw = self.driver.choose(self.observation(), moves)
            problem = None
            if not isinstance(pick, int) or not 0 <= pick < len(moves):
                problem = f"move {pick!r} is not on the list of {len(moves)} legal moves"
            elif moves[pick]["tool"] == "stop":
                problem = "stop refused: the work is not complete by the agent's own state"
            self._record("driver", {"driver": self.driver.name, "moves": moves},
                         {"pick": pick, "why": why, "refused": problem, "raw": raw})
            if not problem:
                s.refused_choices = 0
                move = moves[pick]
                if move["tool"] == "read_script":
                    return "read_script", {"path": self.project / move["path"]}
                return move["tool"], {}
            s.refused_choices += 1
            if s.refused_choices >= MAX_REFUSED:
                raise PolicyRefused(f"{MAX_REFUSED} refused choices in a row; last: {problem}")

    # ---- run ------------------------------------------------------------

    def run(self) -> State:
        self.out.mkdir(parents=True, exist_ok=True)
        start = self.clock()
        s = self.state
        try:
            while True:
                action = self.decide()
                if action is None:
                    s.exit = "done"
                    break
                name, args = action
                if name != "write_report":
                    self._charge(name, start)
                result = self.tools[name](**args)
                self._record(name, args, result)
        except BudgetExhausted as exc:
            s.exit, s.exit_detail = "budget", str(exc)
        except PolicyRefused as exc:
            s.exit, s.exit_detail = "refused", str(exc)
        except GateBlocked as exc:
            s.exit, s.exit_detail = self._gate_exit(str(exc)), str(exc)
        except (OSError, RuntimeError) as exc:   # no key, no network, TLS failure, HTTP error
            s.exit, s.exit_detail = "model_unavailable", f"{type(exc).__name__}: {exc}"
        except Exception as exc:   # review finding 10: anything else still ends recorded
            s.exit, s.exit_detail = "error", f"{type(exc).__name__}: {exc}"
        if not s.report_written:
            self.tool_write_report()
            self._record("write_report", {}, "partial report")
        self._record("stop", {}, {"exit": s.exit, "detail": s.exit_detail})
        self.policy.write_text(self.out / "trace.jsonl",
                               "".join(json.dumps(t, default=str) + "\n" for t in self.trace))
        return s

    def _charge(self, tool: str, start: float) -> None:
        u, b = self.state.used, self.budget
        if self.clock() - start > b.seconds:
            raise BudgetExhausted(f"time limit of {b.seconds}s reached")
        if u["tool_calls"] >= b.tool_calls:
            raise BudgetExhausted(f"tool-call limit of {b.tool_calls} reached")
        if tool == "read_script" and u["scripts"] >= b.scripts:
            raise BudgetExhausted(f"script limit of {b.scripts} reached")
        if tool == "suggest_model" and u["model_calls"] >= b.model_calls:
            raise BudgetExhausted(f"model-call limit of {b.model_calls} reached")
        u["tool_calls"] += 1

    @staticmethod
    def _gate_exit(detail: str) -> str:
        for word in ("refused", "deferred", "stale", "pending"):
            if word in detail:
                return f"gate_{word}"
        return "gate_blocked"

    def _record(self, tool: str, args: dict, result) -> None:
        shown = {}
        for k, v in args.items():
            if isinstance(v, Path):
                v = v.relative_to(self.project).as_posix() if self.project in v.parents else v.name
            elif isinstance(v, tuple):
                v = {"file": v[0], **vars(v[1])} if len(v) == 2 else str(v)
            elif isinstance(v, dict) and "finding" in v:
                v = {"name": v["finding"]["name"], "kind": v["finding"]["kind"]}
            shown[k] = v
        self.trace.append({"step": len(self.trace) + 1, "tool": tool, "args": shown,
                           "result": result})

    # ---- tools ----------------------------------------------------------

    def tool_list_files(self):
        s = self.state
        assets = self.project / "Assets"
        found = sorted(p for p in assets.rglob("*") if p.is_file()) if assets.exists() else []
        s.scripts = [p for p in found if p.suffix == ".cs"]
        s.definitions = [p for p in found
                         if p.suffix in (".controller", ".shader", ".shadergraph", ".inputactions")]
        tm = self.project / "ProjectSettings" / "TagManager.asset"
        if tm.exists():
            s.definitions.append(tm)
        s.queue = list(s.scripts)
        return {"scripts": len(s.scripts), "definition_files": len(s.definitions)}

    def tool_build_index(self):
        self.state.index = build_index(self.policy, self.state.definitions)
        return {k: len(v) for k, v in self.state.index.names.items()}

    def tool_read_script(self, path: Path):
        s = self.state
        text = self.policy.read_text(path)
        rel = path.relative_to(self.project).as_posix()
        refs = []
        for r in scan(text):
            if r.kind in SKIP_WHY:
                s.skipped.append({"file": rel, "line": r.line, "name": r.name,
                                  "why": SKIP_WHY[r.kind]})
            else:
                refs.append(r)
        s.queue.remove(path)
        s.used["scripts"] += 1
        s.scripts_checked.append(rel)
        s.pending_refs.extend((rel, r) for r in refs)
        return {"file": rel, "references": len(refs)}

    def tool_check_name(self, ref: tuple[str, Reference]):
        s = self.state
        rel, r = s.pending_refs.pop(0)
        base = {"file": rel, "line": r.line, "kind": r.kind, "name": r.name}
        if not r.literal:
            s.findings.append({**base, "verdict": "unverifiable", "fix": None,
                               "suggested_by": None})
            return "unverifiable"
        if s.index.defines(r.kind, r.name):
            return "defined"
        if r.kind in s.index.unreadable:
            # Cannot tell "does not exist" from "could not read where it is defined".
            s.findings.append({**base, "verdict": "unverifiable", "fix": None,
                               "suggested_by": None,
                               "why": "; ".join(s.index.unreadable[r.kind])})
            return "unverifiable: definitions unreadable"
        finding = {**base, "verdict": "error", "fix": None, "suggested_by": None}
        s.findings.append(finding)
        s.needs_fix.append({"finding": finding, "snippet": r.snippet})
        return "not defined"

    def tool_suggest_rule(self, item: dict):
        self.state.needs_fix.pop(0)
        f = item["finding"]
        proposed = suggest_rule(f["kind"], f["name"], self.state.index)
        return self._apply(f, proposed, "rule")

    def tool_suggest_model(self):
        s = self.state
        s.model_asked = True
        unresolved = [{"kind": i["finding"]["kind"], "name": i["finding"]["name"],
                       "snippet": i["snippet"]} for i in s.needs_fix]
        items = claude.build_items(unresolved, s.index.as_json())
        payload = {"send_to": claude.API_URL, "model": claude.MODEL, "items": items}
        if self.suggester == "claude":
            fp = gate.write_request(self.policy, self.out, "G1",
                                    "send these items to Claude", payload)
            gate.require_approved(self.out, "G1", payload)
            s.used["model_calls"] += 1
            answers, raw = claude.ask(self.policy, items, g1_approved=True)
            source = "claude"
        else:  # replay: a saved answer file, used for tests and the controlled failure
            fp, raw = gate.fingerprint(payload), None
            answers = {i: self.replay.get(it["name"]) for i, it in enumerate(items)}
            source = "replay"
        results = []
        for i, item in enumerate(s.needs_fix):
            results.append(self._apply(item["finding"], answers.get(i), source))
        s.needs_fix = []
        return {"g1_fingerprint": fp, "results": results, "raw": raw}

    def _apply(self, finding: dict, proposed, source: str) -> dict:
        accepted, rejection = verify_fix(finding["kind"], proposed, self.state.index)
        finding["fix"] = accepted
        finding["suggested_by"] = source if accepted else None
        if rejection:
            finding["rejected_suggestion"] = {"by": source, "fix": proposed,
                                              "reason": rejection}
        return {"name": finding["name"], "proposed": proposed, "accepted": accepted,
                "rejected": rejection}

    def tool_write_report(self):
        from .report import write_report  # local import keeps the tool list readable
        self.state.report_written = True
        return write_report(self)
