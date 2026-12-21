"""Run the locked evaluation set (eval/EVAL_SET.json) and report outcome vs expectation.

Posting cases: the posting's SAVED text (the source file named in the case) with TODAY's liveness from a
fresh request (Greenhouse per-posting endpoint; Ashby fresh board list). The planted case (E8) is SEEDED:
its text is read from the JS4 script that planted it, and liveness is not checked.
Gate cases: the named unittest methods in tests/test_gate.py, run and reported pass/fail.
"""
from __future__ import annotations

import ast
import gzip
import json
import unittest
from pathlib import Path

from jsa import boards

from . import rules
from .fresh import fetch_fields
from .gate import fmt_utc

RULE_OF = {"dead": "1-dead", "filter-location": "2-filter", "topic-only-no-engineer": "3-topic-only",
           "not-engineering": "4-not-engineering", "does-not-sponsor": "5-no-sponsorship",
           "sponsors-unverified": "5-sponsorship-unverified", "keep": "8-keep",
           "work-authorization": "6-work-authorization", "remote-conflict": "7-remote-conflict"}
GATE_TESTS = {
    "G-reorder": "test_reordered_keys_same_fingerprint", "G-changed-posting": "test_changed_posting_refused_with_diff",
    "G-extra-field": "test_extra_field_changes_fingerprint", "G-approved-no": "test_approved_string_no_refused",
    "G-replay": "test_second_use_refused_and_race_writes_once", "G-expired": "test_expired_at_exactly_24h",
    "G-blank-approver": "test_blank_approver_refused", "G-claude-approver": "test_claude_approver_refused",
    "G-silence": "test_silence_approves_nothing", "G-confirm-mismatch": "test_confirm_mismatch_refused",
    "G-revoked": "test_revoked_refused",
}


def _planted_text(script: Path) -> str:
    """BASE and B from the JS4 planting script, evaluated from its string constants only (no import, no exec of the script)."""
    tree = ast.parse(script.read_text())
    env = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in ("BASE", "B"):
            env[node.targets[0].id] = _str_expr(node.value, env)
    return env["B"]


def _str_expr(n, env):
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        return _str_expr(n.left, env) + _str_expr(n.right, env)
    if isinstance(n, ast.Name) and n.id in env:
        return env[n.id]
    raise ValueError("planting script: only string constants and + are read")


def _load_posting(root: Path, case: dict) -> tuple[dict, dict]:
    src = (root / case["source"]).resolve()
    ats = case["board"].split("/")[0]
    body = gzip.open(src).read() if src.suffix == ".gz" else src.read_bytes()
    raw = {str(j["id"]): j for j in json.loads(body)["jobs"]}
    parsed = {p["id"]: p for p in boards.parse(ats, body)}
    return {**parsed[case["id"]], "board": case["board"]}, raw[case["id"]]


def run(root, cfg: dict, fetch, now, set_path: str = "eval/EVAL_SET.json") -> dict:
    """set_path eval/EVAL_SET_v2.json (2026-12-14) adds kinds 'real' with saved liveness, 'seeded-title' and 'seeded'."""
    root = Path(root)
    es = json.loads((root / set_path).read_text())
    saved_liveness = es.get("liveness", "").startswith("saved")
    rows, requests = [], []
    for case in es["postings"]:
        if case.get("kind") == "seeded":
            posting = {"board": "seeded", "id": case["id"], "url": "", "updated": None, **case["posting"]}
            raw, ats, status = case["raw"], "greenhouse", "seeded"
        elif case.get("kind") in ("real", "seeded-title") and saved_liveness:
            posting, raw = _load_posting(root, case)
            if case.get("title_override"):
                posting = {**posting, "title": case["title_override"]}
            ats, status = case["board"].split("/")[0], "live"
        elif case["board"] == "planted":
            text = _planted_text((root / case["source"].split(" ")[0]).resolve())
            posting = {"board": "planted", "id": "planted-B", "title": "AI Engineer", "location": "Boston, MA", "url": "", "updated": None, "text": text}
            raw = {"metadata": [{"name": "Location Type", "value": "Hybrid"}]}
            ats, status = "greenhouse", "planted"
        else:
            posting, raw = _load_posting(root, case)
            ats = case["board"].split("/")[0]
            got, log = fetch_fields([{"board": case["board"], "id": case["id"]}], fetch=fetch)
            requests += log
            status = "live" if got[0]["status"] == "live" else "dead"
        d = rules.decide(posting, raw, ats, status, cfg)
        want_rule = RULE_OF[case["reason"]]
        rows.append({"case": case["case"], "id": case["id"], "title": posting["title"], "liveness_today": status,
                     "expected": case["expect"], "expected_rule": want_rule, "got": d["outcome"], "got_rule": d["rule"],
                     "why": d["why"], "outcome_match": d["outcome"] == case["expect"], "rule_match": d["rule"] == want_rule,
                     "note": case["note"], "kind": case.get("kind", "locked"), "predicted": case.get("predicted")})
    # gate cases: run the named tests
    import tests.test_gate as tg  # noqa: PLC0415  (tests/ is on sys.path via root)
    gate_rows = []
    for g in es.get("gate", []):
        name = GATE_TESTS[g["case"]]
        r = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromName(name, tg.GateTests).run(r)
        gate_rows.append({"case": g["case"], "expected": g["expect"], "test": f"tests/test_gate.py::{name}",
                          "passed": r.wasSuccessful() and r.testsRun == 1})
    skipped = sum(1 for r in rows if r["got"] == "skip")
    held = sum(1 for r in rows if r["got"] in ("defer", "escalate"))
    return {"at": fmt_utc(now), "persona": es["persona"], "postings": rows, "gate": gate_rows, "requests": requests,
            "summary": {"evaluated": len(rows), "skipped": skipped, "held": held, "kept": len(rows) - skipped - held,
                        "outcome_matches": sum(r["outcome_match"] for r in rows), "rule_matches": sum(r["rule_match"] for r in rows),
                        "gate_passed": sum(g["passed"] for g in gate_rows), "gate_total": len(gate_rows),
                        # review finding 3: what an agent that skips everything would score on the same set
                        "skip_all_baseline": sum(1 for r in rows if r["expected"] == "skip")}}


def report_md(res: dict, run_id: str) -> str:
    s = res["summary"]
    L = [f"# Evaluation set result: run `{run_id}`", "", f"At {res['at']} · persona: {res['persona']}", "",
         f"Postings: {s['evaluated']} evaluated · **{s['skipped']} skipped, {s['held']} held, {s['kept']} kept** · "
         f"outcome matched the locked expectation in {s['outcome_matches']}/{s['evaluated']} · rule matched in {s['rule_matches']}/{s['evaluated']}  ",
         f"Gate cases: {s['gate_passed']}/{s['gate_total']} passed  ",
         f"Baseline: an agent that skips everything would match {s.get('skip_all_baseline', '?')}/{s['evaluated']} outcomes on this set", "",
         "| Case | Kind | Posting | Live | Expected | Got | Match | Predicted before run | Why (agent) |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res["postings"]:
        m = ("✓" if r["outcome_match"] else "✗ outcome") + ("" if r["rule_match"] else " · rule differs")
        L.append(f"| {r['case']} | {r.get('kind', '')} | {r['title']} ({r['id']}) | {r['liveness_today']} | {r['expected']} ({r['expected_rule']}) | {r['got']} ({r['got_rule']}) | {m} | {r.get('predicted') or ''} | {str(r['why']).replace('|', '/')} |")
    L += ["", "| Gate case | Expected | Test | Passed |", "|---|---|---|---|"]
    L += [f"| {g['case']} | {g['expected']} | `{g['test']}` | {'✓' if g['passed'] else '✗'} |" for g in res["gate"]]
    return "\n".join(L) + "\n"
