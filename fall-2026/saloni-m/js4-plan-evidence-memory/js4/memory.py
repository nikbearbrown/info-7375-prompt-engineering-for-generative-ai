"""The shared memory (PLAN.md section 7): one versioned state file, written by compare-and-swap.

    state = {"schema", "version", "updated_utc", "updated_by", "boards": {...}, "postings": {...}}

Revision rule. A writer reads version v and may write only if the file is still at v, checked
under an exclusive lock file. The write makes v+1 and keeps a copy as versions/seen.v<N>.json.
Any other write is stale: it is rejected, logged to rejected_writes.jsonl, and StaleWrite is
raised. Nothing is merged silently; the caller re-reads and re-applies its own update.

Every remembered fact is {"value", "source", "observed_utc", "by"}. "live" means "was live when
last observed by that source"; memory never upgrades an old observation to "is live now".

Absence rule (the premortem, PLAN.md section 7): a remembered posting missing from a board's
list is marked gone only if that board was fetched completely in this run (report seen=True).
"""
import datetime as dt
import hashlib
import json
import os
import time

SCHEMA = "js4-seen/1"


class StaleWrite(RuntimeError):
    def __init__(self, expected, found, writer):
        super().__init__(f"stale write by {writer}: expected version {expected}, file is at {found}")
        self.expected, self.found, self.writer = expected, found, writer


class LockTimeout(RuntimeError):
    pass


def utcnow():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def fact(value, source, observed_utc, by):
    return {"value": value, "source": source, "observed_utc": observed_utc, "by": by}


def empty_state():
    return {"schema": SCHEMA, "version": 0, "updated_utc": None, "updated_by": None, "boards": {}, "postings": {}}


def read_state(path):
    """Returns (state, version, sha256 of the bytes read). A missing file is version 0."""
    if not os.path.exists(path):
        return empty_state(), 0, None
    with open(path, "rb") as f:
        raw = f.read()
    state = json.loads(raw)
    return state, state["version"], hashlib.sha256(raw).hexdigest()


class _Lock:
    """Exclusive lock file. Review item 6: a lock older than `expire` seconds is left by a crashed
    writer; it is broken and the break is logged next to it, so a crash cannot block later runs."""
    def __init__(self, path, timeout=15.0, expire=120.0):
        self.path, self.timeout, self.expire = path + ".lock", timeout, expire

    def __enter__(self):
        t0 = time.monotonic()
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    age = time.time() - os.path.getmtime(self.path)
                except FileNotFoundError:
                    continue
                if age > self.expire:
                    with open(self.path + ".broken.log", "a", encoding="utf-8") as f:
                        f.write(f"{utcnow()} broke lock aged {age:.0f}s\n")
                    os.unlink(self.path)
                    continue
                if time.monotonic() - t0 > self.timeout:
                    raise LockTimeout(f"{self.path} held for more than {self.timeout}s")
                time.sleep(0.05)

    def __exit__(self, *exc):
        os.unlink(self.path)


def _require_write(policy, path):
    d = policy.check_write(path)
    if d.outcome != "allow":
        from js4.policy import PolicyError
        raise PolicyError(d)


def _log(policy, path, rec):
    _require_write(policy, path)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def cas_write(policy, path, state, expected_version, writer, run, summary, expected_sha=None):
    """Write state as version expected_version+1, only if the file is still at expected_version."""
    state_dir = os.path.dirname(path)
    os.makedirs(os.path.join(state_dir, "versions"), exist_ok=True)
    with _Lock(path):
        _, found, found_sha = read_state(path)
        if found != expected_version or (expected_sha is not None and found_sha != expected_sha):
            _log(policy, os.path.join(state_dir, "rejected_writes.jsonl"),
                 {"utc": utcnow(), "writer": writer, "run": run, "expected_version": expected_version,
                  "found_version": found, "rejected": True, "would_have_written": summary})
            raise StaleWrite(expected_version, found, writer)
        new = dict(state, version=expected_version + 1, updated_utc=utcnow(), updated_by=f"{writer}@{run}")
        new.setdefault("history", [])
        new["history"] = list(new["history"]) + [{"version": new["version"], "by": writer, "run": run,
                                                 "utc": new["updated_utc"], "summary": summary}]
        body = json.dumps(new, indent=1, ensure_ascii=False, sort_keys=True).encode()
        tmp = path + ".tmp"
        policy.write_bytes(tmp, body)
        _require_write(policy, path)
        os.replace(tmp, path)
        policy.write_bytes(os.path.join(state_dir, "versions", f"seen.v{new['version']}.json"), body)
    return new


def put(rec, key, new):
    """Review item 6, merge rule: a fact is replaced only by an observation at least as new.
    An older observation never overwrites a newer one, whoever wrote it."""
    old = rec.get(key)
    if old is None or (old.get("observed_utc") or "") <= (new.get("observed_utc") or ""):
        rec[key] = new
        return True
    return False


def last_complete_counts(state):
    return {k: b["last_complete_count"]["value"] for k, b in state["boards"].items() if "last_complete_count" in b}


def apply_board(state, report, postings, kept, now, run, writer):
    """Fold one board's fetch into state (in place). Returns counts. `kept`: uid -> filter result."""
    key = report["key"]
    by = f"{writer}@{run}"
    src = report.get("raw_file") or report["url"]
    b = state["boards"].setdefault(key, {})
    b["last_attempt"] = fact(report["status"], report["url"], now, by)
    counts = {"board": key, "seen": report["seen"], "new": 0, "still_listed": 0, "gone": 0, "not_judged": 0}
    remembered = {u for u, p in state["postings"].items() if p["board"]["value"] == key}
    if not report["seen"]:
        counts["not_judged"] = len(remembered)  # absence from a board we did not see is not evidence
        return counts
    prev_complete = b.get("last_complete_fetch")
    b["last_complete_fetch"] = fact(report.get("raw_sha256"), src, now, by)
    b["last_complete_count"] = fact(len(postings), src, now, by)
    listed = set()
    for p in postings:
        u = p["uid"]
        listed.add(u)
        rec = state["postings"].get(u)
        if rec is None:
            rec = state["postings"][u] = {
                "board": fact(key, src, now, by),
                "first_seen": fact(now, src, now, by),
                # "new" is only a fact if this board was completely fetched before; otherwise unknown.
                "new_since_last_complete_fetch": fact(True if prev_complete else "unknown (no earlier complete fetch)",
                                                      f"absent from {prev_complete['source']}" if prev_complete else src,
                                                      now, by),
            }
            counts["new"] += 1
        else:
            rec["new_since_last_complete_fetch"] = fact(False, f"present in {rec['first_seen']['source']}", now, by)
            counts["still_listed"] += 1
        put(rec, "title", fact(p["title"], src, now, by))
        put(rec, "location_field", fact(p.get("location"), src, now, by))
        put(rec, "listed", fact(True, src, now, by))
        put(rec, "live", fact(True, f"listed in {src}", now, by))
        k = kept.get(u)
        put(rec, "kept_by_filter", fact(bool(k and k["decision"] == "keep"),
                                        f"FILTER.md v{k['filter_version']}" if k else "FILTER.md", now, by))
    for u in remembered - listed:
        rec = state["postings"][u]
        was = rec.get("listed", {}).get("value")
        if put(rec, "listed", fact(False, f"absent from complete fetch {src}", now, by)) and was is not False:
            counts["gone"] += 1
        put(rec, "live", fact(False, f"absent from complete fetch {src}", now, by))
    return counts


def apply_liveness(state, records, run, writer):
    """Per-job lookups override list presence; 'unknown' never overwrites a known value."""
    by = f"{writer}@{run}"
    for r in records:
        rec = state["postings"].get(r["uid"])
        if rec is None or r["status"] == "unknown":
            continue
        put(rec, "live", fact(r["status"] == "live", f"GET {r['url']} -> HTTP {r['http_status']}", r["checked_utc"], by))


def apply_claims(state, verified, run, writer):
    by = f"{writer}@{run}"
    for v in verified:
        rec = state["postings"].get(v["uid"])
        if rec is None:
            continue
        rec.setdefault("claims", {})
        for c in v["claims"]:
            rec["claims"][c["kind"]] = fact({"claim": c["value"], "quote": c.get("quote"), "label": c["label"],
                                             "check": c["check"]},
                                            f"claude reply {v['started_utc']} checked by {c['check']}",
                                            v["started_utc"], by)


def diff(old, new):
    """What changed between two state versions, per board."""
    out = {}
    keys = set(old["boards"]) | set(new["boards"])
    for key in sorted(keys):
        o = {u: p for u, p in old["postings"].items() if p["board"]["value"] == key}
        n = {u: p for u, p in new["postings"].items() if p["board"]["value"] == key}
        live = lambda d, u: d[u].get("live", {}).get("value")  # noqa: E731
        out[key] = {
            "added": sorted(set(n) - set(o)),
            "now_gone": sorted(u for u in set(o) & set(n) if live(o, u) is True and live(n, u) is False),
            "came_back": sorted(u for u in set(o) & set(n) if live(o, u) is False and live(n, u) is True),
            "unchanged_live": sorted(u for u in set(o) & set(n) if live(o, u) is True and live(n, u) is True),
        }
    return out


def append_notes(policy, path, notes):
    """Both watchers append here. Text from postings is stored only as the JSON string 'data';
    no code path reads a note back as an instruction, a URL to fetch, or a file to open."""
    with _Lock(path):
        _require_write(policy, path)
        with open(path, "a", encoding="utf-8") as f:
            for n in notes:
                assert set(n) <= {"utc", "writer", "run", "uid", "kind", "data", "source", "flags"}, n
                f.write(json.dumps(n, ensure_ascii=False) + "\n")
