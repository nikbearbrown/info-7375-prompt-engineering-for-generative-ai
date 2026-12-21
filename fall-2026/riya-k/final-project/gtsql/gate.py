"""CONTRACT §6: the human gate on publishing the report card. Adapted from my JS5 gate (v1.1 lessons included).

The proposal is the card file AND the run log it came from. The fingerprint is recomputed from the files on disk at
write time, so a card or log changed after the review cannot ride on an old yes. Times are passed in, never read here.
"""
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

APPROVER = "Riya Kapadnis"
EXPIRY = timedelta(hours=24)
DECISIONS = ("approve", "refuse", "defer")


def iso(dt):
    if dt.tzinfo is None:
        raise ValueError("naive datetime")
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s):
    if not isinstance(s, str) or not s.endswith("Z"):
        raise ValueError(f"time {s!r} is not UTC ISO-8601 ending in Z")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def fingerprint(card_path, log_path):
    """SHA-256 over the canonical card JSON plus the sha256 of the run log. Content identity, not a signature."""
    card = json.loads(Path(card_path).read_text())
    log_sha = hashlib.sha256(Path(log_path).read_bytes()).hexdigest()
    return hashlib.sha256(canonical({"card": card, "log_sha256": log_sha})).hexdigest()


def check(card_path, log_path, decision, now, revoked=(), used_dir=None):
    if not isinstance(decision, dict):
        return {"outcome": "refuse", "reasons": ["no decision record (silence is not approval)"]}
    d = decision.get("decision")
    if not isinstance(d, str) or d not in DECISIONS:
        return {"outcome": "refuse", "reasons": [f"decision {d!r} is not exactly one of {DECISIONS}"]}
    if d == "refuse":
        return {"outcome": "refuse", "reasons": ["Riya refused"]}
    if d == "defer":
        return {"outcome": "defer", "reasons": ["Riya deferred"]}
    reasons = []
    if decision.get("approver") != APPROVER:
        reasons.append(f"approver {decision.get('approver')!r} is not {APPROVER!r}")
    card = json.loads(Path(card_path).read_text())
    if decision.get("fingerprint") != fingerprint(card_path, log_path):   # fresh, from the files on disk
        reasons.append("fingerprint of the card + log on disk differs from the one approved")
    try:
        expires = parse_time(card["expires_at"])
        if not now < expires:
            reasons.append(f"expired at {card['expires_at']}")
        if not parse_time(decision.get("decided_at")) < expires:
            reasons.append("decided after expiry")
    except (ValueError, KeyError) as e:
        reasons.append(str(e))
    did = decision.get("decision_id")
    if not did:
        reasons.append("no decision_id")
    if did in set(revoked):
        reasons.append(f"decision {did} was revoked")
    if used_dir is not None and did and (Path(used_dir) / str(did)).exists():
        reasons.append(f"decision {did} was already used")
    return {"outcome": "refuse" if reasons else "approve", "reasons": reasons}


def render_report(card, decision, now):
    q = card["questions"]
    lines = [f"# Ground Truth SQL agent: report card for run `{card['run_id']}`", "",
             f"Published {iso(now)} after approval by **{decision['approver']}** (decision `{decision['decision_id']}`,"
             f" fingerprint `{decision['fingerprint'][:16]}…`, decided {decision['decided_at']}).", "",
             f"Model: `{card['model']}` · attempts per question: {card.get('attempts')} · prompt sha256 "
             f"`{card['prompt_sha256'][:16]}…`", ""]
    for k, v in (card.get("summary") or {}).items():
        lines.append(f"- **{k}:** {v}")
    lines += ["", "| id | stop | grade | cause | attempts | question |", "|---|---|---|---|---|---|"]
    for x in q:
        lines.append(f"| {x['id']} | {x['stop']} | {x['grade']} | {x.get('cause') or ''} | {x.get('attempts', '')} |"
                     f" {x['question']} |")
    lines += ["", "What this card does not show: accuracy on any other database, questions or model; that the gold"
              " answers are beyond error; that the approver re-derived every answer."]
    return "\n".join(lines) + "\n"


def publish(card_path, log_path, decision, now, state_dir, revoked=()):
    """The ONLY effect: write REPORT.md, once per decision_id, if check() approves."""
    state = Path(state_dir)
    used = state / "used"
    used.mkdir(parents=True, exist_ok=True)
    res = check(card_path, log_path, decision, now, revoked, used)
    res["checked_at"] = iso(now)
    if res["outcome"] != "approve":
        return res
    try:
        fd = os.open(used / decision["decision_id"], os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return {**res, "outcome": "refuse", "reasons": [f"decision {decision['decision_id']} was already used"]}
    with os.fdopen(fd, "w") as f:
        f.write(iso(now) + "\n")
    card = json.loads(Path(card_path).read_text())
    (state / "REPORT.md").write_text(render_report(card, decision, now))
    res["written"] = str(state / "REPORT.md")
    return res
