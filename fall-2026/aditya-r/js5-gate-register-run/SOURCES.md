# SOURCES: where everything came from, and who did what

## 1. Inherited code and data (all unchanged; hashes in [MANIFEST.sha256](MANIFEST.sha256))

- **How the copies were made:** with `git show <rev>:<path>` from a fresh clone of the course repository, not from the old local folder, whose Git worktree pointer is broken ([FRICTIONAL entry 1](FRICTIONAL.md#1-the-old-course-checkout-could-not-be-used-as-a-git-repository-claude--2026-12-10-034x-utc)).
- **What was compared:** the old local JS1–JS4 folders were compared with the posted trees and found identical.

| Source (folder at revision) | Files in JS5 | Use |
|---|---|---|
| my JS3 `fall-2026/aditya-r/js3-filter-tool-score/` at `a87097d7` (tree `46d8511f`) | `js3/{__init__,filter,text,boilerplate,corpus}.py`, `filters/v1.1.json`, `filters/boilerplate_segments.json`, `inherited/{__init__,rules,board,providers}.py`, `resume/priya-nair.resume.example.json` | the frozen filter, the text rendering, the parsers, the persona. `corpus.py` is present only because `boilerplate.py` imports it; JS5 never calls it. |
| my JS3 label files at `a87097d7` (`labels/dev_labels.csv`, `audit_a4_labels.csv`, `heldout2_labels.csv`) | `config/prior_labels.json` (**derived**: verbatim rows for the 11 keys that have a label: 9 from `dev_labels.csv`, 2 from `audit_a4_labels.csv`, none from `heldout2_labels.csv`) | prior human evidence shown to the reviewer; three eval expectations |
| my JS4 `fall-2026/aditya-r/js4-plan-evidence-memory/` at `936294af` (tree `6a84a0a2`) | `raw/live/…` (3 board captures, 2 per-job 404s, sidecars), `config/boards.json`, `config/watchlist.json` | the scope; the allow-list; the 15 carried-forward JS3 ids |
| my JS1 (`693b7d3b`) and JS2 (`2927a321`) | **no files copied.** Cited by path in [packet/plan.md](packet/plan.md). | the record/judgment split, the refusal list, the approval-binds-to-content rule, the endpoint allow-list |

Each artifact's role in the run is in [packet/plan.md, "What each earlier assignment contributes"](packet/plan.md#what-each-earlier-assignment-contributes-to-this-run).

## 2. External sources

| Source | Revision / date read | Used for |
|---|---|---|
| Course repo `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md`, `relative-quartile.md` | `origin/main` `d0cac55c` (2026-12-10); last changed `a8629ce1` | the policy, the frictional rubric, posting rules, quality criteria |
| Course `chapters/13-…`, `14-…`, `15-supervised-capstone.md`; `lessons/15-supervised-capstone/code/main.py` (`validate_packet`); `docs/instructor-decisions.md` | `d0cac55c` | gate, register and packet design; the ten artifact names (stem `pre-mortem`) |
| The JS5 assignment PDF (Canvas, printed 2026-12-09 22:30) | local; **not in the submission** | the source of truth. Its last sentence is cut off ([FRICTIONAL entry 2](FRICTIONAL.md#2-guidance-i-could-not-read-in-full-claude--2026-12-10)). |
| Greenhouse Job Board API documentation, `docs.greenhouse.io/job-board.html` | read 2026-12-10 (UTC) by a web-fetch agent | [REGISTER §1, endpoint terms](REGISTER.md#endpoint-terms) |
| Ashby public job posting API documentation, `developers.ashbyhq.com/docs/public-job-posting-api` (`updatedAt` 2026-10-23) | same | same |
| **Not used** | — | the Reallocation Engine; Madison (no link was given); the AI-policy video (only its summary page was read) |

## 3. Claude Code: what it contributed

- **Tool:** Claude Code 2.1.310 (`claude --version` on this machine), running in the VS Code extension, model `claude-opus-5-5`.
- **When:** one session, beginning on the evening of 2026-12-09 ET (2026-12-10 UTC).
- **How it worked:** Aditya gave one detailed instruction message at the start and reserved his judgments for one consolidated review. **Everything below was done by Claude Code**, at his instruction:
  - **Investigation:** read the PDF, the course guidance and JS1–JS4; made a fresh clone; verified the hashes; scanned the captures for authorization sentences and contact details; read S50's raw record.
  - **Specification:** wrote APPROVAL.md, the frozen evaluation set (13 real, 6 planted), the persona supplement (synthetic, pending Aditya), and REGISTER.md.
  - **Code:**
    - all of `js5/`: the screen, the proposal, the fingerprint, the gate, the independent checker, the planted defect and the CLI;
    - `scripts/check_claims.py`;
    - `scripts/clean_extract_check.sh` and `scripts/package.sh`;
    - **all tests in `tests/`.** **None of these tests were written by Aditya.**
  - **Runs:** the production run, the eval run and the controlled failure.
    - The first checker FAIL and its root cause were Claude Code's.
    - So was the order slip (FRICTIONAL entries 10, 11).
  - **Documents:** all ten packet documents, the claim graph, the README, this file, and the [Claude]-labeled FRICTIONAL entries. Aditya's own words are added only from his reply, and are labeled.
  - **Commits:** made under Aditya's git identity, with a `Co-Authored-By: Claude` trailer. Commit timestamps are real.

## 4. The audit reviewer

Two separate Claude Code agents, both read-only, both 2026-12-10. Each is **another instance of the same model family**, which is a limitation stated in the [audit-note](packet/audit-note.md):
1. **The packet review** of the frozen candidate `bee196ae`: 13 findings. Prompt: [`review/PROMPT.md`](review/PROMPT.md); report: [`review/REVIEW_2026-12-10.md`](review/REVIEW_2026-12-10.md).
2. **The PM-2 technical review**, with read-only access to the repository and git. Prompt: [`review/PM2_PROMPT.md`](review/PM2_PROMPT.md); report: [`review/PM2_REVIEW_2026-12-10.md`](review/PM2_REVIEW_2026-12-10.md).

No human reviewer other than Aditya was involved, and none is claimed.

## 5. Aditya Raj: what he actually contributed

**From earlier assignments, carried into this run (dated, his):**
- the JS3 blind labels, the v1.1 filter decision and the freeze (2026-11-25);
- the JS4 decisions: S50 kept as "conflicting" with Boston eligibility left unresolved; K6/K8 counted as independent (2026-12-06).

**In JS5 (2026-12-09/10):**
- **His instructions (2026-12-10).** He wrote the instruction message that set the scope, the constraints and the review protocol. He set the rule "Approval is solely for my personal review of the exact shortlist. It grants no authority to contact anyone or apply."
- **His consolidated review** (received 2026-12-10T04:59:23Z = 2026-12-09 23:59:23 EST). It is recorded verbatim in `decisions/D-20261210-01.json`, [audit-note §3, §5, §6](packet/audit-note.md), the [transfer-reflection](packet/transfer-reflection.md) and [FRICTIONAL A–C](FRICTIONAL.md#adityas-own-entries-from-his-consolidated-review-received-2026-12-10t045923z). In it he:
  - **ran three checks himself**, at 2026-12-09 23:52:14 EST: the fingerprint display, an independent read of S50's raw record, and the PM-1 replay;
  - **deferred** the proposal `da9e8562…`;
  - **accepted** A1–A6 and the register roles;
  - **chose** the X1 generator fix, and left the corrected proposal unapproved;
  - **decided** R1: ask course staff;
  - **accepted** the PM-1 recovery only, and **asked for** a second controlled failure;
  - **judged** all 13 findings genuine;
  - **wrote** the Gap Account, the NARROW decision, both transfer tasks and four FRICTIONAL observations;
  - **withheld** the sign-off.
- **What Claude Code ran, not Aditya:** the test suite, the claim recomputations, PM-2, and the ZIP checks.

## 6. The JS5 commit sequence (the order the packet's claims rely on)

All commits are on branch `aditya-r/js5-gate-register-run`. Times are UTC from `TZ=UTC git log`.

**To verify in the repository** (the ZIP has no `.git`):

```bash
TZ=UTC git log --reverse --format='%h %ad %s' --date=format-local:'%Y-%m-%dT%H:%M:%SZ' -- fall-2026/aditya-r/js5-gate-register-run
```

| Commit | UTC | What it fixes in time |
|---|---|---|
| `9396346d` | 2026-12-10T03:53:08Z | inherited inputs only; no JS5 code |
| `958505aa` | 03:57:36Z | **APPROVAL.md and the frozen eval set, before any JS5 code** |
| `74724134` | 04:09:18Z | first JS5 code and tests; the first checker FAIL; the **trial run of the plant (order slip)** |
| `4b298c0b` | 04:10:46Z | **pre-mortem P-a to P-f**, before the formal trigger |
| `c8302d52` | 04:12:22Z | the `failure` command, committed before it was run |
| `4b98cc9b` | 04:13:21Z | the formal trigger's evidence (trigger ran 04:12:22Z) |
| `2cce822b` | 04:15:10Z | REGISTER.md |
| `d2169f24` | 04:16:34Z | **final report draft v0, frozen before the claim graph** |
| `27d3a422` | 04:21:22Z | claim graph (orphan C12 removed) |
| `bee196ae` | 04:26:56Z | **frozen review candidate**, including the audit predictions AP1–AP6 |
| `fb09f8d5` | 04:39:26Z | the review received verbatim, **before any response** |
| `cab10573` | 04:50Z | responses to RF1–RF13 (revertible) |
| `1e962dd5` | after 04:59:23Z | Aditya's DEFER transcribed; X1 fix (S1.1); churn evidence |
| `61df12b7` | ~05:03Z | **PM-2 prediction**, before any PM-2 code |
| `b80fe7d2`, `7dba1834` | | PM-2 code; harness fix found by reading, before any run |
| `f09ef227` | after the 05:04:43Z run | PM-2 before-fix evidence |
| `6dcf5e35` | after the 05:06:21Z run | first PM-2 recovery |
| `d68a44e7` | | PM-2 technical review received verbatim |
| later commits | | revised PM-2 recovery; final packet. The final hash is in the Canvas text, because a commit cannot contain its own hash. |
