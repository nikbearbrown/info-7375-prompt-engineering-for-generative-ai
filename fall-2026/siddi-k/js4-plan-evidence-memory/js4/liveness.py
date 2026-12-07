"""S4 (PLAN.md §1, §6): ask the source itself whether a posting is live, and combine that with today's board list
under Siddi's rule: live only if the list AND the per-posting lookup agree; one says yes and the other no is
`conflicting`; neither is `gone`. Every verdict keeps the URL, status, time and the saved raw response."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from urllib.parse import quote

from . import http, policy


class Budget:
    def __init__(self, requests_left: int):
        self.left = requests_left

    def take(self) -> bool:
        if self.left <= 0:
            return False
        self.left -= 1
        return True


def lookup_url(system: str, board: str, pid: str) -> str | None:
    if system == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{quote(board, safe='')}/jobs/{quote(pid, safe='')}"
    if system == "smartrecruiters":
        return f"https://api.smartrecruiters.com/v1/companies/{quote(board, safe='')}/postings/{quote(pid, safe='')}"
    return None          # Ashby's public posting API has no per-posting endpoint: no independent lookup exists


def interpret(system: str, status: int, body: bytes) -> str:
    """found / not_found / error, from the source's own response."""
    if status == 404:
        return "not_found"
    if status != 200:
        return "error"
    if system == "smartrecruiters":
        try:
            d = json.loads(body.decode("utf-8"))
        except ValueError:
            return "error"
        return "found" if d.get("active") is True else "found_inactive"
    return "found"


def verdict(on_list: bool, found: str | None) -> str:
    if found is None:
        return "cannot_tell_no_lookup"
    if found == "error":
        return "cannot_tell_lookup_error"
    yes = found == "found"
    if on_list and yes:
        return "live"
    if not on_list and not yes:
        return "gone"
    return "conflicting"


def check(postings: list[dict], on_list: set[str], run_dir, budget: Budget, fetch=http.fetch) -> list[dict]:
    out = []
    for p in postings:
        key = f"{p['board']}:{p['id']}"
        url = lookup_url(p["system"], p["board"], p["id"])
        rec = {"key": key, "title": p["title"], "on_today_list": key in on_list, "url": url,
               "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if url is None:
            rec.update(lookup=None, verdict=verdict(key in on_list, None),
                       note="Ashby has no per-posting API; only the board list speaks")
        elif not budget.take():
            rec.update(lookup=None, verdict="not_checked_budget", note="request budget exhausted (PLAN §5)")
        else:
            try:
                status, body = fetch(url, 20.0)
            except (TimeoutError, policy.Refused, OSError) as e:
                status, body = None, b""
                rec["error"] = f"{type(e).__name__}: {e}"
            raw = run_dir / "raw" / f"liveness-{p['board']}-{p['id']}.json"
            policy.write_bytes(raw, body)
            found = interpret(p["system"], status, body) if status is not None else "error"
            rec.update(http_status=status, lookup=found, raw=raw.relative_to(policy.ROOT).as_posix(),
                       raw_sha256=hashlib.sha256(body).hexdigest(), verdict=verdict(key in on_list, found))
        out.append(rec)
    return out
