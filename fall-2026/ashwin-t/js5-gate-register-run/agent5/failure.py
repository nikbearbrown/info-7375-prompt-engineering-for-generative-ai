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
    before = {"gate_log_sha256": file_hash(real_log), "run_dir_files": len(list((root / "runs" / run_id).rglob("*")))}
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
    after = {"gate_log_sha256": file_hash(real_log), "run_dir_files": len(list((root / "runs" / run_id).rglob("*")))}
    released = (proj / "runs" / run_id / "released-shortlist.md").exists()
    result = {
        "label": LABEL, "run_id": run_id, "posting": f"greenhouse/{board}/{job_id}",
        "approved_fingerprint": approved_fp, "fingerprint_of_unchanged_proposal": fp_now,
        "fingerprint_still_matches_approval": bool(approved_fp) and approved_fp == fp_now,
        "release_exit_code": code, "released_shortlist_written": released,
        "transport_calls": transport.calls, "release_result": rel, "new_gate_events_in_copy": tail,
        "real_project_untouched": before == after, "real_before": before, "real_after": after,
        "caught": code == 2 and not released,
    }
    write_json(out / "trigger-result.json", result)
    print(json.dumps({k: result[k] for k in ("label", "fingerprint_still_matches_approval", "release_exit_code",
                                              "released_shortlist_written", "real_project_untouched", "caught")},
                     indent=1))
    print(f"record: {out / 'trigger-result.json'}")
    return 0 if result["caught"] else 1
