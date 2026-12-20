"""CONTRACT §9: evaluate a finished run against my committed held-out labels.

    python -B scripts/evaluate.py --run live-3 [--labels eval/heldout_labels.json]

Writes out/eval/<run>/report.json and report.md. Reads only saved files; no network, no LLM, no gate.

Measures (all from §9):
- the pass line: APPLY-TAILOR precision on the held-out set, "cannot judge" under 10 APPLY verdicts, 95% Wilson;
- company-level agreement: my verdict labels against SponsorScout's, as a confusion table;
- posting-level agreement: my qualifies-yes/no label for each held-out posting against the code's decision,
  with a 95% Wilson interval, and the disagreements listed;
- coverage on the 123 (approved boards, verdict counts), reported separately;
- APPLY-TAILOR from R versus from H only; the LLM second-opinion disagreement rate;
- the "does not work" checks that code can make (traceability, replay, unapproved boards, excluded locations,
  contact details). The controlled failure is reported in experiments/CONTROLLED_FAILURE.md.
"""
import argparse
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sponsorscout import gates, mask, rules, stages, util, verdict as V  # noqa: E402
from sponsorscout.run import Run  # noqa: E402

VERDICTS = ["APPLY-TAILOR", "SKIP", "NETWORK", "MANUAL-CHECK"]
PASS = 0.9
MIN_APPLY = 10


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def code_postings(run):
    """posting id -> the code's evaluation, for every posting on an approved board (same code as stage 3)."""
    proposals = run.read_json("proposals.json")["proposals"]
    decisions = gates.valid_decisions(run, proposals)
    excluded = util.read_json(run.path("persona.json")).get("exclude_posting_location_patterns") or []
    evals, _, _ = V.evaluate_boards(run, proposals, decisions, excluded)
    return {e["id"]: e for e in evals}, decisions, proposals


def _audit_row(r, proposals, decisions):
    """An audit 'yes' row, cross-checked against this run: was that same board proposed, and what did I decide at G1?
    Matched on the company and the board's slug (the last part of the URL), so job-boards.greenhouse.io/x and
    boards.greenhouse.io/x are the same board. Facts only; the audit label itself is never changed."""
    slug = (r["board_url"] or "").rstrip("/").rsplit("/", 1)[-1].lower()
    hit = next((p for p in proposals if p["company"] == r["company"] and p["slug"].lower() == slug), None)
    row = {"company": r["company"], "board_url": r["board_url"], "proposed_in_this_run": hit is not None}
    if hit:
        row.update({"proposed_url": hit["board_url"], "my_g1": decisions[gates.board_key(hit)]["decision"],
                    "postings_at_fetch": hit.get("posting_count")})
    return row


def evaluate(run, labels, replay_report=None, scan_paths=()):
    companies = run.read_json("companies.json")["companies"]
    rows = {r["company"]: r for r in run.read_json("verdicts.json")["verdicts"]}
    cards = {n: run.read_json(f"cards/{util.company_key(n)}.json") for n, r in rows.items() if r["status"] == "decided"}
    posts, decisions, proposals = code_postings(run)
    held = [c["company_name"] for c in companies if c.get("set") == "heldout"]
    dev = [c["company_name"] for c in companies if c.get("set") != "heldout"]
    lab_c, lab_p = labels.get("companies", {}), labels.get("postings", {})
    rep = {"run_id": run.run_id, "labels_sha256": labels.get("_sha256"), "verdicts_stop": run.read_json("verdicts.json")["stop"]}

    # pass line: each held-out APPLY verdict is right if a posting the code qualified is labeled "qualifies"
    applies = [n for n in held if rows.get(n, {}).get("verdict") == "APPLY-TAILOR"]
    right = []
    for n in applies:
        boards = {p["board_url"] for p in proposals if p["company"] == n}
        q = [pid for pid, e in posts.items() if e["qualifies"] and e["board_url"] in boards]
        right.append({"company": n, "code_qualifying_postings": q,
                      "right": any(lab_p.get(pid, {}).get("qualifies") for pid in q)})
    k = sum(r["right"] for r in right)
    rep["pass_line"] = {
        "apply_verdicts": len(applies), "right": k,
        "proportion": round(k / len(applies), 3) if applies else None, "wilson95": wilson(k, len(applies)),
        "result": ("cannot judge" if len(applies) < MIN_APPLY else ("pass" if k / len(applies) >= PASS else "fail")),
        "definition": ("right = at least one posting the code qualified is labeled 'yes' in my pass 2, which covers "
                       "CONTRACT §9's title, seniority, years, location and exclusion conditions; §9's 'real' and "
                       "'on the company's own board' rest on my G1 approval of the board, not on a posting label"),
        "per_company": right}

    # company-level confusion: rows = my label, columns = SponsorScout
    conf = {a: Counter() for a in VERDICTS + ["(unlabeled)"]}
    for n in held:
        mine = lab_c.get(n, {}).get("verdict", "(unlabeled)")
        theirs = rows.get(n, {}).get("verdict") or "not reached"
        conf.setdefault(mine, Counter())[theirs] += 1
    agree = sum(conf[v][v] for v in VERDICTS)
    # baseline: what always answering the most common label would score
    common, common_n = Counter(lab_c.get(n, {}).get("verdict", "(unlabeled)") for n in held).most_common(1)[0] if held else (None, 0)
    rep["company_agreement"] = {"agree": agree, "of": len(held), "wilson95": wilson(agree, len(held)),
                                "constant_baseline": {"verdict": common, "agree": common_n},
                                "confusion_label_by_code": {a: dict(c) for a, c in conf.items() if c}}

    # posting-level agreement over every labeled held-out posting
    cells, disagreements, missing = Counter(), [], []
    checked = Counter()                     # only the postings I marked "check" in pass 1 and read in full
    for pid, lab in lab_p.items():
        e = posts.get(pid)
        if e is None:
            missing.append(pid)
            continue
        cells[(lab["qualifies"], e["qualifies"])] += 1
        if (lab.get("pass1") or "").lower() == "check":
            checked[lab["qualifies"] == e["qualifies"]] += 1
        if lab["qualifies"] != e["qualifies"]:
            why = ("title" if not e["title_rule"]["ok"] else "years" if not e["years_rule"]["ok"] else
                   "location" if not e["location_rule"]["ok"] else "exclusion" if e["exclusion_rule"]["excluded"] else "-")
            disagreements.append({"posting_id": pid, "company": lab["company"], "title": e["title"],
                                  "mine": lab["qualifies"], "code": e["qualifies"], "code_failed_on": why,
                                  "my_reason": lab.get("reason")})
    n = sum(cells.values())
    a = cells[(True, True)] + cells[(False, False)]
    rep["posting_agreement"] = {
        "agree": a, "of": n, "wilson95": wilson(a, n),
        "both_yes": cells[(True, True)], "both_no": cells[(False, False)],
        "i_yes_code_no": cells[(True, False)], "i_no_code_yes": cells[(False, True)],
        "code_misses_by_rule": dict(Counter(d["code_failed_on"] for d in disagreements if d["mine"])),
        "disagreements": disagreements, "labels_without_a_saved_posting": missing,
        "checked_in_full": {"agree": checked[True], "of": sum(checked.values()),
                            "wilson95": wilson(checked[True], sum(checked.values()))}}

    # coverage on the 123 and verdict counts, reported separately
    def coverage(names):
        approved = {n for n in names if any(p["company"] == n and decisions[gates.board_key(p)]["decision"] == "approve"
                                           for p in proposals)}
        return {"companies": len(names), "with_a_proposed_board": len({p["company"] for p in proposals} & set(names)),
                "with_an_approved_board": len(approved),
                "verdicts": dict(Counter(rows.get(n, {}).get("verdict") or "not reached" for n in names))}
    rep["coverage"] = {"dev": coverage(dev), "heldout": coverage(held)}

    # APPLY from R or from H only; the LLM disagreement rate
    ap = [c for c in cards.values() if c["verdict"] == "APPLY-TAILOR"]
    rep["apply_source"] = {"from_R": sum(1 for c in ap if c["recent_filing_count"]),
                           "from_H_only": sum(1 for c in ap if not c["recent_filing_count"])}
    so = [n for n in cards if run.exists(f"llm/second_opinion/{util.company_key(n)}.json")]
    dis = [n for n in so if cards[n]["rule"] == 1 and cards[n]["manual_check"]["llm_disagreement"]]
    rep["llm_second_opinion"] = {"companies_sent": len(so), "disagreed": len(dis),
                                 "rate": round(len(dis) / len(so), 3) if so else None, "companies": dis}

    # the unresolved audit (§9), once I've filled in eval/audit.csv
    audit_csv = util.ROOT / "eval" / "audit.csv"
    if audit_csv.exists():
        import csv
        with open(audit_csv, encoding="utf-8-sig", newline="") as f:
            ar = [r for r in csv.DictReader(f)]
        done = [r for r in ar if (r.get("board_missed") or "").strip().lower() in ("yes", "no")]
        missed = [r for r in done if r["board_missed"].strip().lower() == "yes"]
        pool = util.read_json(util.ROOT / "eval" / "audit_companies.json")["pool_size"]
        wi = wilson(len(missed), len(done))
        rep["unresolved_audit"] = {"checked": len(done), "could_not_check": len(ar) - len(done),
                                   "missed_boards": len(missed), "wilson95": wi,
                                   "pool": pool, "estimated_missed_in_pool": [round(x * pool, 1) for x in wi] if wi else None,
                                   "missed": [_audit_row(r, proposals, decisions) for r in missed]}
        never = [m for m in rep["unresolved_audit"]["missed"] if not m["proposed_in_this_run"]]
        wn = wilson(len(never), len(done))
        rep["unresolved_audit"]["never_proposed"] = {
            "count": len(never), "wilson95": wn,
            "estimated_in_pool": [round(x * pool, 1) for x in wn] if wn else None}

    # "does not work" checks that code can make
    checks = {}
    untraced = [c["company"] for c in ap if not (c["boards"] and all(len(b["evidence_sha256"]) == 64 for b in c["boards"])
                                                and (c["recent_h1b_filings"] or c["h_entry"]))]
    checks["every APPLY traces to a filing or H entry, a board URL and a SHA-256"] = not untraced
    unapproved = [c["company"] for c in ap if not any(b["decision"] == "approve" and b["decision_valid"] for b in c["boards"])]
    checks["no APPLY from a board I didn't approve"] = not unapproved
    excluded = util.read_json(run.path("persona.json")).get("exclude_posting_location_patterns") or []
    bad_loc = [p["title"] for c in ap for p in c["postings"] if p["qualifies"] and not rules.location_rule(p["location"], excluded)["ok"]]
    checks["no APPLY posting in a listed excluded location"] = not bad_loc
    leaks = mask.scan_paths([p for p in scan_paths if Path(p).exists()])
    checks["no contact detail in SponsorScout's own outputs"] = not leaks
    if replay_report is not None:
        checks["replay of the run gives done"] = replay_report["reason"] == "done"
    result = rep["pass_line"]["result"]
    checks["APPLY precision not below 9 in 10"] = None if result == "cannot judge" else result == "pass"
    rep["does_not_work_checks"] = {"checks": checks, "untraced": untraced, "unapproved": unapproved,
                                   "excluded_location_postings": bad_loc, "contact_detail_hits": [h for _, h in leaks][:5],
                                   "controlled_failure": "reported in experiments/CONTROLLED_FAILURE.md"}
    return rep


def markdown(rep) -> str:
    pl, ca, pa = rep["pass_line"], rep["company_agreement"], rep["posting_agreement"]
    L = [f"# Evaluation: run {rep['run_id']}", "",
         f"Generated by `scripts/evaluate.py` from saved files only. Labels SHA-256: `{rep['labels_sha256']}`.", "",
         "## Pass line (held-out, APPLY-TAILOR precision)", "",
         f"- APPLY-TAILOR verdicts: **{pl['apply_verdicts']}**; right: **{pl['right']}**; "
         f"proportion: {pl['proportion']}; 95% Wilson: {pl['wilson95']}",
         f"- Result: **{pl['result']}** (needs at least {MIN_APPLY} APPLY verdicts and 9 in 10 right)",
         f"- Definition: {pl['definition']}", "",
         "## Company-level agreement (held-out)", "",
         f"Agree on **{ca['agree']} of {ca['of']}** (95% Wilson {ca['wilson95']}). Rows: my label; columns: SponsorScout.", "",
         f"Baseline: always answering {ca['constant_baseline']['verdict']} would agree on "
         f"**{ca['constant_baseline']['agree']} of {ca['of']}**.", "",
         "| my label \\ SponsorScout | " + " | ".join(VERDICTS + ["not reached"]) + " |",
         "|---|" + "---|" * (len(VERDICTS) + 1)]
    for lab, row in ca["confusion_label_by_code"].items():
        L.append(f"| {lab} | " + " | ".join(str(row.get(v, 0)) for v in VERDICTS + ["not reached"]) + " |")
    L += ["", "## Posting-level agreement (held-out)", "",
          f"Agree on **{pa['agree']} of {pa['of']}** postings (95% Wilson {pa['wilson95']}). Most are titles that are "
          "plainly not data jobs, which any rule gets right, so this figure flatters the code.", "",
          f"On the **{pa['checked_in_full']['of']}** postings I marked `check` in pass 1 and read in full: agree on "
          f"**{pa['checked_in_full']['agree']} of {pa['checked_in_full']['of']}** "
          f"(95% Wilson {pa['checked_in_full']['wilson95']}).", "",
          "| | code: qualifies | code: doesn't |", "|---|---|---|",
          f"| me: qualifies | {pa['both_yes']} | {pa['i_yes_code_no']} |",
          f"| me: doesn't | {pa['i_no_code_yes']} | {pa['both_no']} |", "",
          f"Postings I said qualify but the code rejected, by the rule that rejected them: {pa['code_misses_by_rule'] or 'none'}", ""]
    if pa["disagreements"]:
        L += ["| posting | company | title | me | code | code failed on | my reason |", "|---|---|---|---|---|---|---|"]
        L += [f"| `{d['posting_id']}` | {d['company']} | {d['title']} | {d['mine']} | {d['code']} | {d['code_failed_on']} | {d['my_reason'] or ''} |"
              for d in pa["disagreements"]]
    cv = rep["coverage"]
    L += ["", "## Coverage (observed; says nothing about correctness)", "",
          "| set | companies | proposed board | approved board | verdicts |", "|---|---|---|---|---|"]
    for s in ("dev", "heldout"):
        c = cv[s]
        L.append(f"| {s} | {c['companies']} | {c['with_a_proposed_board']} | {c['with_an_approved_board']} | "
                 + ", ".join(f"{k} {v}" for k, v in sorted(c["verdicts"].items())) + " |")
    so = rep["llm_second_opinion"]
    L += ["", "## Where APPLY-TAILOR came from, and the LLM", "",
          f"- APPLY-TAILOR from a recent filing (R): {rep['apply_source']['from_R']}; from 80 Days history only (H): "
          f"{rep['apply_source']['from_H_only']}",
          f"- Second opinion: {so['companies_sent']} companies sent, {so['disagreed']} disagreements (rate {so['rate']})",
          ""]
    au = rep.get("unresolved_audit")
    if au:
        L += ["## Unresolved audit (CONTRACT §9)", "",
              f"- Sampled {au['checked'] + au['could_not_check']}; could not check {au['could_not_check']} "
              f"(marked unknown); checked {au['checked']}.",
              f"- Of the {au['checked']} checked, boards SponsorScout missed: **{au['missed_boards']}** (95% Wilson {au['wilson95']})",
              f"- Scaled to the {au['pool']} unresolved companies: about {au['estimated_missed_in_pool']} missed boards",
              f"- Of those {au['missed_boards']}, never proposed by SponsorScout in this run: **{au['never_proposed']['count']}** "
              f"(95% Wilson {au['never_proposed']['wilson95']}; scaled: about {au['never_proposed']['estimated_in_pool']}). "
              "The others were proposed and did not become approved boards at my G1:", ""]
        L += ["| company | board I found | proposed in this run | my G1 | postings at fetch |", "|---|---|---|---|---|"]
        L += [f"| {m['company']} | {m['board_url']} | {'yes' if m['proposed_in_this_run'] else 'no'} | "
              f"{m.get('my_g1', '-')} | {m.get('postings_at_fetch', '-')} |" for m in au["missed"]]
        L += [""]
    L += ["## \"Does not work\" checks (CONTRACT §9)", ""]
    for name, ok in rep["does_not_work_checks"]["checks"].items():
        L.append(f"- {'CANNOT JUDGE' if ok is None else 'PASS' if ok else 'FAIL'}: {name}")
    L.append(f"- Controlled failure: {rep['does_not_work_checks']['controlled_failure']}.")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--labels", type=Path, default=ROOT / "eval" / "heldout_labels.json")
    a = ap.parse_args(argv)
    out = ROOT / "out"
    run = Run(out / "runs" / a.run, out, util.Clock())
    labels = util.read_json(a.labels)
    labels["_sha256"] = util.sha256_file(a.labels)
    replay = stages.replay(run)
    rep = evaluate(run, labels, replay, [run.dir, out / "state", out / "extract"])
    util.write_json(out / "eval" / a.run / "report.json", rep, out)
    util.write_bytes(out / "eval" / a.run / "report.md", markdown(rep).encode("utf-8"), out)
    print(markdown(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
