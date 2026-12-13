"""The independent check at gate time: ask the board's own single-posting endpoint whether each shortlisted posting still exists.

It does not use the generator's memory or listing. GET only, allow-list, redirects refused, the JS4 lookup budget.
Statuses: live (200 and the same id), gone (404), failed (anything else, including a 200 for a different id),
not-rechecked (no endpoint, board not configured, or budget spent). Nothing here ever turns "could not check" into "live".
"""
import json
import time
from pathlib import Path

from earlybird import gate as budgets, liveness, tools
from earlybird.policy import Policy

from . import limits as load_limits
from .proposal import item_key

DEFAULT_OPENER = tools.open_no_redirect


def recheck(root, items, opener=None, day=None, boards_file="config/boards.json", sleep=None):
    root = Path(root)
    opener = opener or DEFAULT_OPENER
    sleep = sleep or (time.sleep if opener is DEFAULT_OPENER else (lambda s: None))
    by_key = {b["key"]: b for b in json.loads((root / boards_file).read_text(encoding="utf-8"))}
    lookups = min(load_limits()["lookups"], budgets.MAX_LOOKUPS)
    budget = budgets.Budget(lookups=lookups)
    trace = tools.Trace(budget)
    t = tools.Tools(Policy(root), budget, trace, day, replay=False, opener=opener, sleep=sleep)
    out = {}
    for it in items:
        key = item_key(it)
        board = by_key.get(it["board"])
        if board is None or board["platform"] not in liveness.LOOKUP_URLS:
            out[key] = {"status": "not-rechecked", "why": "no single-posting endpoint" if board else "board not in config"}
            continue
        url = liveness.lookup_url(board, it["id"])
        if not liveness._SAFE_ID.match(str(it["id"])):
            out[key] = {"status": "failed", "why": "unsafe id", "url": url}
            continue
        try:
            budget.spend_lookup(key)
            obs = t.fetch(it["board"], url, f"lookups/{board['platform']}_{board['name']}_{it['id']}.json")
        except budgets.BudgetExhausted as e:
            out[key] = {"status": "not-rechecked", "why": f"budget: {e}"}
            continue
        if obs["status"] == "ok":
            try:
                same = str(json.loads(obs["body"]).get("id")) == str(it["id"])
            except (ValueError, AttributeError):
                same = False
            out[key] = {"status": "live" if same else "failed", "http": 200, "url": url,
                        "why": None if same else "200 but the id in the answer is not this posting"}
        elif obs.get("error") == "HTTP 404":
            out[key] = {"status": "gone", "http": 404, "url": url}
        else:
            out[key] = {"status": "failed", "why": obs.get("error"), "url": url}
    return out
