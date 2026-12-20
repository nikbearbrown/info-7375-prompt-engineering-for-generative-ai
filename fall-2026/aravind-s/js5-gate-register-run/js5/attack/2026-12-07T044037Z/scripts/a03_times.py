from harness import *
import traceback

def try_parse(t):
    try:
        return gate.parse_utc(t).isoformat()
    except BrokenInput as e:
        return f"BrokenInput"
    except Exception as e:
        return f"CRASH {type(e).__name__}: {e}"

for t in ["２０２６-12-07T23:20:00Z", "٢٠٢٦-12-07T23:20:00Z", "2026-12-07T2３:20:00Z", "2026-12-07T23:20:00z",
          "2026-12-07T24:00:00Z", "2026-02-30T00:00:00Z", "2026-12-31T23:59:60Z", "2026-12-07T23:20:00+00:00",
          "2026-12-07 23:20:00Z", "2026-12-07T23:20:00Z\n", " 2026-12-07T23:20:00Z", "9999-12-31T00:00:00Z",
          "0001-01-01T00:00:00Z", "2026-12-07T23:20:00.5Z"]:
    print(repr(t), "->", try_parse(t))

# A5: a full record with full-width year digits is valid and usable
f = Flow(); f.review(); f.decide()
d = gate.read_json(f.folder / "decision.json")
d.update(decided_at="２０２６-12-07T23:20:00Z", expires_at="２０２６-12-08T23:20:00Z", review_started_at="２０２６-12-07T23:00:00Z")
f.write_decision(d)
show("A5 problems", gate.decision_problems(d, f.proposal))
r = f.use()
show("A5 use with full-width digits", (r["status"], f.queue_files()))
f.close()

# A6: 24:00:00 / Feb 30 / leap second in a record: what does use do?
for bad in ("2026-12-07T24:00:00Z", "2026-02-30T00:00:00Z", "2026-12-07T23:59:60Z"):
    f = Flow(); f.review(); f.decide()
    d = gate.read_json(f.folder / "decision.json"); d["review_started_at"] = bad
    f.write_decision(d)
    try:
        r = f.use(); out = (r["status"], r["reasons"][:1])
    except Exception as e:
        out = f"CRASH {type(e).__name__}: {e}"
    show(f"A6 use with review_started_at={bad}", out)
    show("A6 files after", (f.files(), f.queue_files()))
    # propose / gate-status path: statuses() over history
    try:
        st = gate.statuses(gate.history(f.approvals), DECIDED)
        out2 = st
    except Exception as e:
        out2 = f"CRASH {type(e).__name__}: {e}"
    show("A6 statuses (propose and gate-status call this)", out2)
    try:
        rep = gate.status_report(gate.history(f.approvals), DECIDED); out3 = rep["invalid_decisions"]
    except Exception as e:
        out3 = f"CRASH {type(e).__name__}: {e}"
    show("A6 status_report", out3)
    f.close()
