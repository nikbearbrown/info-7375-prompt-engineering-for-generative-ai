# Action-surface map

Capability is what the code can do. Authority is who allows it. "External" means it reaches
something outside this folder.

| What | Where in the code | Who allows it | External? | Reversible? |
|---|---|---|---|---|
| Read a board's job list (GET) | [`jsagent/policy.py`](../jsagent/policy.py), JS4 watchers | the JS4 plan approval ([`plan/APPROVED.json`](../plan/APPROVED.json)) and Shreyash's F for Day 4 ([answers, F](../inputs/answers-round1-2026-12-13.md)) | **external read** | nothing changes there |
| Read one posting's own page (GET) | [`js4/lookup.py`](../js4/lookup.py) | the same | **external read** | nothing changes there |
| Write run files and notes | `runs/`, [`js4/store.py`](../js4/store.py) | the plan | local | deletable (cleanup) |
| Build and freeze a proposal | [`js5/proposal.py`](../js5/proposal.py), `python3 -m js5 propose` | nobody needs to: a proposal is not an effect | local | yes |
| Record a decision | `python3 -m js5 decide` (interactive terminal only); **also `State.append_decision` called directly, with no terminal** (review finding R1) | **Shreyash only** (A2), by the register; the code checks for a terminal only in `decide` | local | append-only: revoke instead of delete |
| **Add postings to Alex's tracker** | [`js5/gate.py`](../js5/gate.py) `act` | **Shreyash's recorded yes**: exact fingerprint, 2 hours, once (A1, A4) | local | partly: rows can be deleted by hand; anything a person did after reading them cannot be undone |
| Pause | `python3 -m js5 pause`; the gate pauses itself | Shreyash; the agent itself for the four serious violations | local | yes, by resume |
| Resume | `python3 -m js5 resume` | **Shreyash only** | local | n/a |
| Hold a contested posting | `python3 -m js5 contest` | anyone, because holding is the safe direction | local | Shreyash closes it |
| Delete old files | `python3 -m js5 cleanup --apply` | Shreyash's E1 | local | **no**, but git history keeps pushed copies |
| Send, apply, email, message, log in, upload | **no code exists** | **never** (the brief, A1, E3) | would be external | would be irreversible |

**Where capability and authority part.** The gate guards the agent's path to the tracker, not the
file itself.

- Anyone with access to this folder can edit `tracker/alex-morgan.jsonl` by hand, and so can Claude
  Code's shell.
- `python3 -m js5 verify` would not notice a row added that way. The tracker is not hash-chained.
- `tools/check_single_use.py` checks only the rows of one decision.
- A row with no `decision_id` is not checked by anything.

This is recorded as a gap in the audit note. JS2's permission policy
([GATE.md section 6](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/177d5a8616304efabb44efaaf3ec76cbfbabdcc6/fall-2026/shreyash-y/js2-loop-tools-diff/GATE.md))
is where the "reads only, three hosts" rule began.
