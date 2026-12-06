"""`js4.py verify-run`: test each PLAN.md §3 edge condition on a run's own files (review §2).

Each check is written so a stranger could repeat it by hand from the files: it names the files it read.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

from . import claims as claims_mod
from .gate import hashes


def _jsonl(p: Path):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def _raw_bytes(root: Path, wd: Path, rel: str) -> bytes:
    p = (wd / rel) if not rel.startswith("../") else (root / rel)
    b = p.read_bytes()
    return gzip.decompress(b) if p.suffix == ".gz" else b


def verify(root, run_dir) -> dict:
    root, run_dir = Path(root), Path(run_dir)
    rows = []

    def add(edge, ok, detail):
        rows.append({"edge": edge, "pass": bool(ok), "detail": detail})

    gate = json.loads((run_dir / "gate.json").read_text()) if (run_dir / "gate.json").exists() else {}
    # The run must have been approved: its hashes equal an approval ON RECORD. That is the current
    # config/plan-approval.json or a kept earlier one (config/plan-approval-v*.json, e.g. v0.2 after the
    # v0.3 re-approval in PLAN §10). Fixed 2026-12-06: it used to compare only with the current record.
    records = sorted((root / "config").glob("plan-approval*.json"))
    match = next((p.name for p in records if json.loads(p.read_text()).get("sha256") == gate.get("hashes_at_run")), None)
    add("S0->S1", gate.get("ok") and match is not None,
        f"gate.json ok, and the SHA-256 of the 4 approved files at run time == config/{match}" if match
        else f"run hashes match none of {[p.name for p in records]}")
    pc = json.loads((run_dir / "plan-check.json").read_text()) if (run_dir / "plan-check.json").exists() else {}
    add("S1->S2", pc.get("order") and not pc.get("failures"), f"plan-check.json: order {pc.get('order')}, failures {pc.get('failures')}")

    for w in ("W-GH", "W-AS"):
        wd = run_dir / w
        if not wd.exists():
            add(f"{w}", False, "watcher folder missing")
            continue
        trace = _jsonl(wd / "trace.jsonl")
        records = _jsonl(wd / "records.jsonl")
        obs = {}
        for t in trace:
            if t["step"] == "S2" and t["event"] == "observation":
                obs[t["board"]] = t
        bad = []
        for b, t in obs.items():
            if t.get("raw"):
                data = _raw_bytes(root, wd, t["raw"])
                if hashlib.sha256(data).hexdigest() != t["sha256"]:
                    bad.append(f"{b}: SHA-256 differs")
            if t.get("kind") == "ok" and sum(1 for r in records if r["board"] == b) != t.get("postings"):
                bad.append(f"{b}: records != trace postings")
            if t.get("kind") != "ok" and "postings" in t:
                bad.append(f"{b}: an error observation carries a postings count")
        add(f"{w} S2->S3", not bad, bad or "every raw file's SHA-256 == trace; ok boards' record counts == trace postings; errors have no count")
        keys = [(r["board"], r["id"]) for r in records]
        add(f"{w} S3->S4", len(keys) == len(set(keys)) == sum(t.get("postings", 0) for t in obs.values() if t.get("kind") == "ok"),
            f"{len(keys)} records, {len(set(keys))} unique, trace total {sum(t.get('postings', 0) for t in obs.values() if t.get('kind') == 'ok')}")
        dif = json.loads((wd / "diff.json").read_text())
        mem = json.loads((root / f"state/versions/memory.v{dif['memory_version_read']:04d}.json").read_text())
        bad = []
        for b, d in dif["boards"].items():
            if d.get("fetch_failed"):
                if d["missing"]:
                    bad.append(f"{b}: failed fetch but postings marked missing")
                continue
            today = {r["id"] for r in records if r["board"] == b}
            if b not in mem["boards"]:
                exp = set()
            else:
                exp = {p["id"] for p in mem["postings"].values() if p["board"] == b and p["facts"]["status"]["value"] == "listed"} - today
            if set(d["missing"]) != exp:
                bad.append(f"{b}: missing {len(d['missing'])} != recomputed {len(exp)}")
        add(f"{w} S4->S5", not bad, bad or "missing == memory-listed minus today's ids, per ok board; baseline boards have none")
        live = json.loads((wd / "liveness.json").read_text()) if (wd / "liveness.json").exists() else []
        missing = {(b, i) for b, d in dif["boards"].items() for i in d["missing"]}
        rowsm = [(x["board"], x["id"]) for x in live if x.get("role", "missing") == "missing"]
        okl = set(rowsm) == missing and len(rowsm) == len(set(rowsm)) and all(
            x["result"] == "unchecked" and x.get("reason") or x.get("at") for x in live)
        add(f"{w} S5->S8", okl, f"{len(missing)} missing, {len(rowsm)} liveness rows; each has a time or an unchecked reason")
        cl = _jsonl(wd / "claims.jsonl")
        ids = {f"{r['board']}/{r['id']}" for r in records}
        badc = [c["key"] for c in cl if c["key"] not in ids or set(c["claims"]) != set(claims_mod.FIELDS)
                or c["claims"]["sponsorship"]["value"] not in claims_mod.VALUES["sponsorship"]
                or c["claims"]["remote"]["value"] not in claims_mod.VALUES["remote"]]
        add(f"{w} S6->S7", not badc, badc or f"{len(cl)} claim rows, each on a known posting with the 4 fields and allowed values")
        ch = _jsonl(wd / "checks.jsonl")
        per = {(c["key"], f) for c in cl for f in claims_mod.FIELDS}
        got = [(c["key"], c["field"]) for c in ch]
        newest = json.loads((root / "state/memory.json").read_text())
        leaked = []
        for c in ch:
            fact = newest["postings"].get(c["key"], {}).get("facts", {}).get(f"{c['field']}_claim_checked")
            if fact and fact["source"].get("run") == run_dir.name and c["verdict"] != "supported":
                leaked.append(f"{c['key']} {c['field']} is {c['verdict']} but stored")
        add(f"{w} S7->S8", set(got) == per and len(got) == len(per) and not leaked,
            leaked or f"{len(got)} check rows for {len(per)} claims; only supported claims stored")
        mw = json.loads((wd / "memory-write.json").read_text())
        okm = mw.get("result") == "written"
        if okm:
            v = json.loads((root / f"state/versions/memory.v{mw['version']:04d}.json").read_text())
            okm = v["parent_version"] == mw["version"] - 1 and v["written_by"] == w
        stale = [a for a in mw["attempts"] if a["result"].startswith("rejected")]
        rej = [r for r in _jsonl(root / "state/rejections.jsonl") if r["run"] == run_dir.name and r["writer"] == w and r["store"] == "memory"]
        add(f"{w} S8->S9", okm and len(stale) == len(rej),
            f"{mw.get('result')} v{mw.get('version')}; {len(stale)} stale attempts, {len(rej)} rejection rows")
    sc = json.loads((run_dir / "summary-check.json").read_text()) if (run_dir / "summary-check.json").exists() else None
    add("S10->S11", sc is not None and all("recomputed" in r for r in sc["summary_rows"]),
        "summary-check.json lists every summary number next to a recomputed value" if sc else "no summary-check.json")
    return {"run": run_dir.name, "pass": all(r["pass"] for r in rows), "edges": rows, "approved_file_hashes_now": hashes(root)}
