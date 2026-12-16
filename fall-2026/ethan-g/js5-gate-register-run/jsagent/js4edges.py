"""JS4: the edge conditions of PLAN.md section 4, checked from the files alone. Each returns (ok, detail)."""
import gzip
import json
from pathlib import Path

from . import js4claims, memory, snapshot

ROOT = Path(__file__).resolve().parent.parent


def integrity(snap_dir):
    """S1/S3: every saved raw file's sha256 equals manifest.json's."""
    bad, n = [], 0
    for row in snapshot.manifest(snap_dir)["boards"]:
        if row.get("file"):
            n += 1
            try:
                snapshot.raw_bytes(snap_dir, row)
            except Exception as e:  # IntegrityError or unreadable
                bad.append(f"{row['file']}: {e}")
    return not bad, {"files_checked": n, "failures": bad}


def s2_to_s3(snap_dir, n_boards, max_requests):
    m = snapshot.manifest(snap_dir)
    ok = len(m["boards"]) == n_boards and all(r.get("outcome") for r in m["boards"]) and m["requests"] <= max_requests
    return ok, {"rows": len(m["boards"]), "requests": m["requests"], "max_requests": max_requests}


def version_doc(mem_dir, v):
    return json.loads(gzip.decompress((Path(mem_dir) / "versions" / f"v{v:04d}.json.gz").read_bytes()))["doc"]


def s4_to_s5(mem_dir, day1_version, day1_dir):
    """The Day-1 memory version holds exactly the posting keys of each observed Day-1 board (sets equal)."""
    doc = version_doc(mem_dir, day1_version)
    raw = js4claims._raw_boards(day1_dir)
    out, ok = {}, True
    for board, b in raw.items():
        want = {f"{b['provider']}:{board}:{i}" for i in b["jobs"]}
        have = {k for k, e in doc["postings"].items() if e["board"] == board}
        out[board] = {"raw": len(want), "memory": len(have), "equal": want == have}
        ok &= want == have
    return ok, out


def s5_to_s6(diffs, day1_dir, day2_dir, frac):
    """For each board observed on both days and not flagged: the diff holds exactly the recomputed new and dropped-off sets."""
    d1, d2 = js4claims._raw_boards(day1_dir), js4claims._raw_boards(day2_dir)
    out, ok = {}, True
    for d in diffs.values():
        for b in d["boards"]:
            name = b["board"]
            prov = d2[name]["provider"]
            ids1, ids2 = set(d1.get(name, {}).get("jobs", {})), set(d2[name]["jobs"])
            if b["outcome"] != "observed" or not ids1 or not ids2:
                exp_new, exp_drop = set(), set()
            else:
                exp_new = {f"{prov}:{name}:{i}" for i in ids2 - ids1}
                exp_drop = {f"{prov}:{name}:{i}" for i in ids1 - ids2}
            eq = set(b["new"]) == exp_new and set(b["dropped_off"]) == exp_drop
            out[name] = {"outcome": b["outcome"], "new": len(b["new"]), "expected_new": len(exp_new),
                         "dropped_off": len(b["dropped_off"]), "expected_dropped_off": len(exp_drop), "equal": eq}
            ok &= eq
    return ok, out


OUTCOMES = {"live", "gone", "cannot tell", "not checked (budget)", "not checked (time budget)"}


def s6_to_s7(chosen, lines):
    """One liveness line for every selected posting, each with an outcome from the closed set and a template URL."""
    keys = [c["key"] for c in chosen]
    got = [l["key"] for l in lines]
    ok = sorted(keys) == sorted(got) and all(l["outcome"] in OUTCOMES and l["url"].startswith("https://") for l in lines)
    return ok, {"selected": len(keys), "lines": len(got)}


def s7_to_s8(claims):
    bad = [c["key"] for c in claims["claims"] if not (c.get("key") and "value" in c and c.get("source", {}).get("file"))]
    return not bad, {"claims": len(claims["claims"]), "without_source": bad}


def unsourced(mem_dir):
    doc = memory.Store(mem_dir).read()[1]
    missing = memory.unsourced(doc)
    return not missing, {"unsourced": missing[:20], "count": len(missing)}
