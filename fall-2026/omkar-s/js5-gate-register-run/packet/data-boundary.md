# 2. Data boundary

*Packet document 2 of 10. Previous: [brief](brief.md "says: The need, and whose it is"). Next: [action-surface-map](action-surface-map.md "says: Action-surface map"). Written by Claude Code, 2026-12-12.*

The full inventory, with where each item is stored, how long it is kept and how it is deleted, is [REGISTER.md §1](../REGISTER.md#1-data-every-source-and-file "says: Raw job-board responses"). The register's data version is [`register/register.json`](../register/register.json "says: omkar-real-resume"). This page is the boundary those rows sit inside.

## What crosses the boundary, by class

| class (by the course rule, not by what passes) | what | where it comes from |
|---|---|---|
| **public** | employers' job-board responses and everything derived from them | three allow-listed ATS hosts, GET only ([JS2 GATE §5](../../js2-loop-tools-diff/GATE.md#5-permission-policy-enforced-in-agentpolicypy-not-in-a-prompt "says: Method GET only")) |
| **synthetic** | the fictional persona; Claude's replies about public text; the 7 CONSTRUCTED evaluation items | written for the course, or model output, each labelled |
| **personal** | Omkar's decisions, his name and his writing | typed by him |
| **personal, outside the boundary** | Omkar's real résumé, contacts and tracker; the Claude Code transcripts | never enter this folder ([JS1 CONTRACT, Refuses](../../js1-contract-and-watch/CONTRACT.md#refuses "says: It never shows a real résumé on screen or on GitHub.")) |

## Exclusions, and how they are enforced

| excluded | enforced by |
|---|---|
| any host but `boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co` | exact-host allow-list in code (`js3/js2/policy.py`), unchanged since JS2 |
| any method but GET; credentials; cookies; redirects | the same policy |
| writes outside `state/ runs/ proposals/ approvals/ approved/ gate-log/ evalset/results/` | `js4/store.py`, `js5/store.py`, tested |
| a real résumé | the persona path is fixed to the fictional example (`js4/watcher.py` line 53) |

## What was checked, and what was not

**Checked:** Claude Code scanned 66 saved raw files on 2026-12-12 for email addresses and phone numbers. It found 3 addresses: two employers' role inboxes and `hr@example.com`, which is synthetic (a CONSTRUCTED JS4 pre-mortem fixture), and 0 phone numbers ([personal-data scan](../evidence/outputs/personal-data-scan.txt "says: distinct email addresses: 3")).

*Clarified by Claude Code on 2026-12-13 (review finding R-8, which Omkar judged genuine):* the 66 files are this folder's raw board files plus the JS4 runs and seed (the scan output says so in its header); 13 of them are in this folder today. The scan output gives no per-file count, so how many of the 1,515 postings in the closed-text scan each file holds is **not shown**. `hr@example.com` is not from an employer's board: it occurs in two raw files of the JS4 pre-mortem P3 runs (`../js4-plan-evidence-memory/runs/premortem-*-P3/G/raw/greenhouse-klaviyo.json.gz`), a CONSTRUCTED fixture, so calling it a "role inbox" was wrong; it is a synthetic address. Names of people inside posting text remain **unscanned** (an open limit). Local retention is now 30 days ([REGISTER §1](../REGISTER.md "says: local: 30 days after the last run")).

**Not checked:**
- names of people inside posting text;
- whether Claude's replies (synthetic) repeat any such name.

**Retention caveat:** anything pushed to the public course repo stays in git history after a deletion commit ([REGISTER.md §1](../REGISTER.md#1-data-every-source-and-file "says: not from history")).
