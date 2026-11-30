"""S3, the draft summary, S5 and S8's view of them (PLAN.md v2.1 §1 S3, S5, S8, §3, §4;
EVIDENCE_MATRIX.md v1.3 §2-§4; CONTRACT.md v0.13-v0.16; GATE.md v0.6 §2).

The order inside a run, after S1 and S2:
1. S3: FILTER.md v2.1 (agent/filter.py with V2_OPTIONS) on this run's new postings. No model call.
2. The trace: S2's lists and S3's verdicts, saved as output/trace_<UTC>.json.
3. The draft summary, written from S1-S3's outputs before S5 runs, as output/draft_summary_<UTC>.json:
   per board, fetched, new, still live and gone (CONTRACT v0.14 item 16); per new posting, its
   title, URL, location (or "not stated") and a liveness claim; per new shortlisted posting, the
   shortlist's lines as EVIDENCE_MATRIX v1.3 words them and the quote producer's quotes.
4. A seeded run's planted step, when one is used, writes a planted copy of the draft (never
   overwriting the draft) and S5 reads that copy.
5. S5 reads the draft back from its file, the saved responses from evidence/, the prior state
   from its file and S2's lists from the trace, runs every check in agent/checks.py on every
   claim, and the liveness lookups (agent/lookup.py) when every board was fetched live. Its
   results are saved as output/checks_<UTC>.json.
6. S8's view (s8_summary): only what S5 supported is stated as fact; every other claim carries its
   label, and a contradicted claim is withdrawn with the value claimed and the value found.

checks.py stays separate code: this module hands it saved bytes and claims, never the producer's
own reading.
"""

import hashlib
import json

from . import DOCUMENTS
from . import checks as C
from . import filter as F
from .lookup import LIST_ONLY, UNCHECKED, Lookups, check_liveness
from .quotes import NOT_STATED, produce

GREENHOUSE = "greenhouse:"
COUNT_NAMES = ("fetched", "new", "still live", "gone")
# EVIDENCE_MATRIX §3's labels, as S8 prints them. Insufficient is reported as "I cannot tell".
REPORT_LABELS = {C.INSUFFICIENT: "I cannot tell", C.UNCHECKED: "unchecked", C.DISPUTED: "disputed",
                 LIST_ONLY: "list-only", "not stated": "not stated"}


class PlantRefused(Exception):
    """The planted step cannot run: it changes nothing and the run is refused before any fetch or write."""


# ---------------------------------------------------------------- S3

def run_s3(diffs, postings_by_board, persona):
    """FILTER.md v2.1 on every new posting of every board with a full valid response.
    Returns (records, shortlist): records in board order, the shortlist in F8 order."""
    records = []
    for diff in diffs:
        if diff.status != "ok" or diff.held or not diff.new:
            continue
        by_id = {}
        for posting in postings_by_board.get(diff.board, ()):
            by_id.setdefault(posting["posting_id"], posting)
        for posting_id in diff.new:
            record = F.judge(by_id[posting_id], persona, F.V2_OPTIONS)
            record["board_key"] = diff.board
            records.append(record)
    return records, F.rank(records)


# ---------------------------------------------------------------- the trace and the draft

def trace_data(stamp, diffs, records, shortlist):
    """S2's lists and S3's verdicts, as saved before the draft (no posting text but ids)."""
    keep = ("board_key", "posting_id", "verdict", "C1", "C2", "C3", "C4", "C4_reason", "score", "title_match",
            "location_match", "skills_found", "missing", "years_matched")
    return {"run": f"trace_{stamp}", "filter": "FILTER.md v2.1 (agent/filter.py V2_OPTIONS)",
            "boards": {d.board: {"status": d.status, "baseline": d.baseline, "held": d.held, "reason": d.reason,
                                 "fetched": d.fetched, "new": d.new, "still_live": d.still_live, "gone": d.gone,
                                 "listed": d.listed, "source": d.source} for d in diffs},
            "verdicts": [{k: r[k] for k in keep if k in r} for r in records],
            "shortlist": [[r["board_key"], r["posting_id"]] for r in shortlist]}


def _location(posting):
    place = posting.get("location")
    name = place.get("name") if isinstance(place, dict) else None
    return name if isinstance(name, str) and name.strip() else NOT_STATED


def _shortlist_claims(record, posting, max_years):
    """The shortlist's lines as EVIDENCE_MATRIX v1.3 words them, and the quotes (E1)."""
    claims = [{"row": "The title names a target role", "term": t, "claim": f"The title names a target role: {t}."}
              for t in record["title_match"]]
    claims.append({"row": "The title has no seniority word", "claim": "The title has no seniority word."})
    if record.get("years_matched"):
        claims.append({"row": "Years", "restated": False,
                       "claim": f"The posting asks for no more than {max_years} years of experience."})
    else:
        claims.append({"row": "Years", "restated": True, "claim": "The text states no number of years."})
    claims += [{"row": "The text mentions {skill}", "skill": s, "claim": f"The text mentions {s}."}
               for s in record["skills_found"]]
    claims += [{"row": "Location", "term": t, "value": _location(posting), "claim": f"The location is workable: {t}."}
               for t in record["location_match"]]
    made = produce(posting)
    for kind, row in (("pay", "Pay"), ("work_authorization", "Work authorization or sponsorship")):
        quotes = made[kind]
        claims.append({"row": row, "kind": kind, "quotes": quotes,
                       "claim": f"{row}: " + (NOT_STATED if quotes == NOT_STATED else
                                              " ".join(q["sentence"] for q in quotes))})
    return claims


def draft_data(stamp, lines, diffs, records, shortlist, postings_by_board, max_years):
    """The draft summary (EVIDENCE_MATRIX v1.1 E4): written from S1-S3's outputs, before S5."""
    by_board = {d.board: d for d in diffs}
    boards = []
    for line in lines:
        entry = {"board": line["board"], "status": line["status"], "line": line["line"]}
        diff = by_board.get(line["board"])
        if line["status"] == "ok" and diff is not None and not diff.held:
            entry["counts"] = {"fetched": diff.fetched, "new": len(diff.new), "still live": len(diff.still_live),
                               "gone": len(diff.gone)}
            entry["gone_ids"] = list(diff.gone)
        boards.append(entry)
    on_list = {(r["board_key"], r["posting_id"]): n for n, r in enumerate(shortlist, start=1)}
    verdicts = {(r["board_key"], r["posting_id"]): r for r in records}
    postings = []
    for diff in diffs:
        if diff.status != "ok" or diff.held:
            continue
        by_id = {}
        for posting in postings_by_board.get(diff.board, ()):
            by_id.setdefault(posting["posting_id"], posting)
        for posting_id in diff.new:
            posting, key = by_id[posting_id], (diff.board, posting_id)
            record = verdicts[key]
            entry = {"board": diff.board, "id": posting_id, "verdict": record["verdict"],
                     "shortlist_position": on_list.get(key),
                     "claims": [{"row": "New", "claim": f"New on {diff.board}."},
                                {"row": "Title", "value": posting.get("title"), "claim": f"Title: {posting.get('title')}"},
                                {"row": "URL", "value": posting.get("absolute_url"),
                                 "claim": f"URL: {posting.get('absolute_url') or NOT_STATED}"},
                                {"row": "Location", "value": _location(posting), "claim": f"Location: {_location(posting)}"},
                                {"row": "Still live", "list_says": "live", "claim": f"Live on {diff.board}'s list."}]}
            if key in on_list:
                entry["claims"] += _shortlist_claims(record, posting, max_years)
            postings.append(entry)
    postings.sort(key=lambda p: (p["shortlist_position"] is None, p["shortlist_position"] or 0, p["board"], p["id"]))
    for posting in postings:
        for number, claim in enumerate(posting["claims"], start=1):
            claim["id"] = f"{posting['board']}/{posting['id']}#{number}"
    return {"run": f"draft_summary_{stamp}", "written_before": "S5", "documents": dict(DOCUMENTS),
            "boards": boards, "postings": postings,
            "shortlist": [[r["board_key"], r["posting_id"]] for r in shortlist]}


def plant(draft, board, number):
    """The planted step (EVIDENCE_MATRIX §4): a copy of the draft with one board's new count
    replaced by number, marked constructed. The copy carries only the marker, the board and the
    planted number, never the honest one (Prasad, 2026-11-27): a check that could read the honest
    number from the file it checks would not be a check. The honest draft is left as written."""
    planted = json.loads(json.dumps(draft))
    entry = next((b for b in planted["boards"] if b["board"] == board), None)
    if entry is None or "counts" not in entry:
        status = "not in this run" if entry is None else f"{entry['status']}: {entry['line']}"
        raise PlantRefused(f"{board} has no new count in this run's draft to plant into ({status})")
    entry["counts"]["new"] = number
    planted["planted"] = {"constructed": True, "board": board, "count": "new", "planted": number,
                          "note": "constructed: seeded run (a)'s planted error (EVIDENCE_MATRIX.md v1.3 §4)"}
    planted["run"] = draft["run"] + "_planted"
    return planted


# ---------------------------------------------------------------- S5

def _result(claim, board, posting_id, result, row=None):
    """One saved check result: the claim, its label and the evidence it rests on."""
    return {"claim_id": claim.get("id"), "board": board, "id": posting_id, "row": row or claim["row"],
            "claim": claim["claim"], "label": result.label, "check": result.check, "detail": result.detail,
            "spans": result.spans, "claimed": result.extra.get("claimed"), "found": result.extra.get("found"),
            "extra": {k: v for k, v in result.extra.items() if k not in ("claimed", "found")}}


def _plain(claim, board, posting_id, label, check, detail, claimed=None, found=None, evidence=None):
    return {"claim_id": claim.get("id"), "board": board, "id": posting_id, "row": claim["row"], "claim": claim["claim"],
            "label": label, "check": check, "detail": detail, "spans": [], "claimed": claimed, "found": found,
            "extra": {"evidence": evidence} if evidence else {}}


def _years_result(claim, result):
    """The draft's years line against check_years: as worded, or restated (EVIDENCE_MATRIX years row)."""
    if not claim.get("restated"):
        return result
    if result.restated is not None:
        return result.restated
    if result.label in (C.SUPPORTED, C.CONTRADICTED):
        # A span ties a number of years to experience: the text does state one.
        spans = ", ".join(s["text"] for s in result.spans)
        return C.Result(claim["claim"], "span lookup: stated years", C.CONTRADICTED,
                        f"the text states a number of years: {spans}", result.spans,
                        extra={"claimed": "no number of years", "found": spans})
    return result


def check_posting_claims(posting, raw, target_titles, max_years, recount):
    """Every claim on one draft posting except liveness, through agent/checks.py."""
    board, posting_id, out = posting["board"], posting["id"], []
    for claim in posting["claims"]:
        row = claim["row"]
        if row == "Still live":
            continue
        if raw is None:
            out.append(_plain(claim, board, posting_id, C.UNCHECKED, "none", "no saved response could be read"))
        elif row == "New":
            new = recount.new if recount else []
            if posting_id in new:
                out.append(_plain(claim, board, posting_id, C.SUPPORTED, "recount", "in the recount's new list"))
            else:
                found = "already seen" if recount and posting_id in recount.still_live else "not in the response"
                out.append(_plain(claim, board, posting_id, C.CONTRADICTED, "recount",
                                  f"the recount does not find it new: {found}", claimed="new", found=found))
        elif row == "Title":
            out.append(_result(claim, board, posting_id, C.check_title(board, raw, posting_id, claim["value"])))
        elif row == "URL":
            out.append(_result(claim, board, posting_id, C.check_url(board, raw, posting_id, claim["value"])))
        elif row == "Location":
            out.append(_result(claim, board, posting_id,
                               C.check_location(board, raw, posting_id, claim["value"], term=claim.get("term"))))
        elif row == "The title names a target role":
            out.append(_result(claim, board, posting_id,
                               C.check_title_role(board, raw, posting_id, claim["term"], target_titles)))
        elif row == "The title has no seniority word":
            out.append(_result(claim, board, posting_id, C.check_no_seniority(board, raw, posting_id, target_titles)))
        elif row == "Years":
            found = _years_result(claim, C.check_years(board, raw, posting_id, max_years))
            out.append(_result(claim, board, posting_id, found))
        elif row == "The text mentions {skill}":
            out.append(_result(claim, board, posting_id, C.check_skill(board, raw, posting_id, claim["skill"]).restated))
        elif row in ("Pay", "Work authorization or sponsorship"):
            quotes = claim["quotes"]
            printed = "" if quotes == NOT_STATED else " ".join(q["sentence"] for q in quotes)
            result = C.check_quotes(board, raw, posting_id, claim["kind"], quotes, printed=printed)
            saved = _result(claim, board, posting_id, result)
            if quotes == NOT_STATED and result.label == C.SUPPORTED:
                saved["label"] = "not stated"  # EVIDENCE_MATRIX §3: a claim about the text, never a fact
            out.append(saved)
        else:
            raise ValueError(f"no check for the draft's row {row!r}")
    return out


def lookup_order(draft):
    """Liveness claims in lookup order (build 3): new shortlisted Greenhouse postings, then the
    Greenhouse ids S2 marked gone this run, then the other new Greenhouse postings; Ashby last,
    since it has no lookup and is list-only."""
    shortlisted, gone, other, ashby = [], [], [], []
    for posting in draft["postings"]:
        claim = next(c for c in posting["claims"] if c["row"] == "Still live")
        item = {"board": posting["board"], "id": posting["id"], "list_says": "live", "claim": claim}
        if not posting["board"].startswith(GREENHOUSE):
            ashby.append(item)
        elif posting["shortlist_position"] is not None:
            shortlisted.append(item)
        else:
            other.append(item)
    for board in draft["boards"]:
        for posting_id in board.get("gone_ids", ()):
            claim = {"id": f"{board['board']}/{posting_id}#gone", "row": "Still live",
                     "claim": f"Gone from {board['board']}'s list."}
            item = {"board": board["board"], "id": posting_id, "list_says": "gone", "claim": claim}
            (gone if board["board"].startswith(GREENHOUSE) else ashby).append(item)
    return shortlisted + gone + other + ashby


def run_s5(tools, config, draft, trace, state_path, sealed, all_live, persona, clock, started, now):
    """S5 over the draft as read from its file. Returns (results, liveness, controls, lookups or None)."""
    sources = {board: info["source"] for board, info in trace["boards"].items()
               if info["status"] == "ok" and not info["held"] and info.get("source")}
    responses = {}
    for board, source in sources.items():
        try:
            raw = tools.read(f"{config.evidence_dir}/{source['file']}")
        except OSError:
            continue
        if hashlib.sha256(raw).hexdigest() == source["sha256"]:
            responses[board] = raw
    seen, live = C.prior_sets(tools.read(state_path) if state_path else None)
    recounts = C.recount(responses, seen, sealed, prior_live=live)
    results = []
    lists_in_trace = {"new": "new", "still live": "still_live", "gone": "gone"}
    for board in draft["boards"]:
        for count in COUNT_NAMES:
            if "counts" not in board:
                break
            claim = {"id": f"{board['board']}#{count}", "row": "The summary's numbers",
                     "claim": f"{board['board']}: {count} = {board['counts'][count]}"}
            trace_list = trace["boards"].get(board["board"], {}).get(lists_in_trace.get(count, ""), None)
            result = C.check_count({"board": board["board"], "count": count, "value": board["counts"][count]},
                                   recounts, trace=trace_list if count != "fetched" else None)
            results.append(_result(claim, board["board"], None, result))
    for posting in draft["postings"]:
        results += check_posting_claims(posting, responses.get(posting["board"]), persona["target_titles"],
                                        persona["max_years_required"], recounts.get(posting["board"]))
    ordered = lookup_order(draft)
    liveness, controls, lookups = [], None, None
    if not all_live:
        for item in ordered:
            ashby = not item["board"].startswith(GREENHOUSE)
            label = LIST_ONLY if ashby else UNCHECKED
            detail = ("no lookup on ashby (CONTRACT v0.13 item 3)" if ashby else
                      "a seeded run makes no lookup: lookups run only when every board was fetched live")
            liveness.append(_plain(item["claim"], item["board"], item["id"], label, "liveness lookup", detail))
        return results + liveness, liveness, controls, lookups
    lookups = Lookups(tools, config.evidence_dir, sealed, now, clock=clock, started=started)
    lists = {board: info["listed"] for board, info in trace["boards"].items()
             if info["status"] == "ok" and not info["held"]}
    claims = [{"board": i["board"], "id": i["id"], "list_says": i["list_says"],
               "source": (sources.get(i["board"]) or {}).get("file")} for i in ordered]
    controls, found = check_liveness(lookups, config.boards, lists, claims)
    for item, result in zip(ordered, found):
        saved = _plain(item["claim"], item["board"], item["id"], result.label, "liveness lookup", result.detail,
                       claimed=item["list_says"], found=result.lookup, evidence=list(result.evidence))
        liveness.append(saved)
    return results + liveness, liveness, controls, lookups


def s7_checks(liveness):
    """S5's liveness results for S7 (CONTRACT v0.13 item 4): agreement supports the flag, a
    disagreement makes it disputed, and the rest keep their label."""
    out = {}
    for result in liveness:
        lookup = next((e["lookup"] for e in result["extra"].get("evidence") or () if "lookup" in e), None)
        out[(result["board"], result["id"])] = {"label": result["label"],
                                                "evidence": {"lookup": lookup} if lookup else None}
    return out


def checks_data(stamp, draft_file, results, controls, lookups):
    return {"run": f"checks_{stamp}", "draft": draft_file, "documents": dict(DOCUMENTS),
            "results": results,
            "controls": None if controls is None else {"passed": controls.passed, "board": controls.board,
                                                       "reason": controls.reason, "stopped": controls.stopped,
                                                       "fake": controls.fake and controls.fake.__dict__,
                                                       "known_live": controls.known_live and controls.known_live.__dict__},
            "lookups": None if lookups is None else {"used": lookups.used, "max": lookups.budget}}


# ---------------------------------------------------------------- S8

def _withdrawn(result):
    return {"claim": result["claim"], "claimed": result["claimed"], "found": result["found"],
            "check": result["check"], "detail": result["detail"]}


def _labeled(result):
    return {"claim": result["claim"], "label": REPORT_LABELS.get(result["label"], result["label"]),
            "detail": result["detail"]}


def s8_summary(draft, results, draft_file, checks_file, planted=None):
    """S8's statements: facts only where S5 supported the claim (EVIDENCE_MATRIX §3; PLAN.md §3 S5 -> S8)."""
    by_claim = {r["claim_id"]: r for r in results}
    withdrawn, boards, postings = [], [], []
    for board in draft["boards"]:
        entry = {"board": board["board"], "status": board["status"], "facts": {}, "labeled": [], "withdrawn": []}
        for count in COUNT_NAMES if "counts" in board else ():
            result = by_claim.get(f"{board['board']}#{count}")
            if result is None:
                entry["labeled"].append({"claim": f"{count} = {board['counts'][count]}", "label": "unchecked",
                                         "detail": "no check ran"})
            elif result["label"] == C.SUPPORTED:
                entry["facts"][count] = board["counts"][count]
            elif result["label"] == C.CONTRADICTED:
                entry["withdrawn"].append(_withdrawn(result))
            else:
                entry["labeled"].append(_labeled(result))
        for posting_id in board.get("gone_ids", ()):
            result = by_claim.get(f"{board['board']}/{posting_id}#gone")
            if result and result["label"] == C.SUPPORTED:
                entry.setdefault("gone_confirmed", []).append(posting_id)
            elif result and result["label"] == C.CONTRADICTED:
                entry["withdrawn"].append(_withdrawn(result))
            elif result:
                entry.setdefault("gone_labeled", []).append({"id": posting_id, **_labeled(result)})
        withdrawn += [{"board": board["board"], **w} for w in entry["withdrawn"]]
        boards.append(entry)
    for posting in draft["postings"]:
        entry = {"board": posting["board"], "id": posting["id"], "shortlist_position": posting["shortlist_position"],
                 "facts": [], "labeled": [], "withdrawn": []}
        for claim in posting["claims"]:
            result = by_claim.get(claim["id"])
            if result is None:
                entry["labeled"].append({"claim": claim["claim"], "label": "unchecked", "detail": "no check ran"})
            elif result["label"] == C.SUPPORTED:
                entry["facts"].append(claim["claim"])
            elif result["label"] == C.CONTRADICTED:
                entry["withdrawn"].append(_withdrawn(result))
            else:
                entry["labeled"].append(_labeled(result))
        withdrawn += [{"board": posting["board"], "id": posting["id"], **w} for w in entry["withdrawn"]]
        postings.append(entry)
    return {"documents": dict(DOCUMENTS), "draft_file": draft_file, "checks_file": checks_file,
            "rule": "Only claims S5 supported are stated as facts; every other claim carries its label "
                    "(EVIDENCE_MATRIX.md v1.3 §3), and a contradicted claim is withdrawn with both values.",
            "planted": planted, "boards": boards, "postings": postings, "withdrawn": withdrawn}
