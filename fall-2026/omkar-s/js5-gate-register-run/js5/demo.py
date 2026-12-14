"""Show every gate outcome APPROVAL.md asks for, on REAL day-5 data, in a THROWAWAY COPY.

    python3 -m js5.demo            # one live fetch of the 5 postings, then everything replays those bytes
    python3 -m js5.demo --offline  # replay the bytes saved in evidence/outputs/demo-fetch/ (no network)

What is real and what is not:
  REAL        the day-5 run's records and board bytes; the per-posting responses fetched once at the start
  CONSTRUCTED the approver ("Demo Approver (CONSTRUCTED)", set in the copy's config/gate.json; the real
              config's only approver is Omkar and is never used here); every decision, which this script
              records itself; the employer's edit to one posting; the hand edit; the smaller attention budget
Nothing is written to the real proposals/, approvals/ or approved/.
"""
import argparse
import copy
import gzip
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from js3.js2 import ats, transport
from js4 import collect

from . import gate as G, proposal as P, store

DAY5 = "runs/2026-12-12T09-57-52Z-day5-live"
FETCH = os.path.join(store.BASE, "evidence", "outputs", "demo-fetch")
DEMO = "Demo Approver (CONSTRUCTED)"
EDIT_KEY = "greenhouse:toast:8386144"
EDIT = "<p>Compensation: $131,000 - $160,000 per year.</p>"  # CONSTRUCTED employer edit


class R:
    def __init__(self, status, body):
        self.status, self.body, self.error_kind = status, body, None


def urls(prop):
    out = []
    for it in prop["items"]:
        a, slug, pid = it["key"].split(":", 2)
        out.append(collect.lookup_url(a, slug, pid) if a in ("greenhouse", "lever") else ats.board_url(a, slug))
    return sorted(set(out))


def fetch_once(prop, offline):
    """REAL bytes for every recheck URL: fetched now (and saved), or read back from the saved copy."""
    cache = {}
    if offline:
        with open(os.path.join(FETCH, "index.json"), encoding="utf-8") as f:
            idx = json.load(f)
        for u, meta in idx["urls"].items():
            cache[u] = (meta["status"], gzip.decompress(Path(os.path.join(FETCH, meta["file"])).read_bytes()))
        return cache, idx["fetched_utc"]
    fetched = P.utcnow()
    os.makedirs(FETCH, exist_ok=False)
    idx = {"fetched_utc": fetched, "urls": {}}
    for i, u in enumerate(urls(prop)):
        r = transport.get(u, 30, 10_000_000)
        cache[u] = (r.status, r.body)
        name = f"{i:02d}.json.gz"
        with gzip.open(os.path.join(FETCH, name), "wb") as f:
            f.write(r.body or b"")
        idx["urls"][u] = {"status": r.status, "file": name}
    with open(os.path.join(FETCH, "index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, indent=1)
    return cache, fetched


def replay(cache, edit=False):
    def get(url, timeout, max_bytes):
        st, body = cache[url]
        if edit and f"/jobs/{EDIT_KEY.rsplit(':', 1)[1]}?" in url:
            j = json.loads(body)
            j["content"] = j["content"] + EDIT  # CONSTRUCTED: the employer edits ONE posting
            body = json.dumps(j).encode()
        return R(st, body)
    return get


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m js5.demo")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    tmp = tempfile.mkdtemp(prefix="js5-demo-")
    out = []

    def say(s=""):
        out.append(s)
        print(s)

    def show(res):
        say(f"  -> {res['verdict']}  ({res['fp16']})")
        for f in res["fired"]:
            say(f"     [{f['verdict']}] {f['rule']}: {f['why']}")

    try:
        shutil.copytree(os.path.join(store.BASE, "config"), os.path.join(tmp, "config"))
        shutil.copytree(os.path.join(store.BASE, DAY5), os.path.join(tmp, DAY5))
        cfgp = os.path.join(tmp, "config", "gate.json")
        cfg = json.loads(Path(cfgp).read_text())
        cfg["approvers"] = [DEMO]
        Path(cfgp).write_text(json.dumps(cfg))
        os.makedirs(os.path.join(tmp, "proposals"))
        now = P.utcnow()
        p1 = P.build(os.path.join(tmp, DAY5), now=now, base=tmp)
        f1 = store.write_json("proposals/p1.json", p1, tmp)
        cache, fetched = fetch_once(p1, a.offline)
        get = replay(cache)
        say(f"# js5.demo, {now}. A throwaway copy of the REAL day-5 run; approver and decisions CONSTRUCTED.")
        say(f"# Recheck bytes: REAL, fetched {fetched} ({'replayed from evidence/outputs/demo-fetch/' if a.offline else 'saved to evidence/outputs/demo-fetch/'}).")
        say(f"\n## 1. P1 = the day-5 proposal: {p1['fingerprint'][:16]} ({len(p1['items'])} items, expires {p1['expires_utc']})")
        show(G.check(f1, live=True, base=tmp, get=get))

        def decide(path, d, who=DEMO, reason="demo"):
            prop = json.loads(Path(path).read_text())
            return G.record_decision(path, d, who, reason, P.fingerprint(prop)[:8], tty=True, base=tmp)

        say(f"\n## 2. A yes from the approver ({DEMO}) on P1, then the gate")
        decide(f1, "approve", reason="demo: read all 5")
        show(G.check(f1, live=True, base=tmp, get=get))

        say(f"\n## 3. ONE posting changes ({EDIT_KEY}: the employer adds a pay line; CONSTRUCTED edit to REAL bytes)")
        d5b = DAY5 + "-employer-edit"
        shutil.copytree(os.path.join(tmp, DAY5), os.path.join(tmp, d5b))
        rawp = os.path.join(tmp, d5b, "G", "raw", "greenhouse-toast.json.gz")
        data = json.loads(gzip.decompress(Path(rawp).read_bytes()))
        for j in data["jobs"]:
            if str(j["id"]) == EDIT_KEY.rsplit(":", 1)[1]:
                j["content"] += EDIT
        with gzip.open(rawp, "wb") as f:
            f.write(json.dumps(data).encode())
        res_path = os.path.join(tmp, d5b, "G", "result.json")
        res = json.loads(Path(res_path).read_text())
        for b in res["boards"]:
            b["raw_path"] = b["raw_path"].replace(DAY5, d5b)
        Path(res_path).write_text(json.dumps(res))
        p2 = P.build(os.path.join(tmp, d5b), now=now, base=tmp)
        f2 = store.write_json("proposals/p2.json", p2, tmp)
        changed = [x["key"] for x, y in zip(p1["items"], p2["items"]) if x["content_sha256"] != y["content_sha256"]]
        say(f"  P2 (the next run sees the edit) = {p2['fingerprint'][:16]}; P1 was {p1['fingerprint'][:16]}; items whose content hash changed: {changed}")
        say("  P2 at the gate (the yes on P1 is still on file):")
        show(G.check(f2, live=True, base=tmp, get=replay(cache, edit=True)))
        say("  P1 at release time, when the employer's endpoint already serves the edited posting:")
        show(G.check(f1, live=True, base=tmp, get=replay(cache, edit=True)))

        say("\n## 4. A hand edit: P1's file with one title changed and the fingerprint recomputed to match")
        p1h = copy.deepcopy(p1)
        p1h["items"][0]["title"] = "Staff Engineer (edited by hand)"
        p1h["fingerprint"] = P.fingerprint(p1h)
        fh = store.write_json("proposals/p1-hand-edited.json", p1h, tmp)
        decide(fh, "approve", reason="demo: approving the edited file")
        show(G.check(fh, live=True, base=tmp, get=get))

        say("\n## 5. Refuse, defer, escalate on P1, and a yes from someone who is not an approver")
        for d, who in (("refuse", DEMO), ("defer", DEMO), ("escalate", DEMO), ("approve", "Claude Code"), ("approve", "")):
            decide(f1, d, who=who, reason=f"demo: {d}")
            say(f"  latest decision: {d} by {who!r}")
            show(G.check(f1, live=True, base=tmp, get=get))

        say("\n## 6. Expiry: the same P1, with a fresh yes, checked one second after it expires")
        decide(f1, "approve", reason="demo: approve again")
        show(G.check(f1, live=True, base=tmp, get=get,
                     now=P.fmt_utc(P.parse_utc(p1["expires_utc"]) + P.dt.timedelta(seconds=1))))

        say("\n## 7. Attention budget: the copy's budget set to 3 (CONSTRUCTED; the real one is 8)")
        cfg["attention_budget"] = 3
        Path(cfgp).write_text(json.dumps(cfg))
        p3 = P.build(os.path.join(tmp, DAY5), now=now, base=tmp)
        f3 = store.write_json("proposals/p3.json", p3, tmp)
        say(f"  P3 = {p3['fingerprint'][:16]}: {len(p3['items'])} items, waiting outside the yes: {p3['waiting']}")
        decide(f3, "approve", reason="demo: read 3")
        r3, path = G.release(f3, base=tmp, get=get)
        show(r3)
        say(f"  released {os.path.basename(path) if path else 'nothing'}; its last line:")
        if path:
            say("    " + Path(path).read_text().strip().splitlines()[-1][:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


if __name__ == "__main__":
    main()
