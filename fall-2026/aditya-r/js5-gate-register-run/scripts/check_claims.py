"""Recompute every numerical claim in the claim-to-evidence graph from the records, and write claims/CLAIMS.md.

Standard library only; imports nothing from js5, js3 or inherited (a third, separate reader).

    python3 scripts/check_claims.py            # exit 0 if every recomputation matches, 3 otherwise
"""
import csv
import gzip
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "out" / "runs" / "production"
CAPS = ["raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
        "raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz",
        "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz"]
S50 = "ashby:notion:85947779-6b87-466a-98bc-30a640448c28"


def jl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def raw(rel):
    return json.loads(gzip.decompress((ROOT / rel).read_bytes()))


def side(rel):
    return json.loads((ROOT / (rel + ".meta.json")).read_text())


def canon_sha(o):
    def nfc(x):
        if isinstance(x, str):
            return unicodedata.normalize("NFC", x)
        if isinstance(x, list):
            return [nfc(v) for v in x]
        if isinstance(x, dict):
            return {unicodedata.normalize("NFC", k): nfc(v) for k, v in x.items()}
        return x
    return hashlib.sha256(json.dumps(nfc(o), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def total_postings():
    n = [len(raw(c)["jobs"]) for c in CAPS]
    return {"per_board": n, "total": sum(n)}, sum(n) == 1154 and n == [845, 132, 177]


def filter_tally():
    rows = jl(RUN / "screen.jsonl")
    t = {v: sum(r["filter"]["verdict"] == v for r in rows) for v in ("keep", "cannot_tell", "reject", "not evaluated")}
    return t, t == {"keep": 13, "cannot_tell": 1, "reject": 1140, "not evaluated": 5}


def screen_tally():
    rows = [r for r in jl(RUN / "screen.jsonl") if r["filter"]["verdict"] != "reject"]
    t = {d: sum(r["disposition"] == d for r in rows) for d in ("SKIP", "DEFER", "INCLUDE")}
    pct = f"{100 * t['SKIP'] / len(rows):.1f}"
    return {"population": len(rows), **t, "skip_percent_1dp": pct}, len(rows) == 19 and t == {"SKIP": 15, "DEFER": 2, "INCLUDE": 2} and pct == "78.9"


def _eval_rows():
    with open(ROOT / "eval/results/rows.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def eval_tally():
    rows = _eval_rows()
    skips = sum(r["skip"] == "yes" for r in rows)
    recount = sum(r["observed"] == "SKIP" for r in rows)
    agree = sum(r["agree"] == "yes" for r in rows)
    pct = f"{100 * skips / len(rows):.1f}"
    return {"rows": len(rows), "skips": skips, "skips_from_observed_column": recount, "skip_percent_1dp": pct, "agree": agree}, \
        len(rows) == 19 and skips == recount == 10 and pct == "52.6" and agree == 17


def eval_disagreements():
    rows = {r["id"]: r for r in _eval_rows()}
    dis = sorted(i for i, r in rows.items() if r["agree"] == "no")
    ok = dis == ["P05", "P06"] and rows["P05"]["observed"] == "INCLUDE" and rows["P06"]["observed"] == "DEFER" \
        and "FOOLED" in rows["P05"]["prediction_before_running"] and "DEFER" in rows["P06"]["prediction_before_running"]
    return {"disagree": dis, "P05": rows["P05"]["observed"], "P06": rows["P06"]["observed"]}, ok


def covered_keys():
    p = json.loads((RUN / "proposal.json").read_text())
    keys = p["decision_covers"]
    years = all(any("5+ years" in e.get("text", "") for c in it["claims"] if c["field"] == "level" for e in c["evidence"]) for it in p["covered"])
    remote = all(any("remotely in the United States" in e.get("text", "") for c in it["claims"] if c["field"] == "workplace"
                     for e in c["evidence"]) for it in p["covered"])
    return {"covers": keys, "all_state_5plus_years": years, "all_state_us_remote": remote}, \
        keys == ["greenhouse:figma:6233043004", "greenhouse:figma:5551532004"] and years and remote


def s50_raw_fields():
    d = raw(CAPS[2])
    j = d["jobs"][24]
    v = {"id": j["id"], "isRemote": j["isRemote"], "workplaceType": j["workplaceType"], "location": j["location"],
         "#LI-Onsite in text": "#LI-Onsite" in (j.get("descriptionHtml") or "")}
    p = json.loads((RUN / "proposal.json").read_text())
    in_needs = any(i["key"] == S50 for i in p["needs_a_person"])
    return {**v, "in_needs_a_person": in_needs}, v["id"] == S50.rsplit(":", 1)[1] and v["isRemote"] is True and \
        v["workplaceType"] == "Hybrid" and v["#LI-Onsite in text"] and in_needs


def check_status():
    c = json.loads((RUN / "check.json").read_text())
    flags = [(r["item"], r["claim"], r["verdict"]) for r in c["results"] if r["verdict"] != "OK"]
    return {"status": c["status"], "non_ok": flags}, c["status"] == "PASS_WITH_FLAGS" and len(flags) == 2 and all(f[1] == "pay" for f in flags)


def fingerprint_and_expiry():
    p = json.loads((RUN / "proposal.json").read_text())
    fp = canon_sha(p)
    first = min(datetime.strptime(side(c)["observed_utc"], "%Y-%m-%dT%H:%M:%SZ") for c in CAPS).replace(tzinfo=timezone.utc)
    exp = (first + timedelta(hours=168)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"fingerprint": fp, "fingerprint_txt": (RUN / "fingerprint.txt").read_text().strip(), "expires_recomputed": exp,
            "expires_in_proposal": p["expires_utc"]}, \
        fp == (RUN / "fingerprint.txt").read_text().strip() == "da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e" \
        and exp == p["expires_utc"] == "2026-12-13T20:54:51Z"


def failure_result():
    r = json.loads((ROOT / "evidence/controlled_failure/formal/RESULT.json").read_text())
    holds = {k: r[k]["holds"] for k in ("P-a", "P-b", "P-c", "P-d", "P-e", "P-f")}
    same = (ROOT / "evidence/controlled_failure/formal/recovered/proposal.json").read_bytes() == (RUN / "proposal.json").read_bytes()
    contradicted = [x["item"] for x in r["independent_check_on_planted"]["non_ok"] if x["verdict"] == "CONTRADICTED"]
    return {"holds": holds, "recovered_byte_identical": same, "contradicted": contradicted}, all(holds.values()) and same and S50 in contradicted


def _newest_log():
    return sorted((ROOT / "evidence/test_runs").glob("unittest_*.txt"))[-1]


def test_log():
    t = _newest_log().read_text()
    names = ["test_change_to_one_posting_makes_old_approval_stale", "test_change_of_scope_makes_old_approval_stale",
             "test_next_batch_is_a_different_proposal", "test_board_outside_allow_list_is_scope_invalid",
             "test_expiry_boundary_with_controlled_clock", "test_js5_imports_no_network_module",
             "test_full_run_and_eval_with_network_disabled", "test_no_email_or_phone_in_the_proposal"]
    okn = {n: bool(re.search(rf"^{n} \(.*\) \.\.\. ok$", t, re.M)) for n in names}
    ran = re.search(r"^Ran (\d+) tests", t, re.M)
    return {"log": _newest_log().name, "ran": int(ran.group(1)) if ran else None, "OK": t.rstrip().endswith("OK"), **okn}, \
        all(okn.values()) and t.rstrip().endswith("OK")


def review_fix_tests():
    t = _newest_log().read_text()
    names = ["test_rf1_synthetic_approval_can_never_be_applied",
             "test_rf1_cli_has_no_registry_switch_and_reads_decisions_only_from_decisions",
             "test_rf2_an_earlier_refusal_blocks_a_later_approval"]
    okn = {n: bool(re.search(rf"^{n} \(.*\) \.\.\. ok$", t, re.M)) for n in names}
    return {"log": _newest_log().name, **okn}, all(okn.values())


SKIPS = {"DEAD", "NOT_OBSERVED", "FILTER_REJECT", "LOCATION", "AUTH_EXPLICIT", "LEVEL_EXCLUDED", "GRAD_WINDOW"}


def eval_without_A1():
    """Counterfactual from the saved rows: a SKIP whose only skip reason is AUTH_EXPLICIT would not be a skip without
    the synthetic supplement A1 (review RF5)."""
    rows = _eval_rows()
    dep = [r["id"] for r in rows if r["observed"] == "SKIP" and set(r["observed_reasons"].split("+")) & SKIPS == {"AUTH_EXPLICIT"}]
    left = sum(r["observed"] == "SKIP" for r in rows) - len(dep)
    pct = f"{100 * left / len(rows):.1f}"
    return {"skips_resting_only_on_A1": dep, "skips_without_A1": left, "percent_1dp": pct}, dep == ["R04", "P01"] and left == 8 and pct == "42.1"


def no_contacts_in_proposal():
    s = (RUN / "proposal.json").read_text()
    e = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", s)
    ph = re.findall(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", s)
    return {"emails": e, "phones": ph}, not e and not ph


def covered_observed():
    c = json.loads((RUN / "check.json").read_text())
    p = json.loads((RUN / "proposal.json").read_text())
    obs = {r["item"] for r in c["results"] if r["claim"] == "observation" and r["verdict"] == "OK"}
    return {"covered": p["decision_covers"], "observation_ok": sorted(obs & set(p["decision_covers"]))}, set(p["decision_covers"]) <= obs


def churn_rates():
    caps = json.loads((ROOT / "evidence/churn/databricks_ids.json").read_text())["captures"]
    o, n = set(caps[0]["ids"]), set(caps[1]["ids"])
    d = {str(j["id"]) for j in raw(CAPS[0])["jobs"]}
    t = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    days1 = (t(caps[1]["observed_utc"]) - t(caps[0]["observed_utc"])).total_seconds() / 86400
    days2 = (t(side(CAPS[0])["observed_utc"]) - t(caps[1]["observed_utc"])).total_seconds() / 86400
    r1, r2 = 100 * len(o - n) / len(o) / days1, 100 * len(n - d) / len(n) / days2
    v = {"oct30": len(o), "nov10": len(n), "dec6": len(d), "absent_oct30_to_nov10": len(o - n), "absent_nov10_to_dec6": len(n - d),
         "percent_per_day": [round(r1, 2), round(r2, 2)]}
    return v, (len(o), len(o - n), len(n), len(n - d)) == (902, 75, 920, 211) and 0.7 <= r1 <= 0.9 and 0.7 <= r2 <= 0.9


def corrected_proposal():
    run = ROOT / "out/runs/corrected"
    p = json.loads((run / "proposal.json").read_text())
    c = json.loads((run / "check.json").read_text())
    fp = canon_sha(p)
    prod = json.loads((RUN / "proposal.json").read_text())
    same_cover = p["decision_covers"] == prod["decision_covers"]
    pay = [e["text"] for it in p["covered"] for cl in it["claims"] if cl["field"] == "pay" for e in cl["evidence"]]
    return {"fingerprint": fp, "check": c["status"], "same_covers_as_original": same_cover, "pay_quotes": pay}, \
        fp == (run / "fingerprint.txt").read_text().strip() == "3c7397bdec11326666c1d5877a392d45a739f8dfc99fb2637f85a9f660468e95" \
        and c["status"] == "PASS" and same_cover and pay == ["$153,000—$296,000 USD", "$153,000—$376,000 USD"]


def aditya_decision():
    d = json.loads((ROOT / "decisions/D-20261210-01.json").read_text())
    g1 = json.loads((ROOT / "evidence/decisions/gate_D-20261210-01_vs_production.json").read_text())
    g2 = json.loads((ROOT / "evidence/decisions/gate_D-20261210-01_vs_corrected.json").read_text())
    return {"outcome": d["outcome"], "decided_utc": d["decided_utc"], "vs_original": g1["status"], "vs_corrected": g2["status"]}, \
        d["outcome"] == "defer" and d["reviewer_kind"] == "human" and g1["status"] == "DEFERRED" and g2["status"] == "STALE"


def pm2_result():
    base = ROOT / "evidence/controlled_failure_2"
    obs = json.loads((base / "before_fix_observed/RESULT.json").read_text())["before_fix"]
    fin = json.loads((base / "formal/RESULT.json").read_text())
    qe = fin["Q-e (after the fix)"]
    v = {"before_fix_observed": {k: obs[k]["holds"] for k in obs}, "checker_before_fix": obs["Q-b"]["check_status"],
         "gate_before_fix": obs["Q-c"]["status"], "manifest_not_ok": obs["Q-d"]["not_ok"], "after_fix_gate": qe["gate_on_saved_tampered_proposal"],
         "run_refused": bool(qe["run_refused"]), "before_fix_reproduced": qe["before_fix_state_reproduced_byte_for_byte"]}
    return v, all(obs[k]["holds"] for k in obs) and qe["holds"] and qe["before_fix_state_reproduced_byte_for_byte"] is True \
        and obs["Q-b"]["check_status"] == "PASS" and obs["Q-c"]["status"] == "APPROVED"


def pm2_review_variants():
    d = ROOT / "evidence/controlled_failure_2/review_variants"
    before, after = (d / "tests_before_fix.txt").read_text(), (d / "tests_after_fix.txt").read_text()
    nb, na = before.count("... FAIL"), after.count("... ok")
    return {"before_fix_FAIL": nb, "after_fix_ok": na}, nb == 5 and na == 5 and "FAILED (failures=5)" in before and after.rstrip().endswith("OK")


CHECKS = {f.__name__: f for f in (total_postings, filter_tally, screen_tally, eval_tally, eval_disagreements, covered_keys,
                                  s50_raw_fields, check_status, fingerprint_and_expiry, failure_result, test_log,
                                  review_fix_tests, eval_without_A1, churn_rates, corrected_proposal, aditya_decision, pm2_result, pm2_review_variants,
                                  no_contacts_in_proposal, covered_observed)}


def main():
    g = json.loads((ROOT / "claims/graph.json").read_text())
    results, all_ok = {}, True
    for name, f in CHECKS.items():
        try:
            val, ok = f()
        except Exception as e:  # a missing record is a failed recomputation, reported, not hidden
            val, ok = {"error": repr(e)}, False
        results[name] = (val, ok)
        all_ok &= ok
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {json.dumps(val, ensure_ascii=False)[:300]}")
    md = ["# Claim-to-evidence graph", "",
          "*Generated by `python3 scripts/check_claims.py` from [`graph.json`](graph.json). Do not edit by hand.*",
          "",
          "- **What it covers:** every consequential claim of the final report (README, \"Final report\").",
          "- **How it was built:** the claims were first written as draft v0 ([`history/final_report_v0_draft.md`](history/final_report_v0_draft.md), commit `d2169f24`). Each was then traced to a record.",
          "- **Recompute:** every recomputation re-derives the number from the records, using code that imports nothing from `js5`.", "",
          "| ID | Final-report wording (v1) | Date | Evidence: record → locator | Recompute | Status |",
          "|---|---|---|---|---|---|"]
    for c in g["claims"]:
        ev = "<br>".join(f"`{e['record']}` → {e['locator']}" for e in c["evidence"])
        rc = "<br>".join(f"`{n}`: {'OK' if results[n][1] else 'FAIL'}" for n in c["recompute"]) or "—"
        wording = c["v1"] if c["v1"] else f"**removed** (v0 sentence {c['v0']})"
        md.append(f"| {c['id']} | {wording} | {c['date']} | {ev} | {rc} | **{c['status']}** |")
    md += ["", "## Notes on narrowed and removed claims", ""]
    md += [f"- **{c['id']}** ({c['status']}): {c['note']}" for c in g["claims"] if c.get("note")]
    md += ["", "## Recomputation output", "", "```text"]
    md += [f"{'OK  ' if ok else 'FAIL'} {n}: {json.dumps(v, ensure_ascii=False)}" for n, (v, ok) in results.items()]
    md += ["```", ""]
    (ROOT / "claims/CLAIMS.md").write_text("\n".join(md), encoding="utf-8")
    print("all recomputations match" if all_ok else "SOME RECOMPUTATIONS FAILED")
    return 0 if all_ok else 3


if __name__ == "__main__":
    sys.exit(main())
