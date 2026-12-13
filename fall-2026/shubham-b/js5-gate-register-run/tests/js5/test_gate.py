"""APPROVAL.md v0.4 §6 tests T1-T10, as Shubham wrote them (expected results unchanged),
plus edge cases Claude added, marked ``(Claude)``. Offline: the conftest guards block
network and subprocesses; the live checker is exercised through an injected ``get``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from job_search_agent.js3.claims import justify
from job_search_agent.js3.corpus import load_inputs
from job_search_agent.js3.filter import load_filter, score
from job_search_agent.js5 import __main__ as cli
from job_search_agent.js5 import gate
from job_search_agent.providers import get_provider
from job_search_agent.resume import default_project_root

REPO = default_project_root()
NOW = datetime.now(UTC).replace(microsecond=0)


def claim(cid: str, label: str, quote: str | None = None) -> dict[str, Any]:
    return {
        "claim_id": cid,
        "label": label,
        "field": "$.content" if quote else None,
        "quote": quote,
    }


def posting(
    key: str = "greenhouse/stripe/1",
    *,
    title: str = "Software Engineer",
    c3: str = "supported",
    c4: str = "supported",
    c5: str = "insufficient",
    c5_quote: str | None = None,
) -> dict[str, Any]:
    claims = [
        claim("C1", "supported"),
        claim("C3", c3),
        claim("C4", c4),
        claim("C5", c5, c5_quote),
    ]
    return {
        "key": key,
        "title": title,
        "company": "Stripe",
        "url": "https://example.invalid/" + key,
        "location": "New York, NY",
        "work_arrangement": "UNKNOWN",
        "compensation": "UNKNOWN",
        "employment_type": "UNKNOWN",
        "claims": claims,
        "authorization": gate.authorization(claims),
        "source_board": key.rsplit("/", 1)[0],
    }


def proposal(
    postings: list[dict[str, Any]],
    *,
    fetched: datetime = NOW,
    incomplete: str | None = None,
    created: datetime = NOW,
) -> dict[str, Any]:
    content = {
        "proposal_id": f"P-{created.strftime('%Y%m%dT%H%M%SZ')}",
        "created_at_utc": gate.iso(created),
        "board_scope": list(gate.BOARDS),
        "fetch": {
            b: {
                "fetched_at_utc": gate.iso(fetched),
                "status": 200,
                "sha256": "0" * 64,
                "complete": b != incomplete,
            }
            for b in gate.BOARDS
        },
        "filter_version": "0.3",
        "posting_keys": [p["key"] for p in postings],
        "postings": postings,
    }
    return {
        "schema": "js5.proposal/1",
        "content": content,
        "fingerprint": gate.fingerprint(content),
        "ranking": {},
        "queue_not_reviewed": [],
        "gated": [],
    }


def verify(
    root: Path,
    prop: dict[str, Any],
    *,
    at: datetime = NOW,
    liveness: dict[str, str] | None = None,
    changed: dict[str, list[dict[str, str]]] | None = None,
) -> Path:
    """Writes a verification record the way the checker lays it out (§3.3)."""
    liveness = liveness or {}
    changed = changed or {}
    rows = [
        {
            "key": k,
            "liveness": liveness.get(k, "listed"),
            "changed_fields": changed.get(k, []),
        }
        for k in prop["content"]["posting_keys"]
    ]
    record = {
        "proposal_id": prop["content"]["proposal_id"],
        "proposal_fingerprint": prop["fingerprint"],
        "verified_at_utc": gate.iso(at),
        "postings": rows,
        "boards_complete": True,
        "outcome": "ok",
    }
    path: Path = (
        root
        / gate.DATA
        / "verifications"
        / prop["fingerprint"][:12]
        / (gate.iso(at).replace(":", "-") + ".json")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def save(root: Path, prop: dict[str, Any]) -> Path:
    return gate.save_proposal(root, prop)


def decisions(root: Path) -> list[dict[str, Any]]:
    return gate.read_jsonl(root / gate.DECISIONS)


@pytest.fixture
def at_terminal(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Pretends to be the owner at a terminal; the test sets what is typed."""
    typed: list[str] = []
    monkeypatch.setattr(cli, "_interactive", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt="": typed.pop(0))
    return typed


def approve_ok(root: Path, prop: dict[str, Any], typed: list[str]) -> None:
    path = save(root, prop)
    verify(root, prop)
    typed += [prop["fingerprint"][:8], "looks right"]
    assert cli.cmd_approve(root, path) == 0


# ---- T1-T10 (Shubham)


def test_t1_non_interactive_approval_is_refused_and_not_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "_interactive", lambda: False)
    prop = proposal([posting()])
    path = save(tmp_path, prop)
    verify(tmp_path, prop)
    assert cli.cmd_approve(tmp_path, path) == 3
    assert not [d for d in decisions(tmp_path) if d["decision"] == "APPROVE"]
    assert gate.status(tmp_path, prop, NOW)[0] == "NO_APPROVAL"


def test_t1_pytest_itself_is_not_an_interactive_terminal() -> None:
    """(Claude) Under pytest, like in Claude Code's shell, stdin is not a terminal."""
    assert cli._interactive() is False


def test_t2_wrong_fingerprint_prefix_records_no_approval(
    tmp_path: Path, at_terminal: list[str]
) -> None:
    prop = proposal([posting()])
    path = save(tmp_path, prop)
    verify(tmp_path, prop)
    at_terminal.append("deadbeef")
    assert cli.cmd_approve(tmp_path, path) == 4
    assert not [d for d in decisions(tmp_path) if d["decision"] == "APPROVE"]


def test_t2_control_right_prefix_records_one_approval(
    tmp_path: Path, at_terminal: list[str]
) -> None:
    """(Claude) The positive control for T2: the same path with the right prefix."""
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    (rec,) = [d for d in decisions(tmp_path) if d["decision"] == "APPROVE"]
    assert rec["actor"] == "human" and rec["approver"] == gate.OWNER
    assert rec["proposal_fingerprint"] == prop["fingerprint"]
    assert gate.status(tmp_path, prop, NOW)[0] == "VALID"


def test_t3_stale_posting_refused_when_confirmed_unavailable(tmp_path: Path) -> None:
    prop = proposal([posting("ashby/ramp/x"), posting("greenhouse/stripe/2")])
    verify(tmp_path, prop, liveness={"ashby/ramp/x": "missing"})
    got = gate.blockers(tmp_path, prop, NOW)
    assert ("REFUSE", got[0][1]) == got[0] and "ashby/ramp/x" in got[0][1]


def test_t3_unknown_liveness_defers(tmp_path: Path) -> None:
    prop = proposal([posting("ashby/ramp/x")])
    verify(tmp_path, prop, liveness={"ashby/ramp/x": "unknown"})
    assert [o for o, _ in gate.blockers(tmp_path, prop, NOW)] == ["DEFER"]


def test_t4_incomplete_board_defers(tmp_path: Path) -> None:
    prop = proposal([posting()], incomplete="ashby/linear")
    verify(tmp_path, prop)
    got = gate.blockers(tmp_path, prop, NOW)
    assert got and all(o == "DEFER" for o, _ in got)
    assert "ashby/linear" in got[0][1]


def test_t5_sponsorship_silence_is_unknown_disclosed_and_eligible() -> None:
    p = posting(c5="insufficient")
    assert p["authorization"]["status"] == "UNKNOWN"
    assert gate.gate_outcome(p)[0] == "ELIGIBLE"
    page = gate.render(proposal([p]))
    assert "Sponsorship (C5): **UNKNOWN** — not verified eligibility" in page


def test_t6_explicit_no_sponsorship_refuses() -> None:
    p = posting(c5="contradicted", c5_quote="We do not sponsor visas")
    assert gate.gate_outcome(p)[0] == "REFUSE"


def test_t7_conflicting_sponsorship_escalates() -> None:
    p = posting(
        c5="insufficient", c5_quote="cannot sponsor | visa sponsorship is available"
    )
    assert p["authorization"]["status"] == "CONFLICTING"
    assert gate.gate_outcome(p)[0] == "ESCALATE"


def test_t8_c4_contradiction_alone_does_not_refuse() -> None:
    p = posting(c4="contradicted")
    assert gate.gate_outcome(p)[0] == "ELIGIBLE"
    assert "C4: **contradicted**" in gate.render(proposal([p]))


def test_t9_material_change_new_fingerprint_old_approval_invalid(
    tmp_path: Path, at_terminal: list[str]
) -> None:
    prop = proposal([posting(title="Software Engineer")])
    approve_ok(tmp_path, prop, at_terminal)
    # The checker re-fetches and finds a new title: the approval stops counting.
    verify(
        tmp_path,
        prop,
        at=NOW + timedelta(minutes=5),
        changed={prop["content"]["posting_keys"][0]: [{"field": "title"}]},
    )
    state, why = gate.status(tmp_path, prop, NOW + timedelta(minutes=6))
    assert state == "INVALIDATED" and "title" in why[0]
    # Regenerated with the new title: a new fingerprint, no approval of its own.
    changed = proposal([posting(title="Senior Software Engineer")])
    assert changed["fingerprint"] != prop["fingerprint"]
    assert gate.status(tmp_path, changed, NOW)[0] == "NO_APPROVAL"


def test_t9_edited_file_is_stale(tmp_path: Path, at_terminal: list[str]) -> None:
    """(Claude) An approved proposal edited in place no longer matches its print."""
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    prop["content"]["postings"][0]["compensation"] = "$1"
    assert gate.status(tmp_path, prop, NOW)[0] == "STALE"


def test_t10_reverification_keeps_fingerprint(
    tmp_path: Path, at_terminal: list[str]
) -> None:
    prop = proposal([posting()])
    fp = prop["fingerprint"]
    approve_ok(tmp_path, prop, at_terminal)
    later = verify(tmp_path, prop, at=NOW + timedelta(minutes=30))
    assert gate.fingerprint(prop["content"]) == fp
    found = gate.latest_verification(tmp_path, fp)
    assert found is not None and found[0] == later
    assert gate.status(tmp_path, prop, NOW + timedelta(minutes=31))[0] == "VALID"


# ---- more of §1-§3 (Claude)


def test_approval_expires_after_24_hours(
    tmp_path: Path, at_terminal: list[str]
) -> None:
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    assert (
        gate.status(tmp_path, prop, NOW + timedelta(hours=24, minutes=1))[0]
        == "EXPIRED"
    )


def test_fetch_older_than_2h_defers(tmp_path: Path) -> None:
    prop = proposal([posting()], fetched=NOW - timedelta(hours=2, minutes=1))
    verify(tmp_path, prop)
    assert {o for o, _ in gate.blockers(tmp_path, prop, NOW)} == {"DEFER"}


def test_verification_older_than_1h_defers(tmp_path: Path) -> None:
    prop = proposal([posting()])
    verify(tmp_path, prop, at=NOW - timedelta(hours=1, minutes=1))
    assert [o for o, _ in gate.blockers(tmp_path, prop, NOW)] == ["DEFER"]


def test_no_verification_defers(tmp_path: Path) -> None:
    assert [o for o, _ in gate.blockers(tmp_path, proposal([posting()]), NOW)] == [
        "DEFER"
    ]


def test_more_than_10_postings_refused(tmp_path: Path) -> None:
    prop = proposal([posting(f"greenhouse/stripe/{i}") for i in range(11)])
    verify(tmp_path, prop)
    assert "REFUSE" in {o for o, _ in gate.blockers(tmp_path, prop, NOW)}


def test_newer_proposal_supersedes(tmp_path: Path, at_terminal: list[str]) -> None:
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    save(tmp_path, proposal([posting()], created=NOW + timedelta(minutes=1)))
    assert gate.status(tmp_path, prop, NOW + timedelta(minutes=2))[0] == "SUPERSEDED"


def test_revoke_ends_approval(tmp_path: Path, at_terminal: list[str]) -> None:
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    path = tmp_path / gate.DATA / "proposals" / f"{prop['content']['proposal_id']}.json"
    assert cli.cmd_decide(tmp_path, path, "revoke", "changed my mind", None) == 0
    assert gate.status(tmp_path, prop, NOW)[0] == "REVOKED"


def test_decision_log_is_hash_chained(tmp_path: Path, at_terminal: list[str]) -> None:
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    lines = (tmp_path / gate.DECISIONS).read_bytes().splitlines()
    assert json.loads(lines[0])["prev_record_sha256"] == hashlib.sha256(b"").hexdigest()


def test_owner_records_carry_no_os_login(
    tmp_path: Path, at_terminal: list[str]
) -> None:
    """(Claude) REGISTER.md §1: APPROVE and decide records keep tty, never login."""
    prop = proposal([posting()])
    approve_ok(tmp_path, prop, at_terminal)
    path = tmp_path / gate.DATA / "proposals" / f"{prop['content']['proposal_id']}.json"
    assert cli.cmd_decide(tmp_path, path, "revoke", "changed my mind", None) == 0
    owner = [d for d in decisions(tmp_path) if d["actor"] == "human"]
    assert len(owner) == 2
    assert all(set(d["terminal"]) == {"tty"} for d in owner)
    assert "login" not in (tmp_path / gate.DECISIONS).read_text()


# ---- the real C5 rules (Claude)


def _scored(content: str) -> Any:
    body = json.dumps(
        {
            "jobs": [
                {
                    "id": 1,
                    "title": "Software Engineer, Backend",
                    "location": {"name": "New York, NY"},
                    "content": content,
                    "absolute_url": "https://example.invalid/1",
                    "updated_at": "2026-12-01T00:00:00Z",
                }
            ],
            "meta": {"total": 1},
        }
    ).encode()
    (p,) = get_provider("greenhouse").parse(body).postings
    return score(
        p,
        "greenhouse/stripe/1",
        "greenhouse/stripe",
        load_filter(REPO / "FILTER.md"),
        load_inputs(REPO),
    )


FILLER = (
    "<p>" + "You will build backend services in Python and TypeScript. " * 6 + "</p>"
)


def test_real_c5_rule_explicit_no_refuses() -> None:
    s = _scored(FILLER + "<p>We are unable to sponsor visas for this role.</p>")
    claims = [
        {"claim_id": c.claim_id, "label": c.label, "quote": c.quote, "field": c.field}
        for c in justify(s).claims
    ]
    assert gate.authorization(claims)["status"] == "NO_SPONSORSHIP_STATED"


def test_real_c5_rule_silence_is_unknown() -> None:
    s = _scored(FILLER)
    claims = [
        {"claim_id": c.claim_id, "label": c.label, "quote": c.quote, "field": c.field}
        for c in justify(s).claims
    ]
    assert gate.authorization(claims)["status"] == "UNKNOWN"


# ---- the independent checker (Claude)


def _checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "liveness", REPO / "scripts/js3_liveness.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_checker_imports_nothing_from_the_agent() -> None:
    lines = (REPO / "scripts/js3_liveness.py").read_text(encoding="utf-8").splitlines()
    imports = [x.strip() for x in lines if x.strip().startswith(("import ", "from "))]
    assert imports and not [x for x in imports if "job_search_agent" in x]


def test_checker_finds_a_missing_posting_and_recomputes_the_fingerprint() -> None:
    live = _checker()
    p = posting("ashby/ramp/gone")
    prop = proposal([p, posting("greenhouse/stripe/7")])

    def get(url: str) -> tuple[int | None, bytes | None]:
        if "ashby" in url:
            return 200, json.dumps({"jobs": [{"id": "other", "title": "x"}]}).encode()
        jobs = [
            {
                "id": 7,
                "title": "Software Engineer",
                "location": {"name": "New York, NY"},
            }
        ]
        return 200, json.dumps({"jobs": jobs}).encode()

    rec = live.check_proposal(prop, get, gate.iso(NOW))
    assert rec["fingerprint_recomputed"] == prop["fingerprint"]
    by_key = {r["key"]: r for r in rec["postings"]}
    assert by_key["ashby/ramp/gone"]["liveness"] == "missing"
    assert by_key["greenhouse/stripe/7"] == {
        "key": "greenhouse/stripe/7",
        "liveness": "listed",
        "changed_fields": [],
    }
    assert rec["outcome"] == "contradicted"


def test_checker_reports_a_failed_board_as_incomplete() -> None:
    live = _checker()
    prop = proposal([posting("greenhouse/stripe/7")])
    rec = live.check_proposal(prop, lambda url: (None, None), gate.iso(NOW))
    assert rec["outcome"] == "incomplete" and not rec["boards_complete"]


def test_eval_set_matches_approval_md() -> None:
    """(Claude) data/js5/eval_set.json keys and predictions match APPROVAL.md §5."""
    spec = (REPO / "APPROVAL.md").read_text(encoding="utf-8")
    cases = json.loads((REPO / "data/js5/eval_set.json").read_text(encoding="utf-8"))[
        "cases"
    ]
    assert len(cases) == 5
    for c in cases:
        section = spec.split(f"### {c['section'].lstrip('§')}", 1)[1].split(
            "\n### ", 1
        )[0]
        assert c["key"] in section
        assert f"**{c['predicted_agent']}**" in section
