"""Turn one supervised run (JS4's pipeline, unchanged) into the gate's proposal (APPROVAL.md §1: shortlist + evidence).

Candidates are every posting the run put forward: new postings either judge selected, plus remembered postings the
rules filter keeps, which S4 re-checked for liveness. Each candidate carries its own evidence: title and location,
the rules verdict and score, Claude's verdict, the liveness verdict and when it was checked, and any work-authorization
wording. A remembered posting that Claude did not judge in this run gets ONE fresh Claude judgment here (same prompt,
same isolated CLI call as JS4's worker), capped by `claude_budget`; past that, its Claude verdict stays missing.

    python -m js5 propose <run_id>
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from js4 import claude_cli, collect, judge, memory, policy
from js4 import filter as flt
from js4.sheet import readable_text

from . import gate

BOARDS = ["stripe:greenhouse", "notion:ashby", "Canva:smartrecruiters"]


def _jsonl(path):
    p = policy.check_read(path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def _plain(p: dict) -> str:
    return readable_text(p) if p.get("text") else ""


def candidates(run_id: str, claude_budget: int = 20, log=print) -> list[dict]:
    rd = policy.ROOT / "runs" / run_id
    cfg = json.loads(policy.check_read("config/filter.v1.2.json").read_text(encoding="utf-8"))
    persona = json.loads(policy.check_read("data/persona_resume.json").read_text(encoding="utf-8"))
    template = policy.check_read("prompts/judge_v1.md").read_text(encoding="utf-8")
    today = {memory.key(p): p for p in collect.load_postings(policy.ROOT / "data" / "collections" / run_id)}
    day1 = {memory.key(p): p for p in collect.load_postings(memory.DAY1_DIR)}
    rules = {r["key"]: r for r in _jsonl(rd / "worker_a_rules.jsonl")}
    claude = {r["key"]: r for r in _jsonl(rd / "worker_b_claude.jsonl")}
    live = {r["key"]: r for r in _jsonl(rd / "checks" / "liveness.jsonl")}

    selected_new = [k for k in rules if rules[k]["verdict"] == "keep" or (claude.get(k) or {}).get("verdict") == "relevant"]
    remembered = [k for k, r in live.items() if "day1_kept" in (r.get("roles") or [])]
    keys = list(dict.fromkeys(selected_new + remembered))
    out, calls = [], 0
    for k in keys:
        p = today.get(k) or day1.get(k)
        role = "new" if k in selected_new else "remembered"
        if k in rules:
            rv, score = rules[k]["verdict"], rules[k].get("score")
        else:
            ev = flt.evaluate(cfg, p)
            rv, score = ev["verdict"], ev.get("score")
        cv, c_source = (claude.get(k) or {}).get("verdict"), "this run's Claude worker (S6)"
        if cv is None and p.get("text"):
            if calls < claude_budget:
                calls += 1
                prompt = judge.fill(template, persona, p, judge.requirements_text(cfg, p))
                _, stdout, _, _ = claude_cli.run(prompt, [])
                policy.write_bytes(rd / "js5" / "claude" / f"judge-{p['board']}-{p['id']}.json", stdout)
                ans, why = judge.validate(stdout)
                cv = ans["verdict"] if ans else None
                c_source = "fresh JS5 judgment (runs/<run>/js5/claude/)" if ans else f"fresh JS5 judgment invalid: {why}"
            else:
                c_source = "not judged: JS5 Claude budget used up"
        lv = live.get(k) or {}
        out.append({"key": k, "board": p["board"], "system": p.get("system"), "id": p["id"], "role": role,
                    "title": p.get("title"), "location": (p.get("location") or {}).get("name"),
                    "url": p.get("url"),
                    "rules_verdict": rv, "rules_score": score,
                    "claude_verdict": cv if cv in ("relevant", "not_relevant") else None, "claude_source": c_source,
                    "liveness": lv.get("verdict"), "liveness_checked_at": lv.get("at"),
                    "liveness_raw": lv.get("raw"), "liveness_reason": lv.get("reason"),
                    "escalation_text": gate.escalation_text(_plain(p)),
                    # reading 3: the posting text's hash, so changed requirements change the fingerprint
                    "content_sha256": hashlib.sha256((p.get("text") or "").encode("utf-8")).hexdigest()})
        log(f"  {k:28} {role:10} rules={rv:12} claude={str(out[-1]['claude_verdict']):12} live={lv.get('verdict')}")
    return out


def propose(run_id: str, cfg_gate: dict, claude_budget: int = 20, log=print, reconsider_from: str | None = None) -> dict:
    """With reconsider_from, every posting that run's proposal deferred is carried into this one (D3): with this run's
    evidence for it if this run has any, otherwise marked as having no fresh evidence."""
    cands = candidates(run_id, claude_budget, log)
    if reconsider_from:
        from . import reconsider
        prev = json.loads(policy.check_read(f"runs/{reconsider_from}/js5/proposal.json").read_text(encoding="utf-8"))
        carried = reconsider.carry_forward(prev, {c["key"]: c for c in cands})
        again = {c["key"] for c in carried}
        cands = [c for c in cands if c["key"] not in again] + carried
        log(f"  reconsidered from {reconsider_from}: {len(carried)} deferred postings")
    prop = gate.build_proposal(run_id, run_id[:10], BOARDS, cands, cfg_gate,
                               now=datetime.now(timezone.utc))
    policy.write_new(policy.ROOT / "runs" / run_id / "js5" / "proposal.json",
                     (json.dumps(prop, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return prop
