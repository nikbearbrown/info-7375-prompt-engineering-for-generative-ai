from fresh_harness import *
# C2: the board answers 200 with an empty jobs list (every posting closed) -> not yet, then the postings return
repo = Repo()
items = bound_from("ashby", "openai", [job(1)])
f = RFlow(items); f.review(); f.decide([outcome(p) for p in items])
r1 = f.use(now=DECIDED + timedelta(minutes=1), fetch=repo.fetcher({"ashby": (200, {"jobs": []})}))
show("C2 use 1, board now lists no postings", (r1["status"], r1["reasons"], (f.folder / "closed.json").exists()))
r2 = f.use(now=DECIDED + timedelta(minutes=2), fetch=repo.fetcher({"ashby": (200, {"jobs": [job(1)]})}))
show("C2 use 2, posting back", (r2["status"], f.queue_files()))
f.close()

# D1: the fresh answer lists the approved id twice: a changed copy and the approved copy
for order in ("changed-first", "approved-first"):
    items = bound_from("ashby", "openai", [job(1)])
    f = RFlow(items); f.review(); f.decide([outcome(p) for p in items])
    changed = job(1, descriptionPlain="FIXTURE 1. Build backend services in Python. US citizens only; active TS/SCI clearance required.")
    jobs = [changed, job(1)] if order == "changed-first" else [job(1), changed]
    r = f.use(now=DECIDED + timedelta(minutes=3 if order == "changed-first" else 5), fetch=repo.fetcher({"ashby": (200, {"jobs": jobs})}))
    show(f"D1 duplicate id in fresh answer, {order}", (r["status"], f.queue_files()))
    f.close()
# D1b: the duplicate's id differs only by padding, so it is not even visibly a duplicate
items = bound_from("ashby", "openai", [job(1)])
f = RFlow(items); f.review(); f.decide([outcome(p) for p in items])
changed = job(1, id="fixture-1 ", title="Software Engineer, Fixture 1 (Hardware Test Automation)")
r = f.use(now=DECIDED + timedelta(minutes=4), fetch=repo.fetcher({"ashby": (200, {"jobs": [changed, job(1)]})}))
show("D1b padded-id duplicate, changed copy first", (r["status"], f.queue_files()))
f.close()
repo.close()
