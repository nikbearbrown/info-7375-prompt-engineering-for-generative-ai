"""The independent check for the controlled failure (CONTROLLED-FAILURE.md): was one yes used once?

python3 tools/check_single_use.py <state-root> <decision-id>

It imports nothing from js5/, js4/ or jsagent/: it reads the files on disk and recomputes their hashes
with its own code. It passes only when all of these hold for the decision:

  1. the decision is in gate/decisions.jsonl, and the proposal it names is in gate/proposals/
  2. the single-use ledger holds exactly one entry for it. This one cannot fail on a double use: it
     counts one exact file name, so it finds 0 or 1, and W3 passed it while using the yes twice (review
     finding R9). It shows only that the entry exists. The other seven checks can fail on a double use
  3. the tracker holds exactly one row per posting of that proposal, and no other row for the decision
  4. the run log has exactly one "consume" and exactly one APPROVED "act" for it; every other act for it
     wrote no tracker row
  5. gate/decisions.jsonl and gate/audit.jsonl are unbroken hash chains (each record's own hash and its
     link to the record before it, recomputed here)

Exit 0 when every check passes, 1 otherwise. Written by Claude Code on 2026-12-13."""
import hashlib
import json
import pathlib
import sys


def canonical_hash(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def records(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def chain_problems(name, recs):
    out, prev = [], "0" * 64
    for i, r in enumerate(recs):
        body = {k: v for k, v in r.items() if k != "hash"}
        if canonical_hash(body) != r.get("hash"):
            out.append(f"{name} record {i}: its hash does not match its content")
        if r.get("prev") != prev:
            out.append(f"{name} record {i}: it does not link to the record before it")
        if r.get("seq") != i:
            out.append(f"{name} record {i}: sequence number {r.get('seq')}")
        prev = r.get("hash")
    return out


def main(root, did):
    root = pathlib.Path(root)
    results = []

    def check(ok, text):
        results.append((bool(ok), text))

    decisions = records(root / "gate" / "decisions.jsonl")
    audit = records(root / "gate" / "audit.jsonl")
    dec = next((r["body"] for r in decisions if r.get("kind") == "decision" and r["body"].get("decision_id") == did), None)
    check(dec is not None, f"decision {did} is in gate/decisions.jsonl")
    prop_file = root / "gate" / "proposals" / f"{(dec or {}).get('fingerprint')}.json"
    prop = json.loads(prop_file.read_text()) if dec and prop_file.exists() else None
    check(prop is not None and canonical_hash(prop) == dec["fingerprint"],
          "the proposal it names is frozen in gate/proposals/ and hashes to its fingerprint")
    keys = [it["key"] for it in (prop or {}).get("items", [])]

    ledger = sorted((root / "gate" / "ledger").glob(f"{did}.used"))
    check(len(ledger) == 1, f"the single-use ledger holds {len(ledger)} entry for it (1 expected)")

    rows = [r for r in records(root / "tracker" / "alex-morgan.jsonl") if r.get("decision_id") == did]
    row_keys = [r.get("key") for r in rows]
    check(sorted(row_keys) == sorted(keys), f"the tracker holds {len(rows)} row(s) for it, one per posting "
          f"({len(keys)} expected): {row_keys}")

    consumes = [r for r in audit if r.get("kind") == "consume" and r["body"].get("decision_id") == did]
    acts = [r for r in audit if r.get("kind") == "act" and r["body"].get("decision_id") == did]
    approved = [r for r in acts if r["body"].get("status") == "APPROVED"]
    others = [r for r in acts if r["body"].get("status") != "APPROVED"]
    check(len(consumes) == 1, f"the run log has {len(consumes)} 'consume' record(s) for it (1 expected)")
    check(len(approved) == 1, f"the run log has {len(approved)} APPROVED act(s) for it (1 expected)")
    check(all(r["body"].get("tracker_rows_written", 0) == 0 for r in others),
          f"the other {len(others)} act(s) for it wrote no tracker row: "
          + "; ".join(f"{r['body'].get('status')} ({(r['body'].get('reasons') or [''])[0][:90]})" for r in others))

    problems = chain_problems("decisions", decisions) + chain_problems("audit", audit)
    check(not problems, "gate/decisions.jsonl and gate/audit.jsonl are unbroken hash chains"
          + ("" if not problems else f": {problems[:3]}"))

    for ok, text in results:
        print(("PASS  " if ok else "FAIL  ") + text)
    failed = sum(1 for ok, _ in results if not ok)
    print(f"\n{len(results) - failed} of {len(results)} checks passed for {did} in {root}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
