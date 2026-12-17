# REQUIREMENTS-MAP — every graded line, and where it is met

Ethan Gomes · INFO 7375 · 2026-12-17

One row per requirement of the final project. The last column names the exact file, test and evidence that meets it. It is
filled in as each part is built; an empty cell means not done yet.

## What "agentic" means here

| Requirement | Where it is met (file · test · evidence) |
|---|---|
| A loop that observes, decides, acts, records and stops, with designed exits | |
| A budget | |
| Tools it uses to act or look things up | |
| A permission policy enforced in code | |
| Memory or state (or a written reason it needs none) | |
| A stop condition that is not "the model said it was done" | |
| A human gate (approve, refuse, defer), bound to what the approver saw | |

## The packet (ten documents, linked; every link checked)

| Document | Where it is met |
|---|---|
| brief | |
| data-boundary | |
| action-surface map | |
| plan | |
| gates | |
| premortem (written before building) | |
| evidence (each result labeled: code inspection, fixture output, model output, human observation) | |
| artifact | |
| audit-note (predictions first, findings judged, failed cases, Gap Account) | |
| transfer-reflection (ship, narrow, defer or stop) | |
| Every link opened and confirmed | |

## What the system must demonstrate

| Requirement | Where it is met |
|---|---|
| Runs from a fresh clone, with exact commands and a toolchain list | |
| Held-out cases set aside before tuning (development versus held-out) | |
| At least five deliberate failure cases | |
| An honest statement of what the sample can and cannot show | |
| A controlled failure: predicted, triggered, caught by an independent check, reviewed recovery | |
| The gate device: the contract and tests written before Claude implemented | |
| The sign-off: checked, how, not checked, not claiming, signed or withheld | |
| The driver's seat: what Claude did, what I did, why that part stays mine | |
| The stranger run (`STRANGER-RUN.md`) | |
| The demo (five minutes or less; the loop, tools and human gate shown) | |
| Privacy: synthetic or public data; other people's data, consent, contest | |

## What to submit

| Item | Where it is met |
|---|---|
| README.md (what it is, language, toolchain, exact commands, what ran, what did not, what changed since October) | |
| The code and tests | |
| Saved evidence and raw outputs | |
| The recording: its link, filename and SHA-256 (the MP4 kept out of GitHub) | |
| SOURCES.md (what I used, what I wrote, what Claude contributed, third-party licenses) | |
| FRICTIONAL.md | |
| Canvas: the zip, the GitHub folder link, the final commit hash, the run instructions | |
| Left out: caches, credentials, private data | |
