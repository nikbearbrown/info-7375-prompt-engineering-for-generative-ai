"""Checks which postings are still open: the JS3 shortlist, or a JS5 proposal.

Independent of the agent: it imports nothing from ``job_search_agent``. It reads the
file it is given as plain JSON, makes one GET per board to the public list endpoint (the
same allow-listed hosts as JS2), and compares posting IDs and the material fields of
APPROVAL.md §3.4 (title, location, work arrangement, compensation, employment type and
sponsorship text) with what it read itself. It recomputes the proposal's fingerprint on
its own.

Usage:
  uv run python scripts/js3_liveness.py
      # JS3: data/js3/shortlist.json
  uv run python scripts/js3_liveness.py --proposal PATH
      # JS5: writes a verification record (APPROVAL.md §3.3)
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
UA = "job-search-agent/0.1 (discovery only; INFO 7375 coursework)"
ENDPOINTS = {
    # the agent's own list URLs: job text, pay and workplace fields included
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
    "?content=true&pay_transparency=true",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{token}"
    "?includeCompensation=true",
}
ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.ashbyhq.com"}

Get = Callable[[str], tuple[int | None, bytes | None]]
"""``get(url) -> (status, body)``; ``(None, None)`` when the request failed."""


def live_get(client: httpx.Client) -> Get:
    """A ``Get`` over one httpx client, refusing hosts off the allow-list."""

    def get(url: str) -> tuple[int | None, bytes | None]:
        if httpx.URL(url).host not in ALLOWED_HOSTS:
            raise ValueError(f"host not allowed: {url}")
        try:
            resp = client.get(url)
        except httpx.HTTPError:
            return None, None
        return resp.status_code, resp.content

    return get


def board_jobs(
    get: Get, board: str
) -> tuple[dict[str, dict[str, Any]] | None, dict[str, Any]]:
    """The jobs listed on one board by ID (``None`` if the list could not be read)."""
    provider, token = board.split("/")
    url = ENDPOINTS[provider].format(token=token)
    status, body = get(url)
    facts: dict[str, Any] = {
        "url": url,
        "status": status,
        "sha256": hashlib.sha256(body).hexdigest() if body is not None else None,
    }
    try:
        jobs = json.loads(body)["jobs"] if status == 200 and body is not None else None
    except (ValueError, KeyError, TypeError):
        jobs = None
    if not isinstance(jobs, list):
        facts["complete"] = False
        return None, facts
    facts.update(complete=True, jobs=len(jobs))
    return {str(j["id"]): j for j in jobs if isinstance(j, dict) and "id" in j}, facts


def _location(provider: str, job: dict[str, Any]) -> str:
    loc = job.get("location")
    if provider == "greenhouse":
        loc = loc.get("name") if isinstance(loc, dict) else None
    return loc.strip() if isinstance(loc, str) and loc.strip() else "UNKNOWN"


def _text(job: dict[str, Any], field: str) -> str:
    v = job.get(field)
    return v.strip() if isinstance(v, str) and v.strip() else "UNKNOWN"


def _compensation(job: dict[str, Any]) -> str:
    """Pay as the proposal states it: Ashby's summary, or Greenhouse's pay ranges."""
    comp = job.get("compensation")
    if isinstance(comp, dict):
        text = comp.get("compensationTierSummary") or comp.get(
            "scrapeableCompensationSalarySummary"
        )
        if isinstance(text, str) and text.strip():
            return text.strip()
    ranges = job.get("pay_input_ranges")
    if isinstance(ranges, list) and ranges:
        parts = [
            f"{r.get('min_cents', 0) // 100}-{r.get('max_cents', 0) // 100} "
            f"{r.get('currency_type', '')} ({r.get('title', '')})".strip()
            for r in ranges
            if isinstance(r, dict)
        ]
        return "; ".join(parts) or "UNKNOWN"
    return "UNKNOWN"


# Plain refusals of sponsorship. Deliberately narrower than the agent's C5 rule: a hit
# on a posting the proposal marks UNKNOWN or SUPPORTED means its text changed (or the
# two rules disagree), and either way the posting must be re-proposed, not approved.
_NO_SPONSOR = re.compile(
    r"\b(?:cannot|can ?not|can't|unable to|not able to|do not|does not|don't|"
    r"doesn't|will not|won't) (?:currently )?(?:provide |offer )?(?:visa )?sponsor"
    r"|\bno (?:visa )?sponsorship\b|\bsponsorship is not (?:currently )?"
    r"(?:available|offered|provided)"
)


def _plain(job: dict[str, Any]) -> str:
    body = job.get("descriptionPlain") or html.unescape(str(job.get("content") or ""))
    return " ".join(re.sub(r"<[^>]+>", " ", str(body)).split()).lower()


def _authorization_change(row: dict[str, Any], job: dict[str, Any]) -> str | None:
    """What changed in the sponsorship evidence, or ``None``."""
    auth = row.get("authorization")
    if not isinstance(auth, dict):
        return None
    text = _plain(job)
    quote = auth.get("quote")
    if isinstance(quote, str) and quote.strip():
        gone = [
            q.strip()
            for q in quote.split(" | ")
            if " ".join(q.split()).lower().strip(" .…") not in text
        ]
        return f"quoted text no longer found: {gone[0]}" if gone else None
    if auth.get("status") != "NO_SPONSORSHIP_STATED" and (
        m := _NO_SPONSOR.search(text)
    ):
        return f"text now says: {m.group(0)}"
    return None


def fingerprint(content: object) -> str:
    """SHA-256 of the canonical JSON (sorted keys, compact, UTF-8), recomputed here."""
    text = json.dumps(
        content, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def check_proposal(proposal: dict[str, Any], get: Get, now: str) -> dict[str, Any]:
    """The verification record for one JS5 proposal (APPROVAL.md §3.3)."""
    content = proposal["content"]
    rows = list(content["postings"]) + list(proposal.get("queue_not_reviewed", []))
    boards = sorted(
        {r["key"].rsplit("/", 1)[0] for r in rows} | set(content["board_scope"])
    )
    listing = {b: board_jobs(get, b) for b in boards}
    results = []
    for r in rows:
        board, pid = r["key"].rsplit("/", 1)
        jobs, _ = listing[board]
        if jobs is None:
            results.append(
                {"key": r["key"], "liveness": "unknown", "changed_fields": []}
            )
            continue
        job = jobs.get(pid)
        if job is None:
            results.append(
                {"key": r["key"], "liveness": "missing", "changed_fields": []}
            )
            continue
        seen = {
            "title": str(job.get("title", "")).strip(),
            "location": _location(board.split("/")[0], job),
            "work_arrangement": _text(job, "workplaceType"),
            "compensation": _compensation(job),
            "employment_type": _text(job, "employmentType"),
        }
        changed = [
            {"field": f, "proposal": r[f], "listed_now": v}
            for f, v in seen.items()
            if f in r and r[f] != v  # older rows carry title and location only
        ]
        if auth := _authorization_change(r, job):
            changed.append(
                {
                    "field": "authorization",
                    "proposal": r["authorization"].get("status"),
                    "listed_now": auth,
                }
            )
        results.append(
            {"key": r["key"], "liveness": "listed", "changed_fields": changed}
        )
    recomputed = fingerprint(content)
    complete = all(facts["complete"] for _, facts in listing.values())
    in_proposal = set(content["posting_keys"])
    bad = [
        r
        for r in results
        if r["key"] in in_proposal
        and (r["liveness"] == "missing" or r["changed_fields"])
    ]
    if recomputed != proposal.get("fingerprint"):
        outcome = "fingerprint_mismatch"
    elif bad:
        outcome = "contradicted"
    elif not complete or any(
        r["liveness"] == "unknown" for r in results if r["key"] in in_proposal
    ):
        outcome = "incomplete"
    else:
        outcome = "ok"
    return {
        "schema": "js5.verification/1",
        "proposal_id": content["proposal_id"],
        "proposal_fingerprint": proposal.get("fingerprint"),
        "fingerprint_recomputed": recomputed,
        "verified_at_utc": now,
        "checker": "scripts/js3_liveness.py",
        "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "boards": {b: facts for b, (_, facts) in listing.items()},
        "boards_complete": complete,
        "postings": results,
        "outcome": outcome,
    }


def main_proposal(path: Path, out: Path | None) -> int:
    """Checks one JS5 proposal; writes its verification record.

    Exit 0 only if ``ok``.
    """
    proposal = json.loads(path.read_text(encoding="utf-8"))
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with httpx.Client(
        timeout=30, headers={"User-Agent": UA}, follow_redirects=False
    ) as c:
        record = check_proposal(proposal, live_get(c), now)
    fp = str(proposal.get("fingerprint", "none"))[:12]
    out = out or ROOT / "data/js5/verifications" / fp / f"{now.replace(':', '-')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    counts = Counter(r["liveness"] for r in record["postings"])
    changed = sum(bool(r["changed_fields"]) for r in record["postings"])
    print(
        f"{record['outcome']}: {dict(counts)}, {changed} with changed fields, "
        f"boards complete={record['boards_complete']}; wrote {out.relative_to(ROOT)}"
    )
    for r in record["postings"]:
        if r["liveness"] != "listed" or r["changed_fields"]:
            print(f"  {r['liveness']:8} {r['key']} {r['changed_fields'] or ''}")
    return 0 if record["outcome"] == "ok" else 1


def open_ids(client: httpx.Client, board: str) -> tuple[set[str], dict[str, object]]:
    """The IDs currently listed on one board, and facts about the request."""
    provider, token = board.split("/")
    url = ENDPOINTS[provider].format(token=token)
    assert httpx.URL(url).host in ALLOWED_HOSTS  # noqa: S101 - fixed allow-list
    resp = client.get(url)
    resp.raise_for_status()
    jobs = resp.json()["jobs"]
    ids = {str(j["id"]) for j in jobs}
    facts = {
        "url": url,
        "status": resp.status_code,
        "jobs": len(jobs),
        "sha256": hashlib.sha256(resp.content).hexdigest(),
    }
    return ids, facts


def main() -> int:
    """Checks every shortlisted posting and writes the result."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--proposal", type=Path, help="JS5 proposal JSON to verify")
    ap.add_argument("--out", type=Path, help="where to write the verification record")
    args = ap.parse_args()
    if args.proposal:
        return main_proposal(args.proposal, args.out)
    shortlist = json.loads(
        (ROOT / "data/js3/shortlist.json").read_text(encoding="utf-8")
    )
    keys = [p["key"] for p in shortlist["postings"]]
    boards = sorted({k.rsplit("/", 1)[0] for k in keys})
    checked_at = datetime.now(UTC).isoformat(timespec="seconds")
    with httpx.Client(
        timeout=30, headers={"User-Agent": UA}, follow_redirects=False
    ) as client:
        listing = {b: open_ids(client, b) for b in boards}
    rows = [
        {
            "key": k,
            "title": p["title"].strip(),
            "still_listed": k.rsplit("/", 1)[1] in listing[k.rsplit("/", 1)[0]][0],
        }
        for k, p in zip(keys, shortlist["postings"], strict=True)
    ]
    out = {
        "checked_at_utc": checked_at,
        "filter_version": shortlist["filter_version"],
        "requests": {b: facts for b, (_, facts) in listing.items()},
        "still_listed": sum(r["still_listed"] for r in rows),
        "n": len(rows),
        "by_board": {
            b: dict(
                Counter(r["still_listed"] for r in rows if r["key"].startswith(b + "/"))
            )
            for b in boards
        },
        "postings": rows,
    }
    path = ROOT / "data/js3/liveness" / f"{checked_at[:10]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    rel = path.relative_to(ROOT)
    print(f"{out['still_listed']} of {out['n']} still listed; wrote {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
