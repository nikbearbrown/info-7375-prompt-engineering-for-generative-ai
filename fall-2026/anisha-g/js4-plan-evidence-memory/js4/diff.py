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
