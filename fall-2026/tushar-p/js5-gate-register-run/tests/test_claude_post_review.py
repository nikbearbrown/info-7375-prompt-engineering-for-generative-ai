"""Post-freeze, after review REVIEW-2026-12-09 (F05). Written by Claude Code on 2026-12-09.

Tests for gate code paths the review found unexercised: packet_tampered, approval_mismatch,
url_out_of_scope, and expiry checked on the execute path (not only assess). No gate code was
changed to add them. All evidence is SYNTHETIC (tests/js5_support.py) and every approval is a
synthetic-test event on a fixed clock, inside a temporary project copy.
"""

import json

import pytest

from agent.gate import SYNTHETIC, approved_dir
from agent.gate.approval import confirmation_for, execute, synthetic_decide
from agent.gate.clock import FixedClock
from agent.gate.proposal import build, make_packet
from agent.gate.approval import save_packet

from js5_support import T_YES, gh_job, make_project, request, write_evidence


def _codes(result):
    return {r["code"] for r in result["reasons"]}


@pytest.fixture
def project(tmp_path):
    root = make_project(tmp_path)
    paths = write_evidence(tmp_path, [gh_job(2000001), gh_job(2000002, title="Software Engineer, Ledger")])
    return root, paths, tmp_path


def _approved(root, req, at=T_YES, session="s1"):
    clock = FixedClock(at)
    packet = make_packet(root, req, build(root, req), clock.now())
    rel = save_packet(root, packet)
    assert packet["machine_decision"]["decision"] == "allow", packet["machine_decision"]
    assert synthetic_decide(root, packet, confirmation_for(packet["fingerprint"]), clock, session)["decision"] == "approve"
    return packet, rel, clock


def _rewrite(root, rel, change):
    path = root / rel
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- packet_tampered

def test_claude_post_review_edited_packet_body_is_tampered(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [2000001]))

    def edit(data):  # change a shown fact but keep the approved fingerprint
        data["body"]["postings"][0]["title"] = "Staff Engineer, Edited After Approval"
    _rewrite(root, rel, edit)
    result = execute(root, rel, clock)
    assert result["decision"] == "refuse" and "packet_tampered" in _codes(result)
    assert result["written"] is None and not (root / packet["body"]["destination"]).exists()


def test_claude_post_review_edited_packet_request_is_tampered(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [2000001]))
    other = f"{approved_dir(SYNTHETIC)}/somewhere-else.json"

    def edit(data):  # point the request at another destination; the body still says the old one
        data["request"]["destination"] = other
    _rewrite(root, rel, edit)
    result = execute(root, rel, clock)
    assert result["decision"] == "refuse" and "packet_tampered" in _codes(result)
    assert not (root / other).exists() and not (root / packet["body"]["destination"]).exists()


# ---------------------------------------------------------------- approval_mismatch

@pytest.mark.parametrize("field,value", [("proposal_id", "another-proposal"), ("revision", 2), ("run_id", "run-other")])
def test_claude_post_review_record_for_another_proposal_is_a_mismatch(project, field, value):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [2000001]))
    record = root / f"out/synthetic-test/approvals/{packet['fingerprint']}.json"
    data = json.loads(record.read_text(encoding="utf-8"))
    data[field] = value
    record.write_text(json.dumps(data), encoding="utf-8")
    result = execute(root, rel, clock)
    assert result["decision"] == "refuse" and "approval_mismatch" in _codes(result)
    assert result["written"] is None and not (root / packet["body"]["destination"]).exists()


# ---------------------------------------------------------------- url_out_of_scope

@pytest.mark.parametrize("url", ["https://evil.example/jobs/search?gh_jid=2000003",
                                 "http://stripe.com/jobs/search?gh_jid=2000003",
                                 "https://jobs.ashbyhq.com/stripe/2000003"])
def test_claude_post_review_posting_url_outside_the_allow_list_refuses(project, tmp_path, url):
    root, _, _ = project
    job = gh_job(2000003)
    job["absolute_url"] = url
    p = write_evidence(tmp_path, [job], name="ev-url")
    req = request(p, [2000003])
    built = build(root, req)
    reasons = {r["code"]: r["decision"] for r in built["reasons"]}
    assert reasons.get("url_out_of_scope") == "refuse", built["reasons"]
    machine = make_packet(root, req, built, FixedClock(T_YES).now())["machine_decision"]
    assert machine["decision"] == "refuse" and "url_out_of_scope" in machine["primary"]


# ---------------------------------------------------------------- expiry on the execute path

def test_claude_post_review_execute_just_before_expiry_writes(project):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [2000001]))
    clock.set("2026-12-04T18:29:59.999999Z")
    result = execute(root, rel, clock)
    assert result["decision"] == "allow" and result["written"] == packet["body"]["destination"]
    assert (root / packet["body"]["destination"]).read_bytes() == build(root, packet["request"])["output"]


@pytest.mark.parametrize("at", ["2026-12-04T18:30:00.000000Z", "2026-12-04T18:30:00.000001Z", "2026-12-05T00:00:00.000000Z"])
def test_claude_post_review_execute_at_or_after_expiry_defers_and_writes_nothing(project, at):
    root, paths, _ = project
    packet, rel, clock = _approved(root, request(paths, [2000001]))
    clock.set(at)
    result = execute(root, rel, clock)
    assert result["decision"] == "defer" and result["primary"] == ["approval_expired"]
    assert result["written"] is None and not (root / packet["body"]["destination"]).exists()
    assert not (root / f"out/synthetic-test/claims/{packet['fingerprint']}.json").exists()
