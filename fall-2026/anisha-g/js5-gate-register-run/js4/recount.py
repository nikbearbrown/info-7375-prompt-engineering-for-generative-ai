"""S11 from SAVED FILES (PLAN v1.3 §12.1). It imports nothing from the diff or verify modules: the partition is
re-derived here with its own code, so a bug in diff.py cannot agree with itself.

Reads:  out/<run>/diff.json, out/<run>/live_checks.json        (the trace as written)
        state/versions/seen.v<read>.json, seen.v<written>.json (memory before and after)
        data/<run>/corpus_*.jsonl.gz                           (today's saved lists)
Trusts: diff.json's board_states (which boards were ok) and memory_version_read; everything else is recomputed.
Returns a list of mismatches {what, claimed, recount[, id]}; [] means every number and memory change checks out."""
import gzip, json
from pathlib import Path

DIGEST_KEYS = ("new", "still_listed", "missing_from_list", "not_compared")


def _board(pid):
    a = pid.split(":")
    return a[0] + ":" + a[1]


def _mem(root, n):
    p = Path(root) / f"state/versions/seen.v{n:04d}.json"
    return json.loads(p.read_text()) if p.exists() else None


def _written_version(root, run, read_v):
    """The version this run wrote: the newest version file whose writer names this run.
    If no version file carries a writer at all (test fixtures), the newest version after the one read."""
    vs = sorted(Path(root, "state/versions").glob("seen.v*.json"))
    docs = [(int(p.stem.split(".v")[1]), json.loads(p.read_text())) for p in vs]
    mine = [n for n, d in docs if d.get("writer") == f"js4.run {run}"]
    if mine: return max(mine)
    if not any("writer" in d for _, d in docs):
        later = [n for n, _ in docs if n > read_v]
        return max(later) if later else None
    return None


def rederive(root, run):
    root = Path(root)
    diff = json.loads((root / f"out/{run}/diff.json").read_text())
    states = diff["board_states"]; read_v = diff["memory_version_read"]
    remembered = _mem(root, read_v)["data"]
    today = set()
    for f in sorted((root / f"data/{run}").glob("corpus_*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as g:
            for line in g:
                if line.strip(): today.add(json.loads(line)["id"])
    out = {k: [] for k in DIGEST_KEYS}
    for pid in sorted(today):
        if states.get(_board(pid)) == "ok": out["still_listed" if pid in remembered else "new"].append(pid)
    for pid in sorted(remembered):
        if states.get(_board(pid)) != "ok": out["not_compared"].append(pid)
        elif pid not in today: out["missing_from_list"].append(pid)
    return diff, remembered, out


def check(root, run, digest):
    root = Path(root); m = []
    diff, remembered, truth = rederive(root, run)
    lc = json.loads((root / f"out/{run}/live_checks.json").read_text())
    # 1. the diff file against the re-derivation
    for k in DIGEST_KEYS:
        if sorted(diff[k]) != truth[k]:
            m.append({"what": f"diff.{k}", "claimed": len(diff[k]), "recount": len(truth[k]),
                      "id": sorted(set(diff[k]) ^ set(truth[k]))[:10]})
    # 2. the digest against the re-derivation and the saved live checks
    n = {k: len(truth[k]) for k in DIGEST_KEYS}
    n["gone_confirmed"] = sum(1 for x in lc if x["result"] == "gone")
    n["live_confirmed"] = sum(1 for x in lc if x["result"] == "live")
    n["unknown_after_check"] = sum(1 for x in lc if x["result"] == "unknown")
    written = _written_version(root, run, diff["memory_version_read"])
    n["memory_version"] = written
    for k, val in n.items():
        if digest.get(k) != val: m.append({"what": f"digest.{k}", "claimed": digest.get(k), "recount": val})
    # 3. the memory this run wrote
    if written is None: return m
    W = _mem(root, written)["data"]
    for pid in truth["new"]:
        if pid not in W: m.append({"what": "memory.new_not_written", "claimed": None, "recount": "live", "id": pid})
    for x in lc:
        if x["result"] == "gone" and (W.get(x["id"]) or {}).get("status") != "gone":
            m.append({"what": "memory.gone_not_applied", "claimed": (W.get(x["id"]) or {}).get("status"), "recount": "gone", "id": x["id"]})
    for pid in truth["not_compared"]:
        if W.get(pid) != remembered.get(pid):
            m.append({"what": "memory.not_compared_changed", "claimed": (W.get(pid) or {}).get("status"), "recount": remembered[pid].get("status"), "id": pid})
    return m
