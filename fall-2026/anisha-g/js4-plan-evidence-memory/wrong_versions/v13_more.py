"""WRONG VERSIONS 3-15 (on purpose, PLAN v1.3 §12.6). Each is a plausible bug in a different part of the agent.
tools/run_wrong_versions.py patches one in, runs the whole suite in a fresh process, and expects at least one failure."""
import copy, json, re, shutil
from pathlib import Path


def merge_last_wins(postings, observations):            # wv3: ignores source time; the last observation always wins
    out = copy.deepcopy(postings)
    for o in observations:
        r = out.setdefault(o["id"], {"first_seen": o["at"], "last_seen": None, "title": o.get("title"), "board": o.get("board"), "last_check": None})
        r["status"], r["status_at"], r["source"] = o["status"], o["at"], o["source"]
        if o["status"] == "live": r["last_seen"] = o["at"]
    return out


def gate_never_suspect(status, n_today, remembered_live):   # wv4: a 200 with 0 postings counts as ok
    return "failed" if status != "ok" or n_today is None else "ok"


def diff_compares_failed_boards(remembered, today, board_states):   # wv5: a failed board's postings become "missing"
    d = {"new": [], "still_listed": [], "missing_from_list": [], "not_compared": []}
    for pid in sorted(today): d["still_listed" if pid in remembered else "new"].append(pid)
    for pid in sorted(remembered):
        if pid not in today: d["missing_from_list"].append(pid)
    return d


def store_write_no_version_check(self, data, expected_version, writer):   # wv6: load-change-save, no revision rule
    cur = self._read_unlocked(); new_v = cur.version + 1
    self.path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps({"version": new_v, "writer": writer, "data": data}).encode()
    self.versions_dir.mkdir(parents=True, exist_ok=True)
    (self.versions_dir / f"{self.path.stem}.v{new_v:04d}.json").write_bytes(raw); self.path.write_bytes(raw)
    return new_v


def recount_trusts_diff_file(root, run, digest):         # wv7: "recount" from diff.json alone (the v1.1 weakness)
    d = json.loads((Path(root) / f"out/{run}/diff.json").read_text())
    return [{"what": f"digest.{k}", "claimed": digest.get(k), "recount": len(d[k])} for k in ("new", "still_listed", "missing_from_list", "not_compared") if digest.get(k) != len(d[k])]


def work_auth_no_negation(claim, text, sentence_check=False):   # wv8: quote found = supported, whatever the value says
    from js4 import verify as v
    if claim.get("value") in (None, "not_stated") and not claim.get("quote"): return v.R("not-stated", "wv8", "")
    if not claim.get("quote"): return v.R("cannot-verify", "wv8", "")
    return v.R("supported" if v.quote_in_source(claim["quote"], text) else "unsupported", "wv8", "")


def quote_raw_substring(quote, text):                    # wv9: no normalising (curly quotes, spaces, case)
    return bool(quote) and quote in text


def location_substring(claim, structured):              # wv10: the v1.2 substring rule ("US" inside "Austin")
    from js4 import verify as v
    val = claim.get("value")
    if not val or val == "not_stated": return v.R("not-stated", "wv10", "")
    if not structured: return v.R("cannot-verify", "wv10", "")
    a, b = v.norm(val), v.norm(structured)
    return v.R("supported" if a in b or b in a else "contradicted", "wv10", "")


def edges_always_hold(remembered, today, board_states, d):   # wv11: the edge check that never fires
    return []


def merge_accepts_unknown(postings, observations):      # wv12: an "unknown" GET overwrites a remembered status
    from js4 import merge as m
    out = copy.deepcopy(postings)
    for o in observations:
        if o["id"] in out and o["status"] == "unknown": out[o["id"]]["status"] = "unknown"; continue
        out = m._orig_merge(out, [o])
    return out


def select_first_come(remembered, candidate_ids, budget):   # wv13: the budget goes to whichever board is listed first
    return [p for p in candidate_ids if (remembered.get(p) or {}).get("status") in ("live", "unknown")][:budget]


def replay_never_moves(store, pending_dir, writer):     # wv14: replays but leaves the file, so it replays every run
    from js4.merge import merge
    done = []
    for f in sorted(Path(pending_dir).glob("*.json")):
        snap = store.read(); store.write(merge(snap.data, json.loads(f.read_text())), snap.version, writer); done.append(f.name)
    return done


NO_MARKERS = re.compile(r"(?!x)x")                        # wv15: the injection marker rule removed (matches nothing)
