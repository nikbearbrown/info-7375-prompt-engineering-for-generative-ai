# 03 · Action-surface map: everything the agent can read, write and send, and the authority each needs
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

| Action | Read / write / send | Allowed? | Authority needed | Enforced by |
|---|---|---|---|---|
| HTTPS GET of a public job list or one posting, on 2 hosts | read | yes | none (public data), within the run budget | [js4/policy.py](../js4/policy.py), which says: "ALLOWED_HOSTS = {\"boards-api.greenhouse.io\", \"api.lever.co\"}" and budgets in [budgets.json](../budgets.json), which says: "liveness_gets_per_run" |
| Any other method, host, port, or an apply/login/message/email path | send | **no**, refused before any request | none can grant it | [js4/policy.py](../js4/policy.py), which says: "only GET (read-only) is allowed" and "the agent never applies, messages, emails or logs in" |
| Write a file | write | only inside data/, out/, state/, logs/ | none; code and budgets are never written | [js4/policy.py](../js4/policy.py), which says: "WRITE_DIRS = (\"data\", \"out\", \"state\", \"logs\")"; every JS5 write goes through it, per [js5/io.py](../js5/io.py), which says: "Every JS5 write goes through the same policy" |
| Write memory | write | yes, with a version check (a stale write is refused, then saved as pending) | the run | [js4/memory.py](../js4/memory.py), which says: "StaleWrite" |
| Call Claude to read a posting | send | only in the claims step, capped; **not used in any final-project run** (`--no-claude`) | budget: 8 calls, $1.00 per run | [budgets.json](../budgets.json), which says: "claude_max_cost_usd_per_run" |
| Approve a shortlist | — | **only Anisha**: the typed name must match the macOS login (new in the final project, from JS5 grader feedback) | me | [js5/approve.py](../js5/approve.py), which says: "the typed name must match the" and [js5/gate.py](../js5/gate.py), which says: "APPROVERS = {\"Anisha\"}" |
| Act on an approval after 24 h, on a changed shortlist, past 5 items, or with a live check older than 2 h | — | no (REFUSE or DEFER) | a fresh approval | [js5/gate.py](../js5/gate.py), which says: "EXPIRY = timedelta(hours=24)" and "LIVE_MAX_AGE = timedelta(hours=2)" and "BUDGET = 5" |
| Reuse an approval after a failure and recovery | — | **no**, a fresh approval is always required (new, from JS5 grader feedback) | a fresh approval | [tools/final_recover.py](../tools/final_recover.py), which says: "my earlier approval is NOT reused" |
| Apply, email, message, log in | send | **never** | none can grant it | [js4/policy.py](../js4/policy.py), which says: "path {u.path} refused: the agent never applies" |
