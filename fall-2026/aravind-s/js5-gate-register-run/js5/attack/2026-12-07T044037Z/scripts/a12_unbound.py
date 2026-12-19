from fresh_harness import *
rules = flt.load_rules(flt.FILTER_MD); profile = flt.load_profile(flt.JANE)
def lever(country):
    return [{"id": "lv-1", "text": "Backend Software Engineer", "hostedUrl": "https://jobs.example/lv-1",
             "categories": {"location": "Remote", "commitment": "Full-time"}, "workplaceType": "remote",
             "country": country, "descriptionPlain": "Build backend services, APIs and distributed systems in Python and Go on cloud infrastructure.",
             "lists": [], "additionalPlain": "", "createdAt": 1764900000000}]
repo = Repo()
for system, board, make, a, b in (("lever", "acme", lever, "US", "CA"),):
    raw_a = providers.read(system, 200, json.dumps(make(a)).encode())[0]
    raw_b = providers.read(system, 200, json.dumps(make(b)).encode())[0]
    ja, jb = flt.judge(raw_a, profile, rules, board=f"{system}:{board}"), flt.judge(raw_b, profile, rules, board=f"{system}:{board}")
    show(f"{system}: filter on country {a} vs {b}", ((ja["fate"], ja["score"]), (jb["fate"], jb["score"])))
    items = [gate.bound_posting(system, board, raw_a)]
    show("bound postings identical?", gate.bound_posting(system, board, raw_a) == gate.bound_posting(system, board, raw_b))
    f = RFlow(items, answers_from={f"{system}:{board}": "r"}); f.review(); f.decide([outcome(p) for p in items])
    r = f.use(now=DECIDED + timedelta(minutes=7), fetch=repo.fetcher({system: (200, make(b))}))
    show(f"use after the posting moved to country {b}", (r["status"], f.queue_files()))
    f.close()
# Ashby: the structured address country changes, the location text stays "Remote"
def ashby(country):
    return {"jobs": [{"id": "as-1", "title": "Backend Software Engineer", "jobUrl": "https://jobs.example/as-1",
                      "location": "Remote", "address": {"postalAddress": {"addressCountry": country}},
                      "employmentType": "FullTime", "workplaceType": "Remote",
                      "descriptionPlain": "Build backend services, APIs and distributed systems in Python and Go on cloud infrastructure."}]}
raw_a = providers.read("ashby", 200, json.dumps(ashby("United States")).encode())[0]
raw_b = providers.read("ashby", 200, json.dumps(ashby("Canada")).encode())[0]
ja, jb = flt.judge(raw_a, profile, rules, board="ashby:acme"), flt.judge(raw_b, profile, rules, board="ashby:acme")
show("ashby: filter on address US vs Canada", ((ja["fate"], ja["score"]), (jb["fate"], jb["score"])))
items = [gate.bound_posting("ashby", "acme", raw_a)]
f = RFlow(items, answers_from={"ashby:acme": "r"}); f.review(); f.decide([outcome(p) for p in items])
r = f.use(now=DECIDED + timedelta(minutes=8), fetch=repo.fetcher({"ashby": (200, ashby("Canada"))}))
show("ashby use after the address moved to Canada", (r["status"], f.queue_files()))
f.close(); repo.close()
