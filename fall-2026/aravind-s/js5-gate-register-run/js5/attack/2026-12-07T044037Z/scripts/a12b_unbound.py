from fresh_harness import *
rules = flt.load_rules(flt.FILTER_MD); profile = flt.load_profile(flt.JANE)
def ashby(country, region):
    return {"jobs": [{"id": "as-1", "title": "Backend Software Engineer", "jobUrl": "https://jobs.example/as-1",
                      "location": "Remote", "address": {"postalAddress": {"addressCountry": country, "addressRegion": region}},
                      "employmentType": "FullTime",
                      "descriptionPlain": "Build backend services, APIs and distributed systems in Python and Go on cloud infrastructure."}]}
raw_a = providers.read("ashby", 200, json.dumps(ashby("United States", "California")).encode())[0]
raw_b = providers.read("ashby", 200, json.dumps(ashby("Canada", "Ontario")).encode())[0]
ja, jb = flt.judge(raw_a, profile, rules, board="ashby:acme"), flt.judge(raw_b, profile, rules, board="ashby:acme")
show("ashby: filter, address California US vs Ontario Canada", ((ja["fate"], ja["score"]), (jb["fate"], jb["score"])))
show("bound identical?", gate.bound_posting("ashby", "acme", raw_a) == gate.bound_posting("ashby", "acme", raw_b))
repo = Repo()
items = [gate.bound_posting("ashby", "acme", raw_a)]
f = RFlow(items, answers_from={"ashby:acme": "r"}); f.review(); f.decide([outcome(p) for p in items])
r = f.use(now=DECIDED + timedelta(minutes=9), fetch=repo.fetcher({"ashby": (200, ashby("Canada", "Ontario"))}))
show("use after the address moved to Canada", (r["status"], f.queue_files()))
f.close(); repo.close()
