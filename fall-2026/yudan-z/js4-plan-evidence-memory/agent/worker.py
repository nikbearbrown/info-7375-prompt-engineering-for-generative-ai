"""One watcher (PLAN S1-S5 for its own boards).

python -m agent.worker --worker A --run <run-id> --mode live|replay [--first-run]

Writes runs/<run>/worker-<W>.json (what S6-S10 need) and runs/<run>/trace-<W>.jsonl, and adds its board
summaries to the shared notes file runs/state/notes.json (keyed by run, worker, board).
"""
import argparse
import datetime
import json
import os
import sys
import time

from agent import ats
from agent.checks import ids_in_raw, sha256
from agent.policy import Policy, Refused
from agent.rule import plain
from agent.store import StaleWrite, VersionedStore
from agent.tools import http_get

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "runs", "state")


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Worker:
    def __init__(self, name, run, mode, first_run, fetcher=http_get, sleep=time.sleep):
        self.name, self.run, self.mode, self.first_run = name, run, mode, first_run
        self.fetcher, self.sleep = fetcher, sleep
        self.dir = os.path.join(ROOT, "runs", run)
        os.makedirs(self.dir, exist_ok=True)
        self.trace_path = os.path.join(self.dir, f"trace-{name}.jsonl")
        self.budget = json.load(open(os.path.join(ROOT, "config", "budget.json")))
        hosts = json.load(open(os.path.join(ROOT, "config", "allowlist.json")))["hosts"]
        self.policy = Policy(ROOT, hosts)
        self.requests = 0
        self.t0 = time.monotonic()

    def log(self, **e):
        e = {"t": round(time.monotonic() - self.t0, 3), "worker": self.name, **e}
        with open(self.trace_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")

    # ------------------------------------------------------------ S2
    def fetch(self, url):
        """PLAN §4: refuse off-list; one retry for timeout/5xx after 5 s, for 429 after Retry-After; none for 4xx.
        Each worker may use at most half of the run's request budget for listings."""
        self.policy.check_fetch(url)
        limit = self.budget["max_requests"] // 2
        for attempt in (1, 2):
            if self.requests >= limit:
                self.log(step="S2", event="budget-exhausted", url=url)
                return None, "budget"
            self.requests += 1
            try:
                status, body = self.fetcher(url, 30)
            except OSError as e:
                status, body = None, str(e).encode()
            self.log(step="S2", event="fetch", url=url, status=status, bytes=len(body or b""), retry=attempt == 2)
            if status == 200:
                return body, 200
            if status is not None and 400 <= status < 500 and status != 429:
                return None, status
            if attempt == 1:
                wait = 5  # PLAN §8 reopened: http_get returns no headers, so Retry-After cannot be honoured
                if time.monotonic() - self.t0 + wait > self.budget["max_seconds"]:
                    return None, status
                self.sleep(wait)
        return None, status

    def get_raw(self, system, board):
        url = ats.url(system, board)
        if self.mode == "replay":
            man = json.load(open(os.path.join(ROOT, "runs", "replay-source", "manifest.json")))
            entry = [b for b in man["boards"] if b["system"] == system and b["board"] == board][0]
            raw = open(os.path.join(ROOT, "runs", "replay-source", f"{system}-{board}.json"), "rb").read()
            edge_ok = entry["bytes_match"] and len(raw) == entry["js2_trace_bytes"]
            self.log(step="S2", event="replay-load", url=url, bytes=len(raw), sha256_now=sha256(raw),
                     js2_trace_bytes=entry["js2_trace_bytes"], edge_S2_S3=edge_ok)
            return (raw if edge_ok else None), url, man["fetched_at"], ("ok" if edge_ok else "edge-failed")
        body, status = self.fetch(url)
        fetched_at = now_utc()
        if body is None:
            return None, url, fetched_at, f"failed:{status}"
        ev = os.path.join(self.dir, "evidence", f"{system}-{board}.json")
        os.makedirs(os.path.dirname(ev), exist_ok=True)
        with open(ev, "xb") as fh:
            fh.write(body)
        saved = open(ev, "rb").read()
        edge_ok = len(body) > 0 and sha256(saved) == sha256(body)
        self.log(step="S2", event="saved", url=url, bytes=len(body), sha256=sha256(body), edge_S2_S3=edge_ok)
        return (body if edge_ok else None), url, fetched_at, ("ok" if edge_ok else "edge-failed")

    # ------------------------------------------------------------ S3, S4
    def board(self, system, board, memory):
        raw, url, fetched_at, status = self.get_raw(system, board)
        key_prefix = f"{system}/{board}/"
        remembered = {k: v for k, v in memory.items() if k.startswith(key_prefix)}
        out = {"system": system, "board": board, "url": url, "fetched_at": fetched_at,
               "kind": "replayed" if self.mode == "replay" else "live", "status": status, "refreshed": False,
               "remembered": len(remembered)}
        if raw is None:
            out["reason"] = status
            return out, {}
        try:
            parsed = ats.parse(system, raw)
        except ats.BadShape as e:
            out.update(status="parse-failed", reason=str(e))
            return out, {}
        ids = [str(p["id"]) for p in parsed]
        raw_ids, total = ids_in_raw(system, raw)
        edge = {"ids_unique": len(set(ids)) == len(ids), "count_equals_raw_recount": len(ids) == len(raw_ids),
                "titles_nonempty": all(p.get("title") for p in parsed),
                "greenhouse_meta_total": (total == len(ids)) if total is not None else "not-available"}
        out["edge_S3_S4"] = edge
        self.log(step="S3", board=f"{system}/{board}", parsed=len(ids), raw_recount=len(raw_ids), meta_total=total, **edge)
        if not all(v is True or v == "not-available" for v in edge.values()):
            out.update(status="edge-failed", reason=edge)
            return out, {}
        today = {key_prefix + str(p["id"]): {
            "board": f"{system}/{board}", "id": str(p["id"]), "title": p["title"],
            "location": (p.get("location") or {}).get("name", ""), "url": p.get("absolute_url", ""),
            "text": plain(p.get("content", ""))} for p in parsed}
        if not today and remembered:  # PLAN v2 #1: an empty listing never turns memory into "gone"
            out.update(status="listing-empty-suspicious", reason=f"0 listed, {len(remembered)} remembered")
            self.log(step="S4", board=f"{system}/{board}", event="listing-empty-suspicious")
            return out, {}
        new = sorted(set(today) - set(remembered))
        gone = sorted(set(remembered) - set(today))
        still = sorted(set(today) & set(remembered))
        sig = lambda e: (e["title"].strip().lower(), e["location"].strip().lower())  # noqa: E731
        gone_sigs = {sig(remembered[k]): k for k in gone}
        reposted = [{"new": k, "gone": gone_sigs[sig(today[k])]} for k in new if sig(today[k]) in gone_sigs]
        out.update(refreshed=True, listed=len(today), new=new, gone=gone, still=still, possibly_reposted=reposted)
        self.log(step="S4", board=f"{system}/{board}", new=len(new), gone=len(gone), still=len(still),
                 possibly_reposted=len(reposted))
        return out, today

    # ------------------------------------------------------------ S5
    def notes(self, boards):
        store = VersionedStore(os.path.join(STATE, "notes.json"), "notes")

        def change(data):
            data = dict(data)
            for b in boards:
                k = f"{self.run}|{self.name}|{b['system']}/{b['board']}"
                data[k] = {"run": self.run, "worker": self.name, "board": f"{b['system']}/{b['board']}",
                           "kind": b["kind"], "fetched_at": b["fetched_at"], "status": b["status"],
                           "refreshed": b["refreshed"], "listed": b.get("listed"), "new": len(b.get("new", [])),
                           "gone": len(b.get("gone", [])), "still": len(b.get("still", [])),
                           "new_titles_sample": b.get("new_titles_sample", [])}
            return data
        if self.first_run and not os.path.exists(store.path):
            try:
                store.write({}, 0, f"{self.name}:create")
            except StaleWrite:
                pass  # the other worker created it first
        try:
            v = store.update(self.name, change, retries=1)
            self.log(step="S5", event="notes-written", version=v, store_log=store.log)
            return v
        except StaleWrite as e:
            self.log(step="S5", event="notes-stopped", reason=str(e), store_log=store.log)
            return None

    def go(self):
        boards = json.load(open(os.path.join(ROOT, "config", "workers.json")))[self.name]
        mem_store = VersionedStore(os.path.join(STATE, "memory.json"), "memory")
        version, memory = mem_store.read(first_run=self.first_run)
        self.log(step="S1", memory_version=version, remembered=len(memory))
        results, postings = [], {}
        for system, board in boards:
            try:
                out, today = self.board(system, board, memory)
            except Refused as e:
                out, today = {"system": system, "board": board, "status": "refused", "reason": str(e),
                              "refreshed": False}, {}
            out["new_titles_sample"] = [today[k]["title"] for k in out.get("new", [])[:5]]
            results.append(out)
            postings.update(today)
        notes_version = self.notes(results)
        doc = {"run": self.run, "worker": self.name, "mode": self.mode, "memory_base_version": version,
               "requests": self.requests, "notes_version": notes_version, "boards": results, "postings": postings}
        with open(os.path.join(self.dir, f"worker-{self.name}.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False)
        for b in results:
            print(f"[{self.name}] {b['system']}/{b['board']}: {b['status']}"
                  + (f"  listed {b['listed']}, new {len(b['new'])}, still {len(b['still'])}, gone {len(b['gone'])}"
                     if b.get("refreshed") else f"  (not refreshed: {b.get('reason')})"))
        return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--worker", required=True, choices=["A", "B"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--mode", required=True, choices=["live", "replay"])
    ap.add_argument("--first-run", action="store_true")
    a = ap.parse_args(argv)
    return Worker(a.worker, a.run, a.mode, a.first_run).go()


if __name__ == "__main__":
    sys.exit(main())
