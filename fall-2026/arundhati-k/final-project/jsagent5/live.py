"""C-LIVE that also returns the posting's text, for G7 (review F1, 2026-12-11).
Same requests as JS4 check_live (Greenhouse single-job endpoint; Ashby board), plus the text extracted with the same
parser the proposal used (checks.raw_text), so the gate can compare hashes. Allow-listed GET only (collect.fetch).
"""
import json

from jsagent4 import checks, collect


def live_with_text(pid, budget=None, fetcher=None, _board_cache={}):
    fetcher = fetcher or (lambda u: collect.fetch(u, budget))
    board, raw_id = pid.split(":", 1)
    url = collect.job_url(board, raw_id)
    base = {"posting": pid, "kind": "live", "claim": True, "check": "C-LIVE"}
    try:
        if collect.BOARDS[board][0] == "ashby" and url in _board_cache:
            status, body = _board_cache[url]
        else:
            status, body = fetcher(url)
            if collect.BOARDS[board][0] == "ashby":
                _board_cache[url] = (status, body)
    except collect.BudgetExceeded:
        raise
    except Exception as e:
        return dict(base, verdict="unknown", detail=f"request failed: {type(e).__name__}: {e}", text=None)
    job = None
    if status == 200:
        data = json.loads(body or b"{}")
        if collect.BOARDS[board][0] == "greenhouse":
            job = data
        else:
            job = next((j for j in data.get("jobs", []) if str(j.get("id")) == raw_id and j.get("isListed", True)), None)
    live = job is not None
    return dict(base, verdict="pass" if live else "fail", detail=f"GET {url} -> {status}; live now = {live}",
                text=checks.raw_text(job) if live else None)
