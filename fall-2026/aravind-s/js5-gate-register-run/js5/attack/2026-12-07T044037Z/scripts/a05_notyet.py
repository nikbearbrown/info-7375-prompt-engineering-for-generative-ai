from harness import *
a = posting(1)
b = posting(2, system="greenhouse", board="verkada", id="2002")
f = Flow(postings=[a, b], answers_from={"ashby:openai": "r", "greenhouse:verkada": "r"})
f.review(); f.decide()
changed_a = dict(a, description=a["description"] + " Requires an active TS/SCI clearance.")
# use 1: posting a changed on a verified board; the other board could not be verified
r1 = f.use(now=DECIDED + timedelta(minutes=5),
           fetch=fake_fetch([changed_a], unverified=[{"board": "greenhouse:verkada", "why": "HTTP 503"}]))
show("use 1 (a changed, other board 503)", (r1["status"], r1["changes"], (f.folder / "closed.json").exists()))
att = sorted((f.folder / "attempts").iterdir())
show("use 1 attempt record mentions the change?", "description" in att[-1].read_text())
# use 2: a's text is back to what I approved, both boards verified
r2 = f.use(now=DECIDED + timedelta(hours=3), fetch=fake_fetch([a, b]))
show("use 2 (text changed back)", (r2["status"], f.queue_files()))
f.close()

# Contrast: with both boards verified, the same change cancels for good
f = Flow(postings=[a, b], answers_from={"ashby:openai": "r", "greenhouse:verkada": "r"}); f.review(); f.decide()
r1 = f.use(fetch=fake_fetch([changed_a, b]))
r2 = f.use(now=DECIDED + timedelta(hours=3), fetch=fake_fetch([a, b]))
show("contrast: change seen with all boards verified, then changed back", (r1["status"], r2["status"], r2["why"]))
f.close()
