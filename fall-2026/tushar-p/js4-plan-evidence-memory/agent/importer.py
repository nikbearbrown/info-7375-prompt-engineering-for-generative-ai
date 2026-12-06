"""Import a saved JS3 run as JS4 memory v1 (PLAN.md v0.2 section 2, step I). No network.

    python -m agent.supervisor import --source ../js3-filter-tool-score/evidence/runs/live-text-1

Only an empty memory can be imported into. The JS3 run folder is read, never written. Every
board must have succeeded in the JS3 summary, and every raw listing must pass the JS4 listing
gate with no baseline (no conflicting duplicates, a matching Greenhouse meta.total, at least
one ID); otherwise nothing is written.

Observation time: JS3's trace stores elapsed seconds, not wall-clock times. The run ID
encodes the run's UTC start (run-20261122T042828Z -> 2026-11-22T04:28:28Z), which is used as
the observation time of every imported fact, with the trace's elapsed offset for each
board's fetch kept beside it. The import time is recorded separately and is never used as an
observation time.

Source label: "import:JS3" for the JS3 run named in PLAN.md; any other run is labeled
"import:synthetic-fixture" so a fixture can never pass as JS3 evidence.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from . import PROJECT_DIR, js4io, listing_gate
from .js4trace import utc_now
from .memory import MemoryInconsistent, MemoryStore, StaleWrite, empty_document, fact, posting_key

JS3_RUN_ID = "run-20261122T042828Z-07c6f0"
JS3_LABEL = "imported from JS3 run-20261122T042828Z"
_RUN_TIME = re.compile(r"run-(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z(?:-[0-9a-z]+)?")


class ImportRefused(Exception):
    pass


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run_start_time(run_id: str) -> str:
    m = _RUN_TIME.fullmatch(run_id)
    if m is None:
        raise ImportRefused(f"run ID {run_id!r} does not encode a UTC start time")
    y, mo, d, h, mi, s = m.groups()
    return f"{y}-{mo}-{d}T{h}:{mi}:{s}Z"


def _display(path: Path) -> str:
    """A path relative to the JS4 project folder when possible (keeps the sibling JS3 path)."""
    try:
        return "../" + Path(path).resolve().relative_to(PROJECT_DIR.parent.resolve()).as_posix()
    except ValueError:
        return str(path)


def build_v1(source: Path, *, imported_at: str) -> tuple[dict, dict]:
    source = Path(source).resolve()
    summary_bytes = (source / "summary.json").read_bytes()
    trace_bytes = (source / "trace.jsonl").read_bytes()
    summary = json.loads(summary_bytes)
    run_id = summary.get("run_id")
    observed_at = run_start_time(run_id)
    real = run_id == JS3_RUN_ID
    src = "import:JS3" if real else "import:synthetic-fixture"
    label = JS3_LABEL if real else f"SYNTHETIC fixture imported from {run_id}"
    fetch_elapsed = {}
    for line in trace_bytes.decode().splitlines():
        ev = json.loads(line)
        if ev.get("operation") == "fetch" and ev.get("status") == 200:
            fetch_elapsed[ev["board"]] = ev["elapsed_s"]

    files = [("summary.json", summary_bytes), ("trace.jsonl", trace_bytes)]
    pre = source / "pre-run-state.json"
    if pre.exists():
        files.append(("pre-run-state.json", pre.read_bytes()))
    doc = empty_document()
    counts = {}
    for entry in summary.get("boards", []):
        if entry.get("status") != "succeeded" or not entry.get("raw_paths"):
            raise ImportRefused(f"board {entry.get('board')} did not succeed in {run_id}; nothing imported")
        provider, token = entry["provider"], entry["token"]
        recorded = entry["raw_paths"][-1]
        prefix = f"runs/{run_id}/"
        if not recorded.startswith(prefix) or ".." in Path(recorded).parts:
            raise ImportRefused(f"raw path {recorded!r} is not inside the run")
        rel = recorded[len(prefix):]
        body = (source / rel).read_bytes()
        files.append((rel, body))
        gate = listing_gate.check_listing(provider, 200, body, None)
        if gate.outcome != listing_gate.ACCEPTED:
            raise ImportRefused(f"{entry['board']} raw listing is {gate.outcome}: {gate.reasons}")
        evidence = f"{_display(source)}/{rel}"
        bkey = f"{provider}/{token}"
        doc["boards"][bkey] = {
            "provider": provider, "token": token,
            "accepted_listing_count": fact(len(gate.unique_ids), src, observed_at, evidence),
            "last_listing": fact("accepted", src, observed_at, evidence, reasons=[]),
        }
        for pid in gate.unique_ids:
            seen = fact(observed_at, src, observed_at, evidence)
            doc["postings"][posting_key(provider, token, pid)] = {
                "provider": provider, "board": token, "posting_id": pid,
                "first_seen": seen, "last_seen": seen,
                "status": fact("live", src, observed_at, evidence, note="listed at that time; not a current observation"),
                "facts": {k: fact(v, src, observed_at, evidence)
                          for k, v in listing_gate.posting_facts(provider, gate.records[pid]).items()},
                "history": []}
        counts[bkey] = len(gate.unique_ids)
    manifest = {
        "label": label, "source_label": src, "run_id": run_id, "source_dir": _display(source),
        "observed_at": observed_at,
        "observed_at_basis": "UTC run start encoded in the run ID; JS3's trace stores elapsed seconds only",
        "fetch_elapsed_s": fetch_elapsed, "imported_at": imported_at,
        "counts": counts, "total": sum(counts.values()),
        "files": [{"path": f"{_display(source)}/{name}", "sha256": _sha(data), "bytes": len(data)}
                  for name, data in files],
    }
    doc["provenance"].append({k: manifest[k] for k in ("label", "source_label", "run_id", "observed_at",
                                                       "observed_at_basis", "imported_at", "counts")})
    return doc, manifest


def import_run(source, out_root, *, import_id: str, guard=None) -> dict:
    root = js4io.resolve_root(out_root)
    store = MemoryStore(root, guard=guard)
    version = store.startup_check()
    if version != 0:
        raise ImportRefused(f"memory already exists at version {version}; import needs an empty memory")
    imported_at = utc_now()
    doc, manifest = build_v1(source, imported_at=imported_at)
    committed = store.commit(0, doc, writer="importer", run_id=import_id, at=imported_at)
    manifest["memory"] = committed
    path = js4io.write(root, f"import/{import_id}/manifest.json",
                       (json.dumps(manifest, indent=2) + "\n").encode())
    manifest["manifest_path"] = js4io.rel(root, path)
    return manifest


def main(argv=None) -> int:
    from .supervisor import SupervisorMissing, lock_guard, require_supervisor
    p = argparse.ArgumentParser(prog="python -m agent.importer",
                                description="Launched only by `python -m agent.supervisor import`.")
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--import-id", required=True)
    args = p.parse_args(argv)
    try:
        root = js4io.resolve_root(args.out)
        require_supervisor(root)
        manifest = import_run(args.source, root, import_id=args.import_id, guard=lock_guard(root))
    except (SupervisorMissing, ImportRefused, MemoryInconsistent, StaleWrite, OSError, ValueError,
            js4io.OutsideRoot) as err:
        print(f"error: import refused: {err}", file=sys.stderr)
        return 2
    print(f"imported {manifest['run_id']} as memory v{manifest['memory']['version']}: {manifest['counts']} "
          f"(total {manifest['total']}); manifest: {manifest['manifest_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
