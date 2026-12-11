"""Reproduce review findings F1, F2, F8(b) offline, on SYNTHETIC data in a temp folder. Writes nothing in this folder.
Run from the JS5 folder:  python3 evidence/review/repro_findings.py
Written by Claude 2026-12-11 so Arundhati can see each defect before deciding genuine / false positive.
2026-12-11 later: the fake live check now also returns the board's text (as jsagent5/live.py does), so the script
still reproduces F1 on the pre-fix gate (commit 0c81c582) and shows the fix after it. The approval below goes to a temporary log, like the unit tests; it is not a decision in approvals/approvals.jsonl.
"""
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from jsagent5 import gate  # noqa: E402

NOW = datetime.now(timezone.utc).replace(microsecond=0)
LOG = Path(tempfile.mkdtemp()) / "approvals.jsonl"
def LIVE(text):  # the board still lists the posting and returns this text (G7 compares it, after the fix)
    return lambda pid: {"posting": pid, "check": "C-LIVE", "verdict": "pass", "detail": "fake 200 (still listed)", "text": text}


def build(url="https://stripe.com/jobs/search?gh_jid=1"):
    return {"scope": {"boards": ["stripe"], "board_status": {}, "snapshot_date": "SYNTHETIC", "seeded": True,
                      "filter_version": "v1.1", "persona": "persona/rohan-desai.resume.example.json"},
            "items": [{"id": "stripe:1", "title": "Software Engineer", "location": "New York, NY", "url": url,
                       "filter_reason": "kept", "rank": 3, "topics": [], "evidence": []}],
            "skipped": [], "counts": {"evaluated": 1, "kept": 1, "skipped": 0, "skip_reasons": {}}}


print("F1 — text changes on the board after my yes, posting stays live")
text_when_approved = "Build Java services. Pay: $120,000 - $150,000."
p = gate.make_proposal(build(), {"stripe:1": text_when_approved}, NOW)
gate.record_decision(p, "approve", gate.OWNER, p["fingerprint"][:8], NOW, LOG)
text_on_board_now = "Requires 8+ years and an active security clearance. Pay: $120,000 - $150,000."
print(f"  approved text sha: {p['items'][0]['text_sha256'][:12]}   board text now sha: "
      f"{gate._sha(text_on_board_now)[:12]}  (different)")
r = gate.authorize(p, LOG, NOW + timedelta(hours=1), LIVE(text_on_board_now))
print(f"  act -> {r['status'].upper()}  open={r['open']}  {r['reasons']}")
print("  => " + ("REPRODUCED: the old yes released a posting whose text changed" if r["status"] == "allowed" else "not reproduced"))

print("\nF2 — the URL released is not the URL C-LIVE checked")
look_alike = "https://stripe-careers.example.test/jobs/1"
p2 = gate.make_proposal(build(url=look_alike), {"stripe:1": text_when_approved}, NOW)
gate.record_decision(p2, "approve", gate.OWNER, p2["fingerprint"][:8], NOW, LOG)
r2 = gate.authorize(p2, LOG, NOW, LIVE(text_when_approved))
print(f"  C-LIVE would GET: https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1   released: {r2['open']}  {r2['reasons']}")
print("  => " + ("REPRODUCED: an unofficial host was released" if look_alike in r2["open"] else "not reproduced"))

print("\nF8(b) — 'opt in' read as work-authorization language")
d, why = gate.triage({}, "You can opt in to our newsletter. Pay: $100,000 - $120,000.")
print(f"  triage -> {d}: {why}")
print("  => " + ("REPRODUCED: escalated for 'opt in'" if d == "escalate" else "not reproduced"))
