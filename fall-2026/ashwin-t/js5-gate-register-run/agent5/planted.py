"""PLANTED-ERROR demo on a real run (the evidence matrix's "42 in the trace, 99 in the claim" case).

Reads a finished run folder and never changes it. Each planted case copies one artifact, changes exactly one
fact, and hands the copy to the real checker:

  S6 audit cases  copy report.md, change one displayed fact, run audit.run_audit on the copy
  S4 check case   copy one claim from claims.json, change its value, run checks.check_claim on the copy

The unmodified report is audited too, as a control. Every case and its result is written under `out`, which must
not exist yet. The planted texts are LABELED PLANTED and are not reports the agent produced.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .audit import run_audit
from .canon import doc_hash, utc_now, write_json
from .checks import check_claim

REPORT_CASES = [
    ("count-131-shown-as-99", "greenhouse/klaviyo: 131 observed", "greenhouse/klaviyo: 99 observed"),
    ("pay-174000-shown-as-184000", "$174,000", "$184,000"),
    ("unit-invented-per-year", "USD, unit not stated", "USD, per year"),
    ("currency-usd-shown-as-cad", "$174,000 USD, unit not stated", "$174,000 CAD, unit not stated"),
    ("sponsorship-insufficient-upgraded-to-supported",
     "none found (check: insufficient)", "none found (check: supported)"),
    ("absence-404-shown-as-200", "7517734003: in the historical memory as remembered-seen, seen 2026-10-31T16:09:43Z; "
     "individual recheck HTTP 404 (check: contradicted)", "7517734003: in the historical memory as remembered-seen, "
     "seen 2026-10-31T16:09:43Z; individual recheck HTTP 200 (check: supported)"),
]


def planted_demo(project: Path, run_id: str, out: Path) -> int:
    project, out = Path(project), Path(out)
    run_dir = project / "runs" / run_id
    if out.exists():
        print(f"{out} exists; refusing to overwrite an earlier demo")
        return 2
    out.mkdir(parents=True)
    text = (run_dir / "report.md").read_text()
    proposal = json.loads((run_dir / "proposed-memory.json").read_text())
    manifest = json.loads((run_dir / "manifest.json").read_text())
    hist = None
    if manifest.get("historical"):   # the audit needs the same historical memory the run used (run.py passes it)
        hist = json.loads((project / manifest["historical"]["path"]).read_text())
        if doc_hash(hist) != manifest["historical"]["doc_hash"]:
            raise SystemExit("historical memory changed since the run; refusing to audit against a different memory")
    results = {"label": "PLANTED-ERROR demo: one fact changed per case, on copies; the run folder is not modified",
               "utc": utc_now(), "run": f"runs/{run_id}", "cases": []}
    control = run_audit(run_dir, text, proposal, hist)
    base = {(f["line"], f["why"]) for f in control["failures"]}
    results["control"] = {"what": "unmodified report.md", "passed": control["passed"], "failures": control["failures"]}
    print(f"control (unmodified report): audit passed={control['passed']}")
    for name, old, new in REPORT_CASES:
        if text.count(old) != 1:
            raise SystemExit(f"case {name}: expected the text exactly once in report.md")
        bad = text.replace(old, new)
        (out / f"PLANTED-{name}.md").write_text(bad)
        res = run_audit(run_dir, bad, proposal, hist)
        line = text[:text.index(old)].count("\n") + 1
        new_f = [f for f in res["failures"] if (f["line"], f["why"]) not in base]
        caught = any(f["line"] == line for f in new_f)   # a failure the control lacks, on the changed line
        results["cases"].append({"case": name, "checker": "S6 audit.run_audit", "changed_line": line,
                                 "changed_from": old, "changed_to": new, "caught": caught,
                                 "new_failures": new_f, "all_failures": res["failures"]})
        print(f"{name}: line {line}; audit passed={res['passed']}; caught={caught}; "
              f"{'; '.join(f['why'] for f in new_f) or 'no new failure'}")
    claims = json.loads((run_dir / "claims.json").read_text())
    baseline = json.loads((run_dir / "baseline-memory.json").read_text())
    pay = next(c for c in claims if c["kind"] == "pay")
    bad_claim = copy.deepcopy(pay)
    bad_claim["value"]["ranges"][0]["max"] = 184000
    write_json(out / "PLANTED-producer-pay-claim.json", bad_claim)
    good, wrong = check_claim(pay, run_dir, baseline), check_claim(bad_claim, run_dir, baseline)
    results["cases"].append({"case": "producer-pay-claim-max-184000", "checker": "S4 checks.check_claim",
                             "changed_from": pay["value"]["ranges"][0], "changed_to": bad_claim["value"]["ranges"][0],
                             "caught": wrong["result"] == "contradicted", "control_result": good["result"],
                             "result": wrong["result"], "evidence": wrong.get("evidence")})
    print(f"producer-pay-claim-max-184000: S4 control={good['result']}, planted={wrong['result']}; "
          f"caught={wrong['result'] == 'contradicted'}")
    write_json(out / "planted-results.json", results)
    caught = sum(c["caught"] for c in results["cases"])
    print(f"caught {caught} of {len(results['cases'])} planted errors; control passed={control['passed']}")
    return 0 if control["passed"] and caught == len(results["cases"]) else 1
