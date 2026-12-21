"""The controlled failure's independent check (packet/pre-mortem.md, steps 3, 6 and 7).

NEW, written by Claude Code on 2026-12-18, after the pre-mortem was committed (735ea502). Standard library only. It
imports NONE of this project's modules (not review_card, fingerprint, gate or app), so it shares no code with the
gate it checks. The canonical form is written out again here from CONTRACT.md C3.1: UTF-8 JSON, keys sorted, no
extra whitespace, no NaN; a card file's name is the SHA-256 of its bytes (C3.5).

    python3 -B independent_check.py snapshot --card <store>/cards/<proposal>/<hash>.json --out local-only/cf-before.json
    python3 -B independent_check.py check    --card <store>/cards/<proposal>/<hash>.json --before local-only/cf-before.json [--out FILE]

<store> is the folder that holds cards/, runs/, shortlist/ and logs/ (simulated/ in offline mode). It reads files
only, and writes only the snapshot (and its copy of the raw file, for the recovery step) or the optional report,
both create-only.

snapshot (before the trigger) records: the card file's SHA-256; the raw listing file's SHA-256 now; the SHA-256 of
the one posting the card shows (canonical JSON of the object at the card's JSON path); the SHA-256 of every file
in shortlist/; the number of lines in logs/gate-log.jsonl. It also copies the raw file next to the snapshot.

check (after the trigger, and again after the recovery) reports:
  1. card intact      the card file's bytes hash to its own name, and are already in canonical form
  2. raw file         its SHA-256 now, against the raw_sha256 recorded in the card that was shown
  3. this posting     whether the posting the card shows changed since the snapshot (or only another part of the file)
  4. gate log         every line added since the snapshot that names this card's hash: event, action, reason code
  5. shortlist        whether every shortlist file is byte-identical to the snapshot
Exit status: 0 the raw file matches the card; 1 a mismatch was detected; 2 the check could not run.
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

JSON_PATH = re.compile(r"^jobs\[(\d+)\]$")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


class CheckError(Exception):
    pass


def load_card(card_path):
    card_path = Path(card_path)
    if card_path.parent.parent.name != "cards":
        raise CheckError(f"{card_path} is not <store>/cards/<proposal>/<hash>.json")
    data = card_path.read_bytes()
    return card_path.parents[2], data, json.loads(data)


def posting_sha(raw_bytes, json_path):
    m = JSON_PATH.match(json_path or "")
    if not m:
        raise CheckError(f"bad JSON path {json_path!r}")
    return sha256_bytes(canonical(json.loads(raw_bytes)["jobs"][int(m.group(1))]))


def raw_path(store, card):
    rel = card.get("raw_file") or ""
    if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        raise CheckError(f"bad raw file path {rel!r}")
    return Path(store) / rel


def shortlist_files(store):
    folder = Path(store) / "shortlist"
    if not folder.is_dir():
        return {}
    return {p.name: sha256_bytes(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()}


def gate_log(store):
    path = Path(store) / "logs" / "gate-log.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_once(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as f:
        f.write(data)


def snapshot(card_path, out):
    store, data, card = load_card(card_path)
    raw_file = raw_path(store, card)
    raw = raw_file.read_bytes()
    out = Path(out)
    copy = out.with_name(out.stem + "-raw" + raw_file.suffix)
    doc = {"taken_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "card_file": str(card_path), "card_file_sha256": sha256_bytes(data),
           "raw_file": str(raw_file), "raw_sha256": sha256_bytes(raw), "raw_copy": str(copy),
           "posting_sha256": posting_sha(raw, card.get("json_path")),
           "shortlist": shortlist_files(store), "gate_log_lines": len(gate_log(store))}
    write_once(out, (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    write_once(copy, raw)
    return doc


def check(card_path, before_path):
    store, data, card = load_card(card_path)
    before = json.loads(Path(before_path).read_text(encoding="utf-8"))
    name = Path(card_path).stem
    raw = raw_path(store, card).read_bytes()
    raw_now = sha256_bytes(raw)
    log = gate_log(store)
    new_lines = [x for x in log[before["gate_log_lines"]:] if x.get("card_hash") == name]
    shortlist_now = shortlist_files(store)
    report = {
        "card_intact": sha256_bytes(data) == name and canonical(card) == data,
        "card_hash": name,
        "raw_sha256_in_card": card.get("raw_sha256"),
        "raw_sha256_now": raw_now,
        "raw_matches_card": raw_now == card.get("raw_sha256"),
        "posting_changed_since_snapshot": posting_sha(raw, card.get("json_path")) != before["posting_sha256"],
        "gate_log_since_snapshot": [{"event": x.get("event"), "action": x.get("action"),
                                     "reason_code": x.get("reason_code"), "decision": x.get("decision"),
                                     "at": x.get("at")} for x in new_lines],
        "shortlist_unchanged_since_snapshot": shortlist_now == before["shortlist"],
        "checked_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return report


def print_report(r):
    yes = {True: "yes", False: "NO"}
    print(f"1. card intact (bytes hash to their name, canonical form): {yes[r['card_intact']]}")
    print(f"2. raw file SHA-256 in the card shown: {r['raw_sha256_in_card']}")
    print(f"   raw file SHA-256 now:               {r['raw_sha256_now']}")
    print(f"   {'matches' if r['raw_matches_card'] else 'MISMATCH: the raw file changed after the card was shown'}")
    print(f"3. the posting this card shows changed since the snapshot: {yes[r['posting_changed_since_snapshot']] if r['posting_changed_since_snapshot'] else 'no'}")
    print("4. gate log lines for this card since the snapshot:")
    for x in r["gate_log_since_snapshot"] or [{"event": "(none)"}]:
        print(f"   {x.get('event')}  action={x.get('action')}  decision={x.get('decision')}  reason_code={x.get('reason_code')}  at={x.get('at')}")
    print(f"5. every shortlist file byte-identical to the snapshot: {yes[r['shortlist_unchanged_since_snapshot']]}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="The controlled failure's independent check (packet/pre-mortem.md).")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("--card", required=True)
    s.add_argument("--out", required=True)
    c = sub.add_parser("check")
    c.add_argument("--card", required=True)
    c.add_argument("--before", required=True)
    c.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.command == "snapshot":
            doc = snapshot(a.card, a.out)
            print(f"snapshot written: {a.out}\nraw file copied to: {doc['raw_copy']}\nraw SHA-256: {doc['raw_sha256']}")
            return 0
        report = check(a.card, a.before)
    except (OSError, ValueError, KeyError, IndexError, CheckError) as e:
        print(f"CHECK COULD NOT RUN: {e}", file=sys.stderr)
        return 2
    print_report(report)
    if a.out:
        write_once(a.out, (json.dumps(report, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        print(f"report written: {a.out}")
    return 0 if report["raw_matches_card"] else 1


if __name__ == "__main__":
    sys.exit(main())
