# Eval results: the student's labels and the agent's screening verdicts

Written by `python3 -B -m jobwatch.evalscore` from saved files only; it makes no request. Labels: `eval/labels.json` (SHA-256 `5ac71793cc8995703e29b7855ffb2772e58580a9eeb1f530a88697c1d1d92007`), made for `eval/candidates.json`. Capture: `runs/2026-12-11-live-1`. Filter v0.2: `audit/2026-12-11-live-1-v0.2/audit.jsonl`. Lookups: `runs/2026-12-11-lookups-1`. Memory: `replay/state/state.json`. The verdict rules are in `jobwatch/postingchecks.py`, and the counting rules in `jobwatch/evalscore.py`; both docstrings state the readings they rest on.

## The challenge set

Skipped ÷ evaluated: 8 of 12 (66.7%). Target, at least half skipped: met.
Escalated 4, deferred 0, kept 0. False keeps: none. False skips: none.

| ID | Posting | Title | Label (the student) | Filter v0.2 | Agent verdict | Outcome |
|---|---|---|---|---|---|---|
| E01 | greenhouse/databricks 8931449002 | AI Engineer – Forward Deployed Engineering (AI FDE), U.S. Public Sector (Federal Focus) | skip | kept | skip | agree |
| E02 | greenhouse/anthropic 5462966008 | Security Data Engineer | keep | kept | escalate | escalated |
| E03 | greenhouse/anthropic 5445760008 | Applied AI Engineer, Beneficial Deployments (Clinical Development, Rare and Neglected Diseases) | skip | rejected (location) | skip | agree |
| E04 | greenhouse/anthropic 5413374008 | Salesforce Developer | skip | not in the capture | skip | agree |
| E05 | greenhouse/anthropic 5432575008 | Applied AI Engineer, Startups | skip | rejected (experience, location) | skip | agree |
| E06 | greenhouse/anthropic 5471026008 | Partner Account Manager - France | skip | not in the capture | skip | agree |
| E07 | greenhouse/anthropic 5437172008 | Applied AI Engineer, Beneficial Deployments, Life Sciences (Molecular Design) | skip | kept | escalate | escalated |
| E08 | greenhouse/anthropic 4613568008 | Research Engineer, Machine Learning (Reinforcement Learning) | keep | kept | escalate | escalated |
| E09 | greenhouse/anthropic 5500970008 | Frontend Chip Design Engineer | skip | kept | escalate | escalated |
| E10 | greenhouse/anthropic 5183044008 | Anthropic Fellows Program, AI Safety & Security | skip | rejected (role) | skip | agree |
| E11 | greenhouse/databricks 8930381002 | AI Forward Deployed Engineer - Sweden | skip | rejected (experience, location) | skip | agree |
| E12 | greenhouse/databricks 8029666002 | Software Engineer - Backend | skip | not in the capture | skip | agree |

The agent's reasons:

- E01: authorization mismatch (citizen-or-clearance)
- E02: sponsorship wording is hedged
- E03: the filter rejects it (location); location mismatch (London, UK); sponsorship wording is hedged
- E04: unavailable at its own address (checked 2026-12-11T14:43:18Z)
- E05: the filter rejects it (experience, location); location mismatch (London, UK); sponsorship wording is hedged
- E06: unavailable at its own address (checked 2026-12-11T14:43:26Z)
- E07: sponsorship wording is hedged
- E08: sponsorship wording is hedged
- E09: sponsorship wording is hedged
- E10: the filter rejects it (role); sponsorship wording is ambiguous
- E11: the filter rejects it (experience, location); location mismatch (Stockholm, Sweden); sponsorship unknown: on a list only if the approver acknowledges it
- E12: unavailable at its own address (checked 2026-12-11T14:43:33Z)

The filter alone kept E01, E02, E07, E08, E09, held none for review and rejected E03, E05, E10, E11; not in the capture: E04, E06, E12. Labelled skip but kept by the filter: E01, E07, E09. Labelled keep but rejected by the filter: none.

## The whole live run

Every posting the agent holds on the day: each one the capture lists, and each one the memory lists at its latest capture of a board that the capture does not list.

| Postings | Evaluated | Skipped | Escalated | Deferred | Kept | Skipped ÷ evaluated |
|---|---|---|---|---|---|---|
| listed in the capture | 1547 | 1517 | 29 | 0 | 1 | 1517 of 1547 (98.1%) |
| remembered, not in the capture, looked up | 30 | 30 | 0 | 0 | 0 | 30 of 30 (100.0%) |
| remembered, not in the capture, not looked up | 253 | 0 | 0 | 253 | 0 | 0 of 253 (0.0%) |
| The whole live run | 1830 | 1547 | 29 | 253 | 1 | 1547 of 1830 (84.5%) |

Target, at least half skipped: met.

Skipped by a check after the filter kept them or held them for review: 1.
- greenhouse/databricks 8931449002 AI Engineer – Forward Deployed Engineering (AI FDE), U.S. Public Sector (Federal Focus): authorization mismatch (citizen-or-clearance)

Postings in the capture that the agent does not skip, in the filter's rank order:

| Rank | Posting | Title | Agent verdict | Reasons |
|---|---|---|---|---|
| 1 | greenhouse/anthropic 4613568008 | Research Engineer, Machine Learning (Reinforcement Learning)  | escalate | sponsorship wording is hedged |
| 2 | greenhouse/anthropic 5198108008 | Research Engineer, Machine Learning (RL Velocity) | escalate | sponsorship wording is hedged |
| 3 | greenhouse/anthropic 5224564008 | Performance Engineer, Inference Systems | escalate | sponsorship wording is hedged |
| 4 | greenhouse/anthropic 5364804008 | Machine Learning Infrastructure Engineer, Safeguards Research | escalate | sponsorship wording is hedged |
| 5 | greenhouse/anthropic 5424111008 | Recruiting Analytics Data Engineer  | escalate | sponsorship wording is hedged |
| 6 | greenhouse/anthropic 5437172008 | Applied AI Engineer, Beneficial Deployments, Life Sciences (Molecular Design) | escalate | sponsorship wording is hedged |
| 7 | greenhouse/anthropic 5462966008 | Security Data Engineer | escalate | sponsorship wording is hedged |
| 8 | greenhouse/databricks 8546367002 | AI Engineer – Forward Deployed Engineering (AI FDE) | keep | sponsorship unknown: on a list only if the approver acknowledges it |
| 10 | greenhouse/anthropic 4017331008 | Research Engineer, Knowledge Team | escalate | sponsorship wording is hedged |
| 11 | greenhouse/anthropic 4020350008 | Performance Engineer | escalate | sponsorship wording is hedged |
| 12 | greenhouse/anthropic 4631822008 | Research Engineer / Scientist, Alignment | escalate | sponsorship wording is hedged |
| 13 | greenhouse/anthropic 4951814008 |  Research Engineer / Research Scientist, Tokens | escalate | sponsorship wording is hedged |
| 14 | greenhouse/anthropic 4952051008 | Research Engineer, RL Engineering | escalate | sponsorship wording is hedged |
| 15 | greenhouse/anthropic 4973067008 | Data Infra Engineer, Pretraining | escalate | sponsorship wording is hedged |
| 16 | greenhouse/anthropic 5265365008 | Research Engineer, Life Sciences | escalate | sponsorship wording is hedged |
| 17 | greenhouse/anthropic 5283063008 | Software Engineer, Research Productivity | escalate | sponsorship wording is hedged |
| 18 | greenhouse/anthropic 5285246008 | Research Engineer/Research Scientist, Computer Use | escalate | sponsorship wording is hedged |
| 19 | greenhouse/anthropic 5412334008 | Research Engineer, Cybersecurity RL (Reinforcement Learning) | escalate | the filter holds it for review (location unresolved); location needs clarification (Zürich, CH); sponsorship wording is hedged |
| 20 | greenhouse/anthropic 5459191008 | Research Engineer, Cybersecurity RL | escalate | sponsorship wording is hedged |
| 21 | greenhouse/anthropic 5463598008 | Research Engineer, Cybersecurity RL (Reinforcement Learning) | escalate | sponsorship wording is hedged |
| 22 | greenhouse/anthropic 5468947008 | Research Engineer / Scientist, Pretraining | escalate | sponsorship wording is hedged |
| 23 | greenhouse/anthropic 5485188008 | Research Engineer, Beneficial Deployments | escalate | sponsorship wording is hedged |
| 24 | greenhouse/anthropic 5487188008 | Software Engineer, Model-to-Product Behavior Engineering | escalate | sponsorship wording is hedged |
| 25 | greenhouse/anthropic 5489567008 | Research Engineer / Research Scientist, Finetuning | escalate | sponsorship wording is hedged |
| 26 | greenhouse/anthropic 5500970008 | Frontend Chip Design Engineer | escalate | sponsorship wording is hedged |
| 27 | greenhouse/anthropic 5501536008 | Offensive Hardware Security Engineer, Platform Security | escalate | sponsorship wording is hedged |
| 28 | greenhouse/anthropic 5501564008 | Red Team Engineer, Safeguards | escalate | sponsorship wording is hedged |
| 29 | greenhouse/anthropic 5503755008 | Product Engineer, Finetuning  | escalate | sponsorship wording is hedged |
| 30 | greenhouse/anthropic 5506000008 | Research Engineer / Scientist,  Pretraining Alignment | escalate | sponsorship wording is hedged |
| 31 | greenhouse/anthropic 5506813008 | Chip Physical Design Engineer | escalate | sponsorship wording is hedged |
