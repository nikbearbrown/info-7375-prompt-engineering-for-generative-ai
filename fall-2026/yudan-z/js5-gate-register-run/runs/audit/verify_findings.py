"""Tests of the reviewer's testable findings, on COPIES in a temp folder (the real runs/approvals is not touched).
python runs/audit/verify_findings.py  (from the project root)"""
import copy, datetime as dt, json, os, re, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
from agent import gate as G
REAL = G.ROOT
tmp = tempfile.mkdtemp()
for d in ("config", "filter"):
    shutil.copytree(os.path.join(REAL, d), os.path.join(tmp, d))
RUN = "day3-live-20261213"
os.makedirs(os.path.join(tmp, "runs", RUN))
for f in ("worker-A.json", "worker-B.json", "proposal.json"):
    shutil.copy(os.path.join(REAL, "runs", RUN, f), os.path.join(tmp, "runs", RUN, f))
G.ROOT = tmp
P = os.path.join(tmp, "runs", RUN, "proposal.json")
prop = json.load(open(P, encoding="utf-8"))
T = dt.datetime(2026, 12, 13, 21, 30, tzinfo=dt.timezone.utc)
ok = lambda u, t: (200, b"different body")
dead0 = lambda u, t: (404, b"") if u.endswith("/8214783") else (200, b"{}")   # item 1 died after approval
# every check below uses a FAKE fetcher: after the fix for #2 an approval forces a recheck, and this script
# must not touch the network (the first post-fix run did; see FRICTIONAL)
out = []
def say(k, v): out.append(f"{k}: {v}"); print(out[-1])

# #1 anyone can type --as yudan
path, rec = G.decide(P, "yudan", "approve", prop["fingerprint"][:12], note="typed by Claude's process in a temp copy", now=T)
say("#1 decide --as yudan from Claude's own process", f"recorded ({rec['decision']} by {rec['by']}); check -> {G.check(P, now=T, write=False, fetcher=ok)['verdict']}")
# #2 relabel liveness of a greenhouse item after approval
q = json.load(open(P, encoding="utf-8")); q["items"][0]["liveness"] = {"kind": "listing-only", "status": None, "at": None, "url": None}
P2 = P.replace("proposal.json", "proposal-relabelled.json"); json.dump(q, open(P2, "w", encoding="utf-8"))
say("#2 fingerprint after relabelling liveness", "unchanged" if G.fingerprint(q) == prop["fingerprint"] else "changed")
say("#2 check without --recheck on the relabelled file, item 1 dead on the board", G.check(P2, now=T, write=False, fetcher=dead0)["verdict"])
# #3 recheck with a 200 and a different body
say("#3 check --recheck when every lookup returns 200 with a different body", G.check(P, recheck=True, fetcher=ok, now=T, write=False)["verdict"])
# #4 change a claim label
q = json.load(open(P, encoding="utf-8")); q["items"][0]["claims"][-1]["label"] = "contradicted"
say("#4 fingerprint after changing a claim label", "unchanged" if G.fingerprint(q) == prop["fingerprint"] else "changed")
# #9 a second, untouched proposal in a run that already has a decision
P3 = P.replace("proposal.json", "proposal-second.json")
q = json.load(open(P, encoding="utf-8")); q["items"] = q["items"][:9]; q["fingerprint"] = G.fingerprint(q); json.dump(q, open(P3, "w", encoding="utf-8"))
r = G.check(P3, now=T, write=False, fetcher=ok); say("#9 untouched second proposal, no decision on it", f"{r['verdict']} {r['reasons']}")
# #10 revoke by 12-char prefix
json.dump([prop["fingerprint"][:12]], open(os.path.join(tmp, "runs", "approvals", "revoked.json"), "w"))
say("#10 revoked.json holds the 12-char prefix", G.check(P, now=T, write=False, fetcher=ok)["verdict"])
# #22 regex
for s in ("on Optional Practical Training", "H-1B visa", "OPT-in to emails", "opt for", "on OPT"):
    say(f"#22 AUTH_WORDS on '{s}'", bool(G.AUTH_WORDS.search(s)))
G.ROOT = REAL
# #6 lookups across all of today's commands
p = json.load(open(os.path.join(REAL, "runs", RUN, "proposal.json"), encoding="utf-8"))
fc = json.load(open(os.path.join(REAL, "runs", RUN, "gate-check-proposal-from-memory-2026-12-13T204949Z.json"), encoding="utf-8"))
ev = json.load(open(os.path.join(REAL, "runs", "eval", "eval-result.json"), encoding="utf-8"))
ct = json.load(open(os.path.join(REAL, "runs", RUN, "commit-trace.json"), encoding="utf-8"))
js4 = sum(1 for e in ct if e.get("event") == "lookup")
n = p["lookups_used"] + sum(1 for x in fc["rechecks"] if x["kind"] == "lookup") + ev["lookups"] + js4
say("#6 lookups on 2026-12-13", f"JS4 commit step {js4} + propose {p['lookups_used']} + failure recheck {sum(1 for x in fc['rechecks'] if x['kind']=='lookup')} + eval {ev['lookups']} = {n}")
# #16 skipped not by filter v4
k = [x for x, r in p["skipped"].items() if not any(s.startswith("filter v4 rejected") for s in r)]
say("#16 skipped postings whose reasons do not include 'filter v4 rejected'", f"{len(k)}: {[(x, p['skipped'][x]) for x in k]}")
shutil.rmtree(tmp, ignore_errors=True)
open(os.path.join(REAL, "runs", "audit", "verify.txt"), "w", encoding="utf-8").write(f"ran {G.utc()}\n" + "\n".join(out) + "\n")
