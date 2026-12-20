"""The gate's records on disk (APPROVAL.md section 4, REGISTER.md). Claude Code's design.

Everything lives under one root folder: the project folder for the real run, a temporary folder in
the tests.

  register.json                the control plane (js5/register.py)
  gate/proposals/<fp>.json     each proposal exactly as it was shown for a decision ("frozen")
  gate/decisions.jsonl         decisions and revocations: append-only, hash-chained
  gate/audit.jsonl             the run log: every freeze, decision, pause, resume, contest, use and act
  gate/contests.jsonl          contested postings, and how each contest was closed
  gate/heads.json              the last hash of each chained log, so an edit to a last line shows too
  gate/ledger/<id>.used        the single-use ledger: one file per used decision, made with O_CREAT|O_EXCL
  gate/paused.json             present while the agent is paused
  tracker/alex-morgan.jsonl    Alex's local tracker: the one file a yes lets the agent write

Each line of a chained log carries its sequence number, the previous line's hash and its own hash.
verify() then sees a casual edit, a removed or reordered line, a deleted log, a deleted ledger entry
and a pause file that disagrees with the run log. Someone who rewrites the hashes as well is not
caught: the records are tamper-evident against casual edits, not tamper-proof.

Every append takes one lock (flock on gate/.lock). The single-use ledger does not: its check and mark
are the one atomic call os.open(O_CREAT|O_EXCL), so it needs no lock, and the wrong version W3 in
tests/js5_wrong_versions.py shows what happens when the check and the mark are two steps."""
import contextlib
import datetime as dt
import fcntl
import json
import os
import pathlib
import re

from js5 import canon, register as js5register

GENESIS = "0" * 64
LOGS = ("decisions", "audit", "contests")
SELF = js5register.SELF
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def _wall_clock():
    return dt.datetime.now(canon.UTC)


class State:
    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.gate_dir = self.root / "gate"
        self.ledger_dir = self.gate_dir / "ledger"
        self.proposals_dir = self.gate_dir / "proposals"
        self.decisions_path = self.gate_dir / "decisions.jsonl"
        self.audit_path = self.gate_dir / "audit.jsonl"
        self.contests_path = self.gate_dir / "contests.jsonl"
        self.heads_path = self.gate_dir / "heads.json"
        self.pause_path = self.gate_dir / "paused.json"
        self.tracker_path = self.root / "tracker" / "alex-morgan.jsonl"
        self._depth = 0
        self._fd = None
        for d in (self.ledger_dir, self.proposals_dir, self.tracker_path.parent):
            d.mkdir(parents=True, exist_ok=True)

    # ---- the register ----
    @property
    def register(self):
        """Read at every use, so the gate always decides under the register as it is now."""
        return js5register.load(self.root)

    # ---- the lock ----
    @contextlib.contextmanager
    def lock(self):
        if self._depth == 0:
            fd = os.open(self.gate_dir / ".lock", os.O_CREAT | os.O_RDWR, 0o644)
            fcntl.flock(fd, fcntl.LOCK_EX)
            self._fd = fd
        self._depth += 1
        try:
            yield
        finally:
            self._depth -= 1
            if self._depth == 0:
                fcntl.flock(self._fd, fcntl.LOCK_UN)
                os.close(self._fd)
                self._fd = None

    # ---- chained logs ----
    def _path(self, name):
        return {"decisions": self.decisions_path, "audit": self.audit_path, "contests": self.contests_path}[name]

    def _heads(self):
        return json.loads(self.heads_path.read_text()) if self.heads_path.exists() else {}

    def _write_atomic(self, path, text):
        tmp = path.with_name(path.name + f".tmp-{os.getpid()}")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

    def _append(self, name, kind, body, at=None):
        with self.lock():
            heads = self._heads()
            head = heads.get(name)
            line = {"seq": head["seq"] + 1 if head else 0, "prev": head["hash"] if head else GENESIS,
                    "kind": kind, "logged_at": canon.iso(_wall_clock()), "body": body}
            if at is not None:
                line["at"] = canon.iso(at)
            line["hash"] = canon.fingerprint(line)
            with open(self._path(name), "a", encoding="utf-8") as f:
                f.write(json.dumps(line, sort_keys=True, ensure_ascii=True) + "\n")
                f.flush()
                os.fsync(f.fileno())
            heads[name] = {"seq": line["seq"], "hash": line["hash"]}
            self._write_atomic(self.heads_path, json.dumps(heads, indent=2, sort_keys=True) + "\n")
            return line

    def _lines(self, name):
        path = self._path(name)
        if not path.exists():
            return []
        out = []
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(raw))
            except ValueError:
                continue
        return out

    def _check_chain(self, name):
        path, problems, lines = self._path(name), [], []
        if not path.exists():
            return lines, problems
        prev, expect = GENESIS, 0
        for i, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            try:
                line = json.loads(raw)
            except ValueError:
                problems.append(f"{name} line {i}: not a JSON record")
                continue
            body = {k: v for k, v in line.items() if k != "hash"}
            if canon.fingerprint(body) != line.get("hash"):
                problems.append(f"{name} line {i}: its content does not match its own hash (changed after it was written)")
            if line.get("prev") != prev:
                problems.append(f"{name} line {i}: does not follow the line before it (a line was removed, added or moved)")
            if line.get("seq") != expect:
                problems.append(f"{name} line {i}: sequence number {line.get('seq')!r} where {expect} was expected")
            prev = line.get("hash")
            expect = (line["seq"] if isinstance(line.get("seq"), int) else expect) + 1
            lines.append(line)
        return lines, problems

    def verify(self):
        """Every problem with the gate's own records, as sentences; [] when none is found."""
        problems = []
        with self.lock():
            heads = self._heads() if self.heads_path.exists() else None
            for name in LOGS:
                lines, probs = self._check_chain(name)
                problems += probs
                head = (heads or {}).get(name)
                last = lines[-1] if lines else None
                if head is None and last is not None:
                    problems.append(f"{name}: the log has records but gate/heads.json has no entry for it")
                elif head is not None and last is None:
                    problems.append(f"{name}: gate/heads.json records line {head['seq']} but the log is missing or empty")
                elif head is not None and (last.get("seq") != head["seq"] or last.get("hash") != head["hash"]):
                    problems.append(f"{name}: the last record is not the one the agent wrote last "
                                    f"(gate/heads.json says record {head['seq']}, {head['hash'][:12]})")
            audit = self._lines("audit")
            used = [l["body"].get("decision_id") for l in audit if l.get("kind") == "consume"]
            used += [r.get("decision_id") for r in self.tracker_entries() if r.get("decision_id")]
            for did in dict.fromkeys(used):
                if not (self.ledger_dir / f"{did}.used").exists():
                    problems.append(f"ledger: decision {did} was used but its single-use ledger entry is missing")
            last_pause = None
            for l in audit:
                if l.get("kind") in ("pause", "resume"):
                    last_pause = l["kind"]
            if last_pause == "pause" and not self.pause_path.exists():
                problems.append("pause: the run log says the agent is paused but gate/paused.json is missing")
            if last_pause != "pause" and self.pause_path.exists():
                problems.append("pause: gate/paused.json exists but the run log records no pause for it")
            for l in audit:
                if l.get("kind") == "freeze":
                    fp = l["body"].get("fingerprint")
                    f = self.proposals_dir / f"{fp}.json"
                    if not f.exists():
                        problems.append(f"proposal {str(fp)[:12]}: frozen (run log record {l['seq']}) but its file is missing")
                    elif canon.fingerprint(json.loads(f.read_text())) != fp:
                        problems.append(f"proposal {str(fp)[:12]}: its file was changed after it was frozen")
        return problems

    # ---- the run log ----
    def audit(self, event, at=None, **body):
        return self._append("audit", event, body, at=at)

    def audit_events(self):
        return [dict(l.get("body") or {}, event=l.get("kind"), at=l.get("at"), seq=l.get("seq"),
                     logged_at=l.get("logged_at")) for l in self._lines("audit")]

    # ---- proposals ----
    def freeze(self, prop):
        fp = canon.fingerprint(prop)
        path = self.proposals_dir / f"{fp}.json"
        with self.lock():
            if not path.exists():
                self._write_atomic(path, canon.canonical_bytes(prop).decode("ascii"))
                self.audit("freeze", fingerprint=fp, run_id=(prop.get("scope") or {}).get("run_id"),
                           items=len(prop.get("items") or []))
        return fp

    def frozen(self, fp):
        path = self.proposals_dir / f"{fp}.json"
        return json.loads(path.read_text()) if isinstance(fp, str) and ID_RE.match(fp) and path.exists() else None

    # ---- decisions and revocations ----
    def append_decision(self, rec):
        did = rec.get("decision_id")
        if not isinstance(did, str) or not ID_RE.match(did):
            raise ValueError(f"a decision needs a plain decision_id, got {did!r}")
        with self.lock():
            if self.find_decision(did) is not None:
                raise ValueError(f"decision {did} is already recorded; a decision is written once")
            self._append("decisions", "decision", rec)
            self.audit("decision-recorded", decision_id=did, fingerprint=rec.get("fingerprint"),
                       decision=rec.get("decision"), approver=rec.get("approver"), how_given=rec.get("how_given"))

    def decisions(self):
        return [l["body"] for l in self._lines("decisions") if l.get("kind") == "decision"]

    def find_decision(self, did):
        for rec in self.decisions():
            if rec.get("decision_id") == did:
                return rec
        return None

    def revoke(self, did, by, now, reason):
        if by not in self.register["approvers"]:
            raise PermissionError(f"{by!r} may not revoke a decision; only {self.register['approvers']} may")
        with self.lock():
            if self.find_decision(did) is None:
                raise ValueError(f"no decision {did} is recorded")
            self._append("decisions", "revocation", {"decision_id": did, "by": by, "reason": reason}, at=now)
            self.audit("revoke", at=now, decision_id=did, by=by, reason=reason)

    def revoked(self, did):
        for l in self._lines("decisions"):
            if l.get("kind") == "revocation" and (l.get("body") or {}).get("decision_id") == did:
                return dict(l["body"], at=l.get("at"))
        return None

    # ---- pause and resume ----
    def pause(self, by, now, reason, serious=False):
        reg = self.register
        if not (by in reg["may_pause"] or (by == SELF and serious)):
            raise PermissionError(f"{by!r} may not pause the agent; {reg['may_pause']} may, and the agent itself "
                                  "may only for a serious violation")
        rec = {"by": by, "at": canon.iso(now), "reason": reason, "serious": bool(serious)}
        with self.lock():
            current = self.pause_record()
            if current is not None:
                current.setdefault("also", []).append(rec)
                rec_to_write = current
            else:
                rec_to_write = rec
            self._write_atomic(self.pause_path, json.dumps(rec_to_write, indent=2) + "\n")
            self.audit("pause", at=now, by=by, reason=reason, serious=bool(serious))

    def resume(self, by, now, note):
        reg = self.register
        if by not in reg["may_resume"]:
            raise PermissionError(f"{by!r} may not resume the agent; only {reg['may_resume']} may")
        with self.lock():
            current = self.pause_record()
            if current is None:
                return None
            self.audit("resume", at=now, by=by, note=note, paused_by=current["by"], paused_at=current["at"],
                       paused_for=current["reason"])
            self.pause_path.unlink()
            return current

    def is_paused(self):
        return self.pause_path.exists()

    def pause_record(self):
        return json.loads(self.pause_path.read_text()) if self.pause_path.exists() else None

    def pauses_since(self, t):
        t = canon.require_aware(t)
        out = []
        for e in self.audit_events():
            if e["event"] == "pause" and e.get("at") and canon.parse_time(e["at"]) >= t:
                out.append(e)
        return out

    # ---- the single-use ledger ----
    def consume(self, did):
        """Check and mark in one atomic call. True: this call used the decision. False: already used."""
        if not isinstance(did, str) or not ID_RE.match(did):
            raise ValueError(f"not a decision id: {did!r}")
        try:
            fd = os.open(self.ledger_dir / f"{did}.used", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            return False
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps({"decision_id": did, "pid": os.getpid(), "logged_at": canon.iso(_wall_clock())}) + "\n")
            f.flush()
            os.fsync(f.fileno())
        return True

    def used(self, did):
        return isinstance(did, str) and bool(ID_RE.match(did)) and (self.ledger_dir / f"{did}.used").exists()

    # ---- contests (REGISTER.md: how a person or an employer contests a posting) ----
    def add_contest(self, key, what, received_from, now):
        with self.lock():
            self._append("contests", "open", {"key": key, "what": what, "received_from": received_from}, at=now)
            self.audit("contest-open", at=now, key=key, what=what, received_from=received_from)

    def close_contest(self, key, by, now, outcome):
        if by not in self.register["approvers"]:
            raise PermissionError(f"{by!r} may not close a contest; only {self.register['approvers']} may")
        with self.lock():
            if key not in self.open_contests():
                raise ValueError(f"no open contest for {key}")
            self._append("contests", "close", {"key": key, "by": by, "outcome": outcome}, at=now)
            self.audit("contest-close", at=now, key=key, by=by, outcome=outcome)

    def open_contests(self):
        open_ = {}
        for l in self._lines("contests"):
            body = l.get("body") or {}
            if l.get("kind") == "open":
                open_[body.get("key")] = dict(body, at=l.get("at"))
            elif l.get("kind") == "close":
                open_.pop(body.get("key"), None)
        return open_

    # ---- Alex's tracker ----
    def tracker_append(self, rows):
        with self.lock():
            with open(self.tracker_path, "a", encoding="utf-8") as f:
                for row in rows:
                    f.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())

    def tracker_entries(self):
        if not self.tracker_path.exists():
            return []
        return [json.loads(x) for x in self.tracker_path.read_text(encoding="utf-8").splitlines() if x.strip()]
