# data-boundary — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The inventory
of record is the REGISTER data table ([REGISTER: Data](../REGISTER.md#data)). This page summarizes it and
adds what JS5 created.

## Sources and classes (by the project's real policy)
| Source or file | Class | Provenance | Access | Kept / deleted |
|---|---|---|---|---|
| Verbatim board responses, `runs/**/raw/*.body` | public | GET from three allow-listed URLs, with sha256 and `fetched_at` in each `*.meta.json` | laptop and GitHub fork | until the final grade, then the run folders are deleted ([REGISTER](../REGISTER.md#data)) |
| A Faire employee's email inside Faire's posting text | public, but another person's data | inside the verbatim bodies only | not extracted, indexed or used | with the bodies ([REGISTER: "It is never extracted, indexed, copied into memory or notes"](../REGISTER.md#data)) |
| `memory/memory.json`, `notes/notes.jsonl`, diffs, claims, reports | public-derived | written by the agent from the bodies; notes quote posting text, with provenance | laptop and fork | as above |
| `approved/` (proposals, decisions, outcomes, approved files) | personal (Nishant U's decisions), published by choice | written by `agent5` commands that Nishant U ran | laptop and fork | as above |
| Priya Nair's résumé | synthetic | the course example persona | laptop and fork | as above |
| E5 and other constructed fixtures | synthetic, labeled CONSTRUCTED | written by hand or by tests ([EVALUATION: "E5 is CONSTRUCTED."](../EVALUATION.md#what-ran)) | laptop and fork | as above |
| Claude outputs (reviews, judges, MCP transcripts) | model output | redacted of local paths | laptop and fork; unredacted originals local only | as above |
| Real résumé, contacts, tracker, transcripts | personal | — | **laptop only, never in this folder** | never committed ([REGISTER: "never committed"](../REGISTER.md#data)) |

## Exclusions
- Anything behind a login, any POST, any host or path off the allow-list
  ([PLAN: Permissions](../PLAN.md#permissions-23)).
- No data about any other real person beyond the verbatim public responses ([REGISTER](../REGISTER.md#never)).
- The agent calls no model. The filter and the claim checks are rule code, so no posting text goes to a
  model provider in the JS4/JS5 path.

## How the boundary constrains the action map
Because the only external data is public and read-only, the action map has no "send" or "publish"
column the agent can reach ([action-surface-map.md](action-surface-map.md)). The `approved/` records are
the only personal class written by the agent's commands, and they hold decisions, not data about people.

## Open items
- notes.jsonl stores full posting text, quoted. Some of it contains company boilerplate about named
  programs. It is public, but it is copied, which the REGISTER allows only as "derived" files. Nishant U
  should confirm this reading of the REGISTER.
- Retention is until the final grade ("expected January 2027"). Nobody has scheduled the deletion yet.
