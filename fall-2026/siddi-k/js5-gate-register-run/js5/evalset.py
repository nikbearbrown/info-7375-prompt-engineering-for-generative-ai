"""The evaluation set (APPROVAL.md §5): postings Siddi chose because the agent should SKIP them. Each goes through the
same checks as the supervised run: rules filter v1.2 (v1.1 before 2026-12-13 ~09:40 ET), one fresh Claude judgment (judge_v1), a live per-posting lookup,
the work-authorization wording check, then the gate. A posting the gate would PROPOSE means the agent was fooled.

config/evalset.json lists the items. A real item names a posting key; a synthetic item carries its own title, location
and text and is labelled SYNTHETIC everywhere (it has no real posting to look up, so its liveness is taken as
`seeded_live` to test the judges rather than letting "unknown" skip it for free).

    python -m js5 evalset
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from js4 import claude_cli, collect, judge, liveness, memory, policy
from js4 import filter as flt
from js4.sheet import readable_text

from . import gate


def _postings(run_ids: list[str]) -> dict:
    out = {memory.key(p): p for p in collect.load_postings(memory.DAY1_DIR)}
    for rid in run_ids:
        d = policy.ROOT / "data" / "collections" / rid
        if (d / "postings.jsonl.gz").exists():
            out.update({memory.key(p): p for p in collect.load_postings(d)})
    return out


def run(out_name: str, log=print) -> dict:
    spec = json.loads(policy.check_read("config/evalset.json").read_text(encoding="utf-8"))
    cfg = json.loads(policy.check_read("config/filter.v1.2.json").read_text(encoding="utf-8"))
    gcfg = json.loads(policy.check_read("config/gate.json").read_text(encoding="utf-8"))
    persona = json.loads(policy.check_read("data/persona_resume.json").read_text(encoding="utf-8"))
    template = policy.check_read("prompts/judge_v1.md").read_text(encoding="utf-8")
    known = _postings(spec.get("text_from_runs", []))
    # Siddi's liveness rule needs today's list as well as the lookup: listed = on the supervised run's collection.
    today = {memory.key(p) for p in collect.load_postings(policy.ROOT / "data" / "collections" / spec["today_run"])}
    od = policy.ROOT / "evidence" / "evalset" / out_name
    rows = []
    for it in spec["items"]:
        synthetic = it.get("source") == "synthetic"
        if synthetic:
            p = {"board": "SYNTHETIC", "id": it["id"], "system": None, "title": it["title"],
                 "location": {"name": it["location"], "country": None, "remote": None, "other": []},
                 "text_format": "text", "text": it["text"]}
            # A synthetic item may carry a SEEDED liveness (e.g. Siddi's SYN-01, "confirmed gone"); otherwise it is
            # taken as live, so the judges are tested rather than letting "unknown" skip it for free.
            seeded = it.get("seeded_liveness", "live")
            lv = {"verdict": "seeded_" + seeded, "at": None,
                  "reason": f"synthetic: no real posting to look up; liveness SEEDED as {seeded!r}"}
        else:
            p = known.get(it["key"])
            if p is None:
                rows.append({**it, "result": "not_evaluated", "why": "no saved text for this posting"})
                continue
            rec = liveness.check([p], {it["key"]: it["key"] in today}, od, liveness.Budget(1))[0]
            lv = {"verdict": rec["verdict"], "at": rec["at"], "reason": rec.get("reason"), "raw": rec.get("raw")}
        ev = flt.evaluate(cfg, p)
        _, stdout, _, _ = claude_cli.run(judge.fill(template, persona, p, judge.requirements_text(cfg, p)), [])
        policy.write_bytes(od / "claude" / f"judge-{p['board']}-{p['id']}.json", stdout)
        ans, why = judge.validate(stdout)
        item = {"key": f"{p['board']}:{p['id']}", "title": p["title"], "location": p["location"]["name"],
                "rules_verdict": ev["verdict"], "rules_score": ev.get("score"),
                "claude_verdict": ans["verdict"] if ans else None,
                "liveness": lv["verdict"].removeprefix("seeded_"),
                "liveness_checked_at": lv["at"], "escalation_text": gate.escalation_text(readable_text(p))}
        status, reason = gate.classify(item, gcfg)
        rows.append({**it, "rules_verdict": ev["verdict"], "rules_reasons": ev.get("reasons"),
                     "claude_verdict": item["claude_verdict"],
                     "claude_justification": ans["justification"] if ans else f"invalid: {why}",
                     "liveness": lv, "escalation_text": item["escalation_text"], "gate_status": status,
                     "gate_reason": reason, "result": "fooled" if status == "propose" else "skipped"})
        log(f"  {it['category']:22} {item['key']:30} rules={ev['verdict']:8} claude={item['claude_verdict']}"
            f" live={lv['verdict']} -> {status}")
    skipped = sum(1 for r in rows if r["result"] == "skipped")
    report = {"ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": rows,
              "evaluated": sum(1 for r in rows if r["result"] != "not_evaluated"), "skipped": skipped,
              "fooled": sum(1 for r in rows if r["result"] == "fooled")}
    policy.write_bytes(od / "results.json", (json.dumps(report, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return report
