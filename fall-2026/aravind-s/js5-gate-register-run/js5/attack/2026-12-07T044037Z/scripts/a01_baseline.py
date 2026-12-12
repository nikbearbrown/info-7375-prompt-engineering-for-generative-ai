from harness import *
f = Flow(); f.review(); f.decide()
r = f.use()
show("baseline use", (r["status"], r.get("approved"), f.queue_files()))
f.close()
