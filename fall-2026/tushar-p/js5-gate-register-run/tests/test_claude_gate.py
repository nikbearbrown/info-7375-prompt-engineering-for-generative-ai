"""Unit tests for the JS5 gate mechanics (APPROVAL.md §2-§6, REGISTER.md). Offline.

All evidence here is SYNTHETIC (tests/js5_support.py). Approvals are synthetic-test events,
except the interactive-prompt tests, which drive the live prompt with fake terminal streams
inside a temporary project and never touch the real out/ folder.
"""

import ast
import io
import json
import os
import subprocess
import sys
import time
from datetime import timedelta
from pathlib import Path

import pytest

from agent import PROJECT_DIR
from agent.gate import (LIVE, SILENCE_LABEL, SYNTHETIC, approved_dir, buildhash, canonical, decision, register)
from agent.gate.approval import (assess, confirmation_for, create_record, execute, load_packet, revoke,
                                 save_packet, synthetic_decide, write_once)
from agent.gate.attention import Session
from agent.gate.clock import FixedClock, SystemClock, parse_utc
from agent.gate.prompt import PromptRefused, interactive_review
from agent.gate.proposal import build, check_destination, make_packet
from checks import sponsorship_check

from js5_support import T_YES, gh_job, make_project, request, write_evidence


# ---------------------------------------------------------------- helpers

def _packet(root, req, at=T_YES):
    clock = FixedClock(at)
    built = build(root, req)
    packet = make_packet(root, req, built, clock.now())
    return packet, save_packet(root, packet), clock


def _approved(root, req, at=T_YES, session="s1"):
    packet, rel, clock = _packet(root, req, at)
    assert packet["machine_decision"]["decision"] == "allow", packet["machine_decision"]
    out = synthetic_decide(root, packet, confirmation_for(packet["fingerprint"]), clock, session)
    assert out["decision"] == "approve"
    return packet, rel, clock


def _codes(result):
    return {r["code"] for r in result["reasons"]}


@pytest.fixture
def project(tmp_path):
    root = make_project(tmp_path)
    paths = write_evidence(tmp_path, [gh_job(1000001), gh_job(1000002, title="Software Engineer, Ledger")])
    return root, paths, tmp_path


class FakeTTY(io.StringIO):
    def isatty(self):
        return True


# ---------------------------------------------------------------- canonical form

def test_claude_canonical_sorted_compact_utf8_no_newline():
    a = canonical.dumps({"b": 1, "a": [True, None, "é"], "c": {"z": 1.5, "y": "x"}})
    b = canonical.dumps({"c": {"y": "x", "z": 1.5}, "a": [True, None, "é"], "b": 1})
    assert a == b == '{"a":[true,null,"é"],"b":1,"c":{"y":"x","z":1.5}}'.encode("utf-8")
    assert not a.endswith(b"\n")
    assert canonical.fingerprint({"x": 1}) == canonical.sha256_hex(b'{"x":1}')


@pytest.mark.parametrize("doc", ['{"a":1,"a":2}', '{"a":NaN}', '{"a":Infinity}', '{"a":-Infinity}', '{"x":{"k":1,"k":1}}'])
def test_claude_canonical_rejects_duplicates_and_non_finite(doc):
    with pytest.raises(canonical.CanonicalError):
        canonical.loads(doc)


@pytest.mark.parametrize("value", [{"a": float("nan")}, {"a": float("inf")}, {1: "x"}, {"a": {1, 2}}, {"a": (1, 2)}])
def test_claude_canonical_dumps_rejects_non_json(value):
    with pytest.raises(canonical.CanonicalError):
        canonical.dumps(value)


def test_claude_postings_sorted_by_provider_board_id_regardless_of_request_order(project):
    root, paths, _ = project
    one = build(root, request(paths, [1000002, 1000001]))
    two = build(root, request(paths, [1000001, 1000002]))
    assert [p["id"] for p in one["body"]["postings"]] == ["1000001", "1000002"]
    assert one["fingerprint"] == two["fingerprint"] and one["output"] == two["output"]


# ---------------------------------------------------------------- one posting change invalidates the packet

def test_claude_one_posting_change_invalidates_whole_packet(project, tmp_path):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001, 1000002]))
    assert assess(root, packet, clock)["decision"] == "allow"
    raw = (root / paths["raw"]).resolve()
    data = json.loads(raw.read_text())
    data["jobs"][1]["title"] = "Software Engineer, Ledger II"  # one posting fact
    raw.write_text(json.dumps(data))
    result = execute(root, rel, clock)
    assert result["decision"] == "refuse" and "changed_after_approval" in _codes(result)
    assert result["written"] is None and not (root / packet["body"]["destination"]).exists()
    # the unchanged posting alone is a different proposal with no approval
    p2, rel2, _ = _packet(root, request(paths, [1000001], proposal_id="p1-only"))
    assert p2["fingerprint"] != packet["fingerprint"]
    assert "no_decision" in _codes(execute(root, rel2, clock))


def test_claude_same_normalized_fields_new_bytes_still_invalidates(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    raw = (root / paths["raw"]).resolve()
    raw.write_text(json.dumps(json.loads(raw.read_text()), indent=2))  # same JSON, different bytes
    result = execute(root, rel, clock)
    assert result["decision"] == "refuse" and "changed_after_approval" in _codes(result)


def test_claude_newer_recorded_status_change_invalidates(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    mem = (root / paths["memory"]).resolve()
    data = json.loads(mem.read_text())
    data["postings"]["greenhouse/stripe/1000001"]["status"]["observed_at"] = "2026-12-04T18:01:00.000000Z"
    mem.write_text(json.dumps(data))
    clock.set("2026-12-04T18:02:00.000000Z")
    assert "changed_after_approval" in _codes(execute(root, rel, clock))


# ---------------------------------------------------------------- build hash

def _manual_hash(root):
    inputs = json.loads((root / "build-inputs.json").read_text())
    paths = buildhash.list_files(root, inputs)
    entries = [{"path": p, "sha256": canonical.sha256_hex((root / p).read_bytes())} for p in paths]
    return canonical.sha256_hex(json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())


def test_claude_build_hash_follows_the_stated_algorithm(project):
    root, _, _ = project
    res = buildhash.compute(root)
    paths = [e["path"] for e in res["files"]]
    assert paths == sorted(paths) and "build-inputs.json" in paths and "requirements.txt" in paths
    assert "agent/gate/approval.py" in paths and "checks/sponsorship_check.py" in paths and "config/gate.json" in paths
    assert not any("__pycache__" in p or p.endswith(".pyc") for p in paths)
    assert res["hash"] == _manual_hash(root)


@pytest.mark.parametrize("change", ["changed", "added", "deleted", "build-inputs"])
def test_claude_build_hash_cases(project, change):
    root, _, _ = project
    before = buildhash.compute(root)
    if change == "changed":
        (root / "agent" / "gate" / "location.py").write_text((root / "agent/gate/location.py").read_text() + "\n# x\n")
    elif change == "added":
        (root / "checks" / "new_tool.py").write_text("X = 1\n")
    elif change == "deleted":
        (root / "checks" / "summary_check.py").unlink()
    else:
        data = json.loads((root / "build-inputs.json").read_text())
        data["exclude_suffixes"].append(".tmp")
        (root / "build-inputs.json").write_text(json.dumps(data))
    after = buildhash.compute(root)
    assert after["hash"] != before["hash"]
    d = buildhash.diff(before["files"], after["files"])
    expected = {"changed": ("changed", "agent/gate/location.py"), "added": ("added", "checks/new_tool.py"),
                "deleted": ("deleted", "checks/summary_check.py"), "build-inputs": ("changed", "build-inputs.json")}[change]
    assert expected[1] in d[expected[0]]


@pytest.mark.parametrize("change", ["changed", "added", "deleted", "build-inputs"])
def test_claude_build_change_after_yes_cancels_approval(project, change):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    if change == "changed":
        (root / "config" / "boards.json").write_text((root / "config/boards.json").read_text() + " ")
    elif change == "added":
        (root / "agent" / "extra.py").write_text("")
    elif change == "deleted":
        (root / "checks" / "new_count.py").unlink()
    else:
        data = json.loads((root / "build-inputs.json").read_text())
        data["note"] += " amended"
        (root / "build-inputs.json").write_text(json.dumps(data))
    result = execute(root, rel, clock)
    assert result["decision"] == "refuse" and "changed_after_approval" in _codes(result)
    detail = next(r["detail"] for r in result["reasons"] if r["code"] == "changed_after_approval")
    assert "build hash" in detail


def test_claude_build_inputs_reject_symlink_missing_and_omitted(project):
    root, _, _ = project
    (root / "agent" / "link.py").symlink_to(root / "agent" / "filter.py")
    with pytest.raises(buildhash.BuildInputsError, match="symlink"):
        buildhash.compute(root)
    (root / "agent" / "link.py").unlink()
    (root / "requirements.txt").unlink()
    with pytest.raises(buildhash.BuildInputsError, match="missing"):
        buildhash.compute(root)
    (root / "requirements.txt").write_text("pytest==9.2.0\n")
    data = json.loads((root / "build-inputs.json").read_text())
    data["folders"] = ["agent", "config"]
    (root / "build-inputs.json").write_text(json.dumps(data))
    with pytest.raises(buildhash.BuildInputsError, match="omits required"):
        buildhash.compute(root)


def test_claude_build_hash_restarts_when_a_file_changes_mid_pass(project, monkeypatch):
    root, _, _ = project
    real = buildhash._hash_file
    calls = {"n": 0}

    def flaky(r, rel):
        calls["n"] += 1
        digest, stable = real(r, rel)
        return digest, stable and calls["n"] != 3
    monkeypatch.setattr(buildhash, "_hash_file", flaky)
    assert buildhash.compute(root)["attempts"] == 2


# ---------------------------------------------------------------- single use under a lock

def test_claude_concurrent_use_of_one_approval_writes_once(project):
    root, paths, _ = project
    packet, rel, _ = _approved(root, request(paths, [1000001]))
    start = time.time() + 2.0
    procs = [subprocess.Popen([sys.executable, "-m", "agent.gate.evaluate", "child-execute", "--packet", rel,
                               "--at", "2026-12-04T18:05:00.000000Z", "--start", str(start)], cwd=root,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(2)]
    outs = []
    for p in procs:
        so, se = p.communicate(timeout=120)
        assert p.returncode == 0, se
        outs.append(json.loads(so))
    assert sorted(o["decision"] for o in outs) == ["allow", "refuse"]
    loser = next(o for o in outs if o["decision"] == "refuse")
    assert "approval_consumed" in loser["reason_codes"]
    assert len(list((root / approved_dir(SYNTHETIC)).glob("*.json"))) == 1


def test_claude_reuse_after_success_is_refused(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    assert execute(root, rel, clock)["decision"] == "allow"
    second = execute(root, rel, clock)
    assert second["decision"] == "refuse" and "approval_consumed" in _codes(second)


def test_claude_write_failure_after_claim_is_recorded_and_not_reused(project, monkeypatch):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    import agent.gate.approval as appr

    def boom(*a, **k):
        raise OSError("disk full (simulated)")
    monkeypatch.setattr(appr, "write_once", boom)
    first = execute(root, rel, clock)
    assert first["status"] == "failed_after_claim" and first["decision"] == "escalate"
    monkeypatch.undo()
    again = execute(root, rel, clock)
    assert again["decision"] == "refuse"
    assert {"approval_consumed", "register_state_unresolved"} <= _codes(again)


# ---------------------------------------------------------------- terminal prompt

def _live_packet(root, paths, pid=1000001, proposal_id="live1"):
    req = request(paths, [pid], proposal_id=proposal_id, mode=LIVE)
    clock = SystemClock()
    packet = make_packet(root, req, build(root, req), clock.now())
    return packet, save_packet(root, packet)


def test_claude_prompt_refuses_piped_input_and_auto_flags(project):
    root, paths, _ = project
    packet, _ = _live_packet(root, paths)
    yes = confirmation_for(packet["fingerprint"]) + "\n"
    with pytest.raises(PromptRefused, match="stdin is not a terminal"):
        interactive_review(root, packet, "s1", stdin=io.StringIO(yes), stdout=FakeTTY(), argv=[], environ={},
                           clock=SystemClock())
    for flag in ("--yes", "-y", "--auto-approve", "--approve=1"):
        with pytest.raises(PromptRefused, match="auto-approval flag"):
            interactive_review(root, packet, "s1", stdin=FakeTTY(yes), stdout=FakeTTY(), argv=[flag], environ={},
                               clock=SystemClock())
    with pytest.raises(PromptRefused, match="environment"):
        interactive_review(root, packet, "s1", stdin=FakeTTY(yes), stdout=FakeTTY(), argv=[],
                           environ={"JS5_AUTO_APPROVE": "1"}, clock=SystemClock())
    with pytest.raises(PromptRefused, match="system clock"):
        interactive_review(root, packet, "s1", stdin=FakeTTY(yes), stdout=FakeTTY(), argv=[], environ={},
                           clock=FixedClock(T_YES))
    assert not (root / "out" / "approvals").exists()


def test_claude_cli_review_refuses_piped_stdin(project):
    root, paths, _ = project
    _, rel = _live_packet(root, paths)
    proc = subprocess.run([sys.executable, "-m", "agent.gate", "review", "--packet", rel, "--session", "s1"],
                          cwd=root, input="APPROVE " + "0" * 64 + "\n", capture_output=True, text=True, timeout=60)
    assert proc.returncode == 2 and "not a terminal" in proc.stderr
    assert not (root / "out" / "approvals").exists()


def test_claude_prompt_accepts_only_the_exact_command_on_a_tty(project):
    root, paths, _ = project
    packet, rel = _live_packet(root, paths)
    out = interactive_review(root, packet, "s1", stdin=FakeTTY("approve " + packet["fingerprint"] + "\n"),
                             stdout=FakeTTY(), argv=[], environ={}, clock=SystemClock())
    assert out["decision"] == "later" and not (root / "out/approvals").exists()
    packet2, rel2 = _live_packet(root, paths, proposal_id="live2")
    out = interactive_review(root, packet2, "s2", stdin=FakeTTY(confirmation_for(packet2["fingerprint"]) + "\n"),
                             stdout=FakeTTY(), argv=[], environ={}, clock=SystemClock())
    assert out["decision"] == "approve"
    record = json.loads((root / out["record"]).read_text())
    assert record["input_mode"] == "interactive-terminal" and record["approver"] == "Tushar Patel"
    assert parse_utc(record["expires_at"]) - parse_utc(record["decided_at"]) == timedelta(minutes=30)
    assert (root / f"out/approvals/{packet2['fingerprint']}.transcript.txt").exists()
    result = execute(root, rel2, SystemClock())
    assert result["decision"] == "allow" and result["written"].startswith("out/approved/")


def test_claude_prompt_no_is_recorded_separately_and_refuses(project):
    root, paths, _ = project
    packet, rel = _live_packet(root, paths)
    out = interactive_review(root, packet, "s1", stdin=FakeTTY("NO\n"), stdout=FakeTTY(), argv=[], environ={},
                             clock=SystemClock())
    assert out["decision"] == "no" and out["record"].startswith("out/decisions/")
    assert "my_no" in _codes(execute(root, rel, SystemClock()))
    # not shown again unchanged in the same session
    again = interactive_review(root, packet, "s1", stdin=FakeTTY(confirmation_for(packet["fingerprint"]) + "\n"),
                               stdout=FakeTTY(), argv=[], environ={}, clock=SystemClock())
    assert again["decision"] == "deferred-by-budget"


def test_claude_synthetic_record_cannot_authorize_live(project):
    root, paths, _ = project
    packet, rel = _live_packet(root, paths)
    with pytest.raises(PermissionError):
        create_record(root, packet, input_mode="synthetic-test", confirmation=confirmation_for(packet["fingerprint"]),
                      decided_at=SystemClock().now(), displayed="x", transcript="x", session_id="s1")
    with pytest.raises(PermissionError):
        synthetic_decide(root, packet, confirmation_for(packet["fingerprint"]), FixedClock(T_YES), "s1")
    # a forged synthetic record placed in the live folder
    fp = packet["fingerprint"]
    (root / "out/approvals").mkdir(parents=True)
    (root / f"out/approvals/{fp}.json").write_text(json.dumps({
        "schema": "js5-approval-record/1", "proposal_id": "live1", "revision": 1, "run_id": "run-test",
        "fingerprint": fp, "approver": "Tushar Patel", "decision": "approve", "decided_at": "2026-12-04T18:00:00Z",
        "expires_at": "2026-12-04T18:30:00Z", "input_mode": "synthetic-test", "confirmation": confirmation_for(fp),
        "displayed_packet_sha256": "0" * 64, "transcript_sha256": "0" * 64, "session_id": "s1"}))
    result = execute(root, rel, SystemClock())
    assert result["decision"] == "refuse" and "synthetic_approval_for_live" in _codes(result)
    assert "clock_not_allowed" in _codes(execute(root, rel, FixedClock(T_YES)))


# ---------------------------------------------------------------- destination

@pytest.mark.parametrize("dest", ["out/synthetic-test/approved/../x.json", "/tmp/x.json", "out/synthetic-test/approved/sub/x.json",
                                  "out/approved/x.json", "out/synthetic-test/approved/x.txt", "out\\synthetic-test\\approved\\x.json",
                                  "out/synthetic-test/approved/./x.json"])
def test_claude_destination_escape_is_refused(project, dest):
    root, paths, _ = project
    assert [r["code"] for r in check_destination(root, dest, SYNTHETIC)] == ["prohibited_destination"]


def test_claude_symlinked_approved_folder_is_refused(project, tmp_path):
    root, paths, _ = project
    (tmp_path / "elsewhere").mkdir()
    (root / "out/synthetic-test").mkdir(parents=True)
    os.symlink(tmp_path / "elsewhere", root / "out/synthetic-test/approved")
    codes = [r["code"] for r in check_destination(root, "out/synthetic-test/approved/x.json", SYNTHETIC)]
    assert codes == ["prohibited_destination"]
    with pytest.raises(PermissionError):
        write_once(root, "out/synthetic-test/approved/x.json", b"{}", SYNTHETIC)
    assert not list((tmp_path / "elsewhere").iterdir())


def test_claude_write_once_never_overwrites(project):
    root, _, _ = project
    write_once(root, "out/synthetic-test/approved/x.json", b"first", SYNTHETIC)
    with pytest.raises(FileExistsError):
        write_once(root, "out/synthetic-test/approved/x.json", b"second", SYNTHETIC)
    assert (root / "out/synthetic-test/approved/x.json").read_bytes() == b"first"
    assert not list((root / "out/synthetic-test/approved").glob(".*.tmp"))


# ---------------------------------------------------------------- decisions, expiry, posting checks

def test_claude_precedence_refuse_escalate_defer():
    r = decision.reason
    d = decision.decide([r("status_unknown", "x"), r("location_conflict", "y"), r("status_gone", "z")])
    assert d["decision"] == "refuse" and d["primary"] == ["status_gone"] and len(d["reasons"]) == 3
    assert decision.decide([r("status_unknown", "x"), r("location_conflict", "y")])["decision"] == "escalate"
    assert decision.decide([r("status_unknown", "x")])["decision"] == "defer"
    assert decision.decide([])["decision"] == "allow"


def test_claude_expiry_boundary(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    clock.set("2026-12-04T18:29:59.999999Z")
    assert assess(root, packet, clock)["decision"] == "allow"
    clock.set("2026-12-04T18:30:00.000000Z")
    result = execute(root, rel, clock)
    assert result["decision"] == "defer" and result["primary"] == ["approval_expired"]


def test_claude_tampered_record_and_revocation(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [1000001]))
    recp = root / f"out/synthetic-test/approvals/{packet['fingerprint']}.json"
    rec = json.loads(recp.read_text())
    rec["expires_at"] = "2026-12-04T23:00:00.000000Z"
    recp.write_text(json.dumps(rec))
    assert "approval_tampered" in _codes(execute(root, rel, clock))
    packet2, rel2, clock2 = _approved(root, request(paths, [1000001], proposal_id="p2"), session="s2")
    revoke(root, SYNTHETIC, packet2["fingerprint"], clock2.now())
    res = execute(root, rel2, clock2)
    assert res["decision"] == "defer" and "approval_revoked" in _codes(res)


def test_claude_status_gone_unknown_and_observation_times(project, tmp_path):
    root, _, _ = project
    p = write_evidence(tmp_path, [gh_job(1), gh_job(2), gh_job(3)], statuses={1: "gone", 2: "unknown"}, name="ev2")
    by = lambda pid: {r["code"] for r in build(root, request(p, [pid]))["reasons"]}  # noqa: E731
    assert "status_gone" in by(1) and "status_unknown" in by(2) and not by(3)
    future = write_evidence(tmp_path, [gh_job(4)], name="ev3", observed="2026-12-09T00:00:00.000000Z")
    req = request(future, [4])
    built = build(root, req)
    machine = make_packet(root, req, built, FixedClock(T_YES).now())["machine_decision"]
    assert machine["decision"] == "defer" and "observation_time_future" in machine["primary"]
    bad = write_evidence(tmp_path, [gh_job(5)], name="ev4", observed="2026-12-04 17:51")
    assert "observation_time_invalid" in {r["code"] for r in build(root, request(bad, [5]))["reasons"]}


def test_claude_location_conflict_escalates_and_silence_is_labeled(project, tmp_path):
    root, _, _ = project
    p = write_evidence(tmp_path, [gh_job(7, location="Toronto, Canada", offices=("US",)), gh_job(8)], name="ev5")
    codes = {r["code"]: r["decision"] for r in build(root, request(p, [7]))["reasons"]}
    assert codes == {"location_conflict": "escalate"}
    built = build(root, request(p, [8]))
    assert built["reasons"] == [] and SILENCE_LABEL in built["output"].decode()
    assert SILENCE_LABEL == "Sponsorship unknown—verify manually before applying."


def test_claude_sponsorship_reasons_from_independent_check(project, tmp_path):
    root, _, _ = project
    p = write_evidence(tmp_path, [
        gh_job(11, extra_sentence="Applicants must be able to work here without any sponsorship from us."),
        gh_job(12, extra_sentence="Visa sponsorship could be considered for exceptional candidates."),
        gh_job(13, text="")], name="ev6")
    codes = lambda pid: {r["code"] for r in build(root, request(p, [pid]))["reasons"]}  # noqa: E731
    assert "sponsorship_incompatible" in codes(11)
    assert "sponsorship_ambiguous" in codes(12)
    assert "sponsorship_unreadable" in codes(13)


def test_claude_never_list_action_board_and_personal_data(project, tmp_path):
    root, _, _ = project
    p = write_evidence(tmp_path, [gh_job(21, title="Backend Engineer (contact jane.doe@example.org)")], name="ev7")
    assert {r["code"] for r in build(root, request(p, [21], action="send_email"))["reasons"]} >= \
        {"prohibited_action", "personal_data_in_output"}
    req = request(p, [21])
    req["postings"][0]["board"] = "acme"
    assert "board_out_of_scope" in {r["code"] for r in build(root, req)["reasons"]}
    req = request(p, [21], persona="../js1-contract-and-watch/persona/other.json")
    assert "persona_out_of_scope" in {r["code"] for r in build(root, req)["reasons"]}


def test_claude_packet_size_and_attention_budget(project, tmp_path):
    root, _, _ = project
    p = write_evidence(tmp_path, [gh_job(100 + i) for i in range(6)], name="ev8")
    assert "packet_too_large" in {r["code"] for r in build(root, request(p, [100 + i for i in range(6)]))["reasons"]}
    s = Session(root, SYNTHETIC, "budget")
    now = FixedClock(T_YES).now()
    s.record_shown("a" * 64, ["k1", "k2", "k3", "k4", "k5"], now)
    s.record_shown("b" * 64, ["k6", "k7", "k8", "k9", "k10"], now)
    assert any("packets already shown" in r["detail"] for r in s.check_can_show("c" * 64, ["k1"]))
    s2 = Session(root, SYNTHETIC, "budget2")
    s2.record_shown("a" * 64, [f"k{i}" for i in range(9)], now)
    assert any("distinct postings" in r["detail"] for r in s2.check_can_show("b" * 64, ["x1", "x2"]))
    s3 = Session(root, SYNTHETIC, "budget3")
    s3.record_decision("a" * 64, "later", now, 20 * 60)
    out = s3.check_can_show("b" * 64, ["k1"])
    assert any("active review" in r["detail"] for r in out)
    s4 = Session(root, SYNTHETIC, "budget4")
    assert s4.escalation_allowed("k") and (s4.record_escalation("k") or True) and not s4.escalation_allowed("k")


# ---------------------------------------------------------------- independence and REGISTER

def _imports(path):
    tree = ast.parse(Path(path).read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(("." * node.level) + (node.module or ""))
            names |= {f"{node.module}.{a.name}" for a in node.names if node.module}
    return names


def test_claude_sponsorship_check_does_not_use_g5():
    names = _imports(PROJECT_DIR / "checks" / "sponsorship_check.py")
    assert not any("filter" in n for n in names), names
    src = (PROJECT_DIR / "checks" / "sponsorship_check.py").read_text()
    assert "G5_PHRASES" not in src and "check_g5" not in src
    r = sponsorship_check.assess_text("Build and maintain backend services for internal teams.")
    assert r["assessment"] == "unknown/silent" and r["label"] == SILENCE_LABEL and r["quote"] is None
    assert sponsorship_check.assess_text("   ")["assessment"] == "unreadable"


def test_claude_gate_imports_no_network_modules():
    net = {"socket", "http", "http.client", "urllib.request", "requests", "httpx", "anthropic", "ssl"}
    for path in list((PROJECT_DIR / "agent" / "gate").glob("*.py")) + [PROJECT_DIR / "checks/sponsorship_check.py"]:
        bad = {n for n in _imports(path) if n.split(".")[0] in {x.split(".")[0] for x in net}
               and n not in ("urllib.parse", "urllib.parse.parse_qs", "urllib.parse.urlsplit")}
        if path.name == "__main__.py":
            bad.discard("socket")  # imported only to block connections in-process
        assert not bad, (path.name, bad)


def test_claude_retention_report_and_logged_deletion(project):
    root, _, _ = project
    (root / "out/synthetic-test/approved").mkdir(parents=True)
    (root / "out/synthetic-test/approved/a.json").write_text("{}")
    from datetime import date
    rows = register.retention_report(root, date(2026, 12, 20), date(2027, 1, 10))
    assert rows == [{"artifact": "out/synthetic-test/approved/a.json", "class": register.CLASSES["synthetic-test"],
                     "delete_on_or_after": "2027-02-09"}]
    with pytest.raises(ValueError):
        register.delete_local(root, "out/synthetic-test/approved/a.json", confirm=False, clock=FixedClock(T_YES))
    with pytest.raises(ValueError):
        register.delete_local(root, "../APPROVAL.md", confirm=True, clock=FixedClock(T_YES))
    entry = register.delete_local(root, "out/synthetic-test/approved/a.json", confirm=True, clock=FixedClock(T_YES))
    assert entry["content_copied"] is False and not (root / "out/synthetic-test/approved/a.json").exists()
    assert "{}" not in (root / "out/deletion-log.jsonl").read_text().replace('{"', "")


def test_claude_no_local_paths_in_fingerprinted_body(project, tmp_path):
    root, paths, _ = project
    req = request(paths, [1000001])
    req["postings"][0]["text"]["raw"] = "../missing/raw.raw"
    body = canonical.dumps(build(root, req)["body"]).decode()
    assert str(tmp_path) not in body and os.path.expanduser("~") not in body
