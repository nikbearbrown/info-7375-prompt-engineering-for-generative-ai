"""JS5 approval gate, implementing APPROVAL.md v2 as adopted.

Builds a proposal from a pinned row file, fingerprints it, renders it, and decides
refuse / escalate / defer / approve. Two entry points:

* ``review``: the live historical console (system clock, real prompt, decisions.jsonl);
* ``simulate`` and ``simulate_console``: labeled simulations (test clock, supplied
  response, a separate log). They share the same decision logic.

No network access. No saved decision is ever read back as authority.
"""
from __future__ import annotations

import json
import re
import sys
import uuid
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

import js5_independent

ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "snapshot.jsonl"
POLICY_FILE = ROOT / "APPROVAL.md"
MANIFEST = ROOT / "before-v2.sha256"
INPUTS = ROOT / "inputs.sha256"
DECISIONS = ROOT / "decisions.jsonl"

OWNER = "Revan C."
BUDGET = 2
OPENS_AT = "2026-12-12T05:00:00Z"
EXPIRES_AT = "2026-12-14T05:00:00Z"
HISTORICAL_SCOPE = {
    "purpose": "historical_review",
    "boards": ["duolingo", "klaviyo", "patchmypc"],
    "observed_at": "2026-11-29T04:07:22Z",
    "opens_at": OPENS_AT,
    "expires_at": EXPIRES_AT,
}
SEEDED_SCOPE = {
    "purpose": "seeded_test",
    "boards": ["seeded"],
    "observed_at": OPENS_AT,
    "opens_at": OPENS_AT,
    "expires_at": EXPIRES_AT,
}
PROPOSAL_KEYS = {"policy", "scope", "sources", "counts", "items"}

STATUSES = {"present_at_fetch", "gone_from_listing"}
FATES = {"kept", "hard_rule_reject", "below_threshold"}
AUTHS = {"unknown", "not_eligible_for_sponsorship", "requires_existing_authorization",
         "employer_states_supports_work_authorization"}
SPONSORSHIP_CONFLICT = {"not_eligible_for_sponsorship", "requires_existing_authorization"}
BASE_FIELDS = {"id", "title", "place", "status", "mode", "fate", "auth", "reviewed_phrase"}

HEX64 = re.compile(r"[0-9a-f]{64}")
# Rendered as escapes in the readable column: C0/C1 controls and bidirectional overrides.
UNSAFE = re.compile("[\u0000-\u001f\u007f-\u009f‎‏‪-‮⁦-⁩]")

ATTESTATION = ("Typing `yes <full fingerprint>` attests that I, Revan C., compared every "
               "card above with the independent evidence. It approves review of this "
               "historical batch only: no application, contact or eligibility decision.")


# --------------------------------------------------------------------------- inputs

def _sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _pins(manifest: Path) -> dict:
    out = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        value, name = line.split(maxsplit=1)
        out[name] = value
    return out


def _no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate key {key!r}")
        obj[key] = value
    return obj


def _no_constant(name):
    raise ValueError(f"non-finite number {name}")


def _parse_rows(raw: bytes) -> list:
    """Split on LF only (U+2028 and friends stay inside a row), strict JSON objects."""
    text = raw.decode("utf-8")  # strict: invalid UTF-8 raises UnicodeDecodeError (a ValueError)
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    rows = []
    for number, line in enumerate(lines, 1):
        if line.endswith("\r"):
            raise ValueError(f"line {number}: CR line ending")
        try:
            row = json.loads(line, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {number}: malformed JSON ({exc.msg})") from None
        if not isinstance(row, dict):
            raise ValueError(f"line {number}: not a JSON object")
        rows.append(row)
    return rows


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and value != ""


def _validate(row: dict, seeded: bool) -> None:
    key = row.get("id")
    expected = BASE_FIELDS | ({"closed"} if seeded else set())
    fields = set(row)
    if fields - expected:
        raise ValueError(f"{key}: unexpected field(s) {sorted(fields - expected)}")
    if expected - fields:
        raise ValueError(f"{key}: missing field(s) {sorted(expected - fields)}")
    for name in ("id", "title", "place"):
        if not _nonempty_str(row[name]):
            raise ValueError(f"{key}: {name} must be a nonempty string")
    board, sep, posting = row["id"].partition(":")
    boards = SEEDED_SCOPE["boards"] if seeded else HISTORICAL_SCOPE["boards"]
    if not sep or not posting or board not in boards:
        raise ValueError(f"{key}: id must be board:id on a scoped board {boards} (mixed dataset?)")
    if row["status"] not in STATUSES:
        raise ValueError(f"{key}: status {row['status']!r} outside schema")
    modes = {None, "remote", "onsite"} if seeded else {None, "remote"}
    if row["mode"] not in modes or isinstance(row["mode"], bool):
        raise ValueError(f"{key}: mode {row['mode']!r} outside schema")
    if row["fate"] not in FATES:
        raise ValueError(f"{key}: fate {row['fate']!r} outside schema")
    if not isinstance(row["auth"], str) or row["auth"] not in AUTHS:
        raise ValueError(f"{key}: auth {row['auth']!r} outside schema")
    phrase = row["reviewed_phrase"]
    if phrase is not None and not _nonempty_str(phrase):
        raise ValueError(f"{key}: reviewed_phrase must be null or a nonempty string")
    if seeded and type(row["closed"]) is not bool:
        raise ValueError(f"{key}: closed must be a JSON boolean")


def _first_reason(row: dict):
    """APPROVAL.md screening, first applicable disposition; None means queue."""
    if row["fate"] in ("hard_rule_reject", "below_threshold"):
        return row["fate"]
    if row["status"] == "gone_from_listing":
        return "absent"
    if row.get("closed") is True:
        return "closed"
    boston = row["place"] == "Boston, MA"
    us_remote = row["place"] == "United States" and row["mode"] == "remote"
    if not (boston or us_remote):
        return "location"
    if row["auth"] in SPONSORSHIP_CONFLICT:
        return "sponsorship"
    return None


def _caveats(row: dict, seeded: bool) -> list:
    caveats = []
    if seeded:
        caveats.append("seeded synthetic row; simulation only")
    else:
        caveats.append("observed 2026-11-29T04:07:22Z; not evidence of current availability")
    if row["auth"] == "unknown":
        caveats.append("sponsorship unknown: unresolved for a candidate who needs sponsorship")
    elif row["auth"] == "employer_states_supports_work_authorization":
        caveats.append("employer statement about work authorization; eligibility not determined")
    if row["reviewed_phrase"] is not None:
        caveats.append("reviewed experience requirement: " + row["reviewed_phrase"])
    if row["mode"] == "remote":
        caveats.append("US remote field cannot establish state eligibility")
    return caveats


def _verify_frozen() -> None:
    for name, value in _pins(MANIFEST).items():
        path = ROOT / name
        if not path.exists() or _sha(path) != value:
            raise ValueError(f"frozen file changed or missing: {name}")


def _verify_inputs() -> dict:
    pins = _pins(INPUTS)
    for name, value in pins.items():
        path = ROOT / name
        if not path.exists() or _sha(path) != value:
            raise ValueError(f"pinned input changed or missing: {name}")
    return pins


def _same_file(a: Path, b: Path) -> bool:
    try:
        return Path(a).resolve() == Path(b).resolve()
    except OSError:
        return False


def build(path, seeded: bool) -> dict:
    """Validate a row file and return the proposal. Raises ValueError on bad input."""
    path = Path(path)
    rows = _parse_rows(path.read_bytes())
    seen = set()
    for row in rows:
        _validate(row, seeded)
        if row["id"] in seen:
            raise ValueError(f"duplicate id {row['id']}")
        seen.add(row["id"])
    # Schema first, then provenance, so a schema error is reported as one.
    if seeded:
        sources = {path.name: _sha(path)}
        scope = dict(SEEDED_SCOPE)
    else:
        _verify_frozen()
        sources = _verify_inputs()
        if not _same_file(path, SNAPSHOT) or _sha(path) != sources.get("snapshot.jsonl"):
            raise ValueError("historical rows must be the pinned snapshot.jsonl")
        scope = dict(HISTORICAL_SCOPE)
    reasons, items = {}, []
    present = present_skipped = 0
    for row in rows:
        reason = _first_reason(row)
        if row["status"] == "present_at_fetch":
            present += 1
            present_skipped += reason is not None
        if reason is None:
            board, _, posting = row["id"].partition(":")
            item = dict(row)
            item["evidence"] = {"memory_key": row["id"], "board": board, "posting_id": posting}
            item["caveats"] = _caveats(row, seeded)
            items.append(item)
        else:
            reasons[reason] = reasons.get(reason, 0) + 1
    items.sort(key=lambda item: item["id"])
    return {
        "policy": {"version": 2, "owner": OWNER, "budget": BUDGET, "sha256": _sha(POLICY_FILE)},
        "scope": scope,
        "sources": sources,
        "counts": {"evaluated": len(rows), "skipped": len(rows) - len(items),
                   "present": present, "present_skipped": present_skipped,
                   "reasons": reasons},
        "items": items,
    }


# --------------------------------------------------------------------- fingerprint

def canonical(proposal) -> bytes:
    return json.dumps(proposal, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(proposal) -> str:
    return sha256(canonical(proposal)).hexdigest()


def _readable(value) -> str:
    text = str(value)
    return UNSAFE.sub(lambda m: "\\u%04x" % ord(m.group()), text)


def _escaped(value) -> str:
    return json.dumps(value, ensure_ascii=True)


def render(proposal) -> str:
    fp = fingerprint(proposal)
    scope = proposal.get("scope", {})
    counts = proposal.get("counts", {})
    out = [
        f"Proposal fingerprint (SHA-256): {fp}",
        f"Scope: {_escaped(scope)}",
        f"Counts: {_escaped(counts)}",
        f"Cards: {len(proposal.get('items', []))} (budget {BUDGET} per sitting)",
        "",
    ]
    for number, item in enumerate(proposal.get("items", []), 1):
        out.append(f"Card {number}: {_readable(item.get('id'))}")
        for name in ("title", "place", "mode", "status", "auth"):
            value = item.get(name)
            out.append(f"  {name}: {_readable(value)}    escaped: {_escaped(value)}")
        phrase = item.get("reviewed_phrase")
        if phrase is not None:
            out.append(f"  reviewed excerpt: \"{_readable(phrase)}\"")
        out.append(f"  evidence: {_escaped(item.get('evidence'))}")
        for caveat in item.get("caveats", []):
            out.append(f"  caveat: {_readable(caveat)}")
        out.append("")
    out.append("Exact proposal (canonical JSON, non-ASCII shown escaped; the fingerprint "
               "covers the UTF-8 form):")
    out.append(json.dumps(proposal, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                          allow_nan=False))
    out.append("")
    out.append(ATTESTATION)
    return "\n".join(out)


# ----------------------------------------------------------------------- responses

def parse_response(response):
    """Return (category, digest or None). Only the line ending is removed."""
    if response is None:
        return "eof", None
    if response.endswith("\n"):
        response = response[:-1]
        if response.endswith("\r"):
            response = response[:-1]
    exact = {"no": "no", "flag-mismatch": "flag-mismatch", "flag-conflict": "flag-conflict",
             "need-eligibility": "need-eligibility", "later": "later", "": "empty",
             "yes": "yes-bare"}
    if response in exact:
        return exact[response], None
    if response.startswith("yes "):
        argument = response[4:]
        if argument == "":
            return "yes-bare", None
        if HEX64.fullmatch(argument):
            return "yes-digest", argument
        return "yes-malformed", None
    return "unrecognized", None


RESPONSE_REASONS = {
    "no": ("refuse", "response_no"),
    "flag-mismatch": ("refuse", "response_flag_mismatch"),
    "yes-malformed": ("refuse", "fingerprint_malformed"),
    "flag-conflict": ("escalate", "flag_conflict"),
    "need-eligibility": ("escalate", "need_eligibility"),
    "later": ("defer", "response_later"),
    "empty": ("defer", "response_empty"),
    "eof": ("defer", "response_eof"),
    "interrupt": ("defer", "response_interrupt"),
    "yes-bare": ("defer", "response_incomplete"),
    "unrecognized": ("defer", "response_unrecognized"),
}


# ------------------------------------------------------------------------- checks

def _parse_time(value: str) -> datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise ValueError("time must carry a UTC offset")
    return moment.astimezone(timezone.utc)


def _now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _source_checks(proposal, source, source_sha256, historical: bool, refuse: list,
                   unevaluated: list) -> None:
    """Integrity of policy, scope, sources, and a rebuild compared item by item."""
    if not isinstance(proposal, dict) or set(proposal) != PROPOSAL_KEYS:
        refuse.append("proposal_schema")
        if not isinstance(proposal, dict):
            unevaluated.append("source_comparison")
            return
    try:
        _verify_frozen()
    except ValueError:
        refuse.append("manifest_mismatch")
    expected_policy = {"version": 2, "owner": OWNER, "budget": BUDGET,
                       "sha256": _sha(POLICY_FILE)}
    if proposal.get("policy") != expected_policy:
        refuse.append("policy_mismatch")
    if proposal.get("scope") != (HISTORICAL_SCOPE if historical else SEEDED_SCOPE):
        refuse.append("scope_mismatch")

    source = Path(source)
    if not source.exists():
        refuse.append("source_missing")
        unevaluated.append("source_comparison")
        return
    actual = _sha(source)
    if historical:
        try:
            pins = _verify_inputs()
        except ValueError:
            refuse.append("source_hash_mismatch")
            unevaluated.append("source_comparison")
            return
        if actual != pins.get("snapshot.jsonl") or source_sha256 != actual:
            refuse.append("source_hash_mismatch")
            unevaluated.append("source_comparison")
            return
        if proposal.get("sources") != pins:
            refuse.append("sources_mismatch")
    else:
        if source_sha256 is None or actual != source_sha256:
            refuse.append("source_hash_mismatch")
            unevaluated.append("source_comparison")
            return
        if proposal.get("sources") != {source.name: source_sha256}:
            refuse.append("sources_mismatch")
    try:
        rebuilt = build(source, seeded=not historical)
    except ValueError:
        refuse.append("source_invalid")
        unevaluated.append("source_comparison")
        return
    if proposal.get("counts") != rebuilt["counts"]:
        refuse.append("counts_mismatch")
    shown = proposal.get("items")
    shown = shown if isinstance(shown, list) else []
    expected = {item["id"]: item for item in rebuilt["items"]}
    shown_ids = [item.get("id") if isinstance(item, dict) else None for item in shown]
    if shown_ids != [item["id"] for item in rebuilt["items"]]:
        refuse.append("items_mismatch")
    for item in shown:
        if not isinstance(item, dict) or item.get("id") not in expected:
            continue
        original = expected[item["id"]]
        if item.get("title") != original["title"]:
            refuse.append("source_title_mismatch")
        others = {k: v for k, v in item.items() if k != "title"}
        if others != {k: v for k, v in original.items() if k != "title"}:
            refuse.append("source_item_mismatch")
    if historical:
        # Separate reader of the JS4 originals; it imports neither this module nor project.py.
        refuse.extend(js5_independent.check(proposal, root=ROOT))


def _dedupe(values):
    seen, out = set(), []
    for value in values:
        if value not in seen:
            seen.add(value)
            out.append(value)
    return out


def _decide(proposal, *, source, source_sha256, historical, now, reviewer, private,
            pending, category=None, digest=None, displayed=None, responded=True):
    refuse, escalate, defer, unevaluated = [], [], [], []
    _source_checks(proposal, source, source_sha256, historical, refuse, unevaluated)
    current = fingerprint(proposal) if isinstance(proposal, dict) else None
    if displayed is not None and current != displayed:
        refuse.append("display_changed")
    try:
        moment = _parse_time(now)
        if not (_parse_time(OPENS_AT) <= moment < _parse_time(EXPIRES_AT)):
            refuse.append("out_of_window")
    except (TypeError, ValueError):
        refuse.append("clock_invalid")
    if reviewer != OWNER:
        refuse.append("wrong_reviewer")
    counts = proposal.get("counts") if isinstance(proposal, dict) else None
    if "counts_mismatch" not in refuse and "source_comparison" not in unevaluated \
            and isinstance(counts, dict):
        present, skipped = counts.get("present", 0), counts.get("present_skipped", 0)
        if present and skipped * 2 < present:
            refuse.append("below_half_skipped")
    items = proposal.get("items") if isinstance(proposal, dict) else None
    if isinstance(items, list):
        if not items:
            defer.append("empty_queue")
        elif len(items) > BUDGET:
            defer.append("over_budget")
    if pending:
        defer.append("pending_independent_review")
    if not private:
        defer.append("terminal_unavailable")

    if not responded:
        unevaluated.extend(["response", "fingerprint"])
    else:
        if category == "yes-digest":
            targets = {current} | ({displayed} if displayed is not None else set())
            if targets != {digest}:
                refuse.append("fingerprint_mismatch")
        else:
            unevaluated.append("fingerprint")
        if category in RESPONSE_REASONS:
            kind, reason = RESPONSE_REASONS[category]
            {"refuse": refuse, "escalate": escalate, "defer": defer}[kind].append(reason)

    if refuse:
        outcome = "refused"
    elif escalate:
        outcome = "escalated"
    elif defer or not responded:
        outcome = "deferred"
    elif category == "yes-digest":
        outcome = "approved"
    else:  # unreachable: every category maps to a reason
        outcome = "deferred"
    return {
        "outcome": outcome,
        "reasons": _dedupe(refuse + escalate + defer),
        "unevaluated": _dedupe(unevaluated),
        "fingerprint": current,
        "displayed_fingerprint": displayed,
    }


def _log(result: dict, log, role: str, category, digest, now) -> dict:
    record = {
        "run_id": uuid.uuid4().hex,
        "mode": result["mode"],
        "dataset": result["dataset"],
        "time": now,
        "role": role,
        "fingerprint": result["fingerprint"],
        "displayed_fingerprint": result["displayed_fingerprint"],
        "response": category,
        "supplied_digest": digest,
        "outcome": result["outcome"],
        "reasons": result["reasons"],
        "unevaluated": result["unevaluated"],
    }
    try:
        with open(log, "a", encoding="ascii") as handle:
            handle.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
        result["run_id"] = record["run_id"]
    except OSError:
        result["reasons"].append("log_write_failed")
        if result["outcome"] == "approved":
            result["outcome"] = "deferred"
    return result


def _dataset(source) -> bool:
    """True when the source is the pinned historical snapshot. Never read from the proposal."""
    return _same_file(Path(source), SNAPSHOT)


def _guard_simulation_log(log) -> None:
    if Path(log).name == DECISIONS.name or _same_file(Path(log), DECISIONS):
        raise ValueError("simulations never write the owner's decisions.jsonl")


# ------------------------------------------------------------------- entry points

def simulate(proposal, *, source, source_sha256, response, now, log,
             reviewer=OWNER, private=True, pending=False) -> dict:
    """Labeled simulation: a response supplied together with the proposal, a test clock."""
    _guard_simulation_log(log)
    historical = _dataset(source)
    category, digest = parse_response(response)
    result = _decide(proposal, source=source, source_sha256=source_sha256,
                     historical=historical, now=now, reviewer=reviewer, private=private,
                     pending=pending, category=category, digest=digest)
    result.update(mode="simulation", dataset="historical" if historical else "seeded")
    return _log(result, log, "simulated_reviewer", category, digest, now)


def _console(proposal, *, source, source_sha256, prompt, clock, log, mode, reviewer,
             private, historical, extra_display=""):
    now = clock()
    pre = _decide(proposal, source=source, source_sha256=source_sha256,
                  historical=historical, now=now, reviewer=reviewer, private=private,
                  pending=False, responded=False)
    dataset = "historical" if historical else "seeded"
    if pre["reasons"]:
        # Refusal or deferral already decided at display: never prompt.
        pre.update(mode=mode, dataset=dataset)
        return _log(pre, log, "owner" if mode == "live" else "simulated_reviewer",
                    None, None, now)
    displayed = fingerprint(proposal)
    display = render(proposal) + extra_display
    try:
        response = prompt(display)
        category, digest = parse_response(response)
    except KeyboardInterrupt:
        category, digest = "interrupt", None
    except EOFError:
        category, digest = "eof", None
    later = clock()
    result = _decide(proposal, source=source, source_sha256=source_sha256,
                     historical=historical, now=later, reviewer=reviewer, private=private,
                     pending=False, category=category, digest=digest, displayed=displayed)
    result.update(mode=mode, dataset=dataset)
    return _log(result, log, "owner" if mode == "live" else "simulated_reviewer",
                category, digest, later)


def simulate_console(proposal, *, source, source_sha256, prompt, clock, log,
                     reviewer=OWNER, private=True) -> dict:
    """Labeled simulation of the prompt sequence with a test driver and test clock."""
    _guard_simulation_log(log)
    return _console(proposal, source=source, source_sha256=source_sha256, prompt=prompt,
                    clock=clock, log=log, mode="simulation", reviewer=reviewer,
                    private=private, historical=_dataset(source))


def review(proposal, *, source=SNAPSHOT, log=DECISIONS, prompt=None, reviewer=OWNER) -> dict:
    """The live historical console: system clock, one prompt, decisions.jsonl."""
    if Path(log).name.startswith("simulated"):
        raise ValueError("the live console never writes a simulation log")
    historical = _dataset(source)
    if not historical:
        now = _now_utc()
        result = {"outcome": "refused", "reasons": ["scope_mismatch"],
                  "unevaluated": ["response", "fingerprint"],
                  "fingerprint": fingerprint(proposal) if isinstance(proposal, dict) else None,
                  "displayed_fingerprint": None, "mode": "live", "dataset": "seeded"}
        return _log(result, log, "owner", None, None, now)
    private = True
    if prompt is None:
        private = sys.stdin.isatty() and sys.stdout.isatty()
        prompt = _terminal_prompt
    source_sha256 = _sha(Path(source)) if Path(source).exists() else None
    extra = _independent_summary(proposal)
    return _console(proposal, source=source, source_sha256=source_sha256, prompt=prompt,
                    clock=_now_utc, log=log, mode="live", reviewer=reviewer,
                    private=private, historical=True, extra_display=extra)


def _independent_summary(proposal) -> str:
    lines = ["", "Independent evidence (js5_independent, read from the JS4 originals):"]
    for line in js5_independent.describe(proposal, root=ROOT):
        lines.append("  " + _readable(line))
    return "\n".join(lines) + "\n"


def _terminal_prompt(display: str) -> str:
    print(display)
    print()
    return input("Response (no / flag-mismatch / flag-conflict / need-eligibility / later / "
                 "yes <fingerprint>): ")


# --------------------------------------------------------------------------- CLI

def main(argv=None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("build", help="build the historical proposal and print it")
    show.add_argument("--out", type=Path, help="also write the proposal JSON here (new file only)")
    sub.add_parser("review", help="live owner review on this terminal; logs to decisions.jsonl")
    args = parser.parse_args(argv)
    proposal = build(SNAPSHOT, seeded=False)
    if args.command == "build":
        if args.out:
            with open(args.out, "x", encoding="utf-8") as handle:
                json.dump(proposal, handle, ensure_ascii=False, sort_keys=True, indent=1)
                handle.write("\n")
        print(render(proposal))
        return 0
    result = review(proposal)
    print(json.dumps({k: result[k] for k in ("outcome", "reasons", "unevaluated", "run_id")
                      if k in result}, indent=1))
    return {"approved": 0, "deferred": 20, "escalated": 21, "refused": 22}[result["outcome"]]


if __name__ == "__main__":
    sys.exit(main())
