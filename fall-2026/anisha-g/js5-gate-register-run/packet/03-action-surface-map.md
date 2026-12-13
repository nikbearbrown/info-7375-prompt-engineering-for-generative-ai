# 03 · Action-surface map: everything the agent can do, and what stops the rest
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

| Action | Allowed? | Enforced by |
|---|---|---|
| HTTPS GET of a public job list or one posting, on 2 hosts | yes | [js4/policy.py](../js4/policy.py), which says: "ALLOWED_HOSTS = {\"boards-api.greenhouse.io\", \"api.lever.co\"}" |
| Any other method (POST, PUT…), any other host, a login/apply/message/email path | **no**, refused before any request | [js4/policy.py](../js4/policy.py), which says: "the agent never applies, messages, emails or logs in" |
| Follow a redirect during a liveness check | no (3xx means "unknown") | [js4/liveness.py](../js4/liveness.py), which says: "Redirects, other codes, non-JSON bodies" |
| Write a file | only inside data/, out/, state/ and logs/ | [js4/policy.py](../js4/policy.py), which says: "WRITE_DIRS = (\"data\", \"out\", \"state\", \"logs\")"; every JS5 write goes through it, per [js5/io.py](../js5/io.py), which says: "Every JS5 write goes through the same policy" |
| Call Claude (`claude -p`, no tools) to read a posting | only in the JS4 claims step, capped per run; **not used in any JS5 run** | [js4/claims.py](../js4/claims.py), which says: "Claude (claude -p, no tools)" |
| Approve a shortlist | **no**: the agent only proposes. An approval counts only under the name "Anisha", **but the name is typed, with no login**, so this is a rule, not a protection (review finding #5, which I judged genuine) | [js5/gate.py](../js5/gate.py), which says: "APPROVERS = {\"Anisha\"}" |
| Act on an approval after 24 h, on a changed shortlist, or past 5 items | no | [js5/gate.py](../js5/gate.py), which says: "EXPIRY = timedelta(hours=24)" and "BUDGET = 5" |
| Apply, email, message, log in | **never**: the agent sends only GET requests, and the policy refuses apply/login/message/email paths before any request | my never-list, [REGISTER.md §3](../REGISTER.md), which says: "The agent should never apply for jobs"; enforced by [js4/policy.py](../js4/policy.py), which says: "only GET (read-only) is allowed" |
| Store another person's data | **never** (my rule), but **not enforced in code**: posting texts are stored in full, and names inside them were not checked (review finding #9) | [REGISTER.md](../REGISTER.md), which says: "Names of people inside posting texts were not checked" |
