"""S4: the board gate (PLAN v1.1 §10.2) and the diff between memory and today's lists (PLAN §3, S3->S4, S4->S5)."""


def board_of(pid): return ":".join(pid.split(":")[:2])


def board_gate(status, n_today, remembered_live):
    """ok | suspect | failed. A 200 with 0 postings, or with under half the remembered live count, is suspect."""
    if status != "ok" or n_today is None: return "failed"
    if n_today == 0 and remembered_live > 0: return "suspect"
    if remembered_live > 0 and n_today < 0.5 * remembered_live: return "suspect"
    return "ok"


def compute_diff(remembered, today, board_states):
    """remembered: {id: rec}; today: {id: posting}; board_states: {board: ok|suspect|failed}.
    Only boards that are ok are compared; remembered ids on other boards are 'not_compared' (status left alone)."""
    d = {"new": [], "still_listed": [], "missing_from_list": [], "not_compared": []}
    for pid in sorted(today):
        if board_states.get(board_of(pid)) != "ok": continue
        d["still_listed" if pid in remembered else "new"].append(pid)
    for pid in sorted(remembered):
        if board_states.get(board_of(pid)) != "ok": d["not_compared"].append(pid)
        elif pid not in today: d["missing_from_list"].append(pid)
    return d


def check_edges(remembered, today, board_states, d):
    """PLAN §3 S3->S4 and S4->S5 (coded in v1.3 §12.2). Returns a list of violations; [] means the edge holds."""
    bad = []
    rem_ok = {p for p in remembered if board_states.get(board_of(p)) == "ok"}
    still, miss, new = set(d["still_listed"]), set(d["missing_from_list"]), set(d["new"])
    if still & miss: bad.append(f"in both still_listed and missing_from_list: {sorted(still & miss)[:5]}")
    if rem_ok != still | miss: bad.append(f"remembered ids on ok boards not partitioned: {sorted(rem_ok ^ (still | miss))[:5]}")
    if new & set(remembered): bad.append(f"new but already remembered: {sorted(new & set(remembered))[:5]}")
    for b in sorted(k for k, v in board_states.items() if v == "ok"):
        n_today = sum(1 for p in today if board_of(p) == b)
        n_diff = sum(1 for p in new | still if board_of(p) == b)
        if n_today != n_diff: bad.append(f"{b}: |new|+|still| = {n_diff}, today's list = {n_today}")
    nc = {p for p in remembered if board_states.get(board_of(p)) != "ok"}
    if nc != set(d["not_compared"]): bad.append(f"not_compared differs: {sorted(nc ^ set(d['not_compared']))[:5]}")
    return bad
