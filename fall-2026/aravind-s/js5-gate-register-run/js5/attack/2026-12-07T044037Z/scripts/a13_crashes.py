from fresh_harness import *
def attempt(label, fn, flow=None):
    try:
        out = fn()
        out = out["status"] if isinstance(out, dict) and "status" in out else out
    except Exception as e:
        out = f"RAISES {type(e).__name__}: {str(e)[:110]}"
    extra = ""
    if flow is not None:
        extra = f" | attempts: {len(list((flow.folder / 'attempts').glob('*'))) if (flow.folder / 'attempts').exists() else 0}" \
                f" | closed: {(flow.folder / 'closed.json').exists()} | queue: {flow.queue_files()}"
    show(label, f"{out}{extra}")

# 1. a lone surrogate in a board's posting text
raw = providers.read("ashby", 200, b'{"jobs":[{"id":"s-1","title":"Software Engineer","descriptionPlain":"Build APIs \\ud800 in Python."}]}')[0]
item = gate.bound_posting("ashby", "openai", raw)
tmp = tempfile.TemporaryDirectory(); root = Path(tmp.name) / "approvals"
records = [{"_key": gate.posting_key(item), "id": "s-1", "title": "Software Engineer", "score": 80, "publishedAt": None,
            "fate": "kept", "score_terms": [], "cautions": [], "flags": []}]
current = {"records": records, "chosen": {"top": records}, "postings": {gate.posting_key(item): item},
           "filter_version": FV, "profile_sha256": PROFILE,
           "sources": [{"system": "ashby", "name": "openai", "run": "r", "file": None, "sha256": None}]}
attempt("1 propose with a lone surrogate from the board", lambda: gate.propose(T0, current=current, approvals_root=root))
show("1 left behind", [str(p.relative_to(root)) for p in root.rglob("*")])
attempt("1 propose again in the same second", lambda: gate.propose(T0, current=current, approvals_root=root))
tmp.cleanup()

# 2. an empty closed.json (a closing being written at that moment by another process)
f = Flow(); f.review(); f.decide(); (f.folder / "closed.json").write_text("")
attempt("2 use while closed.json is still empty", lambda: f.use(), f); f.close()

# 3. a clock without a zone
f = Flow(); f.review(); f.decide()
attempt("3 use with a naive datetime", lambda: gate.use(f.folder, datetime(2026, 12, 7, 23, 30), fetch_boards=fake_fetch(f.postings), queue_root=f.queue), f); f.close()

# 4. fetch_fresh on scope entries it cannot build a URL for (after the run folder is created)
repo = Repo()
for bad in ("ashby", "ashby:Open_AI", "workday:acme"):
    try:
        gate.fetch_fresh([bad], T0 + timedelta(seconds=len(bad)), runs_root=repo.path / "js5" / "runs", get=lambda u: None, files=repo.files)
        out = "returned"
    except Exception as e:
        out = f"RAISES {type(e).__name__}: {str(e)[:80]}"
    show(f"4 fetch_fresh([{bad!r}])", out)
show("4 run folders left behind", sorted(str(p.relative_to(repo.path)) for p in (repo.path / "js5" / "runs").rglob("*")))
repo.close()

# 5. revoke on a decision.json without decision_id
f = Flow(); f.review(); f.decide()
d = gate.read_json(f.folder / "decision.json"); d.pop("decision_id"); f.write_decision(d)
attempt("5 revoke a record with no decision_id", lambda: gate.revoke(f.folder, reason="x", approver="aravind", now=DECIDED), f); f.close()

# 6. a 5000-digit integer in decision.json
f = Flow(); f.review(); f.decide()
d = gate.read_json(f.folder / "decision.json")
f.write_decision(None, raw=json.dumps(d)[:-1] + ', "x": ' + "9" * 5000 + "}")
attempt("6 use with a 5000-digit integer in the record", lambda: f.use(), f)
attempt("6 statuses over that history", lambda: gate.statuses(gate.history(f.approvals), DECIDED)); f.close()

# 7. a duplicate key in decision.json
f = Flow(); f.review(); f.decide()
txt = (f.folder / "decision.json").read_text(); f.write_decision(None, raw=txt.replace('"approver":', '"approver": "jane", "approver":', 1))
attempt("7 use with a duplicate key in the record", lambda: f.use(), f); f.close()

# 8. two different decisions used in the same second with the real fetch: run folder name collides
repo = Repo()
items = bound_from("ashby", "openai", [job(1)])
f1 = RFlow(items); f1.review(); f1.decide([outcome(p) for p in items])
f2 = RFlow(items); f2.review(); f2.decide([outcome(p) for p in items])
same = DECIDED + timedelta(minutes=11)
attempt("8 use decision A", lambda: f1.use(now=same, fetch=repo.fetcher({"ashby": (200, {"jobs": [job(1)]})})), f1)
attempt("8 use decision B in the same second", lambda: f2.use(now=same, fetch=repo.fetcher({"ashby": (200, {"jobs": [job(1)]})})), f2)
f1.close(); f2.close(); repo.close()
