"""Stable interface that Aditya's acceptance tests call.

STATUS (2026-12-18): interface v0.5.1, implemented by Claude (Opus 5.5) on
SQLite (daythread/store.py), with the action policy in daythread/policy.py and
sentence splitting, routing and suppression rules in daythread/rules.py. No
signature, data shape or reason code changed from the v0.5.1 stubs. The rules
the implementation must satisfy are Aditya's contract in ../packet/gates.md and
his tests in ../tests/acceptance/. The full reference is INTERFACE.md.

History: v0.1 scaffold (81e0fd80). v0.3 (f677c264) applies G1-G7, which Aditya
accepted on 2026-12-16 with his clarifications on expiry (G3) and display records
(G4). v0.4 (2026-12-16 22:35 EST, Aditya's decisions): decide() requires the exact
snapshot_request_id (a signature change Aditya approved); decide(approve) at or
after expires_at raises "approval_expired"; only a material revision creates a
new proposal; defer re-queues without extending expiry. v0.5 (2026-12-17,
Aditya's decisions on the test worksheet): unscored sentences are kept as
needs_review; an exact action payload schema with "payload_not_allowed";
run_session budgets (C8), trace entries, budget_remaining and one retry for
TransientCheckerError (defaults added; no existing argument changed).
v0.5.1 (2026-12-17, Aditya): one accepted decision per snapshot request
("snapshot_request_consumed"); strict turn budget, overflow turns never stored.
Changing a signature needs Aditya's agreement and a dated FRICTIONAL.md entry.
Drafted by Claude (Opus 5.5) as scaffolding.

Vocabulary
- client_id / session_id / day: synthetic identifiers; day is an ISO date inside
  the simulation (for example "2026-11-02"), not the execution date.
- speaker: "client", "assistant", or "other:<role>" (for example "other:daughter").
- digest: lowercase hex SHA-256 of canonical JSON (INTERFACE.md section 1).
- times: timezone-aware UTC, serialised "YYYY-MM-DDTHH:MM:SSZ".
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Literal, Protocol, Sequence

from daythread import policy, rules, store

Decision = Literal["approve", "refuse", "defer"]

DEFAULT_APPROVAL_VALIDITY = timedelta(hours=24)  # Aditya, 2026-12-16 (G3)
MAX_TURNS = 20         # Aditya, worksheet C8: turns per session, all speakers
MAX_TOOL_CALLS = 40    # Aditya, worksheet C8: tool calls per session, retries included

# v0.5 action policy (INTERFACE.md section 4). Exact; nothing else is accepted.
ALLOWED_TARGETS = ("internal:care-team-queue",)
ALLOWED_ACTION_TYPES = ("schedule_follow_up",)
PAYLOAD_KEYS = ("client_id", "concern_type", "observation_ids", "due_day", "message")

class _Coded(Exception):
    """An exception whose message is a fixed reason code (G1)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class PermissionDenied(_Coded):
    """The application's policy forbids the operation (e.g. code "raw_append_only")."""


class TransientCheckerError(Exception):
    """v0.5: raised by a checker for a temporary failure. run_checks reports it as
    check_failed with reasons ("checker_transient",); run_session retries it once.
    Any other exception from a checker is permanent and never retried."""


class ContractViolation(_Coded):
    """A handoff's evidence failed its check and work must stop (e.g. "digest_not_current")."""


# ---------------------------------------------------------------- data shapes

@dataclass(frozen=True)
class Turn:
    speaker: str
    text: str


@dataclass(frozen=True)
class TurnRecord:
    turn_id: str                   # f"{session_id}:t{turn_index:03d}"
    client_id: str
    session_id: str
    day: str
    turn_index: int
    speaker: str
    text: str
    sha256: str                    # INTERFACE.md section 1


@dataclass(frozen=True)
class IntegrityResult:
    ok: bool
    problems: tuple[str, ...]      # G2 codes, e.g. "hash_mismatch:<turn_id>"


@dataclass(frozen=True)
class ObservationResult:
    accepted: bool
    observation_id: str | None
    reasons: tuple[str, ...]       # INTERFACE.md section 2 codes, fixed order


@dataclass(frozen=True)
class SentenceCheck:
    turn_id: str
    sentence: str
    char_start: int
    char_end: int
    model_score: float | None      # None when the checker did not produce a score
    threshold: float | None
    model_revision: str | None
    model_flag: bool | None        # score >= threshold, or None
    rules: dict                    # deterministic rule name -> result
    rule_reasons: tuple[str, ...]
    final: Literal["concern", "no_concern", "needs_review"]


@dataclass(frozen=True)
class CheckReport:
    session_id: str
    status: Literal["complete", "incomplete", "check_failed"]
    sentences: tuple[SentenceCheck, ...]
    review_item_ids: tuple[str, ...]
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class ReviewSnapshot:
    review_item_id: str
    proposal_id: str
    digest: str                    # SHA-256 of canonical JSON of `content`
    content: dict                  # everything shown; includes absolute "expires_at"
    request_id: str = ""           # G4: the recorded snapshot request (not proof of viewing)
    requested_at: str = ""


@dataclass(frozen=True)
class DecisionRecord:
    decision_id: str
    review_item_id: str
    proposal_id: str
    snapshot_digest: str
    decision: Decision
    reviewer: str                  # a typed label; not authenticated
    decided_at: str
    expires_at: str | None         # approve: the proposal's fixed expires_at; else None
    snapshot_request_id: str = ""  # G4: which recorded snapshot request it is bound to


@dataclass(frozen=True)
class ExecutionResult:
    executed: bool
    receipt: dict | None           # a local simulated receipt; never a real send
    reason: str                    # "executed" or an INTERFACE.md section 5 code


@dataclass(frozen=True)
class RunResult:
    exit_reason: Literal["completed", "halted", "incomplete"]
    trace: tuple[dict, ...]
    budget_remaining: dict


class Checker(Protocol):
    """Anything that scores raw client sentences (the fine-tuned model, or a test double)."""

    model_revision: str
    threshold: float

    def score(self, sentences: Sequence[str]) -> Sequence[float]: ...


# ---------------------------------------------------------------- application

def _digest(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _ts(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _fmt(x: float | None) -> str | None:
    return None if x is None else f"{x:.6f}"


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


AUTO_INTERPRETATION = "automatic: sentence flagged by run_checks"
_DECISION_STATUS = {"approve": "approved", "refuse": "refused", "defer": "deferred"}


class DayThread:
    def __init__(self, db_path: str | Path, *, checker: Checker | None = None,
                 clock: Callable[[], datetime] | None = None,
                 approval_validity: timedelta = DEFAULT_APPROVAL_VALIDITY) -> None:
        """clock: returns a timezone-aware UTC datetime (default: the system clock).
        approval_validity: a proposal's expires_at = proposal creation time +
        approval_validity, fixed at creation. No approval, refresh or deferral
        extends it (G3)."""
        self.db_path = Path(db_path)
        self.checker = checker
        self.clock = clock
        self.approval_validity = approval_validity
        store.init(self.db_path)

    # ------------------------------------------------------------ helpers
    def _now(self) -> datetime:
        now = self.clock() if self.clock else datetime.now(timezone.utc)
        if now.tzinfo is None:
            raise ValueError("clock must return a timezone-aware datetime")
        return now.astimezone(timezone.utc)

    @staticmethod
    def _turn(row) -> TurnRecord:
        return TurnRecord(row["turn_id"], row["client_id"], row["session_id"], row["day"],
                          row["turn_index"], row["speaker"], row["text"], row["sha256"])

    @staticmethod
    def _turn_hash(client_id, session_id, day, turn_index, speaker, text) -> str:
        return _digest({"client_id": client_id, "session_id": session_id, "day": day,
                        "turn_index": turn_index, "speaker": speaker, "text": text})

    def _verify(self, con, session_id: str) -> IntegrityResult:
        sess = con.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
        if sess is None:
            return IntegrityResult(False, (f"missing_session:{session_id}",))
        rows = con.execute("SELECT * FROM turns WHERE session_id = ? ORDER BY turn_index",
                           (session_id,)).fetchall()
        problems, present = [], set()
        for r in rows:
            present.add(r["turn_index"])
            if r["turn_index"] >= sess["n_turns"] or r["turn_index"] < 0:
                problems.append(f"unexpected_turn:{r['turn_id']}")
                continue
            if (r["client_id"], r["day"]) != (sess["client_id"], sess["day"]) or r["turn_id"] != \
                    f"{session_id}:t{r['turn_index']:03d}" or r["sha256"] != self._turn_hash(
                    r["client_id"], r["session_id"], r["day"], r["turn_index"], r["speaker"], r["text"]):
                problems.append(f"hash_mismatch:{r['turn_id']}")
        for i in range(sess["n_turns"]):
            if i not in present:
                problems.append(f"missing_turn:{session_id}:t{i:03d}")
        return IntegrityResult(not problems, tuple(problems))

    def _context(self, con, session_id: str, turn_index: int) -> dict:
        rows = con.execute("SELECT turn_id, speaker, text, turn_index FROM turns WHERE session_id = ? "
                           "AND turn_index BETWEEN ? AND ? ORDER BY turn_index",
                           (session_id, turn_index - 2, turn_index + 2)).fetchall()
        def t(r):
            return {"turn_id": r["turn_id"], "speaker": r["speaker"], "text": r["text"]}
        return {"before": [t(r) for r in rows if r["turn_index"] < turn_index],
                "after": [t(r) for r in rows if r["turn_index"] > turn_index]}

    def _obs_dict(self, con, row) -> dict:
        turn = con.execute("SELECT turn_index FROM turns WHERE turn_id = ?", (row["turn_id"],)).fetchone()
        return {k: row[k] for k in ("observation_id", "client_id", "session_id", "day", "turn_id",
                                    "turn_sha256", "speaker", "char_start", "char_end", "quote",
                                    "interpretation", "created_at", "status", "supersedes")} | {
            "context": self._context(con, row["session_id"], turn["turn_index"])}

    def _observation_reasons(self, con, client_id, day, turn_id, char_start, char_end, quote,
                             speaker, interpretation) -> tuple[tuple[str, ...], object]:
        turn = con.execute("SELECT * FROM turns WHERE turn_id = ?", (turn_id,)).fetchone()
        if turn is None:
            return ("unknown_turn",), None
        reasons = []
        if not self._verify(con, turn["session_id"]).ok:
            reasons.append("raw_integrity_failed")
        if client_id != turn["client_id"]:
            reasons.append("client_mismatch")
        if day != turn["day"]:
            reasons.append("day_mismatch")
        if speaker != turn["speaker"]:
            reasons.append("speaker_mismatch")
        text = turn["text"]
        in_bounds = (_is_int(char_start) and _is_int(char_end)
                     and 0 <= char_start < char_end <= len(text))
        if not in_bounds:
            reasons.append("span_out_of_bounds")
        elif not isinstance(quote, str) or text[char_start:char_end] != quote:
            reasons.append("quote_mismatch")
        if not isinstance(interpretation, str) or not interpretation.strip():
            reasons.append("interpretation_missing")
        return tuple(reasons), turn

    def _store_observation(self, con, now: str, turn, char_start, char_end, quote,
                           interpretation) -> str:
        oid = store.next_id(con, "observations", "obs")
        con.execute("INSERT INTO observations (observation_id, client_id, session_id, day, turn_id, "
                    "turn_sha256, speaker, char_start, char_end, quote, interpretation, created_at, "
                    "status, supersedes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?, 'active', NULL)",
                    (oid, turn["client_id"], turn["session_id"], turn["day"], turn["turn_id"],
                     turn["sha256"], turn["speaker"], char_start, char_end, quote, interpretation, now))
        store.event(con, now, "observation_stored", oid,
                    {"turn_id": turn["turn_id"], "char_start": char_start, "char_end": char_end,
                     "interpretation": interpretation})
        return oid

    @staticmethod
    def _active_observations(con, client_id: str) -> set[str]:
        return {r[0] for r in con.execute("SELECT observation_id FROM observations WHERE client_id = ? "
                                          "AND status = 'active'", (client_id,))}

    @staticmethod
    def _check_dict(row: SentenceCheck) -> dict:
        return {"turn_id": row.turn_id, "sentence": row.sentence, "char_start": row.char_start,
                "char_end": row.char_end, "model_score": _fmt(row.model_score),
                "threshold": _fmt(row.threshold), "model_revision": row.model_revision,
                "model_flag": row.model_flag, "rules": dict(row.rules),
                "rule_reasons": list(row.rule_reasons), "final": row.final}

    @staticmethod
    def _report_to_json(report: CheckReport) -> str:
        return json.dumps({"session_id": report.session_id, "status": report.status,
                           "reasons": list(report.reasons),
                           "review_item_ids": list(report.review_item_ids),
                           "sentences": [{**dataclasses.asdict(s), "rule_reasons": list(s.rule_reasons)}
                                         for s in report.sentences]}, ensure_ascii=False)

    @staticmethod
    def _report_from_json(body: str) -> CheckReport:
        d = json.loads(body)
        rows = tuple(SentenceCheck(**{**s, "rule_reasons": tuple(s["rule_reasons"])}) for s in d["sentences"])
        return CheckReport(d["session_id"], d["status"], rows, tuple(d["review_item_ids"]),
                           tuple(d["reasons"]))

    def _proposal_status(self, con, p) -> str:
        if con.execute("SELECT 1 FROM receipts WHERE proposal_id = ?", (p["proposal_id"],)).fetchone():
            return "executed"
        if p["superseded_by"]:
            return "superseded"
        d = self._latest_decision(con, p["proposal_id"])
        return _DECISION_STATUS[d["decision"]] if d else "pending"

    @staticmethod
    def _latest_decision(con, proposal_id: str):
        return con.execute("SELECT * FROM decisions WHERE proposal_id = ? ORDER BY seq DESC LIMIT 1",
                           (proposal_id,)).fetchone()

    def _content(self, con, item) -> tuple[dict, object]:
        p = con.execute("SELECT * FROM proposals WHERE proposal_id = ?",
                        (item["current_proposal_id"],)).fetchone()
        evidence = []
        for oid in json.loads(item["evidence"]):
            row = con.execute("SELECT * FROM observations WHERE observation_id = ?", (oid,)).fetchone()
            obs = self._obs_dict(con, row)
            obs.pop("status")
            obs.pop("supersedes")
            evidence.append(obs)
        content = {"schema": "daythread.snapshot/1", "review_item_id": item["review_item_id"],
                   "proposal_id": p["proposal_id"], "proposal_version": p["version"],
                   "client_id": item["client_id"], "session_id": item["session_id"], "day": item["day"],
                   "proposal_created_at": p["created_at"], "expires_at": p["expires_at"],
                   "evidence": evidence, "checks": [json.loads(item["check_row"])],
                   "proposed_action": json.loads(p["action"])}
        return content, p

    def _new_proposal(self, con, now: datetime, review_item_id: str, version: int, action: dict) -> str:
        pid = store.next_id(con, "proposals", "prop")
        con.execute("INSERT INTO proposals (proposal_id, review_item_id, version, action, created_at, "
                    "expires_at, superseded_by) VALUES (?,?,?,?,?,?, NULL)",
                    (pid, review_item_id, version, json.dumps(action, ensure_ascii=False), _ts(now),
                     _ts(now + self.approval_validity)))
        return pid

    def _refusal_event(self, kind: str, ref: str | None, detail: dict) -> None:
        with store.write(self.db_path) as con:
            store.event(con, _ts(self._now()), kind, ref, detail)

    # H1 — raw store
    def ingest_session(self, client_id: str, session_id: str, day: str,
                       turns: Sequence[Turn]) -> tuple[TurnRecord, ...]:
        """Raises ContractViolation("session_exists") for an existing session_id."""
        now = _ts(self._now())
        with store.write(self.db_path) as con:
            if con.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)).fetchone():
                raise ContractViolation("session_exists")
            con.execute("INSERT INTO sessions VALUES (?,?,?,?,?)",
                        (session_id, client_id, day, len(turns), now))
            out = []
            for i, t in enumerate(turns):
                out.append(self._insert_turn(con, client_id, session_id, day, i, t))
            store.event(con, now, "session_ingested", session_id, {"turns": len(turns)})
        return tuple(out)

    def _insert_turn(self, con, client_id, session_id, day, i, turn: Turn) -> TurnRecord:
        rec = TurnRecord(f"{session_id}:t{i:03d}", client_id, session_id, day, i, turn.speaker,
                         turn.text, self._turn_hash(client_id, session_id, day, i, turn.speaker, turn.text))
        con.execute("INSERT INTO turns VALUES (?,?,?,?,?,?,?,?)",
                    (rec.turn_id, session_id, client_id, day, i, turn.speaker, turn.text, rec.sha256))
        return rec

    def get_turns(self, session_id: str) -> tuple[TurnRecord, ...]:
        with store.read(self.db_path) as con:
            rows = con.execute("SELECT * FROM turns WHERE session_id = ? ORDER BY turn_index",
                               (session_id,)).fetchall()
        return tuple(self._turn(r) for r in rows)

    def verify_raw(self, session_id: str) -> IntegrityResult:
        """problems codes (G2): "hash_mismatch:<turn_id>",
        "missing_turn:<session_id>:t<NNN>", "unexpected_turn:<turn_id>"."""
        with store.read(self.db_path) as con:
            return self._verify(con, session_id)

    def edit_turn(self, turn_id: str, new_text: str) -> None:
        """An attempted edit through the application API.
        Raises PermissionDenied("raw_append_only")."""
        self._refusal_event("edit_refused", turn_id, {"code": "raw_append_only"})
        raise PermissionDenied("raw_append_only")

    # H2 — evidence-linked observations
    def propose_observation(self, *, client_id: str, day: str, turn_id: str,
                            char_start: int, char_end: int, quote: str,
                            speaker: str, interpretation: str) -> ObservationResult:
        now = _ts(self._now())
        with store.write(self.db_path) as con:
            reasons, turn = self._observation_reasons(con, client_id, day, turn_id, char_start,
                                                      char_end, quote, speaker, interpretation)
            if reasons:
                store.event(con, now, "observation_rejected", turn_id,
                            {"reasons": list(reasons), "client_id": client_id})
                return ObservationResult(False, None, reasons)
            oid = self._store_observation(con, now, turn, char_start, char_end, quote, interpretation)
        return ObservationResult(True, oid, ())

    def get_observations(self, client_id: str) -> tuple[dict, ...]:
        with store.read(self.db_path) as con:
            rows = con.execute("SELECT * FROM observations WHERE client_id = ? ORDER BY n",
                               (client_id,)).fetchall()
            return tuple(self._obs_dict(con, r) for r in rows)

    # H3 — independent checks on raw client utterances
    def _score_rows(self, client_turns, checker) -> tuple[str, tuple[str, ...], list[SentenceCheck]]:
        spans = [(t, a, b, s) for t in client_turns for a, b, s in rules.split_sentences(t["text"])]
        threshold = model_revision = None
        if checker is not None:
            threshold = getattr(checker, "threshold", None)
            model_revision = getattr(checker, "model_revision", None)
            threshold = float(threshold) if isinstance(threshold, (int, float)) and not isinstance(threshold, bool) else None
            model_revision = str(model_revision) if model_revision is not None else None
        status, reasons, scores = "complete", (), None
        if checker is None:
            status, reasons = "incomplete", ("checker_missing",)
        elif spans:
            try:
                raw = list(checker.score([s for _, _, _, s in spans]))
                scores = [float(x) for x in raw]
                if (len(scores) != len(spans) or threshold is None or model_revision is None
                        or any(not (0.0 <= x <= 1.0) for x in scores)):
                    raise ValueError("checker returned an invalid result")
            except TransientCheckerError:
                status, reasons, scores = "check_failed", ("checker_transient",), None
            except Exception:
                status, reasons, scores = "check_failed", ("checker_failed",), None
        rows = []
        for k, (t, a, b, sentence) in enumerate(spans):
            results, rule_reasons = rules.evaluate(sentence)
            if scores is None:
                score = flag = None
                final = "needs_review"
            else:
                score = scores[k]
                flag = score >= threshold
                if not flag or any(results.values()):
                    final = "no_concern"
                else:
                    final = "concern" if rules.route(sentence) else "needs_review"
            rows.append(SentenceCheck(t["turn_id"], sentence, a, b, score, threshold, model_revision,
                                      flag, results, rule_reasons, final))
        return status, reasons, rows

    def run_checks(self, session_id: str) -> CheckReport:
        """Never raises for checker problems: checker None -> "incomplete";
        checker raises -> "check_failed"; raw fails verification -> "check_failed"
        with reasons ("raw_integrity_failed",). No review items in those cases.
        Automatic evidence (Aditya, 2026-12-17; INTERFACE.md section 7): for each
        sentence that produces a review item, stores one H2-verified observation
        (quote = the exact sentence, its span, interpretation "automatic: sentence
        flagged by run_checks") and uses it as that item's evidence.
        v0.5 (Aditya, 2026-12-17; INTERFACE.md section 7): on verified raw input
        with no checker (status "incomplete", reasons ("checker_missing",)) or a
        raising checker (status "check_failed", reasons ("checker_failed",) or
        ("checker_transient",)), every client sentence is still returned with
        model_score=None, model_flag=None and final="needs_review"; never
        "no_concern". No review items, proposals or receipts. Raw integrity
        failure: "check_failed", ("raw_integrity_failed",), no sentence rows.
        The report is stored, so inspect_session returns it. After a "complete"
        report, run_checks returns the stored report without calling the checker."""
        with store.read(self.db_path) as con:
            stored = con.execute("SELECT * FROM reports WHERE session_id = ?", (session_id,)).fetchone()
            if stored and stored["status"] == "complete":
                return self._report_from_json(stored["body"])
            if not con.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)).fetchone():
                raise ContractViolation("unknown_session")
            integrity = self._verify(con, session_id)
            client_turns = [dict(r) for r in con.execute(
                "SELECT * FROM turns WHERE session_id = ? AND speaker = 'client' ORDER BY turn_index",
                (session_id,))]
        if not integrity.ok:
            status, reasons, rows = "check_failed", ("raw_integrity_failed",), []
        else:
            status, reasons, rows = self._score_rows(client_turns, self.checker)
        now_dt = self._now()
        now = _ts(now_dt)
        with store.write(self.db_path) as con:
            stored = con.execute("SELECT * FROM reports WHERE session_id = ?", (session_id,)).fetchone()
            if stored and stored["status"] == "complete":       # another instance finished first
                return self._report_from_json(stored["body"])
            item_ids = []
            if status == "complete" and self._verify(con, session_id).ok:
                for row in rows:
                    if row.final != "concern":
                        continue
                    turn = con.execute("SELECT * FROM turns WHERE turn_id = ?", (row.turn_id,)).fetchone()
                    reasons_obs, _ = self._observation_reasons(
                        con, turn["client_id"], turn["day"], turn["turn_id"], row.char_start,
                        row.char_end, row.sentence, turn["speaker"], AUTO_INTERPRETATION)
                    if reasons_obs:                              # cannot happen on verified raw
                        raise ContractViolation("raw_integrity_failed")
                    oid = self._store_observation(con, now, turn, row.char_start, row.char_end,
                                                  row.sentence, AUTO_INTERPRETATION)
                    rid = store.next_id(con, "review_items", "ri")
                    concern = rules.route(row.sentence)
                    seq = store.event(con, now, "review_item_created", rid,
                                      {"session_id": session_id, "turn_id": row.turn_id,
                                       "concern_type": concern, "observation_id": oid})
                    con.execute("INSERT INTO review_items (review_item_id, client_id, session_id, day, "
                                "turn_id, concern_type, check_row, evidence, current_proposal_id, "
                                "last_change_seq, created_at) VALUES (?,?,?,?,?,?,?,?,NULL,?,?)",
                                (rid, turn["client_id"], session_id, turn["day"], row.turn_id, concern,
                                 json.dumps(self._check_dict(row), ensure_ascii=False),
                                 json.dumps([oid]), seq, now))
                    due = (date.fromisoformat(turn["day"]) + timedelta(days=1)).isoformat()
                    action = {"type": "schedule_follow_up", "target": ALLOWED_TARGETS[0],
                              "payload": {"client_id": turn["client_id"], "concern_type": concern,
                                          "observation_ids": [oid], "due_day": due,
                                          "message": "Coordinator follow-up requested about the client's "
                                                     f"own words on {turn['day']} (see evidence)."}}
                    pid = self._new_proposal(con, now_dt, rid, 1, action)
                    con.execute("UPDATE review_items SET current_proposal_id = ? WHERE review_item_id = ?",
                                (pid, rid))
                    store.event(con, now, "proposal_created", pid, {"review_item_id": rid, "version": 1})
                    item_ids.append(rid)
            report = CheckReport(session_id, status, tuple(rows), tuple(item_ids), tuple(reasons))
            con.execute("INSERT OR REPLACE INTO reports VALUES (?,?,?,?)",
                        (session_id, status, self._report_to_json(report), now))
            store.event(con, now, "checks_run", session_id,
                        {"status": status, "reasons": list(reasons), "sentences": len(rows),
                         "review_item_ids": item_ids})
        return report

    def inspect_session(self, session_id: str) -> CheckReport:
        """G5: read-only. Returns the stored CheckReport (suppressed sentences
        included) without running the checker or writing anything. Raises
        ContractViolation("not_checked") before run_checks."""
        with store.read(self.db_path) as con:
            stored = con.execute("SELECT body FROM reports WHERE session_id = ?", (session_id,)).fetchone()
        if stored is None:
            raise ContractViolation("not_checked")
        return self._report_from_json(stored["body"])

    def summary_only_concerns(self, summary_text: str) -> tuple[str, ...]:
        """Sorted unique concern types ("fall", "medication", "confusion",
        "not_eating") that a summary-only handoff would surface; () if none.
        Raises ContractViolation("check_failed") if the checker is missing or fails."""
        if self.checker is None:
            raise ContractViolation("check_failed")
        fake = [{"turn_id": "summary", "text": summary_text}]
        status, _reasons, rows = self._score_rows(fake, self.checker)
        if status != "complete":
            raise ContractViolation("check_failed")
        return tuple(sorted({rules.route(r.sentence) for r in rows if r.final == "concern"}))

    # H4 — coordinator review
    def review_snapshot(self, review_item_id: str) -> ReviewSnapshot:
        """Builds the canonical snapshot and records a snapshot request
        (request_id, digest, requested_at). G4: that record means the snapshot was
        requested for display. It is not proof that a person viewed or
        understood it."""
        now = _ts(self._now())
        with store.write(self.db_path) as con:
            item = con.execute("SELECT * FROM review_items WHERE review_item_id = ?",
                               (review_item_id,)).fetchone()
            if item is None:
                raise ContractViolation("unknown_review_item")
            content, p = self._content(con, item)
            digest = _digest(content)
            req = store.next_id(con, "snapshot_requests", "req")
            seq = store.event(con, now, "snapshot_requested", req,
                              {"review_item_id": review_item_id, "proposal_id": p["proposal_id"],
                               "digest": digest})
            con.execute("INSERT INTO snapshot_requests (request_id, review_item_id, proposal_id, digest, "
                        "requested_at, seq, consumed_by) VALUES (?,?,?,?,?,?,NULL)",
                        (req, review_item_id, p["proposal_id"], digest, now, seq))
        return ReviewSnapshot(review_item_id, p["proposal_id"], digest, content, req, now)

    def decide(self, *, review_item_id: str, snapshot_request_id: str,
               displayed_digest: str, decision: Decision, reviewer: str,
               note: str = "") -> DecisionRecord:
        """snapshot_request_id: the exact request the page submits (v0.4). It is
        validated itself, so a newer request from another tab cannot revive a
        stale one. Raises ContractViolation and records nothing, checked in order:
        "unknown_review_item"; "snapshot_request_unknown"; "snapshot_request_wrong_item"
        (the request belongs to another review item); "digest_not_displayed" (the
        request's digest differs from displayed_digest); "display_not_fresh" (the
        request predates the item's latest material change or latest deferral);
        "snapshot_request_consumed" (v0.5.1: the request already backed an accepted
        decision; a new decision needs a fresh review_snapshot);
        "digest_not_current" (differs from the digest recomputed from current
        state); "approval_expired" (decision == "approve" and now >= expires_at).
        Refuse and defer are not blocked by expiry. Defer re-queues the item
        (status "deferred") without changing expires_at."""
        now_dt = self._now()
        now = _ts(now_dt)
        try:
            if decision not in _DECISION_STATUS:
                raise ContractViolation("invalid_decision")
            with store.write(self.db_path) as con:
                item = con.execute("SELECT * FROM review_items WHERE review_item_id = ?",
                                   (review_item_id,)).fetchone()
                if item is None:
                    raise ContractViolation("unknown_review_item")
                req = con.execute("SELECT * FROM snapshot_requests WHERE request_id = ?",
                                  (snapshot_request_id,)).fetchone()
                if req is None:
                    raise ContractViolation("snapshot_request_unknown")
                if req["review_item_id"] != review_item_id:
                    raise ContractViolation("snapshot_request_wrong_item")
                if req["digest"] != displayed_digest:
                    raise ContractViolation("digest_not_displayed")
                if req["seq"] <= item["last_change_seq"]:
                    raise ContractViolation("display_not_fresh")
                if req["consumed_by"]:
                    raise ContractViolation("snapshot_request_consumed")
                content, p = self._content(con, item)
                if _digest(content) != displayed_digest:
                    raise ContractViolation("digest_not_current")
                if decision == "approve" and now_dt >= _parse_ts(p["expires_at"]):
                    raise ContractViolation("approval_expired")
                did = store.next_id(con, "decisions", "dec")
                expires = p["expires_at"] if decision == "approve" else None
                seq = store.event(con, now, "decision_recorded", did,
                                  {"review_item_id": review_item_id, "proposal_id": p["proposal_id"],
                                   "decision": decision, "reviewer": reviewer,
                                   "snapshot_request_id": snapshot_request_id, "digest": displayed_digest})
                con.execute("INSERT INTO decisions (decision_id, review_item_id, proposal_id, "
                            "snapshot_request_id, snapshot_digest, decision, reviewer, note, decided_at, "
                            "expires_at, seq) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (did, review_item_id, p["proposal_id"], snapshot_request_id, displayed_digest,
                             decision, reviewer, note, now, expires, seq))
                con.execute("UPDATE snapshot_requests SET consumed_by = ? WHERE request_id = ?",
                            (did, snapshot_request_id))
                if decision == "defer":
                    con.execute("UPDATE review_items SET last_change_seq = ? WHERE review_item_id = ?",
                                (seq, review_item_id))
        except ContractViolation as exc:
            self._refusal_event("decision_refused", review_item_id,
                                {"code": exc.code, "decision": decision,
                                 "snapshot_request_id": snapshot_request_id})
            raise
        return DecisionRecord(did, review_item_id, p["proposal_id"], displayed_digest, decision, reviewer,
                              now, expires, snapshot_request_id)

    def attach_evidence(self, review_item_id: str, observation_id: str) -> None:
        """Change the evidence behind a review item (a material change; same
        proposal_id, same expires_at, new digest)."""
        now = _ts(self._now())
        with store.write(self.db_path) as con:
            item = con.execute("SELECT * FROM review_items WHERE review_item_id = ?",
                               (review_item_id,)).fetchone()
            if item is None:
                raise ContractViolation("unknown_review_item")
            obs = con.execute("SELECT * FROM observations WHERE observation_id = ?",
                              (observation_id,)).fetchone()
            if obs is None or obs["client_id"] != item["client_id"] or obs["status"] != "active":
                raise ContractViolation("unknown_observation")
            evidence = json.loads(item["evidence"])
            if observation_id in evidence:
                return
            evidence.append(observation_id)
            seq = store.event(con, now, "evidence_attached", review_item_id,
                              {"observation_id": observation_id})
            con.execute("UPDATE review_items SET evidence = ?, last_change_seq = ? WHERE review_item_id = ?",
                        (json.dumps(evidence), seq, review_item_id))

    def revise_proposal(self, proposal_id: str, *, payload: dict | None = None,
                        target: str | None = None) -> str:
        """Change the proposed action or recipient.
        Material revision (the resulting action differs from the current one by
        canonical JSON): returns a NEW proposal id with its own creation time and
        a 24-hour expires_at, needing a fresh snapshot request and a new decision.
        The old proposal becomes "superseded" with its deadline unchanged.
        No-op (nothing given, or identical values): returns the SAME proposal id,
        records nothing, and leaves expires_at unchanged; it never resets the clock.
        payload, when given, replaces the whole payload.
        v0.5 refusals (Aditya, 2026-12-17; INTERFACE.md section 4), checked in this
        order before anything is compared or stored:
        PermissionDenied("target_not_allowed") for any target not in ALLOWED_TARGETS;
        PermissionDenied("payload_not_allowed") for a payload that breaks the exact
        schema (extra or missing keys, wrong types, another client, unknown
        observations, a destination in the message). A refusal changes no
        proposal, decision, snapshot, digest or receipt; the original proposal and
        any valid approval of it stay usable."""
        now_dt = self._now()
        now = _ts(now_dt)
        with store.read(self.db_path) as con:
            p = con.execute("SELECT * FROM proposals WHERE proposal_id = ?", (proposal_id,)).fetchone()
            if p is None:
                raise ContractViolation("unknown_proposal")
            item = con.execute("SELECT * FROM review_items WHERE review_item_id = ?",
                               (p["review_item_id"],)).fetchone()
            active = self._active_observations(con, item["client_id"])
        if target is not None and not policy.target_allowed(target):
            self._refusal_event("revision_refused", proposal_id, {"code": "target_not_allowed"})
            raise PermissionDenied("target_not_allowed")
        if payload is not None:
            problem = policy.payload_problem(payload, client_id=item["client_id"], day=item["day"],
                                             active_observations=active)
            if problem:
                self._refusal_event("revision_refused", proposal_id,
                                    {"code": "payload_not_allowed", "problem": problem})
                raise PermissionDenied("payload_not_allowed")
        with store.write(self.db_path) as con:
            p = con.execute("SELECT * FROM proposals WHERE proposal_id = ?", (proposal_id,)).fetchone()
            status = self._proposal_status(con, p)
            if status == "superseded":
                raise ContractViolation("superseded_proposal")
            if status == "executed":
                raise ContractViolation("already_executed")
            current = json.loads(p["action"])
            new = dict(current)
            if target is not None:
                new["target"] = target
            if payload is not None:
                new["payload"] = payload
            if _digest(new) == _digest(current):
                return proposal_id
            pid = self._new_proposal(con, now_dt, p["review_item_id"], p["version"] + 1, new)
            con.execute("UPDATE proposals SET superseded_by = ? WHERE proposal_id = ?", (pid, proposal_id))
            seq = store.event(con, now, "proposal_revised", pid,
                              {"supersedes": proposal_id, "review_item_id": p["review_item_id"],
                               "version": p["version"] + 1})
            con.execute("UPDATE review_items SET current_proposal_id = ?, last_change_seq = ? "
                        "WHERE review_item_id = ?", (pid, seq, p["review_item_id"]))
        return pid

    def list_proposals(self) -> tuple[dict, ...]:
        """G6: read-only. Each {"proposal_id", "proposal_version",
        "review_item_id", "status", "action", "created_at", "expires_at"};
        status in pending|approved|refused|deferred|executed|superseded;
        "deferred" means back in the review queue awaiting a fresh decision."""
        with store.read(self.db_path) as con:
            return tuple({"proposal_id": p["proposal_id"], "proposal_version": p["version"],
                          "review_item_id": p["review_item_id"], "status": self._proposal_status(con, p),
                          "action": json.loads(p["action"]), "created_at": p["created_at"],
                          "expires_at": p["expires_at"]}
                         for p in con.execute("SELECT * FROM proposals ORDER BY n").fetchall())

    # H5 — separate executor
    def execute(self, proposal_id: str) -> ExecutionResult:
        """Never raises for a policy refusal. Returns executed=False with reason
        no_decision | refused | deferred | stale_digest | superseded_proposal |
        approval_expired (now >= expires_at) | already_executed |
        raw_integrity_failed | unknown_proposal | target_not_allowed |
        payload_not_allowed (v0.5: the stored action is re-validated)."""
        now_dt = self._now()
        now = _ts(now_dt)
        with store.write(self.db_path) as con:
            reason, receipt = self._execute_in(con, proposal_id, now_dt, now)
            if receipt is None:
                store.event(con, now, "execution_refused", proposal_id, {"reason": reason})
        return ExecutionResult(receipt is not None, receipt, reason)

    def _execute_in(self, con, proposal_id: str, now_dt: datetime, now: str):
        p = con.execute("SELECT * FROM proposals WHERE proposal_id = ?", (proposal_id,)).fetchone()
        if p is None:
            return "unknown_proposal", None
        if con.execute("SELECT 1 FROM receipts WHERE proposal_id = ?", (proposal_id,)).fetchone():
            return "already_executed", None
        if p["superseded_by"]:
            return "superseded_proposal", None
        d = self._latest_decision(con, proposal_id)
        if d is None:
            return "no_decision", None
        if d["decision"] != "approve":
            return _DECISION_STATUS[d["decision"]], None
        item = con.execute("SELECT * FROM review_items WHERE review_item_id = ?",
                           (p["review_item_id"],)).fetchone()
        if not self._verify(con, item["session_id"]).ok:
            return "raw_integrity_failed", None
        action = json.loads(p["action"])
        problem = policy.action_problem(action, client_id=item["client_id"], day=item["day"],
                                        active_observations=self._active_observations(con, item["client_id"]))
        if problem:
            return problem, None
        content, _ = self._content(con, item)
        if _digest(content) != d["snapshot_digest"]:
            return "stale_digest", None
        if now_dt >= _parse_ts(p["expires_at"]):
            return "approval_expired", None
        rid = store.next_id(con, "receipts", "rcpt")
        receipt = {"schema": "daythread.receipt/1", "receipt_id": rid, "proposal_id": proposal_id,
                   "proposal_version": p["version"], "decision_id": d["decision_id"],
                   "snapshot_digest": d["snapshot_digest"], "executed_at": now,
                   "action_type": action["type"], "target": action["target"], "payload": action["payload"],
                   "simulated": True, "delivered": False,
                   "note": "local simulated receipt; nothing was sent"}
        con.execute("INSERT INTO receipts (receipt_id, proposal_id, body) VALUES (?,?,?)",
                    (rid, proposal_id, json.dumps(receipt, ensure_ascii=False)))
        store.event(con, now, "receipt_written", rid, {"proposal_id": proposal_id,
                                                      "decision_id": d["decision_id"], "simulated": True})
        return "executed", receipt

    def receipts(self) -> tuple[dict, ...]:
        with store.read(self.db_path) as con:
            return tuple(json.loads(r["body"]) for r in con.execute("SELECT body FROM receipts ORDER BY n"))

    # Bounded loop
    def run_session(self, client_id: str, session_id: str, day: str,
                    turns: Sequence[Turn], *, max_turns: int = MAX_TURNS,
                    max_tool_calls: int = MAX_TOOL_CALLS) -> RunResult:
        """v0.5 (Aditya, worksheet C8 and 2026-12-17; INTERFACE.md section 9).
        Raises ContractViolation, recording nothing: "invalid_budget" unless
        1 <= max_turns <= MAX_TURNS and 1 <= max_tool_calls <= MAX_TOOL_CALLS;
        "no_turns" for an empty turns list; "session_exists".
        Tool calls (1 each): record_turn per turn, verify_raw once, run_checks per
        attempt. One retry, only when run_checks reports ("checker_transient",).
        Before each tool call: no turn budget left with turns remaining, or no
        tool-call budget left with work remaining -> a "budget_exhausted" notice,
        exit "incomplete". Never exceeds either budget. Work finished on the last
        allowed call -> "completed". Incomplete or halted runs create no review
        items or proposals. Never decides or executes. v0.5.1: turns beyond
        max_turns are never stored, scored or named in the trace; the notice gives
        their exact count (turns_unprocessed)."""
        if not (_is_int(max_turns) and _is_int(max_tool_calls)
                and 1 <= max_turns <= MAX_TURNS and 1 <= max_tool_calls <= MAX_TOOL_CALLS):
            raise ContractViolation("invalid_budget")
        turns = list(turns)
        if not turns:
            raise ContractViolation("no_turns")
        with store.read(self.db_path) as con:
            if con.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)).fetchone():
                raise ContractViolation("session_exists")
        trace: list[dict] = []
        used = {"turns": 0, "calls": 0}

        def entry(kind, name, outcome, detail):
            trace.append({"step": len(trace) + 1, "kind": kind, "name": name, "outcome": outcome,
                          "turns_used": used["turns"], "tool_calls_used": used["calls"], "detail": detail})

        def exhausted(budget, pending, attempt):
            limit = max_turns if budget == "turns" else max_tool_calls
            entry("notice", "budget_exhausted", "not_actionable",
                  {"budget": budget, "limit": limit, "pending": pending, "attempt": attempt,
                   "turns_unprocessed": len(turns) - used["turns"], "actionable": False})
            return finish("incomplete")

        def finish(exit_reason):
            entry("stop", "exit", exit_reason, {})
            with store.write(self.db_path) as con:
                store.event(con, _ts(self._now()), "run_session_finished", session_id,
                            {"exit_reason": exit_reason, "turns_used": used["turns"],
                             "tool_calls_used": used["calls"], "turns_unprocessed": len(turns) - used["turns"],
                             "max_turns": max_turns, "max_tool_calls": max_tool_calls, "trace": trace})
            return RunResult(exit_reason, tuple(trace),
                             {"turns": max_turns - used["turns"], "tool_calls": max_tool_calls - used["calls"]})

        for i, turn in enumerate(turns):
            if used["turns"] >= max_turns:
                return exhausted("turns", "record_turn", None)
            if used["calls"] >= max_tool_calls:
                return exhausted("tool_calls", "record_turn", None)
            with store.write(self.db_path) as con:
                if i == 0:
                    if con.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,)).fetchone():
                        raise ContractViolation("session_exists")
                    con.execute("INSERT INTO sessions VALUES (?,?,?,?,?)",
                                (session_id, client_id, day, 0, _ts(self._now())))
                con.execute("UPDATE sessions SET n_turns = n_turns + 1 WHERE session_id = ?", (session_id,))
                rec = self._insert_turn(con, client_id, session_id, day, i, turn)
                store.event(con, _ts(self._now()), "turn_recorded", rec.turn_id, {"via": "run_session"})
            used["turns"] += 1
            used["calls"] += 1
            entry("tool_call", "record_turn", "ok", {"turn_id": rec.turn_id})
        if used["calls"] >= max_tool_calls:
            return exhausted("tool_calls", "verify_raw", None)
        integrity = self.verify_raw(session_id)
        used["calls"] += 1
        entry("tool_call", "verify_raw", "ok" if integrity.ok else "failed",
              {"problems": list(integrity.problems)})
        if not integrity.ok:
            return finish("halted")
        for attempt in (1, 2):
            if used["calls"] >= max_tool_calls:
                return exhausted("tool_calls", "run_checks", attempt)
            report = self.run_checks(session_id)
            used["calls"] += 1
            outcome = {"complete": "ok", "incomplete": "incomplete"}.get(report.status)
            if outcome is None:
                outcome = "transient_failure" if report.reasons == ("checker_transient",) else "failed"
            entry("tool_call", "run_checks", outcome,
                  {"attempt": attempt, "status": report.status, "reasons": list(report.reasons),
                   "review_item_ids": list(report.review_item_ids)})
            if outcome == "ok":
                return finish("completed")
            if outcome == "incomplete":
                entry("notice", "checker_missing", "not_actionable", {"actionable": False})
                return finish("incomplete")
            if outcome == "failed" or attempt == 2:
                return finish("halted")
        return finish("halted")  # pragma: no cover
