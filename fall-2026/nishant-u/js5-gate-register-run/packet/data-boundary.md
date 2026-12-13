# data-boundary — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The inventory
of record is the REGISTER data table ([REGISTER: Data](../REGISTER.md#data)). This page summarizes it and
adds what JS5 created.

## Sources and classes (by the project's real policy)
| Source or file | Class | Provenance | Access | Kept / deleted |
|---|---|---|---|---|
| Verbatim board responses: `runs/**/raw/*.body`, `out/**/raw/*.body`, `runs/2026-10-2*/raw.json`, and the `seeded/` copies | public | GET from three allow-listed URLs, with sha256 and `fetched_at` in each `*.meta.json` | laptop and GitHub fork | until the final grade, then the run folders, the branch on the fork and the local clone are deleted ([REGISTER](../REGISTER.md#data)); copies in git history and any fork clones by others are not reached by that |
| A Faire employee's email inside Faire's posting text | public, but another person's data | inside 10 verbatim raw files, listed in [REGISTER: Amendments](../REGISTER.md#amendments); republished on the GitHub fork | not extracted, indexed or used | with the bodies ([REGISTER: "It is never extracted, indexed, copied into memory or notes"](../REGISTER.md#data)) |
| `memory/memory.json`, `notes/notes.jsonl`, snapshots, diffs, claims, verify files, reports, `out3/`, `audit/postings/*.txt` | public-derived | written by the agent from the bodies; notes quote posting text, with provenance and with email addresses removed (since 2544fb32) | laptop and fork | as above |
| `audit/audit.csv`, `experiment/labeling/labels.csv` | personal (Nishant U's judgments), published by choice | written by Nishant U | laptop and fork | as above |
| `approved/` (proposals, decisions, outcomes, approved files) | personal (Nishant U's decisions), published by choice | proposals: written by `propose`, run by Claude (c89a63d6 at 15:13Z, e278d802 at 15:26Z, f915046f at 15:34Z on 2026-12-12); decisions, refusal, revoke and the approved file: written by commands Nishant U ran | laptop and fork | as above |
| Priya Nair's résumé | synthetic | the course example persona | laptop and fork | as above |
| E5 and other constructed fixtures | synthetic, labeled CONSTRUCTED | written by hand or by tests ([EVALUATION: "E5 is CONSTRUCTED."](../EVALUATION.md#what-ran)) | laptop and fork | as above |
| Claude outputs (reviews, judges, MCP transcripts) | model output | redacted of local paths | laptop and fork; unredacted originals local only | as above |
| Real résumé, contacts, tracker, transcripts | personal | — | **laptop only, never in this folder** | never committed ([REGISTER: "never committed"](../REGISTER.md#data)) |

## Exclusions
- Anything behind a login, any POST, any host or path off the allow-list
  ([PLAN: Permissions](../PLAN.md#permissions-23)).
- No data about any other real person beyond the verbatim public responses ([REGISTER](../REGISTER.md#never)).
- The agent's runtime path calls no model: the filter and the claim checks are rule code. Claude did read
  posting text while building this project (for example, comparing descriptions for C16) and drafted most
  documents, so posting text has gone to a model provider outside the agent's own path.

## How the boundary relates to the action map
The data classes don't limit what code can do. The no-send guarantee rests on code: the allow-list in
`agent4/policy.py`, and no POST or send path in `agent4`/`agent5` ([action-surface-map.md](action-surface-map.md)).
What the boundary adds is which data may be written where. The `approved/` records hold decisions, not
data about people.

## Open items
- notes.jsonl stores full posting text, quoted. Some of it contains company boilerplate about named
  programs. It is public, but it is copied, which the REGISTER allows only as "derived" files. Nishant U
  should confirm this reading of the REGISTER.
- Retention is until the final grade ("expected January 2027"). Nobody has scheduled the deletion yet.

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **C3.** Before: `approved/` was "written by `agent5` commands that Nishant U ran". Claude ran all three `propose` commands.
- **C4.** Before: the inventory listed only `runs/**/raw/*.body`, the derived files and `approved/`. It now adds `out/**/raw`, `runs/2026-10-2*`, `seeded/`, `out3/`, `audit/` and the label files, and the full deletion rule from REGISTER, and it says git history is not reached by deletion.
- **A13.** Before: "no posting text goes to a model provider in the JS4/JS5 path". That is true of the runtime path only.
- **C5.** Before: "Because the only external data is public and read-only, the action map has no 'send' or 'publish' column the agent can reach." That was circular with the action map. The guarantee rests on code.
