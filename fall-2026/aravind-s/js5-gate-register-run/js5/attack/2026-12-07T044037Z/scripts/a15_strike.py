from fresh_harness import *
def gh(content):
    return {"jobs": [{"id": 5005, "title": "Backend Software Engineer", "absolute_url": "https://boards.example/5005",
                      "location": {"name": "New York, NY"}, "metadata": [{"name": "Employment Type", "value": "Full-time"}],
                      "content": content}]}
import html as h
reviewed = h.escape("<p>Visa sponsorship: <s>not</s> available for this role.</p>")   # employer page reads: sponsorship available
later = h.escape("<p>Visa sponsorship: not available for this role.</p>")             # employer page now reads: not available
a = gate.bound_posting("greenhouse", "acme", providers.read("greenhouse", 200, json.dumps(gh(reviewed)).encode())[0])
b = gate.bound_posting("greenhouse", "acme", providers.read("greenhouse", 200, json.dumps(gh(later)).encode())[0])
show("bound description before/after", (a["description"], b["description"], a == b))
repo = Repo()
f = RFlow([a], answers_from={"greenhouse:acme": "r"}); f.review(); f.decide([outcome(a)])
r = f.use(now=DECIDED + timedelta(minutes=12), fetch=repo.fetcher({"greenhouse": (200, gh(later))}))
show("use after the strike-through was removed", (r["status"], f.queue_files()))
f.close(); repo.close()
