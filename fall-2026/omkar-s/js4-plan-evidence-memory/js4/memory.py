"""The shared memory (the "notes file" both watchers write): versioned, compare-and-swap, append-only log.

    state/seen-postings.json     the current version  {"schema", "version", "parent_version", "written_by", ...,
                                                       "records": {key: record}}
    state/versions/vNNNN.json.gz an immutable copy of every accepted version (v0001, v0002, ...)
    state/writes.jsonl           one row per write ATTEMPT: accepted or rejected (append-only)
    state/proposals/<id>.json    a rejected (stale) write, preserved for review — never retried automatically

Rules (PLAN.md §4 S9, Ch. 12):
- A writer says which version it read (`base_version`). The compare (current version == base_version) and
  the replace happen INSIDE one lock, so two writers cannot both pass the compare.
- A stale write is REJECTED and kept as a proposal. It is not retried at the fresh version here.
  `reconcile()` may rebase a proposal only when none of its keys changed since its base version
  (checked against the saved versions); otherwise the proposal waits for a human (`resolve()`).
- The version check decides ORDER, not merit: an accepted write is not a true write. Truth of the facts
  inside a record is the evidence checks' job (js4.checks), and every fact carries its own source block.
- Version 0 means "no state file yet" (an API state, not a stored null).
"""
import copy
import datetime as dt
import errno
import gzip
import hashlib
import json
import os
import time

SCHEMA = "js4-seen-postings/1"


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def source_of(doc, fact):
    """The observation a fact came from (its provenance), or None."""
    return (doc.get("records") or {}).get((fact or {}).get("src"))


def _t(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def shown_status(doc, fact, now_utc, expire_hours=72):
    """PLAN §2 'expiration': a listed/live fact older than `expire_hours` at `now_utc` is shown as
    'last seen <date>', never as current. Returns (text, expired?). The stored fact is not changed."""
    v = (fact or {}).get("value")
    o = source_of(doc, fact) or {}
    obs = o.get("observed_utc")
    if v in ("listed", "live") and obs:
        age = (_t(now_utc) - _t(obs)).total_seconds() / 3600
        if age > expire_hours:
            return f"last seen {v} {obs} ({age:.0f} h before {now_utc}; older than {expire_hours} h, so not shown as current)", True
    return v, False


class StaleWrite(Exception):
    def __init__(self, base, current, proposal_id):
        super().__init__(f"stale write: read version {base}, current is {current}; kept as proposal {proposal_id}")
        self.base, self.current, self.proposal_id = base, current, proposal_id


class LockTimeout(Exception):
    pass


class Memory:
    def __init__(self, state_dir, lock_timeout=10.0):
        from . import store
        if store._inside(state_dir, store.BASE):  # inside this folder: only state/ is allowed (PLAN §1 Scope)
            store.check(os.path.join(state_dir, "seen-postings.json"))
        self.dir = state_dir
        self.path = os.path.join(state_dir, "seen-postings.json")
        self.versions = os.path.join(state_dir, "versions")
        self.log = os.path.join(state_dir, "writes.jsonl")
        self.proposals = os.path.join(state_dir, "proposals")
        self.lockpath = os.path.join(state_dir, ".lock")
        self.lock_timeout = lock_timeout

    # ---------- reading ----------
    def read(self):
        """-> (version, doc). A deep copy: changing it changes nothing on disk."""
        if not os.path.exists(self.path):
            return 0, {"schema": SCHEMA, "version": 0, "parent_version": None, "written_by": None,
                       "written_utc": None, "reason": "no state yet", "records": {}}
        with open(self.path, encoding="utf-8") as f:
            doc = json.load(f)
        if doc.get("schema") != SCHEMA or not isinstance(doc.get("version"), int):
            raise ValueError(f"{self.path}: not a {SCHEMA} file with an integer version")
        return doc["version"], copy.deepcopy(doc)

    def read_version(self, n):
        if n == 0:
            return {"version": 0, "records": {}}
        with gzip.open(os.path.join(self.versions, f"v{n:04d}.json.gz"), "rt", encoding="utf-8") as f:
            return json.load(f)

    # ---------- the lock ----------
    def _acquire(self):
        os.makedirs(self.dir, exist_ok=True)
        t0 = time.monotonic()
        while True:
            try:
                fd = os.open(self.lockpath, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {utcnow()}".encode())
                os.close(fd)
                return
            except OSError as e:
                if e.errno != errno.EEXIST:
                    raise
                if time.monotonic() - t0 > self.lock_timeout:
                    raise LockTimeout(f"{self.lockpath} held for > {self.lock_timeout}s; not breaking it automatically")
                time.sleep(0.02)

    def _release(self):
        try:
            os.remove(self.lockpath)
        except FileNotFoundError:
            pass

    # ---------- writing ----------
    def _append_log(self, row):
        with open(self.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    def _atomic_write(self, path, doc, compact=False):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.tmp-{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            if compact:  # one record per line: readable with grep, diffable, a third of the size
                f.write("{\n")
                head = {k: v for k, v in doc.items() if k != "records"}
                for k in sorted(head):
                    f.write(f" {json.dumps(k)}: {json.dumps(head[k], ensure_ascii=False, sort_keys=True)},\n")
                f.write(' "records": {\n')
                ks = sorted(doc["records"])
                for n, k in enumerate(ks):
                    f.write(f"  {json.dumps(k)}: {json.dumps(doc['records'][k], ensure_ascii=False, sort_keys=True)}"
                            f"{',' if n < len(ks) - 1 else ''}\n")
                f.write(" }\n}\n")
            else:
                json.dump(doc, f, indent=1, ensure_ascii=False, sort_keys=True)
                f.write("\n")
        os.replace(tmp, path)

    def _write_version(self, n, doc):
        os.makedirs(self.versions, exist_ok=True)
        path = os.path.join(self.versions, f"v{n:04d}.json.gz")
        if os.path.exists(path):  # versions are immutable: a second v{n} would be a lost write
            raise FileExistsError(f"{path} already exists; refusing to overwrite a saved version")
        data = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True).encode("utf-8")
        tmp = f"{path}.tmp-{os.getpid()}"
        with open(tmp, "wb") as f:
            f.write(gzip.compress(data, mtime=0))
        os.replace(tmp, path)

    def commit(self, writer, base_version, upserts, reason, run=None, _hook_inside_lock=None):
        """Write `upserts` ({key: record}) as version base_version+1, or reject a stale write.

        Returns {"result": "accepted", "version": n}. Raises StaleWrite (after saving the proposal)."""
        self._acquire()
        try:
            if _hook_inside_lock:  # tests only: proves the compare is inside the lock
                _hook_inside_lock()
            current, doc = self.read()
            keys = sorted(upserts)
            attempt = {"utc": utcnow(), "writer": writer, "run": run, "base_version": base_version,
                       "current_version": current, "keys": len(keys), "reason": reason,
                       "keys_sha256": hashlib.sha256("\n".join(keys).encode()).hexdigest()[:16]}
            if current != base_version:
                pid = f"p-{utcnow().replace(':', '')}-{writer}-b{base_version}-{os.getpid()}"
                os.makedirs(self.proposals, exist_ok=True)
                self._atomic_write(os.path.join(self.proposals, pid + ".json"),
                                   {"id": pid, "status": "pending", "writer": writer, "run": run,
                                    "base_version": base_version, "rejected_at_version": current,
                                    "reason": reason, "rejected_utc": attempt["utc"], "upserts": upserts,
                                    "history": [{"utc": attempt["utc"], "status": "pending",
                                                 "why": f"stale: read v{base_version}, current v{current}"}]})
                self._append_log(dict(attempt, result="rejected_stale", proposal=pid))
                raise StaleWrite(base_version, current, pid)
            new = current + 1
            for k, rec in upserts.items():
                old = doc["records"].get(k)
                rec = copy.deepcopy(rec)
                rec["rev"] = (old or {}).get("rev", 0) + 1
                rec["written_by"] = writer
                rec["written_in_version"] = new
                doc["records"][k] = rec
            doc.update(version=new, parent_version=current, written_by=writer, written_utc=attempt["utc"],
                       reason=reason, run=run, schema=SCHEMA)
            self._write_version(new, doc)
            self._atomic_write(self.path, doc, compact=True)
            self._append_log(dict(attempt, result="accepted", new_version=new))
            return {"result": "accepted", "version": new}
        finally:
            self._release()

    # ---------- stale proposals ----------
    def load_proposal(self, pid):
        with open(os.path.join(self.proposals, pid + ".json"), encoding="utf-8") as f:
            return json.load(f)

    def pending(self):
        if not os.path.isdir(self.proposals):
            return []
        out = [self.load_proposal(f[:-5]) for f in sorted(os.listdir(self.proposals)) if f.endswith(".json")]
        return [p for p in out if p["status"] in ("pending", "needs_review")]

    def changed_keys_since(self, base, current):
        """Keys whose record changed between version `base` and `current` (from the saved versions)."""
        changed = set()
        prev = self.read_version(base)["records"]
        for n in range(base + 1, current + 1):
            nxt = self.read_version(n)["records"]
            for k in set(prev) | set(nxt):
                if prev.get(k) != nxt.get(k):
                    changed.add(k)
            prev = nxt
        return changed

    def _set_status(self, prop, status, why):
        prop["status"] = status
        prop["history"].append({"utc": utcnow(), "status": status, "why": why})
        self._atomic_write(os.path.join(self.proposals, prop["id"] + ".json"), prop)

    def reconcile(self, pid, coordinator="coordinator"):
        """The one rebase rule decided in advance (PLAN.md §5): a stale proposal is re-applied at the current
        version ONLY if none of its keys changed after its base version. Overlap -> needs_review (a human).
        Returns the outcome dict. This is a NEW write with a new base, logged with the proposal id."""
        prop = self.load_proposal(pid)
        if prop["status"] not in ("pending",):
            return {"result": "skipped", "status": prop["status"]}
        current, _ = self.read()
        overlap = sorted(self.changed_keys_since(prop["base_version"], current) & set(prop["upserts"]))
        if overlap:
            self._set_status(prop, "needs_review",
                             f"{len(overlap)} key(s) changed since v{prop['base_version']}: {overlap[:5]}")
            return {"result": "needs_review", "overlap": overlap}
        try:
            out = self.commit(coordinator, current, prop["upserts"],
                              f"rebase of {pid}: 0 of {len(prop['upserts'])} keys changed between "
                              f"v{prop['base_version']} and v{current}", run=prop.get("run"))
        except StaleWrite as e:  # someone wrote between our read and our commit: leave it pending
            self._set_status(prop, "pending", f"rebase raced with another write ({e}); still pending")
            return {"result": "still_pending"}
        self._set_status(prop, "rebased", f"applied as v{out['version']} (keys disjoint)")
        return {"result": "rebased", "version": out["version"]}

    def resolve(self, pid, decision, who, why):
        """A human decision on a needs_review proposal. decision: 'accept' | 'reject'. A reason is required."""
        if not why or not why.strip():
            raise ValueError("a reason is required to resolve a proposal")
        prop = self.load_proposal(pid)
        if prop["status"] != "needs_review":
            raise ValueError(f"{pid} is {prop['status']}, not needs_review")
        if decision == "reject":
            self._set_status(prop, "rejected", f"rejected by {who}: {why}")
            return {"result": "rejected"}
        if decision != "accept":
            raise ValueError("decision must be accept or reject")
        current, _ = self.read()
        out = self.commit(f"human:{who}", current, prop["upserts"], f"accepted {pid} by {who}: {why}",
                          run=prop.get("run"))
        self._set_status(prop, "accepted", f"accepted by {who} as v{out['version']}: {why}")
        return {"result": "accepted", "version": out["version"]}


# ---------------- command line ----------------
def _status_counts(doc):
    import collections
    c = collections.Counter()
    for r in doc["records"].values():
        if r.get("kind") == "posting":
            c[((r.get("facts") or {}).get("status") or {}).get("value")] += 1
    return dict(sorted(c.items()))


def diff_versions(m, a, b):
    """Two versions of the memory -> per board: new keys, removed keys, status changes (with provenance)."""
    import collections
    A, B = m.read_version(a)["records"], m.read_version(b)["records"]
    per = collections.defaultdict(lambda: collections.Counter())
    changes = []
    for k in sorted(set(A) | set(B)):
        ra, rb = A.get(k), B.get(k)
        if (rb or ra).get("kind") != "posting":
            continue
        board = (rb or ra)["board"]
        sa = ((ra or {}).get("facts") or {}).get("status", {}).get("value")
        sb = ((rb or {}).get("facts") or {}).get("status", {}).get("value")
        if ra is None:
            per[board]["added"] += 1
        elif sa != sb:
            per[board][f"{sa} -> {sb}"] += 1
            changes.append((k, sa, sb, (rb["facts"]["status"]), (ra["facts"]["status"])))
        else:
            per[board]["unchanged status"] += 1
    return per, changes, B


def main(argv=None):
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="Inspect the shared memory (read-only, except resolve/reconcile).")
    ap.add_argument("cmd", choices=["show", "log", "record", "diff", "proposals", "reconcile", "resolve"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--state", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state"))
    ap.add_argument("--who")
    ap.add_argument("--why")
    ap.add_argument("--at", help="record: show the status as a report at this UTC time would (72 h expiry)")
    a = ap.parse_args(argv)
    m = Memory(a.state)
    if a.cmd == "show":
        v, doc = m.read()
        print(f"version {v} (parent {doc.get('parent_version')}), written {doc.get('written_utc')} by {doc.get('written_by')}")
        print(f"  {len(doc['records'])} records; posting status counts: {_status_counts(doc)}")
        for n in range(1, v + 1):
            d = m.read_version(n)
            print(f"  v{n}: by {d.get('written_by'):<18} {d.get('written_utc')}  parent v{d.get('parent_version')}  "
                  f"{_status_counts(d)}  ({d.get('reason')})")
    elif a.cmd == "log":
        with open(m.log, encoding="utf-8") as f:
            for l in f:
                r = json.loads(l)
                print(f"{r['utc']}  {r['writer']:<18} read v{r['base_version']} current v{r['current_version']}  "
                      f"{r['result']:<15} {r.get('new_version') or r.get('proposal')}")
    elif a.cmd == "record":
        v, doc = m.read() if len(a.args) < 2 else (int(a.args[1]), m.read_version(int(a.args[1])))
        r = doc["records"].get(a.args[0])
        if r is None:
            print("no such record")
            return 1
        print(f"{a.args[0]} in v{v} (rev {r.get('rev')}, written by {r.get('written_by')} in v{r.get('written_in_version')})")
        for name, f in sorted((r.get("facts") or {}).items()):
            group = f.items() if name in ("claims", "proposed_claims") else [(None, f)]
            for sub, x in group:
                o = source_of(doc, x) or {}
                label = f"{name}.{sub}" if sub else name
                val = json.dumps(x.get("value"), ensure_ascii=False)[:90]
                print(f"  {label:<26} {val:<60} <- {o.get('obs_kind')} {o.get('http_status') or ''} "
                      f"observed {o.get('observed_utc')} ingested {o.get('ingested_utc')}"
                      f"{' SEEDED' if o.get('seeded') else ''} [{x.get('src')}]")
                if x.get("verdict"):
                    print(f"  {'':<26} verdict: {x['verdict']['result']} ({x['verdict']['check']}, checks "
                          f"{x['verdict'].get('checks_version') or 'not recorded'})")
        at = a.at or utcnow()
        shown, _ = shown_status(doc, (r.get("facts") or {}).get("status"), at)
        print(f"  as a report at {at} shows it: {shown}")
    elif a.cmd == "diff":
        va, vb = int(a.args[0]), int(a.args[1])
        per, changes, B = diff_versions(m, va, vb)
        print(f"diff v{va} -> v{vb}")
        for board in sorted(per):
            print(f"  {board:<24} " + ", ".join(f"{k}: {n}" for k, n in sorted(per[board].items())))
        print(f"  {len(changes)} status changes; first 10:")
        for k, sa, sb, fb, fa in changes[:10]:
            ob = source_of({"records": B}, fb) or {}
            print(f"    {k}: {sa} -> {sb}  (now from {ob.get('obs_kind')} HTTP {ob.get('http_status')} at {ob.get('observed_utc')})")
    elif a.cmd == "proposals":
        for f in sorted(os.listdir(m.proposals)) if os.path.isdir(m.proposals) else []:
            p = m.load_proposal(f[:-5])
            print(f"{p['id']}  {p['status']:<13} writer {p['writer']} read v{p['base_version']} rejected at "
                  f"v{p['rejected_at_version']}  {len(p['upserts'])} keys  history: "
                  + " / ".join(f"{h['status']}: {h['why'][:60]}" for h in p["history"]))
    elif a.cmd == "reconcile":
        print(m.reconcile(a.args[0]))
    elif a.cmd == "resolve":
        if not a.who or not a.why:
            ap.error("resolve needs --who and --why")
        print(m.resolve(a.args[0], a.args[1], a.who, a.why))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
