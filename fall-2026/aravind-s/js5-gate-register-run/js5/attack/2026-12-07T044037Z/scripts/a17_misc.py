from harness import *
# proposal whose action and queue target say something else
f = Flow(); b = copy.deepcopy(f.proposal["bound"]); b["action"] = "email-recruiters-and-apply"; b["target"]["queue"] = "/etc"
pr = dict(f.proposal, bound=b, fingerprint=gate.fingerprint(b))
show("proposal_problems for action 'email-recruiters-and-apply', queue '/etc'", gate.proposal_problems(pr))
f.close()
# a hand-built proposal whose description is not text passes the structure check, then review crashes
f = Flow(postings=[posting(1, description=["not", "text"])])
try:
    f.review(); out = "reviewed"
except Exception as e:
    out = f"RAISES {type(e).__name__}: {e}"
show("review with a list description", (out, f.files())); f.close()
