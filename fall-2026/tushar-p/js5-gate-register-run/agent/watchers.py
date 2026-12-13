"""The two JS4 watchers (PLAN.md v0.2 sections 3, 4 and 6).

The Greenhouse watcher owns greenhouse boards (Stripe); the Ashby watcher owns ashby boards
(Notion, Linear). Each runs in its own thread inside one controller process and shares the
controller's budget, trace, transport and memory store. They use the same code and rules:
two workers with separate inputs, not two independent opinions.

Per request: policy check (a denial costs no attempt), then a locked budget reservation,
then exactly one transport call. A timeout or HTTP 5xx gets one retry after 1 s if the
budget allows; a 404, a policy denial, invalid JSON, or a stale write is never retried.
"""

import json
import threading

from . import js4io, js4limits as L, listing_gate, providers
from .errors import RequestDenied, TransportError, TransportTimeout
from .memory import MemoryError_, StaleWrite, apply_patch, posting_key
from .policy import check_lookup, check_request, lookup_url
from .transport import send, send_lookup

GONE, LIVE, UNKNOWN = "gone", "live", "unknown"


def classify_lookup(posting_id: int, outcome: dict) -> tuple[str, str]:
    """PLAN section 3 check B: (live | gone | unknown, reason)."""
    if outcome["kind"] != "response":
        return UNKNOWN, f"no response: {outcome['kind']} {outcome.get('error') or outcome.get('limit') or ''}".strip()
    status = outcome["status"]
    if status == 404:
        return GONE, "HTTP 404 from the single-job lookup"
    if status != 200:
        return UNKNOWN, f"HTTP {status}"
    try:
        data = json.loads(outcome["body"])
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError):
        return UNKNOWN, "HTTP 200 with an invalid JSON body"
    if not isinstance(data, dict):
        return UNKNOWN, "HTTP 200 body is not a JSON object"
    got = data.get("id")
    if not isinstance(got, int) or isinstance(got, bool) or got != posting_id:
        return UNKNOWN, f"HTTP 200 with mismatched id {got!r}"
    return LIVE, "HTTP 200 with a matching posting id"


class Watcher:
    def __init__(self, name: str, boards, ctx):
        self.name = name
        self.boards = list(boards)
        self.ctx = ctx
        self.board_results: dict[str, dict] = {}
        self.write = {"status": "not-submitted", "submissions": []}
        self.error: str | None = None
        self.done = threading.Event()

    # ---------- thread body ----------

    def run(self) -> None:
        try:
            entries = [self.watch(board) for board in self.boards]
            self.submit(entries)
        except Exception as err:  # recorded; the controller turns it into exit error
            self.error = f"{type(err).__name__}: {err}"
            self.ctx.trace.event("worker-error", worker=self.name, error=self.error)
        finally:
            self.done.set()

    # ---------- one request with its single retry ----------

    def fetch(self, *, board_key: str, target: str, url: str, check, sender, save_dir: str) -> dict:
        ctx, first = self.ctx, None
        for n in (1, 2):
            if n == 2:
                limit = ctx.budget.retry_wait_blocked(target)
                if limit:
                    ctx.trace.event("retry-pending", worker=self.name, board=board_key, target=target,
                                    limit=limit, first_failure=_brief(first))
                    return {**first, "retry_pending": limit}
                ctx.trace.event("retry-wait", worker=self.name, board=board_key, target=target,
                                seconds=L.RETRY_WAIT_SECONDS, reason=first["kind"])
                ctx.budget.wait_for_retry()
            try:
                check(url)
            except RequestDenied as err:
                ctx.trace.event("permission-denied", worker=self.name, board=board_key, target=target,
                                url=url, error=str(err))
                return {"kind": "denied", "error": str(err), "attempt": n}
            run_attempt, timeout, limit = ctx.budget.reserve(target, retry=n == 2)
            if limit:
                ctx.trace.event("attempt-refused", worker=self.name, board=board_key, target=target,
                                attempt=n, limit=limit, attempts_used=ctx.budget.attempts_used)
                if first is not None:
                    return {**first, "retry_pending": limit}
                return {"kind": "not-attempted", "limit": limit, "attempt": n}
            ctx.trace.event("attempt-start", worker=self.name, board=board_key, target=target, attempt=n,
                            run_attempt=run_attempt, url=url, timeout_s=round(timeout, 3))
            observed_at = ctx.now()
            try:
                response = sender(url, timeout)
                outcome = {"kind": "response", "status": response.status, "body": response.body,
                           "location": response.location}
            except RequestDenied as err:  # policy re-check inside send(); cannot normally happen here
                outcome = {"kind": "denied", "error": str(err)}
            except TransportTimeout as err:
                outcome = {"kind": "timeout", "error": str(err)}
            except TransportError as err:
                outcome = {"kind": "transport-error", "error": str(err)}
            outcome.update(attempt=n, run_attempt=run_attempt, observed_at=observed_at, url=url)
            raw_path = None
            if outcome.get("body"):
                raw_path = js4io.rel(ctx.root, js4io.write(ctx.root, f"{save_dir}/attempt-{n}.raw", outcome["body"]))
            meta = {"label": ctx.mode_label, "target": target, "url": url, "attempt": n,
                    "run_attempt": run_attempt, "observed_at": observed_at, "kind": outcome["kind"],
                    "status": outcome.get("status"), "error": outcome.get("error"),
                    "redirect_location": outcome.get("location"), "raw_path": raw_path,
                    "body_bytes": len(outcome.get("body") or b"")}
            meta_path = js4io.rel(ctx.root, js4io.write(ctx.root, f"{save_dir}/attempt-{n}.meta.json",
                                                        (json.dumps(meta, indent=2) + "\n").encode()))
            outcome.update(raw_path=raw_path, meta_path=meta_path)
            status = outcome.get("status")
            retryable = outcome["kind"] == "timeout" or (status is not None and 500 <= status <= 599)
            ctx.trace.event("attempt-result", worker=self.name, board=board_key, target=target, attempt=n,
                            run_attempt=run_attempt, kind=outcome["kind"], status=status,
                            error=outcome.get("error"), raw_path=raw_path, meta_path=meta_path,
                            next="retry" if retryable and n == 1 else "done")
            if retryable and n == 1:
                first = outcome
                continue
            return outcome
        return outcome

    # ---------- one board ----------

    def watch(self, board: providers.Board) -> dict:
        ctx, key = self.ctx, board.key
        rdir = f"runs/{ctx.run_id}/raw/{board.provider}/{board.token}"
        url = providers.fetch_url(board)
        baseline_fact = (ctx.pre_doc["boards"].get(key) or {}).get("accepted_listing_count")
        baseline = baseline_fact["value"] if baseline_fact else None
        outcome = self.fetch(board_key=key, target=f"listing {key}", url=url,
                             check=lambda u: check_request("GET", u, board),
                             sender=lambda u, t: send(board, "GET", u, transport=ctx.transport, timeout=t),
                             save_dir=rdir)
        result = {"board": key, "provider": board.provider, "token": board.token, "worker": self.name,
                  "fetch": _brief(outcome), "gate": None, "lookups": None}
        listing = None
        gate = None
        if outcome["kind"] == "not-attempted":
            result["listing_outcome"] = "not-attempted"
        else:
            status = outcome.get("status") if outcome["kind"] == "response" else None
            gate = listing_gate.check_listing(board.provider, status, outcome.get("body"), baseline)
            if outcome["kind"] != "response":
                gate.reasons = [f"{outcome['kind']}: {outcome.get('error') or outcome.get('limit')}"]
            result["listing_outcome"] = gate.outcome
            result["gate"] = gate.as_dict()
            listing = {"outcome": gate.outcome, "observed_at": outcome.get("observed_at") or ctx.now(),
                       "evidence": outcome.get("raw_path") or outcome.get("meta_path"),
                       "reasons": gate.reasons,
                       "unique_ids": len(gate.unique_ids) if gate.parsed else None}
            ctx.trace.event("listing-gate", worker=self.name, board=key, outcome=gate.outcome,
                            reasons=gate.reasons, raw_path=outcome.get("raw_path"),
                            meta_path=outcome.get("meta_path"), **{k: v for k, v in gate.as_dict().items()
                                                                     if k not in ("outcome", "reasons")})
        entry = {"provider": board.provider, "token": board.token, "listing": listing, "present": {},
                 "lookups": []}
        if gate is not None and gate.outcome == listing_gate.ACCEPTED:
            entry["present"] = {str(pid): {"posting_id": pid,
                                           "facts": listing_gate.posting_facts(board.provider, rec)}
                                for pid, rec in gate.records.items()}
        if key == f"greenhouse/{_lookup_board()}" and gate is not None and gate.parsed:
            result["lookups"] = self.lookups(key, gate, entry)
        result["_gate_obj"] = gate
        self.board_results[key] = result
        return entry

    def lookups(self, key: str, gate, entry: dict) -> dict:
        ctx = self.ctx
        present = set(gate.unique_ids)
        prerun = {rec["posting_id"]: rec for rec in ctx.pre_doc["postings"].values()
                  if f"{rec['provider']}/{rec['board']}" == key}
        candidates = sorted(pid for pid, rec in prerun.items()
                            if pid not in present and rec["status"]["value"] != GONE)
        selected = candidates[:L.MAX_LOOKUP_TARGETS]
        retained = frozenset(prerun)
        ctx.trace.event("lookup-plan", worker=self.name, board=key, candidates=candidates, selected=selected,
                        not_selected_cap=candidates[L.MAX_LOOKUP_TARGETS:],
                        listing_outcome=gate.outcome)
        results, unchecked = {}, []
        stopped = None
        for pid in selected:
            if stopped:
                unchecked.append(pid)
                continue
            url = lookup_url(pid)
            outcome = self.fetch(board_key=key, target=f"lookup {pid}", url=url,
                                 check=lambda u: check_lookup("GET", u, retained),
                                 sender=lambda u, t: send_lookup("GET", u, retained_ids=retained,
                                                                 transport=ctx.transport, timeout=t),
                                 save_dir=f"runs/{ctx.run_id}/lookups/{key}/{pid}")
            if outcome["kind"] == "not-attempted":
                stopped = outcome["limit"]
                unchecked.append(pid)
                continue
            verdict, note = classify_lookup(pid, outcome)
            if outcome.get("retry_pending"):
                note += f"; retry pending ({outcome['retry_pending']})"
                stopped = outcome["retry_pending"]
            results[pid] = {"posting_id": pid, "result": verdict, "status": outcome.get("status"),
                            "observed_at": outcome.get("observed_at"), "evidence": outcome.get("meta_path"),
                            "raw_path": outcome.get("raw_path"), "note": note}
            ctx.trace.event("lookup-result", worker=self.name, board=key, posting_id=pid, result=verdict,
                            status=outcome.get("status"), note=note, meta_path=outcome.get("meta_path"))
            entry["lookups"].append(results[pid])
        info = {"candidates": candidates, "selected": selected,
                "not_selected_cap": candidates[L.MAX_LOOKUP_TARGETS:],
                "unchecked": unchecked, "stopped_by": stopped, "results": results}
        ctx.trace.event("lookup-done", worker=self.name, board=key, checked=len(results),
                        unchecked=unchecked, stopped_by=stopped)
        return info

    # ---------- the shared-memory write ----------

    def submit(self, entries: list[dict]) -> None:
        ctx = self.ctx
        if not any(e["listing"] is not None or e["lookups"] for e in entries):
            self.write["status"] = "nothing-to-submit"
            ctx.trace.event("memory-skip", worker=self.name, reason="no observations to record")
            return
        patch = {"worker": self.name, "run_id": ctx.run_id, "boards": entries}
        base_version, base_doc = ctx.pre_version, ctx.pre_doc
        for try_no in range(1, L.MEMORY_CONFLICT_RERUNS + 2):
            proposed = apply_patch(base_doc, patch)
            hook = ctx.hooks.get("before_submit")
            if hook:
                hook(self.name, try_no, base_version)
            record = {"label": ctx.mode_label, "worker": self.name, "try": try_no,
                      "base_version": base_version, "patch": patch}
            sub_path = js4io.rel(ctx.root, js4io.write(
                ctx.root, f"runs/{ctx.run_id}/writes/{self.name}-submit-{try_no}.json",
                (json.dumps(record, indent=1, ensure_ascii=False) + "\n").encode("utf-8")))
            ctx.trace.event("memory-submit", worker=self.name, try_no=try_no, base_version=base_version,
                            request=sub_path)
            try:
                committed = ctx.store.commit(base_version, proposed, writer=self.name, run_id=ctx.run_id,
                                             at=ctx.now())
            except StaleWrite as err:
                self.write["submissions"].append({"try": try_no, "result": "rejected", "request": sub_path,
                                                  "expected_version": err.expected,
                                                  "current_version": err.current})
                ctx.trace.event("memory-reject", worker=self.name, try_no=try_no, expected_version=err.expected,
                                current_version=err.current, request=sub_path, error=str(err))
                hook = ctx.hooks.get("after_reject")
                if hook:
                    hook(self.name, try_no, err)
                if try_no > L.MEMORY_CONFLICT_RERUNS:
                    self.write["status"] = "unresolved"
                    ctx.trace.event("memory-unresolved", worker=self.name,
                                    reason="second conflict; worker stops with an unresolved update")
                    return
                base_version, base_doc, _ = ctx.store.read()
                ctx.trace.event("memory-reread", worker=self.name, version=base_version)
                continue
            except MemoryError_ as err:
                self.write["status"] = "failed"
                raise
            self.write["submissions"].append({"try": try_no, "result": "committed", "request": sub_path,
                                              **committed})
            self.write["status"] = "committed"
            ctx.trace.event("memory-commit", worker=self.name, try_no=try_no, base_version=base_version,
                            new_version=committed["version"], sha256=committed["sha256"],
                            snapshot=committed["snapshot"])
            hook = ctx.hooks.get("after_commit")
            if hook:
                hook(self.name, committed)
            return


def _lookup_board() -> str:
    from .policy import LOOKUP_BOARD
    return LOOKUP_BOARD


def _brief(outcome: dict | None) -> dict | None:
    if outcome is None:
        return None
    return {k: outcome.get(k) for k in ("kind", "status", "error", "attempt", "run_attempt", "raw_path",
                                         "meta_path", "observed_at", "limit", "retry_pending")}
