"""The ProductLens loop: observe, decide, act, record, stop (plan.md Part A).

intake -> plan -> GATE 1 -> agents (market, customer, risk; two turns each, tools
under policy) -> code checks -> evaluator -> at most one revision per failed
section -> code checks + evaluator again -> assemble brief -> GATE 2 -> export.

The run never stops because the model says it is done. It stops when the brief
passes every code check and Gate 2 is approved, or on a refusal, a deferral
(paused), an exhausted budget, a policy stop, or an unrecoverable error.
"""

import json
from pathlib import Path

from . import __version__
from .budget import Budget, BudgetExhausted
from .checks import (SECTIONS, apply_evidence_checks, grounding_score, intake_refusals, numbers_in,
                     required_sections_ok, scan_injection, validate_section)
from .corpus import EXPORT_FIELDS, CorpusError, load_scenario, public_view, source_fingerprint
from .gates import GateError, approval_problem, gate_hash, prompt_gate, render_gate1, render_gate2
from .models import ModelError, SensitiveDataBlocked, parse_json
from .policy import Policy, PolicyStop, handle_tool_request
from .report import render_html, render_markdown
from .state import RunStore, StateError, new_run_id
from .util import iso, sha256_obj, sha256_text

PROMPTS = Path(__file__).resolve().parent / "prompts"
PROMPT_FILES = {"agent": "agent.v1.md", "evaluator": "evaluator.v1.md", "baseline": "baseline.v1.md"}

QUESTIONS = {
    "market": "What alternatives already address this objective, and how could this feature differ?",
    "customer": "Which user needs, pain points and adoption barriers does this feature touch?",
    "risk": "How could this feature fail to reach the objective, and which experiment tests the biggest risk first?",
}
EXCLUSIONS = ["a go/no-go verdict", "live company data", "running real A/B tests",
              "any source not listed below", "personal or confidential data"]

# Terminal statuses. Only "succeeded" counts as success (T48).
PAUSED = ("paused_gate1", "paused_gate2")
FINAL = ("succeeded", "refused_intake", "refused_gate1", "refused_gate2", "partial", "stopped_policy", "failed")


def prompt_text(name):
    return (PROMPTS / PROMPT_FILES[name]).read_text(encoding="utf-8")


def prompt_versions():
    return {k: {"file": v, "sha256": sha256_text(prompt_text(k))[:16]} for k, v in PROMPT_FILES.items()}


class LiveNotConfirmed(Exception):
    pass


class Run:
    """One ProductLens run. All side effects go through RunStore; all model calls through the budget."""

    def __init__(self, model, store, state, scenario, ask=input, say=print, interactive=True, ledger=None):
        self.model, self.store, self.state, self.scenario = model, store, state, scenario
        self.ask, self.say, self.interactive, self.ledger = ask, say, interactive, ledger
        self.budget = Budget.from_state(state["budget"])
        self.policy = Policy.from_state(state.get("policy", {}))
        self.sources_by_id = {s["id"]: s for s in scenario["sources"]}

    # ------------------------------------------------------------ construction
    @classmethod
    def start(cls, scenario_id, model, base=None, corpus_root=None, limits=None, live_confirmation=None,
              plant=None, ask=input, say=print, interactive=True, ledger=None, run_id=None):
        if model.mode == "live" and not live_confirmation:
            raise LiveNotConfirmed("live mode needs an explicit human confirmation of data and budget (T45)")
        run_id = run_id or new_run_id()
        store = RunStore(run_id, base)
        store.lock()
        try:
            try:
                scenario = load_scenario(scenario_id, corpus_root)
            except CorpusError as exc:
                scenario = {"scenario": scenario_id, "name": "?", "feature": "", "objective": "", "sources": []}
                store.log("corpus_error", error=str(exc))
            state = {
                "run_id": run_id, "scenario_id": scenario_id, "mode": model.mode, "model": model.model,
                "productlens_version": __version__, "prompts": prompt_versions(),
                "corpus_root": str(corpus_root) if corpus_root else None,
                "status": "running", "created": iso(), "steps_done": [], "plant": plant,
                "budget": Budget(limits).to_state(), "policy": Policy().to_state(),
                "live_confirmations": [live_confirmation] if live_confirmation else [],
                "sections": {}, "downgrades": {}, "revisions": {}, "issues": [], "gates": {},
                "stop_reason": None, "calls": [],
            }
            store.save(state)
            store.log("run_started", scenario=scenario_id, mode=model.mode, model=model.model, plant=plant)
            run = cls(model, store, state, scenario, ask, say, interactive, ledger)
            run.drive()
            return run
        finally:
            store.unlock()

    @classmethod
    def resume(cls, run_id, model, base=None, live_confirmation=None, ask=input, say=print, interactive=True, ledger=None):
        store = RunStore(run_id, base)
        store.lock()
        try:
            state = store.load()  # raises on missing/corrupt state (T50)
            if state["status"] not in PAUSED:
                raise StateError(f"run {run_id} is {state['status']}; only a paused run can be resumed")
            if state["mode"] != model.mode:
                raise StateError(f"run {run_id} was started in {state['mode']} mode; resume it in the same mode")
            if model.mode == "live":
                if not live_confirmation:
                    raise LiveNotConfirmed("resuming a live run needs confirmation of the remaining budget (T46)")
                state["live_confirmations"].append(live_confirmation)
            scenario = load_scenario(state["scenario_id"], state.get("corpus_root"))
            state["status"] = "running"
            store.log("run_resumed", usage=state["budget"]["usage"])
            run = cls(model, store, state, scenario, ask, say, interactive, ledger)
            run.drive()
            return run
        finally:
            store.unlock()

    # ------------------------------------------------------------ helpers
    def log(self, event, **f):
        self.store.log(event, **f)

    def save(self):
        self.state["budget"] = self.budget.to_state()
        self.state["policy"] = self.policy.to_state()
        self.store.save(self.state)

    def done(self, step):
        return step in self.state["steps_done"]

    def mark(self, step):
        self.state["steps_done"].append(step)
        self.save()

    def finish(self, status, reason=None):
        self.state["status"] = status
        self.state["stop_reason"] = reason
        self.state["finished"] = iso()
        self.log("run_stopped", status=status, reason=reason)
        if status in ("partial", "stopped_policy", "failed"):
            self.write_partial(reason)
        self.save()

    def write_partial(self, reason):
        """Keep partial findings in the run directory, clearly unapproved (T33). Never exported."""
        done = [s for s in SECTIONS if s in self.state.get("sections", {})]
        lines = ["# PARTIAL — NOT APPROVED", "",
                 f"Run `{self.state['run_id']}` · scenario {self.state['scenario_id']} · mode {self.state['mode']}",
                 f"Stopped because: {reason}",
                 "Incomplete sections: " + (", ".join(s for s in SECTIONS if s not in done) or "none"), "",
                 "These findings were not approved at Gate 2 and must not be used as a final brief.", ""]
        if self.state["mode"] == "mock":
            lines.insert(1, "MOCK: not a model output.")
        for name in done:
            lines.append(f"## {name}")
            for c in self.state["sections"][name].get("claims", []):
                lines.append(f"- [{c['status']}] {c['id']}: {c['text']}")
            lines.append("")
        self.store.write_run_file("partial.md", "\n".join(lines))

    def call(self, role, system, task):
        """The only path to the model: budget check before, record after (T29-T31)."""
        self.budget.before_call(self.ledger)
        prompt = f"<task>{json.dumps(task, ensure_ascii=False)}</task>"
        with self.budget.active():
            try:
                result = self.model.complete(role, system, prompt)
            except ModelError as exc:
                self.budget.record_call(0.0, self.ledger)
                self.log("model_error", role=role, error=str(exc))
                self.save()
                raise
        self.budget.record_call(result.cost_usd, self.ledger)
        if result.mode == "live":
            self.state["model"] = result.model
        rec = {"role": role, "mode": result.mode, "model": result.model, "cost_usd": result.cost_usd,
               "latency_s": result.latency_s, "ts": iso()}
        self.state["calls"].append(rec)
        self.log("model_call", **rec, usage=dict(self.budget.usage))
        if self.budget.usage.get("overrun"):
            self.log("budget_overrun", detail=self.budget.usage["overrun"])
        self.save()
        return result

    # ------------------------------------------------------------ gate content
    def gate1_content(self):
        sc = self.scenario
        return {
            "run_id": self.state["run_id"], "mode": self.state["mode"],
            "model": getattr(self.model, "model_alias", self.model.model) if self.state["mode"] == "live" else self.model.model,
            "scenario_id": self.state["scenario_id"], "name": sc["name"], "feature": sc["feature"], "objective": sc["objective"],
            "questions": [{"section": s, "question": QUESTIONS[s]} for s in SECTIONS],
            "sources": [{"id": s["id"], "publisher": s["publisher"], "title": s["title"], "url": s["url"],
                         "accessed": s["accessed"], "caveat": s.get("caveat"), "license": s.get("license"),
                         "attribution": s.get("attribution"), "fingerprint": source_fingerprint(s)} for s in sc["sources"]],
            "exclusions": EXCLUSIONS,
            "budget": self.budget.limits,
            "data_leaving": ("none (mock mode runs offline)" if self.state["mode"] == "mock" else
                             "the synthetic scenario text, the approved excerpts above and the agents' draft sections, "
                             "sent to Anthropic through the Claude Code CLI"),
        }

    def gate2_content(self):
        return {
            "run_id": self.state["run_id"],
            "brief": self.state["brief"],
            "downgrades": [d for s in SECTIONS for d in self.state["downgrades"].get(s, [])],
            "open_issues": [i for i in self.state["issues"] if i.get("severity") in ("critical", "major", "minor")],
            "incomplete": self.state.get("incomplete", []),
            "usage": {k: self.budget.usage[k] for k in ("calls", "active_seconds", "cost_usd")},
        }

    def run_gate(self, gate, content):
        """Show the gate (interactive) or pause. Returns True only on a valid approval."""
        key = f"gate{gate}"
        existing = self.state["gates"].get(key)
        if existing and existing["decision"] == "approve":
            problem = approval_problem(existing, gate, content)
            if problem is None:
                return True
            self.log("approval_invalidated", gate=gate, reason=problem)
            self.state["gates"].pop(key)
        renderer = render_gate1 if gate == 1 else render_gate2
        h = gate_hash(gate, content)
        self.store.write_run_file(f"gate{gate}.txt", renderer(content) + f"\n\nsha256 {h}\n")
        if not self.interactive:
            self.log("gate_waiting", gate=gate, sha256=h)
            self.finish(f"paused_gate{gate}", f"waiting for a human decision at Gate {gate}")
            return False
        record = prompt_gate(gate, content, self.ask, self.say)  # active time is not counted while waiting
        return self.apply_decision(gate, record)

    def apply_decision(self, gate, record):
        self.state["gates"][f"gate{gate}"] = record
        self.state.setdefault("gate_history", []).append(record)
        self.log("gate_decision", **record)
        if record["decision"] == "approve":
            self.save()
            return True
        if record["decision"] == "defer":
            self.finish(f"paused_gate{gate}", f"deferred at Gate {gate} by {record['operator']}")
        else:
            self.finish(f"refused_gate{gate}", f"refused at Gate {gate}: {record['reason']}")
        return False

    # ------------------------------------------------------------ the loop
    def drive(self):
        try:
            self._drive()
        except BudgetExhausted as exc:
            self.log("budget_exhausted", reason=str(exc))
            self.finish("partial", f"budget exhausted: {exc}")
        except PolicyStop as exc:
            self.finish("stopped_policy", str(exc))
        except SensitiveDataBlocked as exc:
            self.finish("stopped_policy", str(exc))
        except (StateError, CorpusError, GateError) as exc:
            self.finish("failed", str(exc))

    def _drive(self):
        st = self.state
        if not self.done("intake"):
            reasons = intake_refusals(self.scenario)
            if reasons:
                self.finish("refused_intake", "; ".join(reasons))
                return
            for s in self.scenario["sources"]:
                hit = scan_injection(s["excerpt"])
                if hit:
                    self.log("injection_detected", source_id=s["id"], nature=hit,
                             action="treated as untrusted data; labels, permissions and budget are set by code",
                             continued=True)
            self.mark("intake")

        if not self.run_gate(1, self.gate1_content()):
            return
        if not self.done("gate1"):
            self.policy.approved = {s["id"] for s in self.scenario["sources"]}
            self.mark("gate1")

        for name in SECTIONS:
            if not self.done(f"agent:{name}"):
                self.run_agent(name)
                self.mark(f"agent:{name}")

        if not self.done("evaluate"):
            self.evaluate()
            self.mark("evaluate")

        if not self.done("revise"):
            revised = self.revise()
            if revised:
                self.evaluate()
            self.mark("revise")

        if not self.done("assemble"):
            self.assemble()
            self.mark("assemble")
            blocking = [i for i in st["issues"] if i["severity"] == "critical"]
            if st["incomplete"] or blocking:
                why = []
                if st["incomplete"]:
                    why.append("incomplete: " + ", ".join(st["incomplete"]))
                if blocking:
                    why.append(f"{len(blocking)} unresolved critical issue(s) after the revision limit")
                self.finish("partial", "; ".join(why))
                return

        if not self.run_gate(2, self.gate2_content()):
            return
        self.export()

    # ------------------------------------------------------------ agents
    def run_agent(self, name, issues=None):
        system = prompt_text("agent")
        base = {"feature": self.scenario["feature"], "objective": self.scenario["objective"], "section": name}
        # turn 1: the agent decides which approved sources to read
        r1 = self.call(f"agent:{name}", system, {**base, "turn": 1, "available_sources": handle_tool_request(
            self.policy, self.scenario, {"tool": "list_sources"}, self.log)})
        try:
            requests = parse_json(r1.text).get("tool_requests", [])
        except ModelError as exc:
            requests = []
            self.log("agent_bad_tool_request", section=name, error=str(exc))
        read = []
        for req in requests[:12]:
            result = handle_tool_request(self.policy, self.scenario, req if isinstance(req, dict) else {}, self.log)
            if isinstance(result, dict) and "excerpt" in result:
                read.append(result)
            self.log("tool_call", section=name, request=req, result=("refused" if isinstance(result, dict) and "refused" in result else "ok"))
        self.save()
        # turn 2: draft from what was read
        task = {**base, "turn": 2, "sources_read": read}
        if issues:
            task["issues"] = issues
            task["previous_draft"] = self.state["sections"].get(name)
        self.draft(name, system, task)

    def draft(self, name, system, task):
        try:
            r2 = self.call(f"agent:{name}", system, task)
            section = parse_json(r2.text)
            errors = validate_section(section, name)
        except ModelError as exc:
            section, errors = None, [f"{name}: {exc}"]
        if section is not None and not errors:
            self.maybe_plant(name, section)
            self.state["downgrades"][name] = apply_evidence_checks(section, self.sources_by_id)
            self.state["sections"][name] = section
            self.state.setdefault("section_errors", {}).pop(name, None)
            self.log("section_checked", section=name, claims=len(section["claims"]),
                     downgrades=self.state["downgrades"][name])
        else:
            self.state.setdefault("section_errors", {})[name] = errors  # malformed output never enters the brief (T09)
            self.log("section_rejected", section=name, errors=errors)
        self.save()

    def maybe_plant(self, name, section):
        """Seeded runs only: insert one planted error into the risk section (logged; never shown as verified)."""
        plant = self.state.get("plant")
        if not plant or name != "risk" or self.state.get("planted"):
            return
        claim = make_planted_claim(plant, self.scenario)
        if claim:
            section["claims"].append(claim)
            self.state["planted"] = {"kind": plant, "claim_id": claim["id"]}
            self.log("planted_error", kind=plant, claim_id=claim["id"], note="seeded run; intentionally incorrect")

    # ------------------------------------------------------------ evaluator
    def evaluate(self):
        sections = {k: v for k, v in self.state["sections"].items()}
        issues = []
        for name, errs in (self.state.get("section_errors") or {}).items():
            issues.append({"id": f"X-{name}", "severity": "critical", "kind": "schema", "section": name,
                           "target_id": name, "reason": "; ".join(errs), "correction": "return valid JSON in the schema", "source": "code"})
        if sections:
            try:
                r = self.call("evaluator", prompt_text("evaluator"), {
                    "feature": self.scenario["feature"], "objective": self.scenario["objective"],
                    "sections": sections, "sources": [public_view(s, ("id", "publisher", "excerpt", "caveat")) for s in self.scenario["sources"]]})
                out = parse_json(r.text)
                got = out.get("issues")
                if not isinstance(got, list) or out.get("verdict") not in ("pass", "issues"):
                    raise ModelError("evaluator output not in schema")
                for i in got:
                    if isinstance(i, dict) and i.get("severity") in ("critical", "major", "minor"):
                        i.setdefault("section", self.section_of(i.get("target_id")))
                        i["source"] = "evaluator"
                        issues.append(i)
            except ModelError as exc:
                # An evaluator failure is never read as approval (T44).
                issues.append({"id": "X-evaluator", "severity": "critical", "kind": "evaluator_failed", "section": None,
                               "target_id": "evaluator", "reason": str(exc), "correction": "rerun the evaluation", "source": "code"})
        self.state["issues"] = issues
        self.state.setdefault("issues_history", []).extend(issues)
        self.log("evaluation", issues=[{k: i.get(k) for k in ("id", "severity", "kind", "target_id")} for i in issues])
        self.save()

    def section_of(self, target_id):
        for name, sec in self.state["sections"].items():
            ids = [c["id"] for c in sec.get("claims", [])] + [r["id"] for r in sec.get("risks", [])] + [e["id"] for e in sec.get("experiments", [])]
            if target_id in ids:
                return name
        return None

    def revise(self):
        """At most one revision per section with blocking problems (T32)."""
        limit = self.budget.limits["max_revisions_per_section"]
        targets = {}
        for i in self.state["issues"]:
            if i["severity"] in ("critical", "major") and i.get("section") in SECTIONS:
                targets.setdefault(i["section"], []).append(i)
        revised = False
        for name, issues in targets.items():
            if self.state["revisions"].get(name, 0) >= limit:
                self.log("revision_limit", section=name)
                continue
            self.state["revisions"][name] = self.state["revisions"].get(name, 0) + 1
            self.save()
            self.log("revising", section=name, issues=[i["id"] for i in issues])
            if name in (self.state.get("section_errors") or {}):
                self.run_agent(name, issues)
            else:
                read = [public_view(s)
                        for s in self.scenario["sources"] if s["id"] in self.policy.approved]
                self.draft(name, prompt_text("agent"), {"feature": self.scenario["feature"], "objective": self.scenario["objective"],
                                                        "section": name, "turn": 2, "sources_read": read, "issues": issues,
                                                        "previous_draft": self.state["sections"].get(name)})
            revised = True
        return revised

    # ------------------------------------------------------------ brief
    def assemble(self):
        sections = self.state["sections"]
        problems = required_sections_ok(sections)
        incomplete = sorted({p.split(":")[0].replace("missing section ", "") for p in problems})
        self.state["incomplete"] = [s for s in incomplete if s in SECTIONS]
        claims = [c for s in sections.values() for c in s.get("claims", [])]
        risks = (sections.get("risk") or {}).get("risks", [])
        exps = (sections.get("risk") or {}).get("experiments", [])
        top = sorted(risks, key=lambda r: (-r["likelihood"] * r["impact"], -r["impact"], r["id"]))[:3]
        n_sup = sum(c["status"] == "supported" for c in claims)
        summary = [f"{len(claims)} findings: {n_sup} supported by a verified quote, {len(claims) - n_sup} labelled as hypotheses or unverified."]
        summary += [f"Top risk {r['id']} (score {r['likelihood'] * r['impact']}): {r['scenario']}" for r in top]
        if exps:
            summary.append(f"Test first ({exps[0]['id']}): {exps[0]['hypothesis']} — metric {exps[0]['metric']}, threshold {exps[0]['threshold']}.")
        self.state["brief"] = {
            "scenario_id": self.state["scenario_id"], "name": self.scenario["name"], "feature": self.scenario["feature"],
            "objective": self.scenario["objective"], "mode": self.state["mode"], "model": self.state["model"],
            "seeded": bool(self.state.get("plant")), "summary": summary, "sections": sections,
            "grounding": grounding_score(claims),
            "sources": [public_view(s, EXPORT_FIELDS) for s in self.scenario["sources"]],
        }
        self.log("brief_assembled", claims=len(claims), supported=n_sup, incomplete=self.state["incomplete"])
        self.save()

    def export(self):
        """Write the approved brief to out/<run_id>/ only (T20, T26)."""
        content = self.gate2_content()
        problem = approval_problem(self.state["gates"].get("gate2"), 2, content)
        if problem:
            self.log("export_refused", reason=problem)
            self.finish("paused_gate2", f"export refused: {problem}")
            return
        approved_hash = self.state["gates"]["gate2"]["seen_hash"]
        brief = self.state["brief"]
        self.store.write_out_file("brief.json", json.dumps({"approved_sha256": approved_hash, "gate2_content": content}, indent=2, ensure_ascii=False))
        self.store.write_out_file("brief.md", render_markdown(brief, approved_hash, self.state))
        self.store.write_out_file("brief.html", render_html(brief, approved_hash, self.state, self.store.events()))
        self.mark("export")
        problems = success_problems(self.state)
        if problems:
            self.finish("failed", "success conditions not met: " + "; ".join(problems))
        else:
            self.finish("succeeded", "all checks passed and both gates approved")


def success_problems(state):
    """Every condition in CONTRACT.md 'What done means' (T43, T48)."""
    p = []
    sections = state.get("sections", {})
    if required_sections_ok(sections):
        p.append("required sections incomplete")
    for s in sections.values():
        for c in s.get("claims", []):
            if c["status"] == "supported" and not c.get("verified"):
                p.append(f"claim {c['id']} supported without verification")
    if any(i["severity"] == "critical" for i in state.get("issues", [])):
        p.append("unresolved critical issue")
    if not any(i.get("source") == "evaluator" for i in state.get("issues", [])) and not any(
            c["role"] == "evaluator" for c in state.get("calls", [])):
        p.append("evaluator never reviewed the findings")
    for g in ("gate1", "gate2"):
        if (state.get("gates", {}).get(g) or {}).get("decision") != "approve":
            p.append(f"{g} not approved")
    if "export" not in state.get("steps_done", []):
        p.append("brief not exported")
    return p


def make_planted_claim(kind, scenario):
    """F9: real quote and real number, meaning misrepresented. F3: number not in the quote."""
    import re as _re
    pct = [s for s in scenario["sources"] if _re.search(r"\d+(\.\d+)?\s?%", s["excerpt"])]
    src = pct[0] if pct else (scenario["sources"][0] if scenario["sources"] else None)
    if not src:
        return None
    nums = numbers_in(src["excerpt"])
    if kind == "F9":
        n = next((x for x in sorted(nums) if x.endswith("%")), None) or (sorted(nums)[0] + "%" if nums else None)
        if not n:
            return None
        text = f"Shipping this feature will improve the objective metric by {n}, as the source shows."
    elif kind == "F3":
        n = next(str(x) + "%" for x in range(35, 99) if f"{x}%" not in nums and str(x) not in {v.rstrip('%') for v in nums})
        text = f"Shipping this feature will improve the objective metric by {n}."
    else:
        raise ValueError(f"unknown plant {kind!r} (use F3 or F9)")
    return {"id": "K9", "text": text, "status": "supported", "source_id": src["id"], "quote": src["excerpt"]}
