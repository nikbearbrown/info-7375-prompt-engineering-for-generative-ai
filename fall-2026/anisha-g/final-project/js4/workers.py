"""S3: two workers, one notes file (PLAN §6, v1.1 §10.5, §10.10).

Worker A collects the Greenhouse boards, worker B the Lever board. They are two separate OS processes. Each collects
first, then reads the notes file, waits on a shared barrier, then writes its note (so the race is deterministic, not
luck). The board split is the board budget: A + B = 5 boards.

  python3 -m js4.workers --run day2                      # live: both workers fetch, real writer -> state/notes.json
  python3 -m js4.workers --run day2 --offline            # reuse data/day2/ responses (no network), real writer
  python3 -m js4.workers --run day2 --offline --unsafe-naive-write --notes state/premortem/notes_naive.json
"""
import argparse, gzip, json, multiprocessing as mp, sys
from pathlib import Path
from js4.policy import Policy
from js4.collect import collect, parse_board
from js4 import notes as notes_mod
from js4.memory import now

ROOT = Path(__file__).resolve().parent.parent


def split_boards(boards):
    return [b for b in boards if b["ats"] == "greenhouse"], [b for b in boards if b["ats"] == "lever"]


def _offline_collect(boards, run_dir):
    """Re-parse saved raw responses (data/<run>/raw/<ats>_<slug>.json) without the network."""
    postings, summary = [], {}
    for b in boards:
        key = f"{b['ats']}:{b['slug']}"; raw = run_dir / "raw" / f"{b['ats']}_{b['slug']}.json"
        if not raw.exists(): summary[key] = {"status": "failed", "n": None, "error": "no saved response"}; continue
        ps = parse_board(b["ats"], b["slug"], raw.read_bytes()); postings += ps
        summary[key] = {"status": "ok", "n": len(ps), "error": "", "offline_from": str(raw.relative_to(ROOT))}
    return postings, summary


def worker(name, boards, run, offline, notes_path, naive, barrier, events_q):
    pol = Policy(ROOT); run_dir = ROOT / "data" / run; run_dir.mkdir(parents=True, exist_ok=True)
    started = now()
    if offline:
        postings, summary = _offline_collect(boards, run_dir)
    else:
        from js4.fetch import make_fetch
        base = make_fetch(pol)
        def fetch_and_save(url, timeout):                    # save each raw board response for later offline replays
            r = base(url, timeout)
            b = next(x for x in boards if f"/{x['slug']}" in url)
            if r.status == 200:
                p = pol.check_write(run_dir / "raw" / f"{b['ats']}_{b['slug']}.json"); p.parent.mkdir(exist_ok=True); p.write_bytes(r.body)
            return r
        postings, summary = collect(boards, fetch_and_save)
        with gzip.open(pol.check_write(run_dir / f"corpus_{name}.jsonl.gz"), "wt", encoding="utf-8") as f:
            for p in postings: f.write(json.dumps(p, ensure_ascii=False) + "\n")
        pol.check_write(run_dir / f"summary_{name}.json").write_text(json.dumps({"worker": name, "started": started, "finished": now(), "boards": summary}, indent=1))
    excerpt = postings[0]["text"][:200] if postings else None
    note = {"worker": name, "board_results": {k: {"status": v["status"], "n": v["n"]} for k, v in summary.items()},
            "note": f"worker {name}: {sum(v['n'] or 0 for v in summary.values())} postings from {len(summary)} board(s)",
            "excerpt_of_first_posting": excerpt}
    events = []
    target = ROOT / notes_path
    pol.check_write(target)
    (notes_mod.naive_append if naive else notes_mod.append)(target, note, barrier=barrier, events=events)
    for e in events: events_q.put(e)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--offline", action="store_true")
    ap.add_argument("--unsafe-naive-write", action="store_true"); ap.add_argument("--notes", default="state/notes.json")
    ap.add_argument("--tag", default="", help="suffix for the events log, so replays never overwrite a live run's log")
    a = ap.parse_args(argv)
    boards = json.loads((ROOT / "boards.json").read_text())["boards"]
    budget = json.loads((ROOT / "budgets.json").read_text())["board_list_requests_per_run"]
    A, B = split_boards(boards)
    assert len(A) + len(B) <= budget, "board split exceeds the board budget"
    ctx = mp.get_context("spawn"); bar = ctx.Barrier(2); q = ctx.Queue()
    ps = [ctx.Process(target=worker, args=(n, bs, a.run, a.offline, a.notes, a.unsafe_naive_write, bar, q)) for n, bs in (("A", A), ("B", B))]
    [p.start() for p in ps]; [p.join() for p in ps]
    events = []
    while not q.empty(): events.append(q.get())
    events.sort(key=lambda e: (e["at"], e.get("worker", "")))
    out = Policy(ROOT).check_write(ROOT / "logs" / f"workers_{a.run}{'_naive' if a.unsafe_naive_write else ''}{'_' + a.tag if a.tag else ''}_events.json")
    out.parent.mkdir(parents=True, exist_ok=True)   # FINAL: a fresh clone has no logs/ (bug 2026-12-21)
    out.write_text(json.dumps(events, indent=1))
    for e in events: print(json.dumps(e))
    try:
        notes = json.loads((ROOT / a.notes).read_text())
        kept = (notes.get("data") or notes).get("notes", [])
        print(f"notes file {a.notes}: version {notes.get('version', 'none (naive file has no version)')}, notes kept: {[n['worker'] for n in kept]}")
    except ValueError as e:                                          # added after the premortem run: the naive file was corrupted
        print(f"notes file {a.notes} is NOT valid JSON: {e}")
    return 0 if all(p.exitcode == 0 for p in ps) else 1


if __name__ == "__main__": sys.exit(main())
