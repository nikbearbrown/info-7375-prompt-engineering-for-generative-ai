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


def verdict(on_list: bool | None, found: str | None) -> tuple[str, str | None]:
    """PLAN v2 §6: (verdict, reason). on_list is None when the board's list was not complete (board not `ok`)."""
    if found is None:
        return "unknown", "no per-posting lookup exists for this board"
    if found == "error":
        return "unknown", "the lookup failed or returned an unexpected status"
    if on_list is None:
        return "unknown", "today's board list is not complete, so 'on the list' cannot be decided"
    yes = found == "found"
    if on_list and yes:
        return "live", None
    if not on_list and found == "not_found":
        return "gone", None
    if not on_list and found == "found_inactive":
        # PLAN v3 (Siddi, 2026-12-06 ~20:53 ET): the source's own lookup explicitly says inactive -> gone
        return "gone", "not on the list, and the source's lookup explicitly says inactive (PLAN v3)"
    return "conflicting", f"board list says {'listed' if on_list else 'not listed'}, lookup says {found}"


def check(postings: list[dict], on_list: dict[str, bool | None], run_dir, budget: Budget,
          fetch=http.fetch) -> list[dict]:
    """on_list[key]: True/False from a complete board list, None if that board's list was not complete."""
    out = []
    for p in postings:
        key = f"{p['board']}:{p['id']}"
        url = lookup_url(p["system"], p["board"], p["id"])
        listed = on_list.get(key)
        rec = {"key": key, "title": p["title"], "on_today_list": listed, "url": url,
               "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if url is None:
            v, why = verdict(listed, None)
            rec.update(lookup=None, verdict=v, reason=why)
        elif not budget.take():
            rec.update(lookup=None, verdict="unknown", reason="request budget exhausted (PLAN §5)")
        else:
            try:
                status, body = fetch(url, 20.0)
            except (TimeoutError, policy.Refused, OSError) as e:
                status, body = None, b""
                rec["error"] = f"{type(e).__name__}: {e}"
            raw = run_dir / "raw" / f"liveness-{p['board']}-{p['id']}.json"
            policy.write_bytes(raw, body)
            found = interpret(p["system"], status, body) if status is not None else "error"
            v, why = verdict(listed, found)
            rec.update(http_status=status, lookup=found, raw=raw.relative_to(policy.ROOT).as_posix(),
                       raw_sha256=hashlib.sha256(body).hexdigest(), verdict=v, reason=why)
        out.append(rec)
    return out
