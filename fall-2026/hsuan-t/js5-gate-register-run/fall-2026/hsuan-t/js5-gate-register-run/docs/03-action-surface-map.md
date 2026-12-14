# 03 — Action surface map

Every action the agent can take, and what stands in front of it.

| Action | Who | Guard |
|---|---|---|
| Fetch public board pages | agent | Scope in [APPROVAL.md](../APPROVAL.md) |
| Screen a posting keep/skip | agent | [gate/screen.py](../gate/screen.py), measured in [EVAL_REPORT.md](../EVAL_REPORT.md) |
| Use a shortlist for a run | agent, after approval | [gate/decide.py](../gate/decide.py): approve, refuse, defer, escalate |
| Write run notes and evidence | agent | inside the repository only |
| Approve a shortlist | Isaac only | Cleared by in [APPROVAL.md](../APPROVAL.md) |
| Apply, email, message, log in | nobody through this agent | Never in [REGISTER.md](../REGISTER.md) |
| Ship / narrow / defer / stop | Isaac only | [README sign-off](../README.md) |
