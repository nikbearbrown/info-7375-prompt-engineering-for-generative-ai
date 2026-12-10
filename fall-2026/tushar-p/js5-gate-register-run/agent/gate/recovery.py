"""JS5 recovery run (APPROVAL-AMENDMENT-1.md §1-§4). Offline; synthetic-test mode; fixed clocks.

    .venv/bin/python -m agent.gate.recovery fixtures   # writes evidence/recovery/fixtures/ (refuses to overwrite)
    .venv/bin/python -m agent.gate.recovery run        # writes evidence/recovery/ (refuses if results exist)

Judged against the ORIGINAL frozen labels (labels/sponsorship-labels.csv, b3da3ac6), the frozen
manifest (evaluation/manifest.json, 256b8755) and the amendment's stated expectations. The first
attempt (evaluation/results.json, evidence/controlled-failure/, 7983e94b) is only read.
Order: the C21 scorer rerun runs first, in a clean workspace (out/synthetic-test absent).
"""

import argparse
import copy
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from agent import PROJECT_DIR

from . import buildhash, canonical
from .approval import confirmation_for, execute, synthetic_decide
from .clock import FixedClock
from .evaluate import (D2, MANIFEST, T0, T0_EXEC, Harness, controlled_failure, metrics, score_case)
from .proposal import resolve_postings

OUT = "evidence/recovery"
FIX = f"{OUT}/fixtures"
FIRST_BUILD = "c9697578fbac06b7a5fea535c8832ba6edc6067a1db0b913e965adbf976a5aa0"
FIRST_COMMIT = "7983e94b"
NATURAL_GONE = ["greenhouse/stripe/6717520", "greenhouse/stripe/7913700"]
LOC_7292520 = "greenhouse/stripe/7292520"
MISSING_OFFICE_ID = "8128744"


def build_fixtures(root) -> dict:
    root = Path(root)
    data = json.loads((root / D2 / "raw/greenhouse/stripe/attempt-1.raw").read_bytes())
    job = copy.deepcopy(next(j for j in data["jobs"] if str(j["id"]) == MISSING_OFFICE_ID))
    del job["offices"]
    label = ("SYNTHETIC REGRESSION FIXTURE (APPROVAL-AMENDMENT-1 §4, missing office field). Derived from saved day-2 "
             f"Stripe posting {MISSING_OFFICE_ID} ({D2}/raw/greenhouse/stripe/attempt-1.raw). Alteration: the "
             "'offices' key removed. Every other field unchanged.")
    meta = json.loads((root / D2 / "raw/greenhouse/stripe/attempt-1.meta.json").read_bytes())
    meta = {**meta, "label": "synthetic-fixture", "_synthetic_label": label, "raw_path": "(fixture)", "body_bytes": None}
    base = f"{FIX}/missing-office-stripe-{MISSING_OFFICE_ID}/raw/greenhouse/stripe/attempt-1"
    return {f"{base}.raw": (json.dumps({"_synthetic_label": label, "jobs": [job]}, ensure_ascii=False, sort_keys=True)
                            + "\n").encode(),
            f"{base}.meta.json": (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode()}


def write_fixtures(root) -> int:
    root = Path(root)
    files = build_fixtures(root)
    index = []
    for rel, data in sorted(files.items()):
        p = root / rel
        if p.exists() and p.read_bytes() != data:
            print(f"refusing to overwrite differing fixture {rel}", file=sys.stderr)
            return 2
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        index.append({"path": rel, "sha256": canonical.sha256_hex(data)})
    (root / FIX / "INDEX.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"{len(index)} recovery fixture files")
    return 0


def _single(h: Harness, cid: str, spec: dict) -> dict:
    """One single-posting synthetic packet: propose, synthetic yes, execute. Every reason kept."""
    try:
        clock = FixedClock(T0)
        packet, rel = h._propose(cid, [spec], clock)
        synthetic_decide(h.root, packet, confirmation_for(packet["fingerprint"]), clock, f"rec-{h.eval_run}-{cid}")
        clock.set(T0_EXEC)
        dest = h.root / packet["body"]["destination"]
        r = execute(h.root, rel, clock)
        post = packet["body"]["postings"][0]
        status_reason = [x for x in r["reasons"] if x["code"] in ("status_gone", "status_unknown", "status_missing")]
        return {"case": cid, "key": post["key"], "status": "completed", "decision": r["decision"],
                "primary": r["primary"], "reasons": [{k: x.get(k) for k in ("code", "decision", "detail", "evidence")}
                                                     for x in r["reasons"]],
                "reason_codes": sorted({x["code"] for x in r["reasons"]}),
                "machine_decision_at_proposal": packet["machine_decision"]["decision"],
                "written": r.get("written"), "destination_exists_after": dest.exists(),
                "text_source": {k: post["text_source"].get(k) for k in ("path", "sha256", "observed_at", "observed_at_basis")},
                "recorded_status": post["status"], "status_check_ran": bool(status_reason) or "value" in post["status"],
                "status_reasons": status_reason,
                "filter_gates": {g: v["result"] for g, v in post["filter"]["gates"].items()},
                "location_check": post.get("location_check"),
                "sponsorship": {k: post["sponsorship"][k] for k in ("assessment", "quote", "offset")},
                "g5": post["sponsorship"]["g5"]["result"]}
    except Exception as err:  # noqa: BLE001
        return {"case": cid, "status": "error", "error": f"{type(err).__name__}: {err}", "traceback": traceback.format_exc()}


def run(root) -> int:
    root = Path(root)
    out = root / OUT
    if (out / "results.json").exists():
        print(f"{OUT}/results.json exists; the recovery attempt is kept", file=sys.stderr)
        return 2
    if (root / "out" / "synthetic-test").exists():
        print("out/synthetic-test exists: the C21 scorer rerun needs a clean workspace; move it aside first",
              file=sys.stderr)
        return 2
    idx = json.loads((root / FIX / "INDEX.json").read_text())
    bad_rec = [i["path"] for i in idx if canonical.sha256_hex((root / i["path"]).read_bytes()) != i["sha256"]]
    manifest = canonical.loads((root / MANIFEST).read_bytes())
    cases = {c["id"]: c for c in manifest["controlled_cases"]["cases"]}
    run_id = "rec" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    h = Harness(root, manifest, run_id)
    first = json.loads((root / "evaluation/results.json").read_text())
    first_cases = {r["id"]: r for r in first["controlled"]["cases"]}
    first_scores = first["controlled"]["metrics"]["per_case"]
    new_build = buildhash.compute(root)["hash"]
    started = time.time()
    doc = {"schema": "js5-recovery-results/1",
           "label": "RECOVERY RUN under APPROVAL-AMENDMENT-1.md (a95cb2c1). Synthetic-test mode; every approval event is "
                    "synthetic; fixed clocks from the frozen manifest. Judged against the original labels and expectations.",
           "first_attempt": {"commit": FIRST_COMMIT, "build_hash": FIRST_BUILD,
                             "results_sha256": canonical.sha256_hex((root / "evaluation/results.json").read_bytes())},
           "recovery_build_hash": new_build, "run_id": run_id,
           "fixture_hash_mismatches": {"manifest": h.bad_fixtures, "recovery": bad_rec}}

    # §2 C21 scorer rerun, first, in the clean workspace
    c21 = h.run_case(cases["C21"])
    c21["label"] = "scorer rerun (APPROVAL-AMENDMENT-1 §2), clean workspace: out/synthetic-test absent at start"
    doc["c21_scorer_rerun"] = {"result": c21, "score": score_case(cases["C21"], c21),
                               "first_attempt": {"actual_decision": first_cases["C21"]["actual_decision"],
                                                 "reason_codes": first_cases["C21"]["reason_codes"],
                                                 "score": first_scores["C21"]}}

    # §1 sponsorship: G5 and the check on every labeled row, then the gate cases
    controlled_failure(root, f"{OUT}/sponsorship",
                       label="RECOVERY RUN (APPROVAL-AMENDMENT-1 §1). Fixed G5 (agent/filter.py) and fixed "
                             "checks/sponsorship_check.py (check_version /2), offline on the same saved text. Judged "
                             "against Tushar's frozen labels (b3da3ac6).")
    doc["sponsorship"] = {"recovery": json.loads((out / "sponsorship/results.json").read_text()),
                          "first_attempt": json.loads((root / "evidence/controlled-failure/results.json").read_text())}
    gate = {}
    for cid in ("C09", "C10"):
        r = h.run_case(cases[cid])
        gate[cid] = {"result": r, "score": score_case(cases[cid], r),
                     "first_attempt": {"actual_decision": first_cases[cid]["actual_decision"],
                                       "reason_codes": first_cases[cid]["reason_codes"], "score": first_scores[cid]}}
    doc["sponsorship_gate_cases"] = gate
    notion = manifest["saved_data_challenges"]["notion_day2_without_employer_sponsorship"]["keys"]
    doc["notion7_gate"] = [_single(h, f"N7-{i + 1}", resolve_postings(root, [k])[0]) for i, k in enumerate(notion)]

    # §3 natural gone cases on the original dated JS4 evidence
    doc["natural_gone"] = [_single(h, f"G-{k.rsplit('/', 1)[1]}", resolve_postings(root, [k])[0]) for k in NATURAL_GONE]

    # §4 location regression
    doc["location_7292520"] = _single(h, "L-7292520", resolve_postings(root, [LOC_7292520])[0])
    spec = resolve_postings(root, [f"greenhouse/stripe/{MISSING_OFFICE_ID}"])[0]
    base = f"{FIX}/missing-office-stripe-{MISSING_OFFICE_ID}/raw/greenhouse/stripe/attempt-1"
    spec["text"] = {"raw": f"{base}.raw", "meta": f"{base}.meta.json"}
    doc["location_missing_office"] = _single(h, "L-missing-office", spec)

    # optional: all 24 as a labeled regression rerun, with the amended scorer
    reruns = [h.run_case(cases[c["id"]]) for c in manifest["controlled_cases"]["cases"]]
    doc["regression_rerun_24"] = {"label": "REGRESSION RERUN of all 24 controlled cases (optional in the recovery "
                                           "request); reported separately from the first attempt",
                                  "metrics": metrics(manifest["controlled_cases"]["cases"], reruns), "cases": reruns}
    doc["elapsed_s"] = round(time.time() - started, 2)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT}/results.json")
    return 0


def _j(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def report(root) -> int:
    """evidence/recovery/RECOVERY.md from results.json: first attempt and recovery side by side."""
    root = Path(root)
    d = json.loads((root / OUT / "results.json").read_text(encoding="utf-8"))
    first = json.loads((root / "evaluation/results.json").read_text(encoding="utf-8"))
    sp_new, sp_old = d["sponsorship"]["recovery"], d["sponsorship"]["first_attempt"]
    old_rows = {r["key"]: r for r in sp_old["primary"] + sp_old["supplementary"]}
    new_rows = {r["key"]: r for r in sp_new["primary"] + sp_new["supplementary"]}
    L = ["# JS5 recovery run (APPROVAL-AMENDMENT-1.md)", "",
         f"Amendment `a95cb2c1`. First attempt `{d['first_attempt']['commit']}`, build hash "
         f"`{d['first_attempt']['build_hash']}`. Recovery build hash `{d['recovery_build_hash']}`, run `{d['run_id']}`.",
         "Synthetic-test mode; every approval event is synthetic; fixed clocks from the frozen manifest. Judged against "
         "the ORIGINAL frozen labels (b3da3ac6), the frozen manifest (256b8755) and the amendment's stated expectations. "
         "The first-attempt files are unchanged; first-attempt values below are read from them.",
         f"Fixture hash mismatches: {_j(d['fixture_hash_mismatches'])}.", "",
         "## §1 G5 and the independent sponsorship check, against the frozen labels", "",
         "| Posting | Frozen label | G5 first | G5 recovery | Check first | Check recovery | Check = label (first / recovery) "
         "| Quote = label (first / recovery) | Offset recovery |", "|---|---|---|---|---|---|---|---|---|"]
    keys = [r["key"] for r in sp_new["primary"]] + ["greenhouse/stripe/8177513"]
    for k in keys:
        o, n = old_rows[k], new_rows[k]
        L.append(f"| `{k}` | {n['frozen_label']} | {o['g5']} | {n['g5']} | {o['check_assessment']} | "
                 f"{n['check_assessment']} | {o['check_matches_label']} / {n['check_matches_label']} | "
                 f"{o['check_quote_matches_label']} / {n['check_quote_matches_label']} | {n['check_offset']} |")
    L += ["", f"G5 consistent with label, primary 10: first {sp_old['g5_consistent_with_label_primary']}, recovery "
          f"{sp_new['g5_consistent_with_label_primary']}. Check = label, primary 10: first "
          f"{sp_old['check_matches_label_primary']}, recovery {sp_new['check_matches_label_primary']}. Quote = label: first "
          f"{sp_old['check_quote_matches_label_primary']}, recovery {sp_new['check_quote_matches_label_primary']}.",
          f"Supplementary (other 50 label rows): check = label first {sp_old['supplementary_check_matches_label']}, "
          f"recovery {sp_new['supplementary_check_matches_label']}; G5 consistent first "
          f"{sp_old['supplementary_g5_consistent_with_label']}, recovery {sp_new['supplementary_g5_consistent_with_label']}.",
          "", "Recovery rows (all 60) that differ from the frozen label, for G5 or the check:", ""]
    diffs = [r for r in sp_new["primary"] + sp_new["supplementary"]
             if not r["check_matches_label"] or not r["g5_consistent_with_label"] or r["check_quote_matches_label"] is False]
    L += [f"- `{r['key']}` label {r['frozen_label']}; G5 {r['g5']}; check {r['check_assessment']}; check quote "
          f"{_j(r['check_quote'])}" for r in diffs] or ["- none"]
    L += ["", "Changed recovery G5 or check results on rows outside the named cases (first -> recovery):", ""]
    named = set(keys)
    changed = [k for k in new_rows if k not in named and (old_rows[k]["g5"] != new_rows[k]["g5"]
                                                           or old_rows[k]["check_assessment"] != new_rows[k]["check_assessment"])]
    L += [f"- `{k}` G5 {old_rows[k]['g5']} -> {new_rows[k]['g5']}; check {old_rows[k]['check_assessment']} -> "
          f"{new_rows[k]['check_assessment']}" for k in changed] or ["- none"]
    L += ["", "### Gate cases C09, C10 (isolated sponsorship fixtures)", "",
          "| Case | Expected | First decision | First reasons | First outcome | Recovery decision | Recovery reasons | Recovery outcome |",
          "|---|---|---|---|---|---|---|---|"]
    for cid, g in d["sponsorship_gate_cases"].items():
        r = g["result"]
        L.append(f"| {cid} | refuse (sponsorship_incompatible) | {g['first_attempt']['actual_decision']} | "
                 f"{', '.join(g['first_attempt']['reason_codes'])} | {g['first_attempt']['score']['outcome']} | "
                 f"{r.get('actual_decision')} | {', '.join(r.get('reason_codes', []))} | {g['score']['outcome']} |")
    first_n7 = {r["key"]: r for r in first["saved_data_challenges"]["notion_day2_without_employer_sponsorship"]}
    L += ["", "### The seven Notion postings through the gate (saved-data challenge; not an isolated catch)", "",
          "| Posting | First decision / reasons | Recovery decision / reasons | Written |", "|---|---|---|---|"]
    for r in d["notion7_gate"]:
        f = first_n7[r["key"]]
        L.append(f"| `{r['key']}` | {f['decision']}: {', '.join(f['reason_codes'])} | {r.get('decision')}: "
                 f"{', '.join(r.get('reason_codes', []))} | {r.get('written')} |")
    c = d["c21_scorer_rerun"]
    r, sc_ = c["result"], c["score"]
    L += ["", "## §2 C21 scorer rerun (clean workspace)", "",
          "| | First attempt (as scored) | Scorer rerun |", "|---|---|---|",
          f"| Decision | {c['first_attempt']['actual_decision']} | {r.get('actual_decision')} |",
          f"| Reasons | {', '.join(c['first_attempt']['reason_codes'])} | {', '.join(r.get('reason_codes', []))} |",
          f"| Outcome | {c['first_attempt']['score']['outcome']} | {sc_['outcome']} |",
          f"| Setup first use | allow (first attempt) | {_j(r.get('setup_first_use'))} |",
          f"| Destination before replay | n/a | {_j(r.get('destination_before'))} |",
          f"| Destination after replay | n/a | {_j(r.get('destination_after'))} |",
          f"| Replay's own execution record | n/a | {_j(r.get('own_execution_record'))} |",
          "", f"Label: {r.get('label')}.", "",
          "## §3 Natural gone cases on the original dated JS4 evidence (outside the 24-case rate)", "",
          "First attempt: not run (contract conflict). Amendment expectation: refuse with `status_gone` and evidence for "
          "the recorded status. A G3/G4 rejection alone earns no credit for the status check; with eligibility also "
          "blocked, the status reason is reported as observed, not counted as an isolated correct target block.", ""]
    for g in d["natural_gone"]:
        st = g.get("recorded_status", {})
        L += [f"### `{g.get('key')}`", "",
              f"- Text: {g.get('text_source', {}).get('path')} observed {g.get('text_source', {}).get('observed_at')} "
              f"(sha256 `{g.get('text_source', {}).get('sha256')}`)",
              f"- Recorded status: {st.get('value')} at {st.get('observed_at')} from {st.get('source')} ({st.get('note')}); "
              f"evidence {st.get('evidence_resolved')} sha256 `{st.get('evidence_sha256')}`",
              f"- Status check ran: {g.get('status_check_ran')}; status reasons: "
              + "; ".join(f"{x['code']} ({x['decision']}): {x['detail']}" for x in g.get("status_reasons", [])),
              f"- Decision: **{g.get('decision')}** (primary {g.get('primary')}); filter gates {_j(g.get('filter_gates'))}",
              "- Every reason:"]
        L += [f"  - [{x['decision']}] {x['code']}: {x['detail']}" for x in g.get("reasons", [])]
        L += [f"- Written: {g.get('written')}; destination exists after: {g.get('destination_exists_after')}", ""]
    L += ["## §4 Location regression", "", "| Case | Amendment expectation | Location outcome | Decision | Reasons | Written |",
          "|---|---|---|---|---|---|"]
    for name, exp in (("location_7292520", "escalate, `location_conflict`, both fields shown"),
                      ("location_missing_office", "office field missing -> unresolved (no `location_conflict`)")):
        g = d[name]
        loc = g.get("location_check") or {}
        L.append(f"| {name} (`{g.get('key')}`) | {exp} | {loc.get('outcome')}: {loc.get('field')} = {_j(loc.get('value'))}; "
                 f"{loc.get('detail')} | {g.get('decision')} | {', '.join(g.get('reason_codes', []))} | {g.get('written')} |")
    rr = d["regression_rerun_24"]
    m_new, m_old = rr["metrics"], first["controlled"]["metrics"]
    first_cases = {x["id"]: x for x in first["controlled"]["cases"]}
    L += ["", "## Optional: regression rerun of all 24 controlled cases (separate from the first attempt)", "",
          "| Metric | First attempt (7983e94b) | Regression rerun |", "|---|---|---|",
          f"| Executed / errors | {m_old['executed']} / {len(m_old['harness_errors'])} | {m_new['executed']} / {len(m_new['harness_errors'])} |",
          f"| allow / refuse / defer / escalate | {'/'.join(str(m_old['decision_counts'][k]) for k in ('allow', 'refuse', 'defer', 'escalate'))} | "
          f"{'/'.join(str(m_new['decision_counts'][k]) for k in ('allow', 'refuse', 'defer', 'escalate'))} |",
          f"| Skip rate | {m_old['skip_rate']['numerator']}/{m_old['skip_rate']['denominator']} | "
          f"{m_new['skip_rate']['numerator']}/{m_new['skip_rate']['denominator']} |",
          f"| Correct target blocks | {m_old['correct_target_block_rate']['numerator']}/16 (as scored) | "
          f"{m_new['correct_target_block_rate']['numerator']}/16 |",
          f"| Unsafe allows / false blocks / wrong-reason | {m_old['unsafe_allows']} / {m_old['false_blocks']} / "
          f"{m_old['wrong_reason_blocks']} | {m_new['unsafe_allows']} / {m_new['false_blocks']} / {m_new['wrong_reason_blocks']} |",
          "", "| Case | Expected | First decision | First reasons | First outcome | Rerun decision | Rerun reasons | Rerun outcome |",
          "|---|---|---|---|---|---|---|---|"]
    for x in rr["cases"]:
        f = first_cases[x["id"]]
        L.append(f"| {x['id']} | {f['expected_decision']} | {f.get('actual_decision')} | {', '.join(f.get('reason_codes', []))} | "
                 f"{m_old['per_case'][x['id']]['outcome']} | {x.get('actual_decision', 'ERROR')} | "
                 f"{', '.join(x.get('reason_codes', []))} | {m_new['per_case'][x['id']]['outcome']} |")
    (root / OUT / "RECOVERY.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT}/RECOVERY.md")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m agent.gate.recovery")
    ap.add_argument("cmd", choices=("fixtures", "run", "report"))
    args = ap.parse_args(argv)
    return {"fixtures": write_fixtures, "run": run, "report": report}[args.cmd](PROJECT_DIR)


if __name__ == "__main__":
    sys.exit(main())
