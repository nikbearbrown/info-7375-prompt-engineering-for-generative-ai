"""The teacher's check is bound to what the teacher saw (INFO 7375 final project, Dec 17, 2026).

Contract: packet/plan.md, "Contract 1: the check is bound to what the teacher saw".
Written before the implementation: commit 88b7173, then the option A amendment (plan.md,
"Contract amendment for option A"), each marked xfail(strict=True); the implementation commit
removed the marks. test_a_check_may_not_carry_its_own_fingerprints came with the
implementation, unmarked: it already passed on the code at 88b7173 (plan.md says why).
"""

import re
from typing import Any

from tests.test_api_figures import Api, assert_envelope, run

HEX64 = re.compile(r"^[0-9a-f]{64}$")


async def seen(api: Api, fid: str) -> dict[str, Any]:
    """What the Author page was showing: the draft's edit version and the ETags (sha256) of
    the exact regions.json and rules report responses it rendered."""
    status = (await api.http.get(f"/api/figures/{fid}")).json()
    regions = await api.http.get(f"/api/figures/{fid}/regions.json")
    report = await api.http.get(f"/api/figures/{fid}/report.json")
    return {
        "edit_version": status["job"]["edit_version"],
        "regions_sha256": regions.headers["etag"].strip('"'),
        "report_sha256": report.headers["etag"].strip('"'),
    }


async def edit(api: Api, fid: str, region: str, body: dict[str, Any]) -> None:
    r = await api.http.patch(f"/api/figures/{fid}/regions/{region}", json=body)
    assert r.status_code == 202, r.text
    await api.wait(fid)


async def check(api: Api, fid: str, region: str, *also: str) -> None:
    body = {"op": "check", "also": list(also), "seen": await seen(api, fid)}
    await edit(api, fid, region, body)


async def touchable(api: Api, fid: str) -> set[str]:
    doc = (await api.http.get(f"/api/figures/{fid}/regions.json")).json()
    return {r["id"].partition("_")[0] for r in doc["regions"] if r["touchable"]}


async def started(api: Api) -> str:
    fid: str = (await api.upload()).json()["figure_id"]
    await api.wait(fid)
    return fid


def test_a_check_without_the_view_it_was_made_on_is_refused(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        r = await api.http.patch(f"/api/figures/{fid}/regions/r1", json={"op": "check"})
        assert_envelope(r, 422, "invalid_request")

    run(tmp_path, body)


def test_a_check_made_on_an_outdated_view_is_refused(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        old = await seen(api, fid)
        await edit(api, fid, "r9", {"op": "describe", "description": "A small round hole."})
        r = await api.http.patch(
            f"/api/figures/{fid}/regions/r1", json={"op": "check", "seen": old}
        )
        assert_envelope(r, 409, "view_stale")
        assert "r1" not in await touchable(api, fid)

    run(tmp_path, body)


def test_the_normal_path_publishes_the_approval_records(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        view = await seen(api, fid)
        await check(api, fid, "r3", "r5")
        assert await touchable(api, fid) == {"r3", "r5"}
        r = await api.http.post(f"/api/figures/{fid}/publish")
        assert r.status_code == 201, r.text
        assert "approvals.json" in r.json()["files"]
        rec = (await api.http.get(f"/api/figures/{fid}/published/1/approvals.json")).json()
        assert rec["figure_id"] == fid
        assert rec["version"] == 1
        assert [a["part"] for a in rec["approvals"]] == ["r3", "r5"]
        for a in rec["approvals"]:
            assert HEX64.match(a["fingerprint"])
            assert a["seen"] == view
            assert a["label"]

    run(tmp_path, body)


def test_an_edit_to_a_checked_part_makes_its_check_stale(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r3", "r5")
        await edit(api, fid, "r3", {"op": "label", "label": "right room"})
        assert await touchable(api, fid) == {"r5"}
        r = await api.http.post(f"/api/figures/{fid}/publish")
        assert_envelope(r, 409, "checks_stale")
        assert "r3" in r.json()["error"]["message"]
        await check(api, fid, "r3")  # the teacher looks again and approves the new label
        assert await touchable(api, fid) == {"r3", "r5"}
        assert (await api.http.post(f"/api/figures/{fid}/publish")).status_code == 201

    run(tmp_path, body)


def test_a_merge_into_a_checked_part_clears_its_check(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r7", "r3")
        await edit(api, fid, "r8", {"op": "merge", "into": "r7"})
        assert await touchable(api, fid) == {"r3"}
        assert_envelope(await api.http.post(f"/api/figures/{fid}/publish"), 409, "checks_stale")

    run(tmp_path, body)


def test_a_rerun_that_changes_a_checked_part_makes_its_check_stale(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r3")
        assert await touchable(api, fid) == {"r3"}
        assert (await api.upload(page="a4")).status_code == 202  # a new job, other geometry
        await api.wait(fid)
        assert "r3" not in await touchable(api, fid)
        assert_envelope(await api.http.post(f"/api/figures/{fid}/publish"), 409, "checks_stale")

    run(tmp_path, body)


def test_uncheck_defers_a_part_and_publish_goes_ahead(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r3", "r5")
        await edit(api, fid, "r3", {"op": "label", "label": "right room"})
        await edit(api, fid, "r3", {"op": "uncheck"})
        assert await touchable(api, fid) == {"r5"}
        r = await api.http.post(f"/api/figures/{fid}/publish")
        assert r.status_code == 201, r.text
        rec = (await api.http.get(f"/api/figures/{fid}/published/1/approvals.json")).json()
        assert [a["part"] for a in rec["approvals"]] == ["r5"]

    run(tmp_path, body)


def test_only_an_explicit_check_approves_a_part(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await edit(api, fid, "r3", {"op": "describe", "description": "The right chamber."})
        await edit(api, fid, "r5", {"op": "label", "label": "crossing vessel"})
        await edit(api, fid, "r8", {"op": "merge", "into": "r7"})
        assert await touchable(api, fid) == set()

    run(tmp_path, body)


def test_a_check_survives_an_edit_that_leaves_the_part_unchanged(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r3", "r5")
        await edit(api, fid, "r9", {"op": "describe", "description": "A small round hole."})
        assert await touchable(api, fid) == {"r3", "r5"}
        assert (await api.http.post(f"/api/figures/{fid}/publish")).status_code == 201

    run(tmp_path, body)


def test_a_delete_never_moves_a_check_to_other_content(tmp_path: Any) -> None:
    """Part ids are positions in S2's list. Check four parts, delete one of them, and every
    other check either stays on the content the teacher reviewed or is cleared. The synthetic
    figure has no r4, so r5 stands in. r1 is the deleted r2's parent: its children change, so
    its check clears, as the fingerprint's nesting fields require. r2 is checked too, so that
    r1 is touchable before the delete (option A: a parent waits for its children)."""

    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r1", "r2", "r3", "r5")
        assert await touchable(api, fid) == {"r1", "r2", "r3", "r5"}
        before = (await api.http.get(f"/api/figures/{fid}/regions.json")).json()
        reviewed = {
            r["id"]: (r["label"], r["polygon_mm"]) for r in before["regions"] if r["touchable"]
        }
        await edit(api, fid, "r2", {"op": "delete"})
        after = (await api.http.get(f"/api/figures/{fid}/regions.json")).json()
        for r in after["regions"]:
            if r["touchable"]:
                assert reviewed.get(r["id"]) == (r["label"], r["polygon_mm"]), r["id"]
        assert {r["id"] for r in after["regions"] if r["touchable"]} <= set(reviewed)
        # r1 lost its child, so what a finger inside r1 hears changed: its check clears.
        assert await touchable(api, fid) == {"r3", "r5"}

    run(tmp_path, body)


def test_a_checked_parent_waits_for_its_unchecked_child(tmp_path: Any) -> None:
    """Option A (plan.md): Explore speaks the smallest region under the finger, so a checked
    r1 with an unchecked r2 inside would speak r1's name over r2. r1 stays untouchable until
    r2 is checked, and again once r2 is unchecked. This is the only nested pair in the
    synthetic figure; the suggestion exemption is covered in tests/test_approvals.py."""

    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r1", "r3")
        assert await touchable(api, fid) == {"r3"}
        await check(api, fid, "r2")
        assert await touchable(api, fid) == {"r1", "r2", "r3"}
        await edit(api, fid, "r2", {"op": "uncheck"})
        assert await touchable(api, fid) == {"r3"}
        r = await api.http.post(f"/api/figures/{fid}/publish")
        assert r.status_code == 201, r.text  # deferring a child defers its parent, not publish
        rec = (await api.http.get(f"/api/figures/{fid}/published/1/approvals.json")).json()
        assert [a["part"] for a in rec["approvals"]] == ["r3"]

    run(tmp_path, body)


def test_a_check_may_not_carry_its_own_fingerprints(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        body = {"op": "check", "seen": await seen(api, fid), "fingerprints": {"r3": "0" * 64}}
        r = await api.http.patch(f"/api/figures/{fid}/regions/r3", json=body)
        assert_envelope(r, 422, "invalid_request")

    run(tmp_path, body)


def test_a_version_published_before_approval_records_answers_404_for_them(tmp_path: Any) -> None:
    async def body(api: Api) -> None:
        fid = await started(api)
        await check(api, fid, "r3")
        assert (await api.http.post(f"/api/figures/{fid}/publish")).status_code == 201
        pub = api.service.publications.get(fid, 1)
        assert pub is not None
        api.service.publications.path(pub, "approvals.json").unlink()  # as before Dec 17
        r = await api.http.get(f"/api/figures/{fid}/published/1/approvals.json")
        assert_envelope(r, 404, "not_found")
        assert (await api.http.get(f"/api/figures/{fid}/published/1/regions.json")).is_success

    run(tmp_path, body)
