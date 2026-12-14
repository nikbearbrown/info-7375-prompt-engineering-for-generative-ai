"""Independent reader for a JS5 historical proposal.

Reads the pinned JS4 originals (memory v4 and the saved Klaviyo body) directly and
recomputes the cards and counts with its own code. It deliberately imports neither
js5_gate nor project.py, and does not compute the fingerprint. It returns discrepancy
codes; an empty list means the proposal agrees with the originals.

Shared with the gate (not independent): the selection rules come from the same
APPROVAL.md, and the facts come from JS4 memory, which was produced by JS4's code.

JS4 memory does not record the reviewed experience phrase, so the checker carries its
own copy (REVIEWED, taken from the EVALUATION.md queue table) and requires every
snapshot row and card to carry exactly that phrase, or none. Without this a blanked
phrase would pass: the body check can only catch a phrase that is wrong, not one
that is missing. Caveats are checked against what APPROVAL.md and EVALUATION.md
require them to say, not against the gate's wording.
"""
from __future__ import annotations

import html
import json
import re
import sys
from hashlib import sha256
from pathlib import Path

SCOPE = {
    "purpose": "historical_review",
    "boards": ["duolingo", "klaviyo", "patchmypc"],
    "observed_at": "2026-11-29T04:07:22Z",
    "opens_at": "2026-12-12T05:00:00Z",
    "expires_at": "2026-12-14T05:00:00Z",
}
CONFLICT = ("not_eligible_for_sponsorship", "requires_existing_authorization")
COMPARED = ("place", "mode", "status", "fate", "auth")
# Reviewed experience phrases, per EVALUATION.md ("Queue with two caveats" for A07).
REVIEWED = {"klaviyo:8041054003": "3+ years of professional software engineering experience"}


def _hash(path: Path) -> str:
    with open(path, "rb") as handle:
        return sha256(handle.read()).hexdigest()


def _manifest(path: Path) -> list:
    entries = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if line:
                digest, name = line.split(maxsplit=1)
                entries.append((name, digest))
    return entries


def _matches(root: Path, name: str, digest: str) -> bool:
    path = root / name
    return path.is_file() and _hash(path) == digest


def _memory_rows(memory: dict) -> dict:
    """Rebuild each row from JS4 memory: supported facts only, no projection code."""
    rows = {}
    for key, record in memory["records"].items():
        supported = {}
        for fact in record["facts"]:
            if fact["verdict"] == "supported":
                supported[fact["claim"]] = fact["value"]
        location = supported.get("location") or {}
        rows[key] = {
            "title": supported.get("title"),
            "record_title": record.get("title"),
            "place": location.get("location"),
            "mode": location.get("workplace_type"),
            "status": record["status"],
            "fate": record["filter"]["fate"],
            "filter_version": record["filter"]["version"],
            "auth": supported.get("authorization", "unknown"),
        }
    return rows


def _disposition(row: dict):
    if row["fate"] != "kept":
        return row["fate"]
    if row["status"] != "present_at_fetch":
        return "absent"
    in_boston = row["place"] == "Boston, MA"
    us_remote = row["place"] == "United States" and row["mode"] == "remote"
    if not in_boston and not us_remote:
        return "location"
    if row["auth"] in CONFLICT:
        return "sponsorship"
    return None


def _caveat_problems(item: dict, expected_phrase) -> list:
    """What the caveats must mention, from APPROVAL.md and EVALUATION.md."""
    caveats = item.get("caveats")
    if not isinstance(caveats, list) or not all(isinstance(c, str) for c in caveats):
        return ["caveats_malformed"]
    text = "\n".join(caveats)
    required = [SCOPE["observed_at"]]
    if item.get("auth") == "unknown":
        required.append("sponsorship unknown")
    if expected_phrase is not None:
        required.append(expected_phrase)
    if item.get("mode") == "remote":
        required.append("remote")
    return ["caveat_missing"] if any(r not in text for r in required) else []


def _body_text(body: dict) -> dict:
    texts = {}
    for job in body.get("jobs", []):
        content = html.unescape(job.get("content") or "")
        content = re.sub(r"<[^>]*>", " ", content)
        texts[str(job.get("id"))] = " ".join(html.unescape(content).split())
    return texts


def _load(root: Path):
    """Return (failures, memory rows or None, body texts or None, pins)."""
    failures = []
    manifest = root / "before-v2.sha256"
    if not manifest.is_file():
        return ["manifest_missing"], None, None, {}
    for name, digest in _manifest(manifest):
        if not _matches(root, name, digest):
            failures.append("manifest_mismatch")
            break
    inputs = root / "inputs.sha256"
    pins = dict(_manifest(inputs)) if inputs.is_file() else {}
    memory_rows = body = None
    for name, digest in pins.items():
        ok = _matches(root, name, digest)
        if name.endswith("postings.json"):
            if ok:
                with open(root / name, "rb") as handle:
                    memory_rows = _memory_rows(json.loads(handle.read()))
            else:
                failures.append("memory_hash_mismatch")
        elif name.endswith(".body"):
            if ok:
                with open(root / name, "rb") as handle:
                    body = _body_text(json.loads(handle.read()))
            else:
                failures.append("body_hash_mismatch")
        elif name.endswith("snapshot.jsonl") and not ok:
            failures.append("snapshot_hash_mismatch")
    if not pins:
        failures.append("inputs_manifest_missing")
    return failures, memory_rows, body, pins


def check(proposal, root) -> list:
    """Discrepancy codes between a historical proposal and the JS4 originals."""
    root = Path(root)
    failures, rows, body, pins = _load(root)
    if not isinstance(proposal, dict):
        return failures + ["proposal_not_object"]
    if rows is None:
        return failures + ["source_comparison_unevaluated"]

    for key, row in rows.items():
        if row["title"] != row["record_title"] or row["filter_version"] != "v1":
            failures.append("memory_internal_mismatch")
            break

    # Policy and scope, from the files rather than from the proposal.
    policy_path = root / "APPROVAL.md"
    expected_policy = {"version": 2, "owner": "Revan C.", "budget": 2,
                       "sha256": _hash(policy_path) if policy_path.is_file() else None}
    if proposal.get("policy") != expected_policy:
        failures.append("policy_mismatch")
    if proposal.get("scope") != SCOPE:
        failures.append("scope_mismatch")
    if proposal.get("sources") != pins:
        failures.append("sources_mismatch")

    # Counts and the queue, recomputed from memory.
    reasons, queue = {}, []
    present = present_skipped = 0
    for key in sorted(rows):
        result = _disposition(rows[key])
        if rows[key]["status"] == "present_at_fetch":
            present += 1
            if result is not None:
                present_skipped += 1
        if result is None:
            queue.append(key)
        else:
            reasons[result] = reasons.get(result, 0) + 1
    counts = {"evaluated": len(rows), "skipped": len(rows) - len(queue), "present": present,
              "present_skipped": present_skipped, "reasons": reasons}
    if proposal.get("counts") != counts:
        failures.append("counts_mismatch")

    items = proposal.get("items")
    items = items if isinstance(items, list) else []
    if [i.get("id") if isinstance(i, dict) else None for i in items] != queue:
        failures.append("items_mismatch")
    for item in items:
        if not isinstance(item, dict) or item.get("id") not in rows:
            continue
        row = rows[item["id"]]
        if item.get("title") != row["title"]:
            failures.append("source_title_mismatch")
        for field in COMPARED:
            if item.get(field) != row[field]:
                failures.append(f"source_{field}_mismatch")
        evidence = item.get("evidence")
        if not isinstance(evidence, dict) or evidence.get("memory_key") != item["id"]:
            failures.append("evidence_reference_mismatch")
        phrase = item.get("reviewed_phrase")
        expected_phrase = REVIEWED.get(item["id"])
        if phrase != expected_phrase:
            failures.append("reviewed_phrase_mismatch")
        if phrase is not None:
            board, _, posting = item["id"].partition(":")
            if board != "klaviyo" or body is None or phrase not in body.get(posting, ""):
                failures.append("excerpt_not_in_body")
        failures.extend(_caveat_problems(item, expected_phrase))

    # The projection itself must agree with memory, not only with the proposal.
    snapshot = root / "snapshot.jsonl"
    if snapshot.is_file():
        with open(snapshot, "rb") as handle:
            lines = handle.read().split(b"\n")
        projected = {}
        for line in lines:
            if line.strip():
                record = json.loads(line)
                projected[record.get("id")] = record
        if set(projected) != set(rows):
            failures.append("snapshot_row_mismatch")
        else:
            for key, record in projected.items():
                row = rows[key]
                if record.get("title") != row["title"] or any(
                        record.get(field) != row[field] for field in COMPARED) or (
                        record.get("reviewed_phrase") != REVIEWED.get(key)):
                    failures.append("snapshot_row_mismatch")
                    break
    else:
        failures.append("snapshot_missing")

    seen, unique = set(), []
    for code in failures:
        if code not in seen:
            seen.add(code)
            unique.append(code)
    return unique


def describe(proposal, root) -> list:
    """Lines for the owner: what the originals say about each card."""
    root = Path(root)
    _, rows, body, pins = _load(root)
    lines = []
    for name, digest in pins.items():
        lines.append(f"pinned {name}: {digest}")
    for item in proposal.get("items", []) if isinstance(proposal, dict) else []:
        key = item.get("id") if isinstance(item, dict) else None
        row = (rows or {}).get(key)
        if row is None:
            lines.append(f"{key}: not found in JS4 memory")
            continue
        lines.append(f"{key}: memory title {json.dumps(row['title'], ensure_ascii=True)}, "
                     f"place {row['place']!r}, mode {row['mode']!r}, status {row['status']}, "
                     f"fate {row['fate']}, authorization {row['auth']}")
        phrase = item.get("reviewed_phrase")
        if phrase is not None:
            board, _, posting = key.partition(":")
            found = body is not None and phrase in body.get(posting, "")
            lines.append(f"{key}: excerpt {'found' if found else 'NOT found'} in saved "
                         f"{board} body")
    problems = check(proposal, root)
    lines.append("discrepancies: " + (", ".join(problems) if problems else "none"))
    return lines


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: js5_independent.py PROPOSAL.json", file=sys.stderr)
        return 2
    with open(argv[0], "rb") as handle:
        proposal = json.loads(handle.read())
    for line in describe(proposal, Path(__file__).resolve().parent):
        print(line)
    return 1 if check(proposal, Path(__file__).resolve().parent) else 0


if __name__ == "__main__":
    sys.exit(main())
