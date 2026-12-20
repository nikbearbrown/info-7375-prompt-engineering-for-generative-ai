"""Deliberate breaks ("mutations"): copy the code, break one rule, run the tests, expect failures.
A mutation that leaves every test passing means a rule is untested. Run: python3 -I scripts/mutations.py"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTATIONS = [
    ("M1 release skips fingerprint compare", "source_check/gate.py",
     'elif fingerprint(review_view(store, tid, now)) != d["fingerprint"]:', "elif False:"),
    ("M2 machine ids may decide", "source_check/gate.py", "if reviewer.strip().lower() in MACHINE_IDS:", "if False:"),
    ("M3 approvals never expire", "source_check/gate.py",
     'if now >= parse_utc(d["decided_at"]) + APPROVAL_TTL:', "if False:"),
    ("M4 no retry on broken output", "source_check/loop.py", "for attempt in (1, 2):", "for attempt in (1,):"),
    ("M5 consume is not atomic", "source_check/store.py",
     "fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)", "fd = os.open(p, os.O_CREAT | os.O_WRONLY)"),
    ("M6 source_quote not checked", "source_check/loop.py",
     'missing = [c["source_quote"] for c in claims if c["source_quote"] not in draft]', "missing = []"),
    ("M7 HOLD-rate fires at exactly half", "source_check/loop.py",
     "recent.count(checker.HOLD) * 2 > HOLD_WINDOW", "recent.count(checker.HOLD) * 2 >= HOLD_WINDOW"),
    ("M8 customer name shown to reviewer", "source_check/gate.py",
     'VISIBLE_TICKET_FIELDS = ("booking_date", "travel_date", "fare_type", "booking_changed")',
     'VISIBLE_TICKET_FIELDS = ("booking_date", "travel_date", "fare_type", "booking_changed", "customer_name")'),
    ("M9 send() skips authority", "source_check/store.py",
     "        if not ok:\n            raise PermissionError", "        if False:\n            raise PermissionError"),
    ("M10 booking date ignored (today picks version)", "source_check/checker.py",
     "ok, reason, policy = check_claim(claim, policies, booked)", "ok, reason, policy = check_claim(claim, policies, today)"),
    ("M11 no policy-changed-since-booking check", "source_check/checker.py",
     "elif now is not None and now is not policy", "elif False and now is not None and now is not policy"),
]

COPY = ("source_check", "tests", "data", "fixtures", "config")


def run_copy(mutation=None):
    with tempfile.TemporaryDirectory() as tmp:
        for d in COPY:
            shutil.copytree(ROOT / d, Path(tmp) / d)
        if mutation:
            _, rel, old, new = mutation
            f = Path(tmp) / rel
            src = f.read_text()
            assert old in src, (mutation[0], "pattern not found")
            f.write_text(src.replace(old, new, 1))
        r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                           cwd=tmp, capture_output=True, text=True)
        return r.returncode, (r.stderr.strip().splitlines() or ["?"])[-1]


code, last = run_copy()
print(f"BASELINE (no mutation): {last}")
if code != 0:
    sys.exit("baseline copy fails, so mutation results would mean nothing")
survivors = 0
for m in MUTATIONS:
    code, last = run_copy(m)
    caught = code != 0
    survivors += not caught
    print(f"{'CAUGHT  ' if caught else 'SURVIVED'} {m[0]}: {last}")
print(f"\n{len(MUTATIONS) - survivors}/{len(MUTATIONS)} mutations caught")
sys.exit(1 if survivors else 0)
