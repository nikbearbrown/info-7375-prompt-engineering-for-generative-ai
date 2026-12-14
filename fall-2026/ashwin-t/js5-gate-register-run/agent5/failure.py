"""SIMULATED controlled failure, exactly as Ashwin's CONTROLLED-FAILURE.md F3 describes (committed 15cf41ca, before
this file existed): an HTTP 404 for one approved posting during the pre-release check, without changing the
approved proposal, labeled SIMULATED and kept separate from live evidence.

It copies the run folder, config, FILTER.md and the real gate log (which must already hold Ashwin's real approval)
into failure/<label>/project/ and runs the real `gate.release` there with a transport that answers 404 for that
posting and makes no network call at all. The real runs/ and approvals/ are never written.
Exit codes: 0 the check caught it (release blocked) · 1 it was NOT caught (released) · 2 refused to run.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from . import gate
from .canon import file_hash, write_json
from .config import job_url
from .fetch import TransportFailure
from .net import Response

LABEL = "SIMULATED (not a live observation): HTTP 404 injected for one posting at the pre-release check"


def _snapshot(root: Path, run_id: str) -> dict:
    """F9 fix: sha256 of the real gate log and of every file in the real run folder (not only a file count)."""
    run_dir = root / "runs" / run_id
    return {"gate_log_sha256": file_hash(root / gate.LOG),
            "run_dir_sha256": {str(p.relative_to(run_dir)): file_hash(p) for p in sorted(run_dir.rglob("*")) if p.is_file()}}


def simulated_404(board: str, job_id: str):
    target = job_url(board, job_id)
    calls = []

    def transport(url: str, timeout: float) -> Response:
        calls.append(url)
        if url == target:
            return Response(404, {"content-type": "application/json"},
                            b'{"status":404,"error":"Job not found","SIMULATED":true}')
        raise TransportFailure("connection-error", f"SIMULATED transport: no network; {url} not served")
    transport.calls = calls
    return transport


def trigger(root: Path, run_id: str, board: str = "klaviyo", job_id: str = "8041054003", now=None,
            scope_date: str = gate.SCOPE_DATE) -> int:
    root = Path(root)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = root / "failure" / f"simulated-404-{job_id}-{stamp}"
    if out.exists():
        print(f"refused: {out} exists")
        return 2
    real_log = root / gate.LOG
    if not real_log.exists():
        print("refused: no gate log; Ashwin must show and approve the real proposal first")
        return 2
    before = _snapshot(root, run_id)
    proj = out / "project"
    (proj / "runs").mkdir(parents=True)
    shutil.copytree(root / "runs" / run_id, proj / "runs" / run_id)
    shutil.copytree(root / "config", proj / "config")
    shutil.copy(root / "FILTER.md", proj / "FILTER.md")
    (proj / "approvals").mkdir()
    shutil.copy(real_log, proj / gate.LOG)

    proposal, why = gate.build_proposal(proj, run_id)
    fp_now = gate.fingerprint(proposal) if proposal else None
    approvals = [e for e in gate._events(proj) if e["event"] == "approved" and e["run_id"] == run_id]
    approved_fp = approvals[-1]["fingerprint"] if approvals else None
    transport = simulated_404(board, job_id)
    code = gate.release(proj, run_id, transport=transport, now=now, sleep=lambda s: None, scope_date=scope_date)
    rel_dirs = sorted(p for p in (proj / "runs" / run_id).glob("release-*") if p.is_dir())
    rel = json.loads((rel_dirs[-1] / "release-result.json").read_text()) if rel_dirs and \
        (rel_dirs[-1] / "release-result.json").exists() else None
    tail = [e for e in gate._events(proj)][len(gate._events(root)):]
    after = _snapshot(root, run_id)
    released = (proj / "runs" / run_id / "released-shortlist.md").exists()
    result = {
        "label": LABEL, "run_id": run_id, "posting": f"greenhouse/{board}/{job_id}",
        "approved_fingerprint": approved_fp, "fingerprint_of_unchanged_proposal": fp_now,
        "fingerprint_still_matches_approval": bool(approved_fp) and approved_fp == fp_now,
        "release_exit_code": code, "released_shortlist_written": released,
        "transport_calls": transport.calls, "release_result": rel, "new_gate_events_in_copy": tail,
        "real_project_untouched": before == after, "real_before": before, "real_after": after,
        # F9 fix (Ashwin's ruling): "caught" only when the block came from the availability recheck of this
        # posting, not from any other refusal (e.g., no approval).
        "blocked_by_availability": bool(rel) and any(
            c["key"] == f"greenhouse/{board}/{job_id}" and "availability" in c["fields"] for c in rel["changes"]),
        "caught": code == 2 and not released and bool(rel) and any(
            c["key"] == f"greenhouse/{board}/{job_id}" and "availability" in c["fields"] for c in rel["changes"]),
    }
    write_json(out / "trigger-result.json", result)
    print(json.dumps({k: result[k] for k in ("label", "fingerprint_still_matches_approval", "release_exit_code",
                                              "released_shortlist_written", "real_project_untouched", "caught")},
                     indent=1))
    print(f"record: {out / 'trigger-result.json'}")
    return 0 if result["caught"] else 1


CHANGE_LABEL = "PLANTED (not a live observation): one posting's pay text changed in a copy of a real run's list response"


def change_demo(root: Path, run_id: str, board: str = "klaviyo", job_id: str = "8041054003",
                old: str = "$116,000", new: str = "$126,000", now=None, scope_date: str = gate.SCOPE_DATE) -> int:
    """APPROVAL.md A3 on real data: change one posting in a copy and show the old yes no longer counts.
    Exit 0 if the old approval was refused for approve and release in the copy, 1 otherwise, 2 refused to run."""
    root = Path(root)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = root / "evidence" / f"fingerprint-change-{job_id}-{stamp}"
    approvals = [e for e in gate._events(root) if e["event"] == "approved" and e["run_id"] == run_id]
    if out.exists() or not approvals:
        print("refused: output exists or no real approval for this run")
        return 2
    real_log_hash = file_hash(root / gate.LOG)
    proj = out / "project"
    (proj / "runs").mkdir(parents=True)
    shutil.copytree(root / "runs" / run_id, proj / "runs" / run_id)
    shutil.copytree(root / "config", proj / "config")
    shutil.copy(root / "FILTER.md", proj / "FILTER.md")
    (proj / "approvals").mkdir()
    shutil.copy(root / gate.LOG, proj / gate.LOG)
    before = gate.build_proposal(proj, run_id)[0]
    fp_before = gate.fingerprint(before)
    raw = proj / "runs" / run_id / "raw" / f"list__greenhouse__{board}__attempt-1.json"
    doc = json.loads(raw.read_bytes())
    job = next(j for j in doc["jobs"] if str(j["id"]) == job_id)
    if old not in job["content"]:
        print(f"refused: {old!r} not in the posting's content")
        return 2
    job["content"] = job["content"].replace(old, new, 1)
    raw.write_bytes(json.dumps(doc).encode("utf-8"))
    after = gate.build_proposal(proj, run_id)[0]
    fp_after = gate.fingerprint(after)
    changed = [f for f in gate.A3_FIELDS if before["reviewed"][0].get(f) != after["reviewed"][0].get(f)]
    approved_fp = approvals[-1]["fingerprint"]
    a_code = gate.approve(proj, run_id, gate.APPROVER, approved_fp, "PLANTED demo: the old yes, replayed",
                          now=now, scope_date=scope_date)
    r_code = gate.release(proj, run_id, transport=simulated_404(board, "0"), now=now, sleep=lambda s: None,
                          scope_date=scope_date)
    res = {"label": CHANGE_LABEL, "run_id": run_id, "posting": f"greenhouse/{board}/{job_id}",
           "change": {"field": "content (pay text)", "old": old, "new": new},
           "a3_fields_changed": changed, "fingerprint_before": fp_before, "fingerprint_after": fp_after,
           "approved_fingerprint": approved_fp, "approve_with_old_yes_exit": a_code, "release_exit": r_code,
           "copy_gate_events": gate._events(proj)[len(gate._events(root)):],
           "real_gate_log_unchanged": file_hash(root / gate.LOG) == real_log_hash,
           "old_yes_refused": a_code == 2 and r_code == 2}
    write_json(out / "change-result.json", res)
    print(json.dumps({k: res[k] for k in ("label", "a3_fields_changed", "approve_with_old_yes_exit", "release_exit",
                                          "real_gate_log_unchanged", "old_yes_refused")}, indent=1))
    return 0 if res["old_yes_refused"] else 1


ATTENTION_LABEL = ("PLANTED: copies of one real posting with new ids, marked live without any request, in a copy "
                   "of a real run; not real postings")


def attention_demo(root: Path, run_id: str, copies: int = 8, board: str = "klaviyo", job_id: str = "8041054003",
                   now=None, scope_date: str = gate.SCOPE_DATE) -> int:
    """APPROVAL.md A6 (attention budget of five) on a PLANTED long queue. The real runs of 2026-12-13 never reached it:
    the liveness budget (config/budgets.json) then rechecked at most two kept postings, and the rest were deferred
    (F2). Ashwin raised it to five that evening (packet/gates.md). Here
    `copies` copies of one real kept posting are planted, all marked live, in a copy of the run; `gate show`
    runs in the copy. Exit 0 if exactly five were reviewed and the rest deferred for attention, 1 otherwise,
    2 refused to run."""
    root = Path(root)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = root / "evidence" / f"attention-overflow-{copies}-{stamp}"
    if out.exists() or not (root / "runs" / run_id / "status.json").exists():
        print("refused: output exists or no such run")
        return 2
    before = _snapshot(root, run_id)
    proj = out / "project"
    (proj / "runs").mkdir(parents=True)
    shutil.copytree(root / "runs" / run_id, proj / "runs" / run_id)
    shutil.copytree(root / "config", proj / "config")
    shutil.copy(root / "FILTER.md", proj / "FILTER.md")
    (proj / "approvals").mkdir()
    run_dir = proj / "runs" / run_id
    raw = run_dir / "raw" / f"list__greenhouse__{board}__attempt-1.json"
    doc = json.loads(raw.read_bytes())
    src = next((j for j in doc["jobs"] if str(j["id"]) == job_id), None)
    decisions = json.loads((run_dir / "decisions.json").read_text())
    kept = next((d for d in decisions if d["key"] == f"greenhouse/{board}/{job_id}" and d["decision"] == "KEEP"), None)
    if src is None or kept is None:
        shutil.rmtree(out)
        print(f"refused: {board} {job_id} is not a kept posting in this run")
        return 2
    checks = json.loads((run_dir / "checks.json").read_text())
    planted = []
    for n in range(1, copies + 1):
        pid = f"99000000{n:02d}"
        j = dict(src, id=int(pid), title=f"{src['title']} (PLANTED copy {n})", absolute_url=f"https://example.invalid/{pid}")
        doc["jobs"].append(j)
        decisions.append(dict(kept, key=f"greenhouse/{board}/{pid}", title=j["title"], score=kept["score"],
                              reasons=kept["reasons"] + ["PLANTED copy"]))
        checks["_liveness"].append({"board": board, "id": pid, "category": "liveness", "http_status": 200,
                                    "result": "supported", "outcome": "http", "planted": True,
                                    "why": "PLANTED: marked live; no request was made"})
        planted.append(f"greenhouse/{board}/{pid}")
    raw.write_bytes(json.dumps(doc).encode("utf-8"))
    write_json(run_dir / "decisions.json", decisions)
    write_json(run_dir / "checks.json", checks)
    code = gate.show(proj, run_id, now=now, scope_date=scope_date)
    shown = json.loads((run_dir / "gate-proposal.json").read_text()) if (run_dir / "gate-proposal.json").exists() else {}
    reviewed = [i["key"] for i in shown.get("reviewed", [])]
    deferred_for_attention = [k for k in shown.get("deferred", [])
                              if shown["deferred_why"].get(k) == "attention budget (A6)"]
    after = _snapshot(root, run_id)
    res = {"label": ATTENTION_LABEL, "run_id": run_id, "attention_budget": gate.ATTENTION,
           "kept_in_queue": 1 + copies, "planted": planted, "show_exit": code, "reviewed": reviewed,
           "deferred_for_attention": deferred_for_attention, "deferred_why": shown.get("deferred_why", {}),
           "proposal": f"project/runs/{run_id}/gate-proposal.md",
           "real_project_untouched": before == after,
           "five_reviewed_rest_deferred": len(reviewed) == gate.ATTENTION
                                          and len(deferred_for_attention) == 1 + copies - gate.ATTENTION}
    write_json(out / "attention-result.json", res)
    print(json.dumps({k: res[k] for k in ("label", "kept_in_queue", "reviewed", "deferred_for_attention",
                                          "real_project_untouched", "five_reviewed_rest_deferred")}, indent=1))
    return 0 if res["five_reviewed_rest_deferred"] and res["real_project_untouched"] else 1
