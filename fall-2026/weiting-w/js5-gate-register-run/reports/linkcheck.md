# Link check

Produced by `python3 -m packet.linkcheck`. A packet of ten documents with no working links between them is ten islands, so every link is resolved and every citation that says what its target contains is opened and read.

- documents: **10**
- links resolved: **33**, failed: **1**
- "contains" assertions checked: **28**, failed: **0**

## Links that do not resolve

- `07-evidence.md` -> `../reports/controlled-failure.md` (`../reports/controlled-failure.md`) — does not resolve

## Per-document

| document | links | assertions |
|---|---|---|
| `01-brief.md` | 6 | 3 |
| `02-data-boundary.md` | 3 | 2 |
| `03-action-surface.md` | 2 | 3 |
| `04-plan.md` | 2 | 2 |
| `05-gates.md` | 0 | 3 |
| `06-premortem.md` | 7 | 3 |
| `07-evidence.md` | 7 | 3 |
| `08-artifact.md` | 1 | 3 |
| `09-audit-note.md` | 3 | 3 |
| `10-transfer-reflection.md` | 2 | 3 |

