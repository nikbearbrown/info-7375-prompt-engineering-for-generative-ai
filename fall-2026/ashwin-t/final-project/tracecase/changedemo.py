"""Plant a change under an approved proposal, so the gate has to refuse it.

CONTRACT 6: "a person approves fix A, the evidence under it changes, and the
system must refuse to release.  Triggered on purpose by
``python3 -m tracecase change-demo <run_id>``, which plants a change in a
cited log line inside a copy of the run.  The independent check is the
fingerprint recomputation in ``gate.release``."

Three design decisions are worth stating, because each one could have gone the
other way and the wrong choice would have made the demonstration dishonest.

**The change lands in the run, and the copy is of the original.**  The
contract's phrase is "plants a change in a cited log line inside a copy of the
run", which reads most naturally as: make a copy, change the copy, release the
copy.  That cannot be done honestly here.  ``gate._latest_approval`` matches an
approval by ``run_id`` *and* ``proposal_id``, so a copy under a new run_id
carries no approval and ``release`` would refuse with "no approval for this
proposal" -- the wrong refusal, proving nothing about fingerprints.  The only
way to give the copy a valid approval is to write an approval record for a
decision the human never made, and this project does not fabricate the human's
participation.  So the pristine *original* is copied aside and the planted
change goes into the live run folder, where a real approval already points.
Recorded as C-013.

**The stored EvidenceRecord is not touched.**  Only the source file under
``logs/``, ``traces/`` or ``deploys/`` is edited.  The ``sha256`` frozen into
``evidence.json`` at collection time stays exactly as it was.  That is what
makes the demonstration mean something: ``checker.live_sha256`` re-reads the
locator and gets different bytes than the record claims, so the citation goes
``mismatched`` and ``gate._live_evidence_version`` hashes to something new.
If this tool rewrote the record too, both sides would move together and the
gate would see nothing wrong -- which is precisely the failure mode CONTRACT
2.4 exists to prevent.

**It is reversible, and the reversal is recorded too.**  ``--restore`` puts the
pristine bytes back.  A fault injector that can only break things turns the run
folder into a casualty of its own demo; the run that the human reviewed has to
survive it.  Both the planting and the restore append to
``evidence/controlled-failure/<run_id>/history.jsonl``, which is append-only
for the same reason the gate log is.

This module writes nothing to the gate log.  It is not the gate and it has no
business speaking in the gate's voice; the entries about the refusal come from
``gate.release`` when the human runs it.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from agent import checker, gate
from agent.canon import canonical_json

#: Where pristine copies and the history of plantings live.  Deliberately not
#: under ``evidence/runs/``: the evaluation harness walks that directory and a
#: backup folder sitting in it would look like a run (RM-1 exists because that
#: kind of accident already cost us a scored comparison once).
STORE_DIR = os.path.join("evidence", "controlled-failure")

HISTORY_FILE = "history.jsonl"
BEFORE_DIR = "before"
PLANT_FILE = "plant.json"

#: Marker written into the planted bytes.  A controlled failure that cannot be
#: told apart from a real one, by eye, in a file someone may read a year from
#: now, is a booby trap rather than a demonstration.
MARKER = "CHANGE-DEMO"


class ChangeDemoError(Exception):
    """Something that should stop the demo rather than be worked around."""


def _now(at: Optional[datetime.datetime] = None) -> str:
    if at is None:
        at = datetime.datetime.now(datetime.timezone.utc)
    return at.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: str) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        raise ChangeDemoError("missing %s" % path) from None
    except ValueError as exc:
        raise ChangeDemoError("%s is not valid JSON: %s" % (path, exc)) from None


def _store(run_id: str, root: Any = None) -> str:
    return os.path.join(str(root or gate.PROJECT_ROOT), STORE_DIR, run_id)


def _append_history(run_id: str, entry: Mapping[str, Any], root: Any = None) -> None:
    folder = _store(run_id, root)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, HISTORY_FILE), "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")


# --------------------------------------------------------------------------
# choosing what to change
# --------------------------------------------------------------------------


def cited_records(run_id: str, root: Any = None) -> Tuple[str, List[Dict[str, Any]]]:
    """(run folder, the evidence records the proposal's claims actually cite).

    Order follows the claims, not the evidence file, so "the first cited
    record" means the first one a reader of the proposal would meet.
    """
    folder = gate.run_dir(run_id, root)
    claims = _read_json(os.path.join(folder, "claims.json"))
    evidence = _read_json(os.path.join(folder, "evidence.json"))
    records = evidence.get("records") if isinstance(evidence, Mapping) else evidence
    if not isinstance(records, list):
        raise ChangeDemoError("evidence.json holds no record list")
    index = {
        r["evidence_id"]: r
        for r in records
        if isinstance(r, Mapping) and isinstance(r.get("evidence_id"), str)
    }

    out: List[Dict[str, Any]] = []
    seen = set()
    for claim in claims if isinstance(claims, list) else []:
        for evidence_id in claim.get("cites") or []:
            if evidence_id in seen:
                continue
            seen.add(evidence_id)
            record = index.get(evidence_id)
            if record is not None:
                out.append(dict(record))
    return folder, out


def choose_target(
    records: Sequence[Mapping[str, Any]], wanted: Optional[str] = None
) -> Dict[str, Any]:
    """Pick the record to change.

    The contract says "a cited log line", so a cited ``log_line`` wins if the
    run has one.  Not every run does -- ``dev-stale-cache-01-live-06`` cites a
    trace span and a deploy event and no log line at all -- and refusing to
    demonstrate the gate on those runs would make the demonstration a property
    of the sample rather than of the system.  So the fallback is the first
    cited record of any kind, and the caller is told which rule fired.
    """
    if not records:
        raise ChangeDemoError("the proposal cites no evidence; nothing to change")
    if wanted is not None:
        for record in records:
            if record.get("evidence_id") == wanted:
                return dict(record)
        raise ChangeDemoError(
            "%s is not cited by this proposal (cited: %s)"
            % (wanted, ", ".join(str(r.get("evidence_id")) for r in records))
        )
    for record in records:
        if record.get("kind") == "log_line":
            return dict(record)
    return dict(records[0])


# --------------------------------------------------------------------------
# the plants, one per evidence kind
# --------------------------------------------------------------------------


def _source_path(folder: str, record: Mapping[str, Any]) -> str:
    kind = record.get("kind")
    locator = record.get("locator") or {}
    if kind == "log_line":
        rel = locator.get("file")
        if not isinstance(rel, str):
            raise ChangeDemoError("log_line locator has no file")
        return os.path.join(folder, *rel.split("/"))
    if kind == "trace_span":
        trace_id = locator.get("trace_id")
        if not isinstance(trace_id, str):
            raise ChangeDemoError("trace_span locator has no trace_id")
        return os.path.join(folder, "traces", trace_id + ".json")
    if kind == "deploy_event":
        return os.path.join(folder, "deploys", "deploys.json")
    raise ChangeDemoError("cannot plant a change in evidence of kind %r" % (kind,))


def _plant_log_line(path: str, locator: Mapping[str, Any]) -> str:
    line_no = locator.get("line")
    with open(path, "rb") as handle:
        data = handle.read()
    trailing = data.endswith(b"\n")
    lines = data.split(b"\n")
    if trailing and lines and lines[-1] == b"":
        lines.pop()
    if not isinstance(line_no, int) or line_no < 1 or line_no > len(lines):
        raise ChangeDemoError("line %r is not in %s" % (line_no, path))
    before = lines[line_no - 1]
    # Append rather than rewrite: the original text stays readable beside the
    # marker, so anyone reading the file later can see exactly what was done.
    lines[line_no - 1] = before + (" [%s]" % MARKER).encode("utf-8")
    out = b"\n".join(lines) + (b"\n" if trailing else b"")
    with open(path, "wb") as handle:
        handle.write(out)
    return "appended [%s] to line %d" % (MARKER, line_no)


def _plant_trace_span(path: str, locator: Mapping[str, Any]) -> str:
    span_id = locator.get("span_id")
    doc = _read_json(path)
    for span in doc.get("spans", []) if isinstance(doc, Mapping) else []:
        if isinstance(span, Mapping) and span.get("span_id") == span_id:
            attrs = span.setdefault("attrs", {})
            attrs[MARKER.lower().replace("-", "_")] = True
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(doc, handle, indent=2, sort_keys=True)
                handle.write("\n")
            return "added attrs.%s to span %s" % (
                MARKER.lower().replace("-", "_"),
                span_id,
            )
    raise ChangeDemoError("no span %s in %s" % (span_id, path))


def _plant_deploy_event(path: str, locator: Mapping[str, Any]) -> str:
    deploy_id = locator.get("deploy_id")
    doc = _read_json(path)
    for entry in doc if isinstance(doc, list) else []:
        if isinstance(entry, Mapping) and entry.get("deploy_id") == deploy_id:
            entry[MARKER.lower().replace("-", "_")] = True
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(doc, handle, indent=2, sort_keys=True)
                handle.write("\n")
            return "added %s to deploy %s" % (
                MARKER.lower().replace("-", "_"),
                deploy_id,
            )
    raise ChangeDemoError("no deploy %s in %s" % (deploy_id, path))


_PLANTS = {
    "log_line": _plant_log_line,
    "trace_span": _plant_trace_span,
    "deploy_event": _plant_deploy_event,
}


# --------------------------------------------------------------------------
# plant / restore / status
# --------------------------------------------------------------------------


def _relative_sources(folder: str) -> List[str]:
    """Every file under logs/, traces/ and deploys/, relative to the run."""
    out = []
    for sub in ("logs", "traces", "deploys"):
        base = os.path.join(folder, sub)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if os.path.isfile(os.path.join(base, name)):
                out.append(os.path.join(sub, name))
    return out


def _file_sha(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def is_planted(run_id: str, root: Any = None) -> bool:
    return os.path.exists(os.path.join(_store(run_id, root), PLANT_FILE))


def status(run_id: str, root: Any = None) -> Dict[str, Any]:
    """What the gate would compute right now, without writing anything."""
    folder, records = cited_records(run_id, root)
    proposal = _read_json(os.path.join(folder, gate.PROPOSAL_FILE))
    cited = [r["evidence_id"] for r in records]
    live_evidence = gate._live_evidence_version(
        _evidence_records(folder), cited, folder
    )
    live_world = gate._live_world_version(folder)
    live_fp = gate.fingerprint(
        proposal.get("diagnosis", ""),
        proposal.get("action") or {},
        live_evidence,
        live_world,
    )
    return {
        "run_id": run_id,
        "planted": is_planted(run_id, root),
        "approved_fingerprint": proposal.get("fingerprint"),
        "live_fingerprint": live_fp,
        "approved_evidence_version": proposal.get("evidence_version"),
        "live_evidence_version": live_evidence,
        "approved_world_version": proposal.get("world_version"),
        "live_world_version": live_world,
        "matches": live_fp == proposal.get("fingerprint"),
        "citations": [
            {
                "evidence_id": r["evidence_id"],
                "kind": r.get("kind"),
                "status": checker._status_for(r, folder),
            }
            for r in records
        ],
    }


def _evidence_records(folder: str) -> List[Dict[str, Any]]:
    evidence = _read_json(os.path.join(folder, "evidence.json"))
    records = evidence.get("records") if isinstance(evidence, Mapping) else evidence
    return [r for r in records if isinstance(r, Mapping)] if isinstance(records, list) else []


def plant(
    run_id: str,
    *,
    root: Any = None,
    evidence_id: Optional[str] = None,
    now: Optional[datetime.datetime] = None,
) -> Dict[str, Any]:
    """Copy the run's sources aside, then change one cited locator."""
    if is_planted(run_id, root):
        raise ChangeDemoError(
            "a change is already planted in %s; run --restore first "
            "(planting twice would make the pristine copy ambiguous)" % run_id
        )

    folder, records = cited_records(run_id, root)
    target = choose_target(records, evidence_id)
    rule = (
        "explicit --evidence"
        if evidence_id is not None
        else ("cited log_line" if target.get("kind") == "log_line" else "first cited record (run cites no log_line)")
    )

    before_version = status(run_id, root)

    # Pristine copy first.  If anything below fails, the copy is already safe.
    store = _store(run_id, root)
    before = os.path.join(store, BEFORE_DIR)
    os.makedirs(before, exist_ok=True)
    copied = []
    for rel in _relative_sources(folder):
        src = os.path.join(folder, *rel.split(os.sep))
        dst = os.path.join(before, *rel.split(os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        copied.append({"path": rel.replace(os.sep, "/"), "sha256": _file_sha(src)})

    path = _source_path(folder, target)
    sha_before = _file_sha(path)
    what = _PLANTS[target["kind"]](path, target.get("locator") or {})
    sha_after = _file_sha(path)
    if sha_before == sha_after:
        raise ChangeDemoError("the plant changed nothing; refusing to claim it did")

    after_version = status(run_id, root)

    record = {
        "run_id": run_id,
        "planted_at": _now(now),
        "target": {
            "evidence_id": target.get("evidence_id"),
            "kind": target.get("kind"),
            "locator": target.get("locator"),
            "selection_rule": rule,
        },
        "file": os.path.relpath(path, folder).replace(os.sep, "/"),
        "change": what,
        "file_sha256_before": sha_before,
        "file_sha256_after": sha_after,
        "copied": copied,
        "fingerprint_before": before_version["live_fingerprint"],
        "fingerprint_after": after_version["live_fingerprint"],
        "evidence_version_before": before_version["live_evidence_version"],
        "evidence_version_after": after_version["live_evidence_version"],
        "approved_fingerprint": before_version["approved_fingerprint"],
    }
    with open(os.path.join(store, PLANT_FILE), "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2, sort_keys=True)
        handle.write("\n")
    _append_history(run_id, dict(record, event="planted"), root)
    return record


def restore(
    run_id: str, *, root: Any = None, now: Optional[datetime.datetime] = None
) -> Dict[str, Any]:
    """Put the pristine bytes back and record that it happened."""
    store = _store(run_id, root)
    plant_path = os.path.join(store, PLANT_FILE)
    if not os.path.exists(plant_path):
        raise ChangeDemoError("nothing is planted in %s" % run_id)
    record = _read_json(plant_path)
    folder = gate.run_dir(run_id, root)
    before = os.path.join(store, BEFORE_DIR)

    restored = []
    for item in record.get("copied", []):
        rel = item["path"]
        src = os.path.join(before, *rel.split("/"))
        dst = os.path.join(folder, *rel.split("/"))
        shutil.copy2(src, dst)
        got = _file_sha(dst)
        restored.append({"path": rel, "sha256": got, "matches": got == item["sha256"]})

    bad = [r["path"] for r in restored if not r["matches"]]
    os.remove(plant_path)
    after = status(run_id, root)
    entry = {
        "event": "restored",
        "run_id": run_id,
        "restored_at": _now(now),
        "files": restored,
        "mismatched": bad,
        "fingerprint_after_restore": after["live_fingerprint"],
        "approved_fingerprint": after["approved_fingerprint"],
        "back_to_approved": after["matches"],
    }
    _append_history(run_id, entry, root)
    if bad:
        raise ChangeDemoError(
            "restored, but these files do not match the pristine sha256: %s"
            % ", ".join(bad)
        )
    return entry


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def _print_status(data: Mapping[str, Any]) -> None:
    print("  approved fingerprint : %s" % data["approved_fingerprint"])
    print("  live fingerprint     : %s" % data["live_fingerprint"])
    print("  match                : %s" % ("yes" if data["matches"] else "NO"))
    for item in data["citations"]:
        print("  %-9s %-12s %s" % (item["evidence_id"], item["kind"], item["status"]))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m tracecase change-demo",
        description="Plant a change under an approved proposal (CONTRACT 6).",
    )
    parser.add_argument("run_id")
    parser.add_argument("--root", default=None)
    parser.add_argument(
        "--evidence", default=None, help="cited evidence_id to change (default: a cited log line)"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--restore", action="store_true", help="put the pristine bytes back")
    group.add_argument("--status", action="store_true", help="report, change nothing")
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        if args.status:
            data = status(args.run_id, args.root)
            print("change-demo status for %s" % args.run_id)
            print("  planted              : %s" % ("yes" if data["planted"] else "no"))
            _print_status(data)
            return 0

        if args.restore:
            entry = restore(args.run_id, root=args.root)
            print("restored %d file(s) in %s" % (len(entry["files"]), args.run_id))
            print("  fingerprint now      : %s" % entry["fingerprint_after_restore"])
            print("  back to approved     : %s" % ("yes" if entry["back_to_approved"] else "NO"))
            return 0

        record = plant(args.run_id, root=args.root, evidence_id=args.evidence)
        print("planted a change in %s" % args.run_id)
        print("  target     : %s (%s) -- %s" % (
            record["target"]["evidence_id"],
            record["target"]["kind"],
            record["target"]["selection_rule"],
        ))
        print("  file       : %s" % record["file"])
        print("  change     : %s" % record["change"])
        print("  sha before : %s" % record["file_sha256_before"])
        print("  sha after  : %s" % record["file_sha256_after"])
        print()
        print("  approved fingerprint : %s" % record["approved_fingerprint"])
        print("  live fingerprint     : %s" % record["fingerprint_after"])
        print()
        print("  pristine copy kept in %s" % os.path.join(STORE_DIR, args.run_id, BEFORE_DIR))
        print("  undo with: python3 -m tracecase change-demo %s --restore" % args.run_id)
        return 0
    except (ChangeDemoError, gate.GateRefused) as exc:
        sys.stderr.write("change-demo: %s\n" % exc)
        return 1
