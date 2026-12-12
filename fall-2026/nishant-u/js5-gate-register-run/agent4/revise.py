"""P7 status rules (PLAN.md v2 P7 and the P3 -> P7 / P4 -> P7 edges)."""
from agent4.liveness import outcome


def status_changes(diff_result, checks, run_id):
    """reappeared -> live; Ashby gone_from_list -> absent_from_list (never gone); Greenhouse
    gone_from_list -> the outcome of this run's P4 check, or unconfirmed if unchecked."""
    by_key = {c["key"]: c for c in checks if c.get("run_id") == run_id}
    changes = [{"key": k, "record": {"status": "live"}} for k in diff_result["reappeared"]]
    for k in diff_result["gone_from_list"]:
        rec = {}
        if k.startswith("ashby:"):
            rec["status"] = "absent_from_list"
        else:
            c = by_key.get(k)
            status = outcome(c["http_status"]) if c and c.get("http_status") is not None else None
            rec["status"] = status if status in ("gone", "absent_from_list") else "unconfirmed"
            if c and c.get("checked_at"):
                rec["last_checked"] = c["checked_at"]
        changes.append({"key": k, "record": rec})
    return changes
