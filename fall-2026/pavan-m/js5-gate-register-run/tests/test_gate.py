
from agent.gate import fingerprint, check_approval

P = {"scope": ["ashby:openai", "greenhouse:gleanwork", "lever:palantir"],
     "run_id": "2026-12-12T172524", "expiry": "2026-12-13T17:25:24-05:00",
     "postings": [
        {"board": "ashby:openai", "id": "b", "title": "SWE", "location": "San Francisco", "decision_score": 9},
        {"board": "greenhouse:gleanwork", "id": "a", "title": "SWE", "location": "Mountain View, CA", "decision_score": 8}]}
NOW = "2026-12-13T10:00:00-05:00"
NEWEST = {("ashby:openai", "b"), ("greenhouse:gleanwork", "a")}


def record(**over):
    r = {"fingerprint": fingerprint(P), "approver": "Pavan Jayant Majji", "approved_at": "2026-12-13T09:00:00-05:00",
         "expiry": P["expiry"], "verdict": "APPROVED", "memory_version": 5}
    r.update(over)
    return r


def check(rec, **kw):
    args = dict(now=NOW, memory_version_now=5, liveness_verified=True, newest_ids=NEWEST)
    args.update(kw)
    return check_approval(P, rec, **args)


def with_postings(postings):
    return {**P, "postings": postings}


# ---------- Fingerprint ----------

def test_fingerprint_ignores_input_order():
    flipped = with_postings(list(reversed(P["postings"])))
    assert fingerprint(P) == fingerprint(flipped)


def test_removing_one_posting_changes_fingerprint():
    smaller = with_postings(P["postings"][:1])
    assert fingerprint(P) != fingerprint(smaller)


def test_changing_expiry_changes_fingerprint():
    later = {**P, "expiry": "2026-12-20T17:25:24-05:00"}
    assert fingerprint(P) != fingerprint(later)


def test_changing_a_title_changes_fingerprint():
    edited = with_postings([{**P["postings"][0], "title": "Senior SWE"}, P["postings"][1]])
    assert fingerprint(P) != fingerprint(edited)


# ---------- Approval predicate ----------

def test_valid_record_is_approved():
    assert check(record())["verdict"] == "APPROVED"


def test_no_record_is_not_approved():
    r = check(None)
    assert r["verdict"] == "NOT_YET"


def test_old_yes_does_not_ride_on_changed_proposal():
    old = record(fingerprint="0" * 64)
    r = check(old)
    assert r["verdict"] != "APPROVED"
    assert "fingerprint" in " ".join(r["reasons"]).lower()


def test_expired_approval_does_not_count():
    r = check(record(), now="2026-12-14T09:00:00-05:00")
    assert r["verdict"] != "APPROVED"
    assert "expired" in " ".join(r["reasons"]).lower()


def test_unverified_liveness_is_not_yet():
    r = check(record(), liveness_verified=False)
    assert r["verdict"] == "NOT_YET"


def test_new_memory_version_voids_approval():
    r = check(record(), memory_version_now=6)
    assert r["verdict"] != "APPROVED"


def test_posting_absent_from_newest_response_voids_approval():
    r = check(record(), newest_ids={("ashby:openai", "b")})
    assert r["verdict"] != "APPROVED"


def test_agent_or_claude_cannot_approve():
    for who in ("agent", "Claude", "Claude Code"):
        r = check(record(approver=who))
        assert r["verdict"] != "APPROVED"


def test_recorded_no_stays_no():
    assert check(record(verdict="NO"))["verdict"] == "NO"


def test_someone_else_is_not_approval():
    assert check(record(verdict="SOMEONE_ELSE"))["verdict"] == "SOMEONE_ELSE"
