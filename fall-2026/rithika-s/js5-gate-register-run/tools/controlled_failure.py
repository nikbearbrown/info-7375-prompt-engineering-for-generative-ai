"""JS5 controlled failure. SIMULATED data only: copies of the real Dec 6 raw file
with posting 4534631005 edited. Writes only under evidence/js5/controlled-failure/.
Prediction: evidence/js5/controlled-failure/PREDICTION.md (committed before this ran)."""
import json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from js4 import workers                      # noqa: E402
from js5 import gate as G, proposal as P     # noqa: E402

CF = ROOT / "evidence" / "js5" / "controlled-failure"
RUNROOT = CF / "run"
REAL = ROOT / "out" / "raw" / "20261206T213058Z-live_scaleai.json"
PID = 4534631005
SENTENCE = "We are unable to sponsor visas for this role."
gate_cfg = json.loads((ROOT / "config" / "gate.json").read_text("utf-8"))
owners = json.loads((ROOT / "config" / "owners.json").read_text("utf-8"))
filt = workers.load_filter()
now = datetime.now(timezone.utc).replace(microsecond=0)
stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")


def simulated_raw(tag, add_sentence):
    d = json.loads(REAL.read_text("utf-8"))
    jobs = d["jobs"] if isinstance(d, dict) else d
    hit = [j for j in jobs if int(j["id"]) == PID]
    assert len(hit) == 1, "posting not found exactly once"
    j = hit[0]
    if isinstance(j.get("location"), dict):
        j["location"]["name"] = "Boston, MA"
    else:
        j["location"] = "Boston, MA"
    if add_sentence:
        j["content"] = str(j.get("content", "")) + " &lt;p&gt;" + SENTENCE + "&lt;/p&gt;"
    out = CF / "raw" / f"20261206T213058Z-SIMULATED-{tag}_scaleai.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d), "utf-8")
    return out


def build(tag, add_sentence):
    raw = simulated_raw(tag, add_sentence)
    built = P.build_proposal(str(raw), filt, gate_cfg, now)
    path = Path(P.write_proposal(built, RUNROOT / "out" / "js5" / "proposals" / tag))
    print(f"\n--- proposal {tag}: raw {raw.relative_to(ROOT)}")
    print(f"    fingerprint {built['fingerprint']}")
    for it in built["items"]:
        res = {k: v for k, v in it.items() if "result" in k or k in ("budget_status",)}
        print(f"    {it['id']} | {res} | {str(it.get('title', ''))[:55]}")
    target = [it for it in built["items"] if int(it["id"]) == PID]
    print(f"    FULL ITEM {PID}: {json.dumps(target[0], default=str)[:900]}" if target
          else f"    {PID} NOT IN PROPOSAL")
    return built, path


def approval(built, decisions, reviewed, name):
    a = {"fingerprint": built["fingerprint"], "approver": "rithika-s", "approved_at": stamp,
         "decisions": decisions, "reviewed_ids": reviewed}
    p = RUNROOT / "approvals" / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(a, indent=2), "utf-8")
    return a, p


def gate_check(label, a, ppath):
    r = G.check_approval(a, ppath, owners, RUNROOT, now)
    nums = sorted(f["predicate"] for f in r["failed"])
    print(f"\n=== GATE: {label}\n    counts={r['counts']} failed predicates={nums}")
    for f in r["failed"]:
        print(f"    - {f}")
    return nums


def verifier(label, ppath, apath):
    cmd = [sys.executable, str(ROOT / "checks" / "verify_approval.py"), "--proposal", str(ppath),
           "--approval", str(apath), "--root", str(RUNROOT), "--now", stamp]
    out = subprocess.run(cmd, capture_output=True, text=True)
    print(f"\n=== INDEPENDENT VERIFIER: {label} (exit {out.returncode})")
    print("    " + (out.stdout + out.stderr).strip().replace("\n", "\n    "))


print(f"JS5 CONTROLLED FAILURE | SIMULATED DATA | run at {stamp} | root {RUNROOT.relative_to(ROOT)}")
A, pa = build("A-boston", add_sentence=False)
ida = [it["id"] for it in A["items"] if int(it["id"]) == PID]
appr_a, apa = approval(A, {str(PID): {"decision": "approve"}}, ida, "run-A-approve-4534631005")
gate_check("Run A approval vs proposal A (predicted: no failures)", appr_a, pa)
verifier("Run A approval vs proposal A", pa, apa)

print(f"\n##### TRIGGER: SIMULATED posting body gains: \"{SENTENCE}\"")
B, pb = build("B-boston-nosponsor", add_sentence=True)
print(f"\n    fingerprint changed: {A['fingerprint'] != B['fingerprint']}")
gate_check("Run A approval vs proposal B (predicted: REFUSED, failed [2, 7])", appr_a, pb)
verifier("Run A approval vs proposal B (predicted: predicate 2 FAIL)", pb, apa)

print("\n##### RECOVERY: new review of proposal B; refuse 4534631005 with a reason")
idb = [it["id"] for it in B["items"] if int(it["id"]) == PID]
appr_c, apc = approval(B, {str(PID): {"decision": "refuse",
                       "reason": "posting now says the employer is unable to sponsor; Priya needs sponsorship"}},
                       idb, "recovery-refuse-4534631005")
gate_check("Recovery approval vs proposal B (predicted: no failures)", appr_c, pb)
verifier("Recovery approval vs proposal B", pb, apc)
