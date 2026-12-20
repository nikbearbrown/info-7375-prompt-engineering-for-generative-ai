"""A run folder, out/runs/<run-id>/ (CONTRACT §6 Memory and state), its manifest of SHA-256s, and its log.

Every evidence file a stage writes is recorded in manifest.json with its SHA-256. Stage 3 and replay re-hash
them; any difference is evidence-mismatch (stage 3) or replay-mismatch (replay).
"""
import json
from pathlib import Path

from sponsorscout import util

UNTRACKED = {"run_log.jsonl", "manifest.json", "budget.json"}


class Run:
    def __init__(self, run_dir, out_root, clock):
        self.dir = Path(run_dir)
        self.out_root = Path(out_root)
        self.run_id = self.dir.name
        self.clock = clock

    # paths and files
    def path(self, rel) -> Path:
        return self.dir / rel

    def exists(self, rel) -> bool:
        return self.path(rel).exists()

    def read_json(self, rel):
        return util.read_json(self.path(rel))

    def read_bytes(self, rel) -> bytes:
        return self.path(rel).read_bytes()

    def manifest(self) -> dict:
        p = self.path("manifest.json")
        return util.read_json(p) if p.exists() else {}

    def _record(self, rel, digest):
        m = self.manifest()
        m[rel.replace("\\", "/")] = digest
        util.write_json(self.path("manifest.json"), dict(sorted(m.items())), self.out_root)

    def write_bytes(self, rel, data: bytes) -> str:
        util.write_bytes(self.path(rel), data, self.out_root)
        digest = util.sha256_bytes(data)
        if rel not in UNTRACKED:
            self._record(rel, digest)
        return digest

    def write_json(self, rel, obj) -> str:
        return self.write_bytes(rel, (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))

    def verify(self, prefixes=None) -> list:
        """[(file, problem)] for every manifest entry (optionally only those under `prefixes`) that is missing or
        whose bytes no longer match the recorded SHA-256."""
        bad = []
        for rel, digest in self.manifest().items():
            if prefixes and not any(rel == p or rel.startswith(p) for p in prefixes):
                continue
            p = self.path(rel)
            if not p.exists():
                bad.append((rel, "missing"))
            elif util.sha256_file(p) != digest:
                bad.append((rel, "SHA-256 changed"))
        return bad

    # the log
    def log(self, stage, kind, **kw):
        util.append_jsonl(self.path("run_log.jsonl"), {"t": util.iso(self.clock.now()), "stage": stage,
                                                        "kind": kind, **kw}, self.out_root)

    def logger(self, stage):
        return lambda kind, **kw: self.log(stage, kind, **kw)

    def stop(self, stage, reason, detail=""):
        """CONTRACT §8: each stage ends with exactly one stop reason, recorded in the run log and in out/state."""
        self.log(stage, "stop", reason=reason, detail=detail)
        util.append_jsonl(self.out_root / "state" / "run_logs.jsonl",
                          {"run_id": self.run_id, "stage": stage, "reason": reason, "detail": detail,
                           "at": util.iso(self.clock.now())}, self.out_root)
        return reason

    def stops(self) -> list:
        return [e for e in util.read_jsonl(self.path("run_log.jsonl")) if e.get("kind") == "stop"]
