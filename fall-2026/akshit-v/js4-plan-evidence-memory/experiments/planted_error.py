"""The planted error: "42 in the trace, 99 in the claim" (PLAN.md section 6).

    python -B experiments/planted_error.py <run id>
Takes the real, published summary of a run, makes a copy labeled PLANTED with exactly one number
changed (in its counts and in its prose), and runs the S7 -> S8 recount on both: the real one must
pass and the planted one must be refused. Also runs the wrong version (trust the summary) on the
planted copy to show it would have published it. Writes out/experiments/planted_error.json.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent4 import evidence, policy  # noqa: E402
from tests import wrong_versions as wv  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    run_id = sys.argv[1]
    d = policy.OUT / "runs" / run_id
    real = json.loads((d / "summary.json").read_text(encoding="utf-8"))["summary"]
    truth = next(s for s in json.loads((d / "coordinator.json").read_text(encoding="utf-8"))["steps"]
                 if s["step"] == "S7")["truth"]
    key = max((k for k in truth if k.endswith(".new")), key=lambda k: truth[k])   # the largest "new" count
    true_n = truth[key]
    planted_n = true_n + 57 if true_n != 42 else 99
    planted = json.loads(json.dumps(real))
    planted["counts"][key] = planted_n
    planted["text"] = re.sub(rf"\b{true_n}\b", str(planted_n), planted["text"], count=1)
    planted["_label"] = f"PLANTED: {key} changed from {true_n} to {planted_n}; everything else is the real summary"
    rec = {"run_id": run_id, "field": key, "trace_value": true_n, "planted_value": planted_n,
           "text_changed": planted["text"] != real["text"],
           "recount_real": evidence.recount(real, truth), "recount_planted": evidence.recount(planted, truth),
           "wrong_version_trust_the_summary_on_planted": wv.trust_the_summary(planted, truth),
           "planted_summary": planted}
    policy.write_bytes(policy.OUT / "experiments" / "planted_error.json",
                       (json.dumps(rec, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"{key}: trace {true_n}, planted {planted_n} (prose changed too: {rec['text_changed']})")
    print("recount on the real summary:", rec["recount_real"] or "pass")
    print("recount on the PLANTED summary:", rec["recount_planted"])
    print("wrong version (no recount) on the PLANTED summary:", rec["wrong_version_trust_the_summary_on_planted"] or "publishes it")
    return 0 if not rec["recount_real"] and rec["recount_planted"] else 1


if __name__ == "__main__":
    sys.exit(main())
