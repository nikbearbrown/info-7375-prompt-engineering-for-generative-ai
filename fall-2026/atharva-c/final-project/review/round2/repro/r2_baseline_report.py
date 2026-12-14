import sys, json, copy, time; from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from sf import evaluate as EV, explain as XP, faults as F
from sf.db import Sandbox
from sf.policy import Policy
suite = json.loads((ROOT/"out/run-20261214-heuristic-v2/proposal.json").read_text())["suite"]

print("== A. duplicate ids in --baseline")
dup = [{"id": "x", "type": "range", "column": "trip_distance", "max": 1000},   # catches H03 alone
       {"id": "x", "type": "not_null", "column": "fare_amount"}]
alone = EV.evaluate(ROOT, suite, "heldout", baseline=dup[:1])["baseline"]["heldout_faults_on_other"]
both = EV.evaluate(ROOT, suite, "heldout", baseline=dup)
bb = both["baseline"]["heldout_faults_on_other"]
print("first test alone: H03 caught =", alone["faults"]["H03"]["caught"], "caught", alone["caught"])
print("both (same id):   H03 caught =", bb["faults"]["H03"]["caught"], "caught", bb["caught"],
      "| suite_size", both["baseline"]["suite_size"], "counts keys", list(bb["counts"]), "fa_rate", bb["false_alarm_rate"])
md = EV.report(both, "t", "UNAPPROVED")
print([l for l in md.splitlines() if "person-written" in l or l.startswith("| H03")])

print("== B. empty --baseline accepted, target 'met'")
res = EV.evaluate(ROOT, suite, "heldout", baseline=[])
print("baseline suite_size", res["baseline"]["suite_size"], "fa_rate", res["baseline"]["heldout_faults_on_other"]["false_alarm_rate"])
print([l for l in EV.report(res, "t", "U").splitlines() if "person-written" in l])

print("== C. invalid baseline spec is only rejected after all main cells are scored")
t0 = time.time()
try:
    EV.evaluate(ROOT, suite, "heldout", seeds=3, baseline=[{"id": "bad", "type": "not_null", "column": "nope"}])
except Exception as e:
    print("raised", type(e).__name__, e, f"after {time.time()-t0:.2f}s (main + 2 extra seeds already scored)")

print("== D. false-alarm display rounding vs verdict")
r = copy.deepcopy(res); b = r["heldout_faults_on_other"]
r["suite_size"] = 19; b["false_alarm_rate"] = round(1/19, 4); b["noisy"] = b["noisy"][:1] or [{"id": "z", "clean_failing": 1, "error_if": 0}]
print([l for l in EV.report(r, "t", "U").splitlines() if "false alarms:" in l.lower() and "**" in l])

print("== E. suite-size denominator is diluted by adding never-failing tests")
pad = suite + [{"id": f"pad{i}", "type": "not_null", "column": "tpep_pickup_datetime", "error_if": 0, "rationale": ""} for i in range(53)]
rp = EV.evaluate(ROOT, pad, "heldout")
print("7 real + 53 trivial tests: caught", rp["heldout_faults_on_other"]["caught"], "fa_rate", rp["heldout_faults_on_other"]["false_alarm_rate"])
print([l for l in EV.report(rp, "t", "U").splitlines() if "clean false alarms" in l])

print("== F. test_report_states_pitch_targets substring 'fault by fault' present WITHOUT baseline")
nob = EV.evaluate(ROOT, suite, "heldout", seeds=2)
md = EV.report(nob, "t", "U"); print("'fault by fault' in report without baseline:", "fault by fault" in md, "| 'baseline caught' in it:", "baseline caught" in md)

print("== G. explain example row for D08 under another seed: is the shown row one the oracle flags?")
pol = Policy(ROOT, "evaluate"); sb = Sandbox({"heldout": ROOT/"data/heldout_clean.parquet"}, pol)
d08 = {f["id"]: f for f in F.catalogue(pol)}["D08"]
for k in range(10):
    ex = XP.explain_fault(sb, "heldout", F.reseeded(d08, k), F.oracles(pol)["D08"], suite)
    print(" seed", k, "row", ex["row"], ex["before"]["fare_amount"], "->", ex["after"]["fare_amount"], "flagged by oracle:", ex["after"]["fare_amount"] > 1000)
