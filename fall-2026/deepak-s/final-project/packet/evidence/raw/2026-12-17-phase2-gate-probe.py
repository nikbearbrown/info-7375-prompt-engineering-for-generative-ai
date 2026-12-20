"""Phase 2 probe, read-only: is the teacher's check bound to what the teacher saw?

Not part of the repo. Runs against the synthetic figure in mock mode with the existing test
helpers. Each test PASSES when the current code shows the gap (the check survives a change).
"""

import json
from pathlib import Path
from typing import Any

from shapely.geometry import Polygon

from tests.test_api_figures import Api, run


def _region(doc: dict[str, Any], rid: str) -> dict[str, Any]:
    return next(r for r in doc["regions"] if r["id"] == rid)


def _area(r: dict[str, Any]) -> float:
    return float(Polygon(r["polygon_mm"]).area)


async def _regions(api: Api, fid: str) -> dict[str, Any]:
    out: dict[str, Any] = (await api.http.get(f"/api/figures/{fid}/regions.json")).json()
    return out


def test_probe_a_check_survives_a_later_delete_that_changes_the_part(tmp_path: Path) -> None:
    """Check r1 (outer chamber). Then delete r2 (inner core, r1's child)."""

    async def body(api: Api) -> None:
        fid = (await api.upload()).json()["figure_id"]
        await api.wait(fid)
        await api.http.patch(f"/api/figures/{fid}/regions/r1", json={"op": "check"})
        await api.wait(fid)
        seen = _region(await _regions(api, fid), "r1")
        await api.http.patch(f"/api/figures/{fid}/regions/r2", json={"op": "delete"})
        await api.wait(fid)
        now = _region(await _regions(api, fid), "r1")
        print("\nPROBE A r1 when checked:", json.dumps({"touchable": seen["touchable"],
              "area_mm2": round(_area(seen), 1), "points": len(seen["polygon_mm"])}))
        print("PROBE A r1 after r2 deleted:", json.dumps({"touchable": now["touchable"],
              "area_mm2": round(_area(now), 1), "points": len(now["polygon_mm"])}))
        assert seen["touchable"] and now["touchable"]

    run(tmp_path, body)


def test_probe_b_a_check_survives_a_rerun_with_other_geometry(tmp_path: Path) -> None:
    """Check r1 on a letter-size job. Then a new job for the same figure on A4."""

    async def body(api: Api) -> None:
        fid = (await api.upload()).json()["figure_id"]
        await api.wait(fid)
        await api.http.patch(f"/api/figures/{fid}/regions/r1", json={"op": "check"})
        await api.wait(fid)
        seen = _region(await _regions(api, fid), "r1")
        r = await api.upload(page="a4")
        print("\nPROBE B second upload:", r.status_code, r.json().get("job", {}).get("id"))
        await api.wait(fid)
        now = _region(await _regions(api, fid), "r1")
        print("PROBE B r1 letter:", json.dumps({"touchable": seen["touchable"],
              "first_point": seen["polygon_mm"][0]}))
        print("PROBE B r1 A4:", json.dumps({"touchable": now["touchable"],
              "first_point": now["polygon_mm"][0]}))
        assert seen["touchable"] and now["touchable"]
        assert seen["polygon_mm"] != now["polygon_mm"]

    run(tmp_path, body)


def test_probe_c_the_published_file_records_no_approval_details(tmp_path: Path) -> None:
    """Publish after a check. Look for any record of what the teacher saw."""

    async def body(api: Api) -> None:
        fid = (await api.upload()).json()["figure_id"]
        await api.wait(fid)
        await api.http.patch(f"/api/figures/{fid}/regions/r1", json={"op": "check"})
        await api.wait(fid)
        assert (await api.http.post(f"/api/figures/{fid}/publish")).status_code == 201
        pub = (await api.http.get(f"/api/figures/{fid}/published")).json()
        print("\nPROBE C published listing:", json.dumps(pub)[:400])
        version = pub.get("version") or pub.get("latest") or 1
        doc = (await api.http.get(f"/api/figures/{fid}/published/{version}/regions.json")).json()
        r1 = _region(doc, "r1")
        print("PROBE C r1 keys:", sorted(r1))
        print("PROBE C top-level keys:", sorted(doc))
        text = json.dumps(doc)
        assert "approval" not in text and "reviewed_hash" not in text

    run(tmp_path, body)
