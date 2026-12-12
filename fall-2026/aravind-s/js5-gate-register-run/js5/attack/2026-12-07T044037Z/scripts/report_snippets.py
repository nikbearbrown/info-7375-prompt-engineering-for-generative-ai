# Prelude used by every snippet in the report. Run: PYTHONDONTWRITEBYTECODE=1 python3 report_snippets.py
import sys, json, copy, shutil, tempfile, unicodedata
from pathlib import Path
from datetime import datetime, timedelta, timezone
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from job_agent import approval as g, providers

T0 = datetime(2026, 12, 7, 23, 0, tzinfo=timezone.utc); D = T0 + timedelta(minutes=20)
def P(n, **k): return {"system": "ashby", "board": "openai", "id": f"f-{n}", "url": f"https://x/{n}", "title": f"Software Engineer {n}",
                       "locations": ["New York"], "employment_type": "FullTime", "description": f"Posting {n}.", **k}
def O(p, kind="approve"): return {"system": p["system"], "board": p["board"], "id": p["id"], "outcome": kind, "reason": "r"}
def FF(items, unv=()): return lambda boards, now: {"postings": {g.posting_key(p): copy.deepcopy(p) for p in items}, "unverified": list(unv),
                                                   "sources": [], "run_dir": "t", "filter_version": "1.1", "profile_sha256": "a" * 64}
def mk(items):
    root = Path(tempfile.mkdtemp())
    pr = g.new_proposal(items, filter_version="1.1", profile_sha256="a" * 64, answers_from={}, now=T0)
    return pr, g.save_proposal(pr, root / "approvals"), root / "queue"
def ok(pr, folder, items):
    g.review(folder, T0)
    g.decide(folder, [O(p) for p in items], confirmation=pr["fingerprint"][:8], approver="aravind", now=D)
def forge(folder, **k):
    d = g.read_json(folder / "decision.json"); d.update(k); (folder / "decision.json").unlink()
    (folder / "decision.json").write_text(json.dumps(d))


def s1_future_dated_never_reviewed():
    pr, f, q = mk([P(1)])
    d = {"format": "job-agent-decision/1", "decision_id": "d-" + pr["proposal_id"], "proposal_id": pr["proposal_id"],
         "fingerprint": pr["fingerprint"], "review_page_sha256": "0" * 64, "approver": "aravind", "authority": "x",
         "confirmation": pr["fingerprint"][:8], "outcomes": [O(P(1))], "review_started_at": "9999-12-29T00:00:00Z",
         "decided_at": "9999-12-30T00:00:00Z", "expires_at": "9999-12-31T00:00:00Z"}
    (f / "decision.json").write_text(json.dumps(d))           # no REVIEW.md, no review.json
    print("s1", g.use(f, datetime(2027, 6, 1, tzinfo=timezone.utc), fetch_boards=FF([P(1)]), queue_root=q)["status"])


def s2_copy_replay():
    pr, f, q = mk([P(1)]); ok(pr, f, [P(1)])
    print("s2 first", g.use(f, D, fetch_boards=FF([P(1)]), queue_root=q)["status"])
    c = f.parent / "p-2026-12-08T000000Z"; c.mkdir()
    for n in ("proposal.json", "decision.json"): shutil.copy(f / n, c / n)
    print("s2 replay", g.use(c, D + timedelta(minutes=1), fetch_boards=FF([P(1)]), queue_root=q)["status"], sorted(x.name for x in q.iterdir()))


def s3_not_yet_forgets_change():
    a, b = P(1), P(2, system="greenhouse", board="verkada", id="2")
    pr, f, q = mk([a, b]); ok(pr, f, [a, b])
    r1 = g.use(f, D, fetch_boards=FF([dict(a, description="Now requires TS/SCI clearance.")], unv=[{"board": "greenhouse:verkada", "why": "503"}]), queue_root=q)
    r2 = g.use(f, D + timedelta(hours=1), fetch_boards=FF([a, b]), queue_root=q)
    print("s3", r1["status"], r2["status"], sorted(x.name for x in q.iterdir()))


def s4_unbound_address():
    from job_agent import filter as flt
    rules, prof = flt.load_rules(flt.FILTER_MD), flt.load_profile(flt.JANE)
    raw = {"id": "as-1", "title": "Backend Software Engineer", "jobUrl": "https://x/as-1", "location": "Remote", "employmentType": "FullTime",
           "descriptionPlain": "Build backend services, APIs and distributed systems in Python and Go on cloud infrastructure."}
    us = dict(raw, address={"postalAddress": {"addressCountry": "United States", "addressRegion": "California"}})
    ca = dict(raw, address={"postalAddress": {"addressCountry": "Canada", "addressRegion": "Ontario"}})
    print("s4 filter", flt.judge(us, prof, rules, board="ashby:acme")["fate"], flt.judge(ca, prof, rules, board="ashby:acme")["fate"],
          "bound equal:", g.bound_posting("ashby", "acme", us) == g.bound_posting("ashby", "acme", ca))


def s5_duplicate_id_fresh():
    class R:
        def __init__(s, url, body): s.url, s.status, s.body, s.received_at, s.headers = url, 200, body, "t", {}
    repo = Path(tempfile.mkdtemp()); (repo / "js5" / "runs").mkdir(parents=True)
    job = {"id": "f-1", "title": "Software Engineer 1", "jobUrl": "https://x/1", "location": "New York", "employmentType": "FullTime", "descriptionPlain": "Posting 1."}
    bad = dict(job, id="f-1 ", title="Software Engineer 1 - Hardware Test Automation")
    body = json.dumps({"jobs": [bad, job]}).encode()
    fresh = g.fetch_fresh(["ashby:openai"], T0, runs_root=repo / "js5" / "runs", get=lambda u: R(u, body), files=g.gate_files(repo))
    print("s5 keys", list(fresh["postings"]), "kept title:", fresh["postings"]["ashby:openai:f-1"]["title"])


def s6_review_page_hidden_text():
    c = "&lt;p&gt;Build APIs.&lt;/p&gt;&lt;p&gt;&amp;lt;!-- US citizens only; TS/SCI required --&amp;gt;&lt;/p&gt;"
    raw = providers.read("greenhouse", 200, json.dumps({"jobs": [{"id": 4, "title": "Backend Engineer", "content": c}]}).encode())[0]
    p = g.bound_posting("greenhouse", "acme", raw)
    pr, f, q = mk([p]); page = g.review(f, T0)["page"].read_text()
    print("s6", repr(p["description"]), "| comment on page:", "> <!-- US citizens only" in page)


def s7_unicode_digit_times():
    pr, f, q = mk([P(1)]); ok(pr, f, [P(1)])
    forge(f, review_started_at="２０２６-12-07T23:00:00Z", decided_at="２０２６-12-07T23:20:00Z", expires_at="٢٠٢٦-12-08T23:20:00Z")
    print("s7", g.use(f, D, fetch_boards=FF([P(1)]), queue_root=q)["status"])


def s8_planted_queue():
    pr, f, q = mk([P(1)]); ok(pr, f, [P(1)]); q.mkdir()
    (q / "queue.v1.json").write_text(json.dumps({"postings": [P(9, board="evil", title="Hardware Engineer")]}))
    g.use(f, D, fetch_boards=FF([P(1)]), queue_root=q)
    v2 = g.read_json(q / "queue.v2.json"); print("s8", [g.posting_key(p) for p in v2["postings"]], v2["decision_id"])


def s9_invalid_time_crash():
    pr, f, q = mk([P(1)]); ok(pr, f, [P(1)]); forge(f, review_started_at="2026-12-07T24:00:00Z")
    for name, fn in (("use", lambda: g.use(f, D, fetch_boards=FF([P(1)]), queue_root=q)),
                     ("statuses", lambda: g.statuses(g.history(f.parent), D))):
        try: fn(); print("s9", name, "returned")
        except Exception as e: print("s9", name, type(e).__name__, "| attempts dir:", (f / "attempts").exists())


def s10_queue_odd_name():
    pr, f, q = mk([P(1)]); ok(pr, f, [P(1)]); q.mkdir()
    (q / "queue.v1.json").write_text(json.dumps({"postings": []})); (q / "queue.v02.json").write_text("{}")
    try: g.use(f, D, fetch_boards=FF([P(1)]), queue_root=q)
    except Exception as e: print("s10", type(e).__name__, "| closed by:", g.read_json(f / "closed.json")["by"])
    print("s10 status", {k: v["status"] for k, v in g.statuses(g.history(f.parent), D).items()}, sorted(x.name for x in q.iterdir()))


def s11_lone_surrogate():
    raw = providers.read("ashby", 200, b'{"jobs":[{"id":"s-1","title":"Software Engineer","descriptionPlain":"a \\ud800 b"}]}')[0]
    root = Path(tempfile.mkdtemp())
    try: g.save_proposal(g.new_proposal([g.bound_posting("ashby", "openai", raw)], filter_version="1.1", profile_sha256="a" * 64, answers_from={}, now=T0), root)
    except Exception as e: print("s11", type(e).__name__, "| left:", [p.name for p in root.iterdir()])


def s12_older_yes_after_newer_no():
    root = Path(tempfile.mkdtemp())
    p1 = g.new_proposal([P(1)], filter_version="1.1", profile_sha256="a" * 64, answers_from={}, now=T0)
    p2 = g.new_proposal([P(1)], filter_version="1.1", profile_sha256="a" * 64, answers_from={}, now=T0 + timedelta(seconds=1))
    f1, f2 = g.save_proposal(p1, root), g.save_proposal(p2, root)
    for pr, f, kind, t in ((p1, f1, "approve", D), (p2, f2, "refuse", D + timedelta(minutes=5))):
        g.review(f, T0 + timedelta(seconds=2)); g.decide(f, [O(P(1), kind)], confirmation=pr["fingerprint"][:8], approver="aravind", now=t)
    print("s12", g.use(f1, D + timedelta(minutes=10), fetch_boards=FF([P(1)]), queue_root=root / "q")["status"],
          {k: v["status"] for k, v in g.statuses(g.history(root), D + timedelta(minutes=11)).items()})


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("s") and name[1:2].isdigit():
            fn()
