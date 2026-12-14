"""The proposal builder: board responses -> per-posting decisions -> proposal JSON + the review sheet.

Board responses come from a LIVE fetch or from a saved run (REPLAYED). In replay mode every cached
posting is reported 'live', because being on the cached list is all the builder knows. That is the
weakness F1 predicts; scope.data carries the REPLAYED label so the review sheet shows it.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime

from jsa import boards

from . import canon, rules
from .gate import fmt_utc
from .textnorm import norm

ACTION = {
    "action": "Write this exact list of postings to one local file for Mayank to read.",
    "target": "shortlist/approved-<YYYY-MM-DD>.json inside js5-gate-register-run/ (resolved at execute)",
    "reason": "Priya Nair's search (fictional persona): the postings worth a human read today.",
    "effects": "One local file created. No external effect: the agent never applies, emails, messages or logs in.",
    "evidence": "scope.boards (HTTP status and fetch time per board) and counts/held below; runs/<run>/evaluated.jsonl has every posting's rule and reason.",
    "rollback": "Delete the file: complete for the file, partial for what Mayank already read (a read cannot be undone).",
}


def text_sha256(text: str | None) -> str | None:
    return canon.sha256_bytes(norm(text).encode("utf-8")) if text else None


def raw_content(ats: str, raw_job: dict) -> str | None:
    """The board's raw content string, unparsed (review finding 5)."""
    v = raw_job.get("content") if ats == "greenhouse" else raw_job.get("descriptionHtml")
    return v if isinstance(v, str) and v.strip() else None


def raw_sha256(raw: str | None) -> str | None:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest() if raw else None


def item_fields(board: str, p: dict, status: str, raw: str | None = None) -> dict:
    """The data fields the fresh check at the effect boundary re-derives independently (fresh.py).
    No 'updated' timestamp: Mayank, 2026-12-10 (APPROVAL.md §12 change 2), a bulk timestamp touch with no text
    change must not void an approval. The text hash, title, location, URL and liveness still bind."""
    return {"board": board, "id": p["id"], "title": p["title"].strip(), "location": p["location"], "url": p["url"],
            "text_sha256": text_sha256(p.get("text")), "raw_sha256": raw_sha256(raw), "status": status}


def raw_jobs(body: bytes) -> dict:
    data = json.loads(body.decode("utf-8"))
    return {str(j["id"]): j for j in data.get("jobs", [])}


def evaluate_board(ats: str, slug: str, http_status: int, body: bytes | None, status: str, cfg: dict) -> tuple[list[dict], dict]:
    board = f"{ats}/{slug}"
    info = {"board": board, "http_status": http_status, "postings": None, "error": None}
    if http_status != 200 or body is None:
        info["error"] = f"HTTP {http_status}: an error, never 0 postings"
        return [], info
    parsed = boards.parse(ats, body)
    raw = raw_jobs(body)
    info["postings"] = len(parsed)
    out = []
    for p in parsed:
        p = {**p, "board": board}
        d = rules.decide(p, raw.get(p["id"], {}), ats, status, cfg)
        out.append({"fields": item_fields(board, p, status, raw_content(ats, raw.get(p["id"], {}))), **d})
    return out, info


def _order(e: dict):
    return (-(e["filter"]["score"] or 0), e["fields"]["board"], e["fields"]["id"])


def build(evaluated: list[dict], board_infos: list[dict], *, data_label: str, created_at: datetime,
          scope_hashes: dict, budget: int, run_id: str) -> dict:
    keeps = sorted((e for e in evaluated if e["outcome"] == "keep"), key=_order)
    held = [e for e in evaluated if e["outcome"] in ("defer", "escalate")]
    counts = {o: sum(1 for e in evaluated if e["outcome"] == o) for o in rules.OUTCOMES}
    by_rule = {}
    for e in evaluated:
        by_rule[e["rule"]] = by_rule.get(e["rule"], 0) + 1
    filter_keeps = sum(1 for e in evaluated if e["filter"]["verdict"] == "keep")

    def row(e):
        return {**e["fields"], "rule": e["rule"], "why": e["why"], "sponsorship": e["sponsorship"],
                "sponsorship_spans": e["sponsorship_spans"], "score": e["filter"]["score"]}

    p = {
        "proposal_id": f"P-{created_at.strftime('%Y%m%dT%H%M%SZ')}-{run_id.split('-')[-1]}",
        "created_at": fmt_utc(created_at),
        "run_id": run_id,
        "scope": {"data": data_label, "boards": board_infos, "hosts": ["boards-api.greenhouse.io", "api.ashbyhq.com"],
                  **scope_hashes},
        **ACTION,
        "expires_policy": "24 hours after the decision, UTC (APPROVAL.md §1)",
        "budget_items_per_review": budget,
        "items": [row(e) for e in keeps[:budget]],
        "queued": [row(e) for e in keeps[budget:]],
        "held": [{**row(e), "outcome": e["outcome"]} for e in held],
        "counts": {"evaluated": len(evaluated), **counts, "by_rule": dict(sorted(by_rule.items())),
                   "js4_filter_keeps": filter_keeps,
                   "skip_rate_all": f"{counts['skip']}/{len(evaluated)}",
                   "skip_rate_of_filter_keeps": f"{sum(1 for e in evaluated if e['filter']['verdict'] == 'keep' and e['outcome'] == 'skip')}/{filter_keeps}"},
    }
    p["fingerprint"] = canon.fingerprint(p)
    return p


def _cell(s) -> str:
    """A markdown table cell: '|' inside a location ('San Francisco, CA | New York City, NY') would split the row."""
    return str(s if s is not None else "").replace("|", "\\|")


def review_md(p: dict) -> str:
    fp = p["fingerprint"]
    L = [f"# Review sheet: {p['proposal_id']}", "",
         f"**Data: {p['scope']['data']}**  ", f"Created {p['created_at']} · run `{p['run_id']}`  ",
         f"Fingerprint `{fp}`  ", f"**Confirm code: `{fp[:12]}`**  ",
         f"Expiry: {p['expires_policy']} · budget {p['budget_items_per_review']} items per review", "",
         "Boards: " + "; ".join(f"{b['board']} HTTP {b['http_status']} ({b['postings'] if b['postings'] is not None else b['error']})" for b in p["scope"]["boards"]), "",
         f"## The {len(p['items'])} postings this approval covers", "",
         "| # | Posting | Location | Sponsorship (text) | Why kept |", "|---|---|---|---|---|"]
    for i, it in enumerate(p["items"], 1):
        sp = it["sponsorship"] + (f": “{it['sponsorship_spans'][0]}”" if it["sponsorship_spans"] else "")
        L.append(f"| {i} | [{_cell(it['title'])}]({it['url']}) · {it['board']} {it['id']} | {_cell(it['location'])} | {_cell(sp)} | {_cell(it['why'])} |")
    L += ["", f"## Queued, NOT covered by this approval ({len(p['queued'])})", ""]
    L += [f"- {it['title']} · {it['board']} {it['id']}" for it in p["queued"]] or ["- none"]
    L += ["", f"## Held by the agent ({len(p['held'])}): not on the list", ""]
    L += [f"- **{h['outcome']}** · {h['title']} · {h['board']} {h['id']}: {h['why']}" for h in p["held"]] or ["- none"]
    c = p["counts"]
    L += ["", "## Counts", "",
          f"Evaluated {c['evaluated']} · skip {c['skip']} · defer {c['defer']} · escalate {c['escalate']} · keep {c['keep']}  ",
          f"Skip rate, all evaluated: {c['skip_rate_all']} · of the {c['js4_filter_keeps']} JS4-filter keeps: {c['skip_rate_of_filter_keeps']}  ",
          "By rule: " + ", ".join(f"{k} {v}" for k, v in c["by_rule"].items()), "",
          "## Your decision (type one in the chat or terminal)", "",
          "- `approve <the confirm code at the top of this sheet>`: copy it from the header yourself; no command"
          " is pre-filled for you (review findings 1-2, 2026-12-14). In `--how`, write in your own words what you"
          " read and for how long.", "- `refuse <reason>`", "- `defer <what would end the deferral>`", "- `escalate OGS|TA <reason>`", "",
          "Silence or no answer approves nothing."]
    return "\n".join(L) + "\n"
