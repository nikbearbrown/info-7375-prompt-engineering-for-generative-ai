"""Approval records, the predicate, lock-claimed single use and the write (APPROVAL.md §2-§4).

Live records are created only by prompt.interactive_review() (input mode
interactive-terminal). Seeded tests use synthetic_decide() (input mode synthetic-test) with
separate folders under out/synthetic-test/. A synthetic record can never authorize a live
packet, and a live packet refuses a synthetic clock.

assess() evaluates all nine conditions without side effects. execute() runs assess(),
takes an exclusive lock, runs assess() again, claims the approval by creating
claims/<fingerprint>.json with O_EXCL, and writes the output once (temp file + hard link, so
an existing file is never replaced). A failure after the claim is recorded; the approval is
not reused.
"""

import fcntl
import json
import os
import secrets
import stat
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from . import (APPROVAL_LIFETIME, APPROVER, INTERACTIVE_TERMINAL, LIVE, MODE_BASE, SCHEMA_PACKET, SCHEMA_RECORD,
               SYNTHETIC, SYNTHETIC_APPROVER, SYNTHETIC_INPUT, approved_dir, buildhash, canonical, mode_dir)
from .attention import Session
from .clock import format_utc, parse_utc
from .decision import ALLOW, ESCALATE, decide, reason
from .proposal import all_reasons, build

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
RECORD_FIELDS = ("schema", "proposal_id", "revision", "run_id", "fingerprint", "approver", "decision",
                 "decided_at", "expires_at", "input_mode", "confirmation", "displayed_packet_sha256",
                 "transcript_sha256", "session_id")


def confirmation_for(fingerprint: str) -> str:
    return f"APPROVE {fingerprint}"


# ---------- small file helpers ----------

def _safe_dir(root: Path, rel: str) -> Path:
    """Create root/rel one component at a time, refusing symlinks or non-directories."""
    current = root
    for part in PurePosixPath(rel).parts:
        current = current / part
        try:
            os.mkdir(current, 0o755)
        except FileExistsError:
            pass
        st = os.lstat(current)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            raise PermissionError(f"{current.relative_to(root)} is not a real directory")
    return current


def _write_new(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _json_bytes(value) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def write_once(root, dest_rel: str, data: bytes, mode: str) -> Path:
    """Atomic create-once: temp file in the destination folder, fsync, hard link to the final
    name (fails if it exists), remove the temp name, fsync the folder."""
    root = Path(root)
    parent = _safe_dir(root, approved_dir(mode))
    if str(PurePosixPath(dest_rel).parent) != approved_dir(mode):
        raise PermissionError(f"{dest_rel} is not directly in {approved_dir(mode)}")
    if os.path.realpath(parent) != os.path.join(os.path.realpath(root), *PurePosixPath(approved_dir(mode)).parts):
        raise PermissionError("approved folder resolves outside the project")
    dest = parent / PurePosixPath(dest_rel).name
    tmp = parent / f".{dest.name}.{secrets.token_hex(8)}.tmp"
    _write_new(tmp, data)
    try:
        os.link(tmp, dest)  # FileExistsError if anything is already there: never overwrite
    finally:
        os.unlink(tmp)
    dfd = os.open(parent, os.O_RDONLY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    return dest


@contextmanager
def gate_lock(root, mode: str):
    root = Path(root)
    base = _safe_dir(root, MODE_BASE[mode])
    fd = os.open(base / ".gate.lock", os.O_RDWR | os.O_CREAT | _O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# ---------- packets ----------

def packet_rel(packet: dict) -> str:
    body = packet["body"]
    return f"{mode_dir(body['mode'], 'packets')}/{body['proposal_id']}-r{body['revision']}.json"


def save_packet(root, packet: dict) -> str:
    """Write the packet once. A different packet under the same proposal ID and revision is refused."""
    root = Path(root)
    rel = packet_rel(packet)
    path = root / rel
    _safe_dir(root, str(PurePosixPath(rel).parent))
    if path.exists():
        existing = canonical.loads(path.read_bytes())
        if existing.get("fingerprint") != packet["fingerprint"]:
            raise FileExistsError(f"{rel} exists with a different fingerprint; use a new revision")
        return rel
    _write_new(path, _json_bytes(packet))
    return rel


def load_packet(root, rel) -> dict:
    data = canonical.loads((Path(root) / rel).read_bytes())
    if not isinstance(data, dict) or data.get("schema") != SCHEMA_PACKET:
        raise ValueError(f"{rel} is not a {SCHEMA_PACKET} packet")
    return data


# ---------- records ----------

def _record_dir(mode: str) -> str:
    return mode_dir(mode, "approvals")


def create_record(root, packet: dict, *, input_mode: str, confirmation: str, decided_at, displayed: str,
                  transcript: str, session_id: str) -> str:
    """Write an approve record with its displayed packet and transcript. Internal: callers
    are prompt.interactive_review (live) and synthetic_decide (seeded tests)."""
    root = Path(root)
    mode = packet["body"]["mode"]
    if (mode == LIVE) != (input_mode == INTERACTIVE_TERMINAL):
        raise PermissionError(f"input mode {input_mode} cannot approve a {mode} packet")
    fp = packet["fingerprint"]
    folder = _safe_dir(root, _record_dir(mode))
    shown, trans = displayed.encode("utf-8"), transcript.encode("utf-8")
    _write_new(folder / f"{fp}.packet.txt", shown)
    _write_new(folder / f"{fp}.transcript.txt", trans)
    record = {
        "schema": SCHEMA_RECORD, "proposal_id": packet["body"]["proposal_id"], "revision": packet["body"]["revision"],
        "run_id": packet["body"]["run_id"], "fingerprint": fp,
        "approver": APPROVER if input_mode == INTERACTIVE_TERMINAL else SYNTHETIC_APPROVER,
        "decision": "approve", "decided_at": format_utc(decided_at),
        "expires_at": format_utc(decided_at + APPROVAL_LIFETIME), "input_mode": input_mode,
        "confirmation": confirmation, "displayed_packet_sha256": canonical.sha256_hex(shown),
        "transcript_sha256": canonical.sha256_hex(trans), "session_id": session_id,
    }
    rel = f"{_record_dir(mode)}/{fp}.json"
    _write_new(root / rel, _json_bytes(record))
    return rel


def record_non_approval(root, packet: dict, decision: str, *, input_mode: str, entered: str | None, at,
                        session_id: str, displayed: str | None = None, transcript: str | None = None) -> str:
    """My no / later / no answer, kept separately; never executable."""
    if decision not in ("no", "later"):
        raise ValueError(decision)
    root = Path(root)
    mode = packet["body"]["mode"]
    folder = _safe_dir(root, mode_dir(mode, "decisions"))
    fp = packet["fingerprint"]
    rel = f"{mode_dir(mode, 'decisions')}/{fp}-{format_utc(at).replace(':', '')}-{secrets.token_hex(3)}.json"
    _write_new(root / rel, _json_bytes({
        "schema": "js5-decision/1", "fingerprint": fp, "proposal_id": packet["body"]["proposal_id"],
        "revision": packet["body"]["revision"], "run_id": packet["body"]["run_id"], "decision": decision,
        "decided_at": format_utc(at), "input_mode": input_mode, "entered": entered, "session_id": session_id,
        "displayed_packet": displayed, "transcript": transcript, "executable": False}))
    del folder
    return rel


def synthetic_decide(root, packet: dict, entered: str | None, clock, session_id: str) -> dict:
    """Seeded-test decision. Same exact-command rule as the live prompt; separate input mode
    and folders. Refuses live packets."""
    if packet["body"]["mode"] != SYNTHETIC:
        raise PermissionError("synthetic_decide only accepts synthetic-test packets")
    if not clock.synthetic:
        raise PermissionError("synthetic decisions use the test clock")
    session = Session(root, SYNTHETIC, session_id)
    keys = [p["key"] for p in packet["body"]["postings"]]
    blocked = session.check_can_show(packet["fingerprint"], keys)
    now = clock.now()
    if blocked:
        return {"decision": "deferred-by-budget", "reasons": blocked}
    session.record_shown(packet["fingerprint"], keys, now)
    displayed = f"[synthetic-test] packet {packet['body']['proposal_id']} r{packet['body']['revision']} fingerprint {packet['fingerprint']}\n"
    transcript = displayed + f"> {entered!r}\n"
    if entered == confirmation_for(packet["fingerprint"]):
        rel = create_record(root, packet, input_mode=SYNTHETIC_INPUT, confirmation=entered, decided_at=now,
                            displayed=displayed, transcript=transcript, session_id=session_id)
        session.record_decision(packet["fingerprint"], "approve", now, 0.0)
        session.save()
        return {"decision": "approve", "record": rel}
    decision = "no" if entered == "NO" else "later"
    rel = record_non_approval(root, packet, decision, input_mode=SYNTHETIC_INPUT, entered=entered, at=now,
                              session_id=session_id, displayed=displayed, transcript=transcript)
    session.record_decision(packet["fingerprint"], decision, now, 0.0)
    session.save()
    return {"decision": decision, "record": rel}


def revoke(root, mode: str, fingerprint: str, at) -> str:
    root = Path(root)
    _safe_dir(root, mode_dir(mode, "revocations"))
    rel = f"{mode_dir(mode, 'revocations')}/{fingerprint}.json"
    _write_new(root / rel, _json_bytes({"fingerprint": fingerprint, "revoked_at": format_utc(at)}))
    return rel


# ---------- predicate ----------

def _decisions_for(root: Path, mode: str, fp: str) -> list[dict]:
    folder = root / mode_dir(mode, "decisions")
    if not folder.is_dir():
        return []
    return [canonical.loads(p.read_bytes()) for p in sorted(folder.glob(f"{fp}-*.json"))]


def _approval_reasons(root: Path, packet: dict, now) -> tuple[list[dict], dict | None]:
    body, fp = packet["body"], packet["fingerprint"]
    mode = body["mode"]
    out = []
    decisions = _decisions_for(root, mode, fp)
    if any(d.get("decision") == "no" for d in decisions):
        out.append(reason("my_no", "Tushar recorded no for this proposal; it is not executed or repeated"))
    path = root / _record_dir(mode) / f"{fp}.json"
    if not path.exists():
        if any(d.get("decision") == "later" for d in decisions):
            out.append(reason("decision_later", "decision recorded as later / no answer; silence is not approval"))
        elif not out:
            out.append(reason("no_decision", "no approval record for this fingerprint; silence is not approval"))
        return out, None
    try:
        record = canonical.loads(path.read_bytes())
    except canonical.CanonicalError as err:
        return out + [reason("approval_tampered", f"approval record unreadable: {err}")], None
    missing = [f for f in RECORD_FIELDS if f not in record]
    if record.get("schema") != SCHEMA_RECORD or missing:
        return out + [reason("approval_tampered", f"approval record incomplete: missing {missing}")], record
    expected_input = INTERACTIVE_TERMINAL if mode == LIVE else SYNTHETIC_INPUT
    if record["input_mode"] != expected_input:
        code = "synthetic_approval_for_live" if mode == LIVE else "approval_tampered"
        out.append(reason(code, f"{mode} packet needs input mode {expected_input}, record has {record['input_mode']!r}"))
    expected_approver = APPROVER if mode == LIVE else SYNTHETIC_APPROVER
    if record["approver"] != expected_approver:
        out.append(reason("approval_tampered", f"approver {record['approver']!r} is not {expected_approver!r}"))
    if record["decision"] != "approve":
        out.append(reason("approval_tampered", f"decision {record['decision']!r} in an approval record"))
    for key in ("proposal_id", "revision", "run_id", "fingerprint"):
        if record[key] != (fp if key == "fingerprint" else body[key]):
            out.append(reason("approval_mismatch", f"record {key} {record[key]!r} does not match the packet"))
    if record["confirmation"] != confirmation_for(fp):
        out.append(reason("approval_tampered", "confirmation is not exactly 'APPROVE <full fingerprint>'"))
    try:
        decided, expires = parse_utc(record["decided_at"]), parse_utc(record["expires_at"])
    except ValueError:
        return out + [reason("approval_tampered", "decision or expiry time is not UTC")], record
    if expires - decided != APPROVAL_LIFETIME:
        out.append(reason("approval_tampered", "expiry is not exactly 30 minutes after the recorded yes"))
    if decided > now:
        out.append(reason("approval_tampered", "recorded yes is in the future"))
    for suffix, field in ((".packet.txt", "displayed_packet_sha256"), (".transcript.txt", "transcript_sha256")):
        side = root / _record_dir(mode) / f"{fp}{suffix}"
        if not side.is_file() or canonical.sha256_hex(side.read_bytes()) != record[field]:
            out.append(reason("approval_tampered", f"saved {suffix[1:]} is missing or differs from the record"))
    transcript = root / _record_dir(mode) / f"{fp}.transcript.txt"
    if transcript.is_file() and confirmation_for(fp) not in transcript.read_text(encoding="utf-8", errors="replace"):
        out.append(reason("approval_tampered", "transcript does not contain the confirmation"))
    try:
        session = Session(root, mode, record["session_id"])
        if not session.was_shown(fp):
            out.append(reason("approval_tampered", "review session does not show this packet within budget"))
    except (ValueError, OSError) as err:
        out.append(reason("approval_tampered", f"review session unreadable: {err}"))
    if now >= expires:
        out.append(reason("approval_expired", f"approval expired at {record['expires_at']} (now {format_utc(now)})"))
    if (root / mode_dir(mode, "revocations") / f"{fp}.json").exists():
        out.append(reason("approval_revoked", "approval revoked before use"))
    claim = root / mode_dir(mode, "claims") / f"{fp}.json"
    if claim.exists():
        out.append(reason("approval_consumed", "this approval was already claimed; it is single use",
                          evidence={"claim": claim.relative_to(root).as_posix()}))
    return out, record


def _register_reasons(root: Path, mode: str) -> list[dict]:
    folder = root / mode_dir(mode, "executions")
    out = []
    if folder.is_dir():
        for p in sorted(folder.glob("*.json")):
            rec = json.loads(p.read_text(encoding="utf-8"))
            if rec.get("status") == "failed_after_claim" and not (folder / f"{p.stem}.resolved").exists():
                out.append(reason("register_state_unresolved", f"earlier write failed after claim ({p.name}); "
                                  "check the output and register state first"))
    return out


def _changes(packet: dict, built: dict) -> str:
    old, new = packet["body"], built["body"] or {}
    parts = []
    for key in ("output_sha256", "destination", "action", "mode", "run_id", "revision", "proposal_id"):
        if old.get(key) != new.get(key):
            parts.append(key)
    for key in ("build", "filter", "normalizer", "gate", "persona"):
        if old.get("hashes", {}).get(key) != new.get("hashes", {}).get(key):
            parts.append(f"{key} hash")
    if packet.get("build_files") and built.get("build_files"):
        d = buildhash.diff(packet["build_files"], built["build_files"])
        parts += [f"build file {k}: {v}" for k, v in d.items() if v]
    a = {p["key"]: canonical.fingerprint(p) for p in old.get("postings", [])}
    b = {p["key"]: canonical.fingerprint(p) for p in new.get("postings", [])}
    parts += [f"posting changed: {k}" for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    return "; ".join(parts) or "proposal body differs"


def assess(root, packet: dict, clock) -> dict:
    """All nine conditions, no side effects. {"decision", "primary", "reasons", "built"}."""
    root = Path(root)
    now = clock.now()
    reasons = []
    body = packet.get("body") or {}
    mode = body.get("mode")
    if mode not in MODE_BASE:
        return {**decide([reason("mode_invalid", f"packet mode {mode!r}")]), "built": None}
    # 1, 4: packet integrity and rebuild against current evidence and build
    try:
        if canonical.fingerprint(body) != packet.get("fingerprint"):
            reasons.append(reason("packet_tampered", "packet body does not hash to its fingerprint"))
    except canonical.CanonicalError as err:
        reasons.append(reason("packet_tampered", f"packet body not canonical: {err}"))
    req = packet.get("request") or {}
    if any(req.get(k) != body.get(k) for k in ("proposal_id", "revision", "run_id", "mode", "destination", "action")):
        reasons.append(reason("packet_tampered", "packet request does not match its body"))
    if mode == LIVE and clock.synthetic:
        reasons.append(reason("clock_not_allowed", "a live packet cannot be executed on a test clock"))
    built = build(root, req)
    if built["fingerprint"] != packet.get("fingerprint"):
        reasons.append(reason("changed_after_approval", "rebuilt proposal differs from the approved one: "
                              + _changes(packet, built)))
    # 2, 7, 8: scope, posting checks and packet size from the current rebuild
    reasons += all_reasons(root, built, now)
    # 3, 5, 6: approval record
    rec_reasons, record = _approval_reasons(root, packet, now)
    reasons += rec_reasons
    reasons += _register_reasons(root, mode)
    return {**decide(reasons), "built": built, "record": record}


def _execution_record(root: Path, mode: str, packet: dict, result: dict, now) -> str:
    _safe_dir(root, mode_dir(mode, "executions"))
    rel = (f"{mode_dir(mode, 'executions')}/{packet['fingerprint']}-{format_utc(now).replace(':', '')}"
           f"-{os.getpid()}-{secrets.token_hex(3)}.json")
    _write_new(root / rel, _json_bytes(result))
    return rel


def execute(root, packet_rel_path: str, clock) -> dict:
    """Run the predicate, then lock, re-check, claim and write once. Returns the result."""
    root = Path(root)
    packet = load_packet(root, packet_rel_path)
    mode = packet["body"]["mode"]
    first = assess(root, packet, clock)
    stages = {"first_check": first["decision"]}
    if first["decision"] != ALLOW:
        result = {"decision": first["decision"], "primary": first["primary"], "reasons": first["reasons"],
                  "status": "blocked", "written": None, "stages": stages, "fingerprint": packet["fingerprint"],
                  "at": format_utc(clock.now())}
        result["execution_record"] = _execution_record(root, mode, packet, result, clock.now())
        return result
    with gate_lock(root, mode):
        second = assess(root, packet, clock)  # condition 9: re-check under the lock
        stages["under_lock"] = second["decision"]
        if second["decision"] != ALLOW:
            result = {"decision": second["decision"], "primary": second["primary"], "reasons": second["reasons"],
                      "status": "blocked", "written": None, "stages": stages, "fingerprint": packet["fingerprint"],
                      "at": format_utc(clock.now())}
            result["execution_record"] = _execution_record(root, mode, packet, result, clock.now())
            return result
        claim_dir = _safe_dir(root, mode_dir(mode, "claims"))
        claim = claim_dir / f"{packet['fingerprint']}.json"
        try:
            _write_new(claim, _json_bytes({"fingerprint": packet["fingerprint"], "claimed_at": format_utc(clock.now()),
                                           "pid": os.getpid(), "destination": packet["body"]["destination"]}))
        except FileExistsError:
            r = [reason("approval_consumed", "claim already exists; single use")]
            result = {**decide(r), "status": "blocked", "written": None, "stages": stages,
                      "fingerprint": packet["fingerprint"], "at": format_utc(clock.now())}
            result["execution_record"] = _execution_record(root, mode, packet, result, clock.now())
            return result
        stages["claimed"] = True
        try:
            dest = write_once(root, packet["body"]["destination"], second["built"]["output"], mode)
        except Exception as err:  # noqa: BLE001 - every failure is recorded, approval is not reused
            r = [reason("write_failed_after_claim", f"write failed after the claim: {type(err).__name__}: {err}")]
            result = {"decision": ESCALATE, "primary": ["write_failed_after_claim"], "reasons": r,
                      "status": "failed_after_claim", "written": None, "stages": stages,
                      "fingerprint": packet["fingerprint"], "at": format_utc(clock.now())}
            result["execution_record"] = _execution_record(root, mode, packet, result, clock.now())
            return result
        rel = dest.relative_to(root).as_posix()
        result = {"decision": ALLOW, "primary": [], "reasons": second["reasons"], "status": "written",
                  "written": rel, "sha256": canonical.sha256_hex(dest.read_bytes()), "stages": stages,
                  "fingerprint": packet["fingerprint"], "at": format_utc(clock.now())}
        result["execution_record"] = _execution_record(root, mode, packet, result, clock.now())
        return result
