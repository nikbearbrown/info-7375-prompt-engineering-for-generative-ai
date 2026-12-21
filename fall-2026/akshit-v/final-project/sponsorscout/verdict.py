"""CONTRACT §3.1: the verdict rules (checked in order; the first that applies decides) and the evidence card.

`compute` reads only saved files (stage-1 responses, my G1 decisions, the run's LCA and 80 Days rows, the saved
LLM output and the saved Form D record), so stage 3 and replay run exactly the same code on the same bytes.
"""
from sponsorscout import ats, gates, lca, mask, rules, util

WARNING = ("A past filing shows this employer filed for a role on a given date; a live posting shows a job was open "
           "when fetched. Neither means it will sponsor or hire you now.")


def company_boards(proposals, company):
    return [p for p in proposals if p["company"] == company]


def evaluate_boards(run, boards, decisions, excluded_locations):
    """Postings on approved boards (B), each through every rule. Returns (evals, fetch_problems, board_states)."""
    evals, problems, states = [], [], []
    for p in boards:
        d = decisions[gates.board_key(p)]
        states.append({"board_url": p["board_url"], "ats": p["ats"], "slug": p["slug"], "decision": d["decision"],
                       "decision_valid": d["valid"], "why_invalid": d["why"], "evidence_sha256": p["evidence_sha256"],
                       "api_company_name": p.get("api_company_name"), "from_llm_alias": p.get("from_llm_alias", False)})
        if d["decision"] != "approve":
            continue
        if not p.get("fetch_ok"):
            problems.append(f"stage-1 fetch failed for {p['board_url']}: {p.get('fetch_error')}")
            continue
        try:
            items = ats.postings(p["ats"], run.read_bytes(p["postings_file"]))
        except (ValueError, KeyError, TypeError) as e:
            problems.append(f"stage-1 response for {p['board_url']} could not be read: {type(e).__name__}")
            continue
        for item in items:
            e = rules.evaluate_posting(item, excluded_locations)
            e["id"] = f"{p['ats']}:{p['slug']}:{item['id']}"
            e["board_url"] = p["board_url"]
            e["text_masked"] = mask.mask(item["text"])
            e["text_sha256"] = util.sha256_text(e["text_masked"])
            e["title"] = mask.mask(e["title"])
            evals.append(e)
    return evals, problems, states


def second_opinion_payload(evals):
    """§7: only postings that pass the title and seniority rules, masked."""
    return [{"id": e["id"], "title": e["title"], "location": e["location"], "text_masked": e["text_masked"],
             "text_sha256": e["text_sha256"]} for e in evals if e["passes_title_seniority"]]


def decide(R, H, evals, fetch_problems, so_check, board_states):
    P = [e for e in evals if e["qualifies"]]
    E = [e for e in evals if e["would_qualify_but_excluded"]]
    has_B = any(b["decision"] == "approve" for b in board_states)
    if fetch_problems or (so_check and so_check["disagree"]):
        why = fetch_problems + (so_check["problems"] if so_check else [])
        return "MANUAL-CHECK", 1, "; ".join(why)
    if P and (R or H):
        return "APPLY-TAILOR", 2, f"{len(P)} qualifying posting(s); " + ("recent H-1B filing" if R else "80 Days data history")
    if E and not P:
        return "SKIP", 3, "every relevant posting is excluded by the sponsorship/citizenship rule"
    if not P and R:
        if not has_B:
            pending = any(b["decision"] in ("defer", "pending") for b in board_states)
            return "NETWORK", 7, "recent H-1B filing; " + ("board pending" if pending else "no approved board")
        return "NETWORK", 4, "recent H-1B filing; nothing qualifying open"
    if not P and not R:
        return "MANUAL-CHECK", 5, "no recent filing and no qualifying posting"
    return "MANUAL-CHECK", 6, "a qualifying posting, but no recent filing and no 80 Days data history"


def compute(run, company_row, proposals, decisions, excluded_locations, lca_rows, newest, llm_record, formd_record):
    name = company_row["company_name"]
    boards = company_boards(proposals, name)
    evals, fetch_problems, states = evaluate_boards(run, boards, decisions, excluded_locations)
    sent = second_opinion_payload(evals)
    so_check = None
    if sent:
        from sponsorscout import llm
        if llm_record is None:
            so_check = {"disagree": True, "problems": ["no saved second opinion for postings that needed one"]}
        else:
            if [s["text_sha256"] for s in sent] != llm_record.get("sent_text_sha256"):
                so_check = {"disagree": True, "problems": ["posting text sent to the LLM does not match the saved posting"]}
            else:
                so_check = llm.check_second_opinion(llm_record, sent, {e["id"]: e["qualifies"] for e in evals})
    company_lca = lca_rows.get(name, [])
    R = lca.recent_filings(company_lca, newest)
    H = rules.h_entry(company_row.get("top_job_titles_sponsored"))
    verdict, rule, why = decide(R, H, evals, fetch_problems, so_check, states)
    card = {
        "company": name, "verdict": verdict, "rule": rule, "why": mask.mask(why), "warning": WARNING,
        "website": company_row.get("website"),
        "recent_h1b_filings": [{k: r.get(k) for k in ("CASE_NUMBER", "VISA_CLASS", "CASE_STATUS", "DECISION_DATE",
                                                      "JOB_TITLE", "EMPLOYER_NAME", "WORKSITE_CITY", "WORKSITE_STATE")}
                               for r in R[:5]],         # worksite: premortem row 4 (two companies, one cleaned name)
        "recent_filing_count": len(R),
        "lca_window": {"newest_decision_date": newest, "from": lca.months_back(newest, lca.WINDOW_MONTHS) if newest else None},
        "h_entry": H,
        "boards": states,
        "board_status": ("approved" if any(s["decision"] == "approve" for s in states) else
                         "board pending" if any(s["decision"] in ("defer", "pending") for s in states) else
                         "no approved board"),
        "postings": [{"title": e["title"], "location": e["location"], "url": e["url"], "board_url": e["board_url"],
                      "qualifies": e["qualifies"], "title_rule": e["title_rule"]["why"],
                      "years_rule": {"ok": e["years_rule"]["ok"], "quote": mask.mask(e["years_rule"]["quote"] or "") or None},
                      "location_rule": e["location_rule"]["why"],
                      "exclusion_rule": {"excluded": e["exclusion_rule"]["excluded"],
                                         "quote": mask.mask(e["exclusion_rule"]["quote"] or "") or None},
                      "text_excerpt": e["text_masked"][:600]}
                     for e in evals if e["passes_title_seniority"] or e["would_qualify_but_excluded"]],
        "postings_on_approved_boards": len(evals),
        "manual_check": ({"rule": rule, "llm_disagreement": (so_check or {}).get("problems", []),
                          "fetch_problems": fetch_problems} if verdict == "MANUAL-CHECK" else None),
        "funding": (formd_record if formd_record else "funding: not checked") if verdict == "NETWORK" else None,
    }
    return card, sent, evals


def card_markdown(card) -> str:
    lines = [f"### {card['company']}: **{card['verdict']}** (rule {card['rule']})", "", f"> {card['warning']}", "",
             f"- Why: {card['why']}", f"- Board status: {card['board_status']}"]
    for b in card["boards"]:
        lines.append(f"  - {b['board_url']} [{b['ats']}] decision={b['decision']} evidence={b['evidence_sha256'][:16]}…")
    if card["recent_h1b_filings"]:
        for r in card["recent_h1b_filings"]:
            lines.append(f"- LCA {r['CASE_NUMBER']} {r['VISA_CLASS']} {r['CASE_STATUS']} {r['DECISION_DATE']}: "
                         f"{r['JOB_TITLE']} ({r['EMPLOYER_NAME']}; worksite {r.get('WORKSITE_CITY')}, {r.get('WORKSITE_STATE')})")
    else:
        lines.append("- No recent H-1B filing under this exact legal name")
    if card["h_entry"]:
        lines.append(f"- 80 Days sponsored title: {card['h_entry']}")
    for p in card["postings"][:8]:
        lines.append(f"- Posting: {p['title']} ({p['location']}) qualifies={p['qualifies']} — {p['title_rule']}; "
                     f"years {p['years_rule']}; {p['location_rule']}; exclusion {p['exclusion_rule']}")
    if card["funding"]:
        lines.append(f"- Funding: {card['funding'] if isinstance(card['funding'], str) else card['funding'].get('file_date')}")
    return "\n".join(lines) + "\n"
