"""S2, collection: JS3's per-board fetch (loop.Run.fetch_board) inside JS4's own wrapper.

It never calls loop.run(), which would write JS3-style state and its own report.md (PLAN v1.1, #5).
It writes only the raw responses under runs/<id>/raw/. Budgets, the repeat rule, the retry rule, and
the Greenhouse identity check are JS3's, unchanged. Every attempted board ends with a saved response
file or a trace event naming its error (E2).
"""
import loop
from policy import PolicyViolation
from snapshot import board_key


def collect(tools, trace, run_dir, boards, budgets, sleep=None):
    kwargs = {"sleep": sleep} if sleep else {}
    r = loop.Run(tools, budgets={"boards": budgets["boards"], "requests": budgets["requests"],
                                 "seconds": budgets["collection_seconds"]}, **kwargs)
    results, exit_reason = {}, None
    for board in boards:
        key = board_key(board)
        try:
            r.start_board()
            postings, reason = r.fetch_board(board, f"{run_dir}/raw")
        except loop.BudgetExhausted as e:
            exit_reason = f"budget-exhausted: {e}"
            trace.event("budget exhausted", board=key, reason=str(e))
            break
        except PolicyViolation as e:
            exit_reason = f"error: policy: {e}"
            trace.event("policy violation", board=key, reason=str(e))
            break
        results[key] = {"status": "ok" if postings is not None else "failed", "reason": reason,
                        "postings": len(postings) if postings is not None else None}
        trace.event("board", board=key, status=results[key]["status"], reason=reason,
                    postings=results[key]["postings"])
    for e in r.trace:  # JS3's request/response events, kept in the JS4 trace
        trace.event("http " + e.pop("event"), **{k: v for k, v in e.items() if k != "t"})
    unvisited = [board_key(b) for b in boards if board_key(b) not in results]
    return results, {"requests": r.requests, "boards_started": r.boards_started,
                     "seconds": round(r.clock() - r.start, 3), "unvisited": unvisited, "exit_reason": exit_reason}
