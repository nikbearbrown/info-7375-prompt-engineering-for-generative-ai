# Link check

Produced by `python3 -m packet.linkcheck`. A packet of ten documents with no working links between them is ten islands, so every link is resolved and every citation that says what its target contains is opened and read.

- documents: **10**
- links resolved: **27**, failed: **4**
- "contains" assertions checked: **28**, failed: **2**

## Links that do not resolve

- `06-premortem.md` -> `../FRICTIONAL.md` (`../FRICTIONAL.md`) — does not resolve
- `07-evidence.md` -> `../reports/controlled-failure.md` (`../reports/controlled-failure.md`) — does not resolve
- `09-audit-note.md` -> `../SOURCES.md` (`../SOURCES.md`) — does not resolve
- `10-transfer-reflection.md` -> `../DECISION.md` (`../DECISION.md`) — does not resolve

## Citations whose target does not say what the citation claims

These are the failures a path-resolving link checker cannot see.

- `09-audit-note.md` cites `../SOURCES.md` as containing `what Claude contributed` — **target does not exist**
- `10-transfer-reflection.md` cites `../DECISION.md` as containing `one task handed to an agent more readily` — **target does not exist**

## Per-document

| document | links | assertions |
|---|---|---|
| `01-brief.md` | 6 | 3 |
| `02-data-boundary.md` | 3 | 2 |
| `03-action-surface.md` | 2 | 3 |
| `04-plan.md` | 2 | 2 |
| `05-gates.md` | 0 | 3 |
| `06-premortem.md` | 4 | 3 |
| `07-evidence.md` | 6 | 3 |
| `08-artifact.md` | 1 | 3 |
| `09-audit-note.md` | 1 | 3 |
| `10-transfer-reflection.md` | 2 | 3 |

