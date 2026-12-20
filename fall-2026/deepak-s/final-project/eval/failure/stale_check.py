"""The controlled failure (packet/pre-mortem.md): a teacher's check goes stale after a real
outline edit, and publish must refuse it.

Written by Claude Code on Dec 18, 2026, before Deepak's prediction was committed and before
this script was first run.

Offline, $0: the mock Meta client answers the heart from the live recordings of Oct 30
(fixtures/recorded/replays.json), including the Fix outline clicks for the left ventricle
that tests/test_e2e_heart_replay.py uses. The tests' network guard is installed and must see
no outbound attempt, and the live ledger (eval/live/ledger.jsonl) must not change.

The steps, as a teacher would take them on the Author page:
  1. Upload fixtures/heart.png with no grade band (as the live run of Oct 30 did).
  2. Check the left ventricle, on the draft the page shows.
  3. Fix outline of the left ventricle: three previews with the recorded points, then accept
     (PATCH op outline). This changes the part's outline after the check.
  4. Publish. Contract 1 (packet/plan.md) says: 409 checks_stale, naming the left ventricle.
  5. Recovery: check the left ventricle again, on the draft as it is now. Publish.
     Contract 1 says: 201, version 1, the left ventricle touchable.
  6. Added Dec 18, 2026 after the first run, at Deepak's request (tracker rev 584): version 1's
     approvals.json names the left ventricle only, with the fingerprint and the view of the
     second check, not the first.

Prints one JSON object per step and a summary. Exit 0 when every step behaves as contract 1
says, with no outbound attempt and no ledger change; exit 1 otherwise.

    make controlled-failure
    # or, from services/api: PYTHONPATH=. uv run python ../../eval/failure/stale_check.py
"""

# ruff: noqa: PLR2004 - the expected statuses are written out, step by step

import asyncio
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import httpx

from app.config import load_tactile_rules
from app.main import create_app
from app.meta.mock import MockMetaClient
from app.paths import FIXTURES_DIR, LEDGER
from tests import network_guard

PART = "left ventricle"
# The recorded Fix outline steps for the left ventricle (tests/test_e2e_heart_replay.py):
# positive points, negative points, in figure pixels.
FIX_STEPS: list[tuple[list[list[int]], list[list[int]]]] = [
    ([[1480, 1120]], []),
    ([[1480, 1120], [1380, 1200]], []),
    ([[1480, 1120], [1380, 1200]], [[1052, 1054], [1351, 934]]),
]
STEPS: list[dict[str, Any]] = []


def step(name: str, expected: Any, actual: Any, ok: bool) -> None:
    row = {"step": name, "expected": expected, "actual": actual, "as_expected": ok}
    STEPS.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)


def ledger_state() -> dict[str, Any]:
    data = LEDGER.read_bytes() if LEDGER.exists() else b""
    return {"lines": data.count(b"\n"), "sha256": hashlib.sha256(data).hexdigest()}


def error_of(r: httpx.Response) -> dict[str, Any]:
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    e = body.get("error") or {}
    return {
        "status": r.status_code,
        "code": e.get("code"),
        "message": e.get("message"),
        "parts": e.get("parts"),
    }


async def seen(http: httpx.AsyncClient, base: str) -> dict[str, Any]:
    """What the Author page has loaded: the draft's edit version and the two ETags."""
    status = (await http.get(base)).json()
    regions = await http.get(f"{base}/regions.json")
    report = await http.get(f"{base}/report.json")
    return {
        "edit_version": status["job"]["edit_version"],
        "regions_sha256": regions.headers["etag"].strip('"'),
        "report_sha256": report.headers["etag"].strip('"'),
    }


async def part_id(http: httpx.AsyncClient, base: str) -> str:
    regions = (await http.get(f"{base}/regions.json")).json()["regions"]
    (pid,) = {r["id"].partition("_")[0] for r in regions if r["label"] == PART}
    return str(pid)


async def run(root: Path) -> None:
    app = create_app(data_dir=root, client=MockMetaClient(load_tactile_rules().meta))
    service = app.state.figure_service()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        files = {"file": ("heart.png", (FIXTURES_DIR / "heart.png").read_bytes(), "image/png")}
        up = await http.post("/api/figures", files=files)
        fid = up.json()["figure_id"]
        await service.drain()
        base = f"/api/figures/{fid}"
        job = (await http.get(base)).json()["job"]
        step(
            "1 upload",
            {"status": 202, "job": "done"},
            {"status": up.status_code, "job": job["status"]},
            up.status_code == 202 and job["status"] == "done",
        )

        pid = await part_id(http, base)
        first_view = await seen(http, base)
        r = await http.patch(f"{base}/regions/{pid}", json={"op": "check", "seen": first_view})
        await service.drain()
        step(
            "2 check",
            {"part": PART, "status": 202},
            {"part": PART, "id": pid, "status": r.status_code},
            r.status_code == 202,
        )

        previews = []
        for pos, neg in FIX_STEPS:
            v = await http.post(
                f"{base}/regions/{pid}/fix", json={"positive": pos, "negative": neg}
            )
            previews.append({"status": v.status_code, "outcome": v.json().get("outcome")})
        pos, neg = FIX_STEPS[-1]
        acc = await http.patch(
            f"{base}/regions/{pid}", json={"op": "outline", "positive": pos, "negative": neg}
        )
        await service.drain()
        after = await part_id(http, base)
        step(
            "3 fix outline and accept",
            {"previews": [200, 200, 200], "accept": 202, "same part id": True},
            {"previews": previews, "accept": acc.status_code, "id after": after},
            [p["status"] for p in previews] == [200, 200, 200]
            and acc.status_code == 202
            and after == pid,
        )

        refused = error_of(await http.post(f"{base}/publish"))
        named = f"{PART} ({pid})"
        step(
            "4 publish after the edit",
            {"status": 409, "code": "checks_stale", "parts": [pid], "message names": named},
            refused,
            refused["status"] == 409
            and refused["code"] == "checks_stale"
            and refused["parts"] == [pid]
            and named in (refused["message"] or ""),
        )

        second_view = await seen(http, base)
        r = await http.patch(f"{base}/regions/{pid}", json={"op": "check", "seen": second_view})
        await service.drain()
        pub = await http.post(f"{base}/publish")
        body = pub.json()
        touch: dict[str, bool] = {}
        source: set[str] = set()
        if pub.status_code == 201:
            doc = (await http.get(f"{base}/published/{body['version']}/regions.json")).json()
            for x in doc["regions"]:
                if x["id"].partition("_")[0] == pid:
                    touch[x["id"]] = x["touchable"]
                    source.add(x.get("source") or "")
        step(
            "5 recovery: check again, publish",
            {"check": 202, "publish": 201, "version": 1, "part touchable": True},
            {
                "check": r.status_code,
                "publish": pub.status_code,
                "version": body.get("version"),
                "regions of the part": touch,
                "source": sorted(source),
            },
            r.status_code == 202
            and pub.status_code == 201
            and body.get("version") == 1
            and bool(touch)
            and all(touch.values()),
        )

        # Step 6, added Dec 18, 2026 after the first run (tracker rev 584): the approval record.
        checks = [
            e
            for e in service.edits.list(fid, service.edits.version(fid))
            if e.op == "check" and pid in e.fingerprints
        ]
        stored = [e.fingerprints[pid] for e in checks]
        records: list[dict[str, Any]] = []
        if pub.status_code == 201:
            got = await http.get(f"{base}/published/{body['version']}/approvals.json")
            records = got.json().get("approvals", []) if got.status_code == 200 else []
        rec = next((x for x in records if x.get("part") == pid), {})
        step(
            "6 the approval record of version 1",
            {
                "parts": [pid],
                "fingerprint": "the second check's, not the first's",
                "view": "the second check's, not the first's",
            },
            {
                "parts": [x.get("part") for x in records],
                "checks stored": len(stored),
                "fingerprint is the second check's": len(stored) == 2
                and rec.get("fingerprint") == stored[1],
                "fingerprint is the first check's": bool(stored)
                and rec.get("fingerprint") == stored[0],
                "view is the second check's": rec.get("seen") == second_view,
                "view is the first check's": rec.get("seen") == first_view,
            },
            [x.get("part") for x in records] == [pid]
            and len(stored) == 2
            and stored[0] != stored[1]
            and rec.get("fingerprint") == stored[1]
            and rec.get("seen") == second_view
            and second_view != first_view,
        )


async def main() -> int:
    before = ledger_state()
    network_guard.install()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            await run(Path(tmp))
        attempts = network_guard.take_attempts()
    finally:
        network_guard.uninstall()
    after = ledger_state()
    ok = all(s["as_expected"] for s in STEPS) and len(STEPS) == 6
    summary = {
        "steps": len(STEPS),
        "as expected": sum(s["as_expected"] for s in STEPS),
        "outbound attempts": len(attempts),
        "ledger before": before,
        "ledger after": after,
    }
    print(json.dumps({"summary": summary}), flush=True)
    return 0 if ok and not attempts and before == after else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
