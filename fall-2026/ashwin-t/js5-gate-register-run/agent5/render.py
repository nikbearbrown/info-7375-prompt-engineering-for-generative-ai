"""S5: render the candidate report and the candidate memory proposal.

Every line that states a fact carries its claim id in brackets, so S6 can audit the rendered line against
the raw evidence. Posting text (titles, locations, quoted wording) is rendered as a JSON string literal, so a
newline or quote inside it cannot start a new line or a fake record.
"""
from __future__ import annotations

import copy
import json


def lit(s) -> str:
    return json.dumps(s, ensure_ascii=False)


def money(n: int) -> str:
    return f"${n:,}"


def header(manifest: dict) -> str:
    return (f"Run: {manifest['run_id']} · mode: {manifest['mode']} · "
            f"memory baseline revision {manifest['baseline']['revision']}")


def report(manifest: dict, compared: dict, claims: list, checks: dict, absence: list, historical,
           baseline_boards: dict = None) -> str:
    L = ["# Run report: Job-Search Agent", header(manifest), ""]
    if manifest["mode"] != "live":
        L += ["**SEEDED: this run replays saved responses; it is not a live observation.**", ""]
    blocked = [bk for bk, b in compared["boards"].items() if not b["usable"]]
    if blocked:
        L += [f"**Partial run:** {', '.join(blocked)} not usable; memory keeps that board's earlier records unchanged.", ""]
    L += ["## Boards", ""]
    for bk, b in compared["boards"].items():
        board = bk.split("/", 1)[1]
        prev = ((baseline_boards or {}).get(bk) or {}).get("last_complete")
        seen = b["observed_utc"] if b["usable"] else (prev["observed_utc"] if prev else None)
        L.append(f"- [seen-{board}] {bk}: last complete observation {seen or 'none recorded'}")
        if b["usable"]:
            c = next(x for x in claims if x["claim_id"] == f"count-{board}")["value"]
            L.append(f"- [count-{board}] {bk}: {c['observed']} observed, {c['new']} new to memory, "
                     f"{c['still_listed']} still listed, {c['not_observed']} not observed (needs recheck) "
                     f"(check: {checks[f'count-{board}']['result']})")
        else:
            L.append(f"- [blocked-{board}] {bk}: not usable this run; see the trace and status.json")
    L += ["", "## Shortlist (inherited filter, unchanged)", ""]
    by_post = {}
    for c in claims:
        if c["posting_key"]:
            by_post.setdefault(c["posting_key"], []).append(c)
    titles = {s["key"]: s["title"] for s in compared["shortlist"]}
    if not by_post:
        L.append("No posting passed the filter this run.")
    for key, cs in by_post.items():
        L += [f"### {lit(titles[key])} ({key})", ""]
        for c in cs:
            r = checks[c["claim_id"]]["result"]
            v = c["value"]
            tag = f"- [{c['claim_id']}]"
            if c["kind"] == "listed":
                lv = checks[c["claim_id"]].get("liveness")
                if lv and lv["http_status"] is None:
                    L.append(f"{tag} Still listed: observed in the board list; the individual recheck got no response "
                             f"(check: {r})")
                elif lv:
                    L.append(f"{tag} Still listed: individually rechecked, HTTP {lv['http_status']} (check: {r})")
                else:
                    L.append(f"{tag} Still listed: observed in the board list, not individually rechecked (check: {r})")
            elif c["kind"] == "new":
                L.append(f"{tag} New to memory (baseline revision {v['memory_revision']}): "
                         f"{'yes' if v['new_vs_memory'] else 'no'} (check: {r})")
            elif c["kind"] == "location":
                L.append(f"{tag} Location: {lit(v['location_name'])} (check: {r})")
            elif c["kind"] == "remote":
                L.append(f"{tag} Remote in the location field: {'yes' if v['remote_in_location_field'] else 'no'} "
                         f"(check: {r})")
            elif c["kind"] == "pay":
                if v["ranges"]:
                    parts = [f"{money(x['min'])}–{money(x['max'])} {x['currency'] or 'currency not stated'}, "
                             f"{'per ' + x['unit'] if x['unit'] else 'unit not stated'}" for x in v["ranges"]]
                    L.append(f"{tag} Pay: {'; '.join(parts)} (check: {r})")
                else:
                    L.append(f"{tag} Pay: no range found in the posting text (check: {r})")
            elif c["kind"] == "sponsorship":
                if v["sentences"]:
                    L.append(f"{tag} Sponsorship or work-authorization wording: "
                             f"{' / '.join(lit(s) for s in v['sentences'])} (check: {r}; wording only, meaning not checked)")
                else:
                    L.append(f"{tag} Sponsorship or work-authorization wording: none found (check: {r})")
        L.append("")
    L += ["## Remembered but not seen (fresh is not true)", ""]
    if not absence and not historical:
        L.append("No remembered posting was rechecked this run.")
    for a in absence:
        L.append(f"- [absent-{a['board']}-{a['id']}] greenhouse/{a['board']}/{a['id']}: in {a['memory_label']} as "
                 f"{a['memory_status']}, seen {a['seen_utc']}; individual recheck "
                 f"{'HTTP ' + str(a['http_status']) if a['http_status'] is not None else 'no response'} "
                 f"(check: {a['result']})")
    if historical:
        h = historical
        L.append(f"- [hist-summary] Historical klaviyo memory (IDs only, seen at or before {h['seen_utc']}): "
                 f"{h['remembered']} remembered, {h['missing']} not in this run's list, "
                 f"{h['rechecked']} rechecked individually")
    L += ["", "## What this report does not show", "",
          "- Whether any employer is actually hiring, or will reply.",
          "- What sponsorship wording means for Supriya; that needs a human reading.",
          "- Postings outside the two configured boards, or rejected by the filter.",
          "- Liveness of postings that were not individually rechecked.", ""]
    return "\n".join(L)


def propose(baseline: dict, compared: dict, manifest: dict, liveness: list, absence: list) -> dict:
    new = copy.deepcopy(baseline)
    new["revision"] = baseline["revision"] + 1
    run_id, mode = manifest["run_id"], manifest["mode"]
    for bk, b in compared["boards"].items():
        if not b["usable"]:
            continue  # frozen: previous records stay exactly as they were
        board = bk.split("/", 1)[1]
        posts = [p for p in compared["postings"] if p["board"] == board]
        ref = {"run_id": run_id, "mode": mode, "observed_utc": b["observed_utc"], "source_sha256": b["source_sha256"]}
        new["boards"][bk] = {"last_complete": dict(ref, source_raw=b["source_raw"], count=len(posts))}
        for p in posts:
            rec = new["postings"].get(p["key"])
            if rec is None:
                rec = {"key": p["key"], "board": board, "id": p["id"], "title": p["title"], "status": "listed",
                       "first_observed": ref, "last_observed": ref, "not_observed_since": None,
                       "verified_live_at": None, "verified_absent_at": None,
                       "source_note": f"{mode} list response {b['source_raw']} in run {run_id}"}
                new["postings"][p["key"]] = rec
            else:
                rec.update(title=p["title"], status="listed", last_observed=ref, not_observed_since=None)
        for key in compared["diff"][bk]["not_observed"]:
            rec = new["postings"][key]
            rec["status"] = "not-observed-needs-recheck"
            rec["not_observed_since"] = rec["not_observed_since"] or ref
    for lv in liveness + [a for a in absence if a.get("memory_label") == "this memory"]:
        rec = new["postings"].get(f"greenhouse/{lv['board']}/{lv['id']}")
        if rec is None or lv["http_status"] is None:
            continue
        chk = {"run_id": run_id, "mode": mode, "checked_utc": lv["checked_utc"], "url": lv["url"],
               "http_status": lv["http_status"], "response_sha256": lv["response_sha256"]}
        if lv["result"] == "supported":
            rec["verified_live_at"] = chk
        elif lv["result"] == "contradicted":
            rec["verified_absent_at"] = chk
            rec["status"] = "verified-not-listed"
    return new
