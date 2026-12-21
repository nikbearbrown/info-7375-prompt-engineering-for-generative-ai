"""DayThread local API: a thin FastAPI layer over daythread.api.DayThread (Claude, Opus 5.5, 2026-12-18).

Principles (ARCHITECTURE.md): every write calls a DayThread method; reads come from the same SQLite
database or from saved run files; nothing is computed here and then displayed as a result except
the frozen keyword baseline's hits, which are labelled as such. Local only: no outbound calls, no
delivery, no authentication (the reviewer is a typed label). There is no endpoint that trains a
model or reads the sealed held-out file.

Run:  .venv/bin/python -m server   (or ./start.sh)  -> http://127.0.0.1:8765
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from daythread import store
from daythread.api import MAX_TOOL_CALLS, MAX_TURNS, ContractViolation, DayThread, PermissionDenied, Turn
from eval.baselines import keyword
from server.scenarios import SCENARIOS, SUMMARY_DAMAGED, SUMMARY_FULL, TUMBLE

FP = Path(__file__).resolve().parents[1]
DEFAULT_DB = FP / "var" / "daythread.sqlite"
WEB_DIST = FP / "web" / "dist"


class TurnIn(BaseModel):
    speaker: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=2000)


class SessionIn(BaseModel):
    client_id: str = Field(min_length=1, max_length=80)
    day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    turns: list[TurnIn]
    session_id: str | None = Field(default=None, max_length=80)
    max_turns: int = MAX_TURNS
    max_tool_calls: int = MAX_TOOL_CALLS


class DecisionIn(BaseModel):
    snapshot_request_id: str
    displayed_digest: str
    decision: str
    reviewer: str = Field(min_length=1, max_length=80)
    note: str = ""


class ReviseIn(BaseModel):
    payload: dict | None = None
    target: str | None = None


def _load_checker():
    """The fine-tuned checker if its directory exists, else None (run_checks is then incomplete)."""
    from daythread.checker import default_model_dir, load_checker
    model_dir = default_model_dir()
    if not (model_dir / "checker.json").is_file():
        return None, f"no trained checker at {model_dir.relative_to(FP) if model_dir.is_relative_to(FP) else model_dir}"
    try:
        return load_checker(model_dir), None
    except Exception as exc:                      # shown on the Overview banner, never hidden
        return None, f"checker failed to load: {type(exc).__name__}: {exc}"


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def create_app(db_path: Path | None = None, checker=..., serve_ui: bool = True) -> FastAPI:
    db_path = Path(db_path or os.environ.get("DAYTHREAD_DB", DEFAULT_DB))
    app = FastAPI(title="DayThread (local)", docs_url="/api/docs", openapi_url="/api/openapi.json")
    state = {"checker": None, "checker_note": None}
    if checker is ...:
        state["checker"], state["checker_note"] = _load_checker()
    else:
        state["checker"], state["checker_note"] = checker, None if checker else "no checker configured"

    def dt() -> DayThread:
        return DayThread(db_path, checker=state["checker"])

    dt()  # creates the schema

    @app.exception_handler(ContractViolation)
    async def _cv(_req: Request, exc: ContractViolation):
        return JSONResponse(status_code=409, content={"code": exc.code, "kind": "ContractViolation"})

    @app.exception_handler(PermissionDenied)
    async def _pd(_req: Request, exc: PermissionDenied):
        return JSONResponse(status_code=403, content={"code": exc.code, "kind": "PermissionDenied"})

    def rows(sql: str, args=()):
        with store.read(db_path) as con:
            return [dict(r) for r in con.execute(sql, args).fetchall()]

    # ---------------------------------------------------------------- status
    @app.get("/api/overview")
    def overview():
        c = state["checker"]
        count = lambda sql: rows(sql)[0]["n"]                       # noqa: E731
        finals = {"concern": 0, "no_concern": 0, "needs_review": 0}
        reports = rows("SELECT session_id, status, body FROM reports")
        for r in reports:
            for s in json.loads(r["body"])["sentences"]:
                finals[s["final"]] += 1
        proposals = dt().list_proposals()
        by_status: dict[str, int] = {}
        for p in proposals:
            by_status[p["status"]] = by_status.get(p["status"], 0) + 1
        last = rows("SELECT at, kind, ref FROM events ORDER BY seq DESC LIMIT 1")
        return {"checker": {"loaded": c is not None, "note": state["checker_note"],
                            "model_revision": getattr(c, "model_revision", None),
                            "threshold": getattr(c, "threshold", None)},
                "sessions": count("SELECT COUNT(*) AS n FROM sessions"),
                "reports_by_status": {s: sum(1 for r in reports if r["status"] == s)
                                      for s in ("complete", "incomplete", "check_failed")},
                "sentences_by_final": finals, "proposals_by_status": by_status,
                "receipts": count("SELECT COUNT(*) AS n FROM receipts"),
                "events": count("SELECT COUNT(*) AS n FROM events"),
                "last_event": last[0] if last else None, "database": str(db_path)}

    @app.post("/api/checker/reload")
    def reload_checker():
        state["checker"], state["checker_note"] = _load_checker()
        return overview()["checker"]

    # ---------------------------------------------------------------- sessions
    @app.get("/api/scenarios")
    def scenarios():
        return SCENARIOS

    @app.get("/api/sessions")
    def sessions():
        out = rows("SELECT s.session_id, s.client_id, s.day, s.n_turns, s.created_at, r.status AS report_status "
                   "FROM sessions s LEFT JOIN reports r USING (session_id) ORDER BY s.created_at DESC, s.rowid DESC")
        return out

    @app.post("/api/sessions")
    def run_session(body: SessionIn):
        sid = body.session_id or f"sim-{uuid.uuid4().hex[:8]}"
        result = dt().run_session(body.client_id, sid, body.day, [Turn(t.speaker, t.text) for t in body.turns],
                                  max_turns=body.max_turns, max_tool_calls=body.max_tool_calls)
        return {"session_id": sid, "exit_reason": result.exit_reason, "trace": list(result.trace),
                "budget_remaining": result.budget_remaining}

    @app.get("/api/sessions/{session_id}")
    def session_detail(session_id: str):
        app_ = dt()
        turns = [t.__dict__ for t in app_.get_turns(session_id)]
        if not turns:
            raise HTTPException(404, detail={"code": "unknown_session"})
        try:
            report = app_.inspect_session(session_id)
            rep = {"status": report.status, "reasons": list(report.reasons),
                   "review_item_ids": list(report.review_item_ids),
                   "sentences": [{**s.__dict__, "rule_reasons": list(s.rule_reasons),
                                  "keyword_baseline": keyword.concerns(s.sentence)} for s in report.sentences]}
        except ContractViolation as exc:
            rep = {"status": None, "not_checked": exc.code}
        runs = rows("SELECT seq, at, detail FROM events WHERE kind = 'run_session_finished' AND ref = ? "
                    "ORDER BY seq DESC LIMIT 1", (session_id,))
        run = json.loads(runs[0]["detail"]) | {"at": runs[0]["at"]} if runs else None
        integrity = app_.verify_raw(session_id)
        return {"session_id": session_id, "turns": turns, "report": rep, "run": run,
                "integrity": {"ok": integrity.ok, "problems": list(integrity.problems)}}

    @app.post("/api/sessions/{session_id}/checks")
    def run_checks(session_id: str):
        report = dt().run_checks(session_id)
        return {"status": report.status, "reasons": list(report.reasons),
                "review_item_ids": list(report.review_item_ids)}

    # ---------------------------------------------------------------- review
    @app.get("/api/review")
    def review_queue():
        app_ = dt()
        proposals = {p["proposal_id"]: p for p in app_.list_proposals()}
        items = rows("SELECT review_item_id, client_id, session_id, day, turn_id, concern_type, check_row, "
                     "current_proposal_id, created_at FROM review_items ORDER BY n DESC")
        out = []
        for it in items:
            check = json.loads(it.pop("check_row"))
            history = rows("SELECT decision_id, proposal_id, decision, reviewer, note, decided_at, expires_at, "
                           "snapshot_request_id, snapshot_digest FROM decisions WHERE review_item_id = ? ORDER BY seq",
                           (it["review_item_id"],))
            versions = [p for p in proposals.values() if p["review_item_id"] == it["review_item_id"]]
            out.append({**it, "sentence": check["sentence"], "model_score": check["model_score"],
                        "threshold": check["threshold"], "proposal": proposals.get(it["current_proposal_id"]),
                        "versions": versions, "decisions": history,
                        "receipts": [r for r in app_.receipts()
                                     if r["proposal_id"] in {v["proposal_id"] for v in versions}]})
        return out

    @app.post("/api/review/{review_item_id}/snapshot")
    def snapshot(review_item_id: str):
        s = dt().review_snapshot(review_item_id)
        return {"review_item_id": s.review_item_id, "proposal_id": s.proposal_id, "digest": s.digest,
                "content": s.content, "request_id": s.request_id, "requested_at": s.requested_at}

    @app.post("/api/review/{review_item_id}/decision")
    def decision(review_item_id: str, body: DecisionIn):
        d = dt().decide(review_item_id=review_item_id, snapshot_request_id=body.snapshot_request_id,
                        displayed_digest=body.displayed_digest, decision=body.decision,
                        reviewer=body.reviewer, note=body.note)
        return d.__dict__

    @app.post("/api/proposals/{proposal_id}/revise")
    def revise(proposal_id: str, body: ReviseIn):
        new_id = dt().revise_proposal(proposal_id, payload=body.payload, target=body.target)
        return {"proposal_id": new_id, "material": new_id != proposal_id}

    @app.post("/api/proposals/{proposal_id}/execute")
    def execute(proposal_id: str):
        r = dt().execute(proposal_id)
        return {"executed": r.executed, "receipt": r.receipt, "reason": r.reason}

    @app.get("/api/receipts")
    def receipts():
        return list(dt().receipts())

    # ---------------------------------------------------------------- controlled failure lab
    @app.post("/api/lab/forced-omission")
    def forced_omission():
        app_ = dt()
        out = {"summary_full": SUMMARY_FULL, "summary_damaged": SUMMARY_DAMAGED, "raw_sentence": TUMBLE}
        for key, text in (("full", SUMMARY_FULL), ("damaged", SUMMARY_DAMAGED)):
            try:
                out[f"summary_{key}_concerns"] = list(app_.summary_only_concerns(text))
            except ContractViolation as exc:
                out[f"summary_{key}_concerns"] = None
                out[f"summary_{key}_error"] = exc.code
        scen = next(s for s in SCENARIOS if s["id"] == "raw-tumble")
        sid = f"lab-{uuid.uuid4().hex[:8]}"
        app_.ingest_session(scen["client_id"], sid, scen["day"], [Turn(t["speaker"], t["text"]) for t in scen["turns"]])
        report = app_.run_checks(sid)
        out["raw"] = {"session_id": sid, "status": report.status, "reasons": list(report.reasons),
                      "review_item_ids": list(report.review_item_ids),
                      "sentences": [{**s.__dict__, "rule_reasons": list(s.rule_reasons)} for s in report.sentences]}
        return out

    # ---------------------------------------------------------------- audit, evaluation, training
    @app.get("/api/audit")
    def audit(limit: int = 300, kind: str | None = None):
        limit = max(1, min(limit, 2000))
        if kind:
            ev = rows("SELECT * FROM events WHERE kind = ? ORDER BY seq DESC LIMIT ?", (kind, limit))
        else:
            ev = rows("SELECT * FROM events ORDER BY seq DESC LIMIT ?", (limit,))
        for e in ev:
            e["detail"] = json.loads(e["detail"])
            e["detail"].pop("trace", None)                         # shown in the agent view instead
        return ev

    METHODS = ("keyword", "untrained", "finetuned")

    @app.get("/api/evaluation")
    def evaluation():
        out = {"splits": {}, "final": None, "diagnostics": {}}
        texts = {}
        for split, data in (("dev", "data/dev.jsonl"), ("challenges", "data/challenges.jsonl")):
            path = FP / data
            if path.is_file():
                texts[split] = {json.loads(l)["id"]: json.loads(l) for l in path.read_text().splitlines() if l.strip()}
            folder = FP / "runs" / "eval" / split
            methods = {}
            for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
                res = _read_json(f)
                if f.stem not in METHODS:                          # e.g. shortcut_diagnostics.json
                    out["diagnostics"].setdefault(split, {})[f.stem] = res
                    continue
                if split == "dev":
                    res.pop("predictions", None)                   # 320 rows: summary only here
                else:
                    for p in res.get("predictions", []):
                        p["text"] = texts[split].get(p["id"], {}).get("text")
                methods[f.stem] = res
            out["splits"][split] = methods
        final = FP / "eval" / "results" / "final"
        if final.is_dir() and any(final.iterdir()):
            out["final"] = {f.name: _read_json(f) for f in sorted(final.glob("*.json"))}
        posthoc = FP / "eval" / "results" / "posthoc"
        out["posthoc"] = {f.name: _read_json(f) for f in sorted(posthoc.glob("*.json"))} if posthoc.is_dir() else {}
        return out

    @app.get("/api/demo-evidence")
    def demo_evidence():
        """Recorded demonstrations exported by eval/demo_evidence.py (read-only files)."""
        out = []
        for f in sorted((FP / "runs" / "demo").glob("*/evidence.json")):
            d = _read_json(f)
            out.append({"name": f.parent.name, "source_db_sha256": d.get("source_db_sha256"),
                        "steps": d.get("steps", []), "digest_chain": d.get("digest_chain", []),
                        "raw_integrity": d.get("raw_integrity", {}),
                        "summary_reproduction": d.get("summary_reproduction"),
                        "other_refusals": d.get("other_refusals", [])})
        return out

    @app.get("/api/training")
    def training():
        root = FP / "runs" / "training"
        runs = []
        for d in sorted(root.iterdir()) if root.is_dir() else []:
            if not (d / "run.json").is_file():
                continue
            log = [json.loads(l) for l in (d / "train_log.jsonl").read_text().splitlines() if l.strip()] \
                if (d / "train_log.jsonl").is_file() else []
            epochs = _read_json(d / "epochs.json") if (d / "epochs.json").is_file() else []
            for e in epochs:
                e.pop("dev_scores", None)
            runs.append({"run_id": d.name, "run": _read_json(d / "run.json"), "log": log, "epochs": epochs})
        cfg = FP / "train" / "config.json"
        return {"runs": runs, "config": _read_json(cfg) if cfg.is_file() else None}

    # ---------------------------------------------------------------- UI
    if serve_ui and WEB_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            if path.startswith("api/"):
                raise HTTPException(404)
            root = WEB_DIST.resolve()
            target = (root / path).resolve()
            if path and target.is_file() and root in target.parents:   # never outside web/dist
                return FileResponse(target)
            # always revalidate the page so a rebuilt bundle is never paired with a stale index.html
            return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})

    return app
