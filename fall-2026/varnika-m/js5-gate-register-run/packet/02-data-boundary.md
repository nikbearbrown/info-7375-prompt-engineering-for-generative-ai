# 02 · Data boundary

Packet: [01 brief](01-brief.md) · **02 data-boundary** · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

The full inventory, with the label, storage, retention and deletion of every file, is in [../REGISTER.md](../REGISTER.md), section 1. In short:

| Class | What | Provenance |
|---|---|---|
| **public** | 3 live fetches on 2026-12-13 (`../jobs/raw/`), JS4's fetch of 2026-12-06 (`../data/js4-day2/`), and everything derived from them | Greenhouse `anthropic`, Lever `palantir`, Ashby `linear`, through JS2's loop; every body is hashed in its run record |
| **synthetic** | the persona Aarav Patel; the 7 CONSTRUCTED postings in `../eval/constructed.json` | the Reallocation Engine's example persona; written by Claude Code |
| **personal** (low) | my name and reasons in the decision records and the gate log | typed by me at my terminal |
| **personal**, kept out | my Claude Code transcripts (my machine only); my real résumé, contacts and tracker (never in the project) | — |

## Access

The agent can read only `config/`, `persona/`, `jobs/` and `fixtures/` of its own folder, and fetch only the three allow-listed
API paths ([../../js2-loop-tools-diff/GATE.md](../../js2-loop-tools-diff/GATE.md), section 5, enforced in `../agent/policy.py`).
The JS5 code (`../js5/`) reads the run records and the bodies the loop wrote, and writes in `runs/`, `approved/`, `state/`,
`eval/`, `controlled-failure/` and `gate-evidence/`. **That JS5 code is not under JS2's policy object;** it is my own
script, run by me. I wrote this boundary down rather than claim the policy covers it.

## Exclusions

- No posting page is opened and no host beyond the three, so "dead" means only "not in the board's list".
- No real résumé: `../agent/resume.py` refuses a persona without `@example.com` and a 555 phone.
- No people's names are extracted from postings, though the stored bodies may contain some (REGISTER.md, section 1).

## Retention, honestly

Raw bodies and decisions are kept until the course grade is final, then deleted from my folder in a commit. **Git history keeps
them.** I will not rewrite the shared class repo, so deletion is not complete ([../REGISTER.md](../REGISTER.md), section 6).

This boundary constrains the action map: the agent may read only what is listed here ([03-action-surface-map.md](03-action-surface-map.md)).
