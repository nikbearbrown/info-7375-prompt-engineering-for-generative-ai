"""Test the reviewer's findings on a TEMPORARY copy (offline, fake fetchers, fake passphrase). Writes nothing in the
real project except this script's output file.   python runs/audit-final/verify_findings.py > runs/audit-final/verify-<when>.txt"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))
from agent import final as FN  # noqa: E402
from agent.policy import Refused  # noqa: E402
import test_final as T  # noqa: E402

T0 = T.T0
out = []


def say(n, real, detail):
    out.append(f"finding {n}: {'REAL' if real else 'not reproduced'} — {detail}")


class Box(T.Root):
    def runTest(self):
        pass


def box():
    b = Box()
    b.setUp()
    return b


def live_fetcher(boards):
    """Fake network: serves fixture JSON at the real board URLs, 200 for lookups."""
    def f(url, timeout):
        for name, body in boards.items():
            if f"/boards/{name}/jobs" in url:
                return (200, json.dumps(body).encode()) if body is not None else (500, b"")
        return (200, b"{}")
    return f


def live_run(b, name, a, bb, rules="v5"):
    return FN.run(name, fetcher=live_fetcher({"fixture-a": T.gh_board(a) if a is not None else None,
                                             "fixture-b": T.gh_board(bb) if bb is not None else None}), now=T0, rules=rules)


# 1: forged approval with the published passphrase_id
b = box()
p1 = live_run(b, "f1", [T.good(1)], [T.good(2)])["proposal"]
b.secret()
pid = FN.rjson(FN.secret_path())["hash"][:12]
fp = FN.rjson(p1)["fingerprint"]
os.makedirs(FN.path("runs", "approvals"), exist_ok=True)
FN.wjson(FN.path("runs", "approvals", f"f1-{fp[:12]}-forged.json"),
         {"run": "f1", "fingerprint": fp, "decision": "approve", "by": "yudan", "at": FN.utc(T0), "note": "forged",
          "passphrase_id": pid, "rejected_items": []})
r = FN.check(p1, now=T0, write=False, fetcher=lambda u, t: (200, b"{}"))
say(1, r["verdict"] == "APPROVED", f"hand-written record, no passphrase typed -> {r['verdict']}")
b.tearDown()

# 2: set-passphrase replaces the secret without the old passphrase
b = box()
b.secret()
try:
    FN.set_passphrase("yudan", ask=lambda prompt="": "someone else's phrase", interactive=True)
    say(2, True, "second set-passphrase succeeded without the old passphrase")
except Refused as e:
    say(2, False, str(e))
b.tearDown()

# 3: APPROVED reachable? (a live-mode run with a real approval)
b = box()
p3 = live_run(b, "f3", [T.good(1)], [T.good(2)])["proposal"]
b.secret()
b.decide(p3, decision="approve")
r = FN.check(p3, now=T0, write=True, fetcher=lambda u, t: (200, b"{}"))
has_test = "test_f3_approved_path_live_mode" in open(os.path.join(HERE, "tests", "test_final.py"), encoding="utf-8").read()
say(3, not has_test, f"a test reaching APPROVED exists: {has_test}; on a live-mode run it gives {r['verdict']}, "
             f"shortlist written: {os.path.exists(os.path.join(os.path.dirname(p3), 'approved-shortlist.md'))}")
b.tearDown()

# 9: live run with --rules v4 brings back a rejected item and can be approved
b = box()
p9 = live_run(b, "f9a", [T.good(1), T.good(2)], [])["proposal"]
b.secret()
key = FN.rjson(p9)["items"][0]["key"]
b.decide(p9, reject_items=[1])
p9b = live_run(b, "f9b", [T.good(1), T.good(2)], [], rules="v4")["proposal"]
back = key in [it["key"] for it in FN.rjson(p9b)["items"]]
b.decide(p9b, decision="approve")
r = FN.check(p9b, now=T0, write=False, fetcher=lambda u, t: (200, b"{}"))
say(9, back and r["verdict"] == "APPROVED", f"rejected item back under v4: {back}; approve -> {r['verdict']}")
b.tearDown()

# 10: a board returning 500 -> not partial, approvable
b = box()
p10 = live_run(b, "f10", [T.good(1)], None)["proposal"]
d = FN.rjson(p10)
b.secret()
b.decide(p10, decision="approve")
r = FN.check(p10, now=T0, write=False, fetcher=lambda u, t: (200, b"{}"))
say(10, not d["scope"]["partial"] and r["verdict"] == "APPROVED",
    f"boards read {d['scope']['boards']}, partial={d['scope']['partial']}, approve -> {r['verdict']}")
b.tearDown()

# 12: lookup budget exhausted -> candidates counted as skipped, exit 'finished'
b = box()
b.boards([T.good(i) for i in range(1, 9)], [])
o = FN.run("f12", fixture=b.fx, now=T0, limits={"max_lookups": 4})
d = FN.rjson(o["proposal"])
n = sum(1 for v in d["skipped"].values() if "not-checked" in " ".join(v))
say(12, n > 0, f"{n} unchecked candidates recorded as skipped; exit {o['exit']}")
b.tearDown()

# 18: --reject-items accepted with defer/escalate
b = box()
b.boards([T.good(1), T.good(2)], [])
p18 = FN.run("f18", fixture=b.fx, now=T0)["proposal"]
b.secret()
try:
    b.decide(p18, decision="escalate", reject_items=[1])
    say(18, True, "escalate with --reject-items accepted and remembered as a rejection")
except Refused as e:
    say(18, False, str(e))
b.tearDown()

print(f"verify run {FN.utc(dt.datetime.now(dt.timezone.utc))} (offline, temporary copies)")
print("\n".join(out))
