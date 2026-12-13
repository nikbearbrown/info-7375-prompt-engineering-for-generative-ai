# Implementation notes: where the build had to be more specific than APPROVAL.md

*Written by Claude Code on 2026-12-12, before the supervised run. APPROVAL.md (`7591cb64`) is not changed by this file: section 8 reserves changes for my own dated entries. Each note says whether it needs one.*

## Note 1: JS3 decides first; then the authorization screen

**What the code does** (`proposal.py`, `classify`):
1. JS3 v1.2 decides `confirmed`, `review` or `rejected`.
2. A `rejected` posting is **skipped** with JS3's reason, and its authorization wording is never read.
3. For a posting JS3 keeps, the authorization screen runs:
   - explicit incompatibility with the assumed status → **skip**;
   - wording that **may** exclude it → **escalate**;
   - otherwise → **propose**, with any missing sponsorship wording shown as *unknown*.

**Why:**
- **An escalation spends qualified human advice.** That is an international-student advisor's or an immigration attorney's time, and my own. It is worth spending only on a role I would otherwise pursue.
- **An irrelevant role can be skipped on relevance alone.** JS4's three export-control postings, for example "Optical Mechanical Engineer", are not target roles. JS3 rejects them as "no matching role", so their export-control wording is never reached. This is shown in `tests/test_proposal.py::test_js3_decides_first_so_an_irrelevant_export_control_role_is_skipped` (HISTORICAL, JS4 Day 2).
- **A relevant role with uncertain authorization must escalate,** never be skipped or proposed. This is shown with a SYNTHETIC "Machine Learning Engineer" posting carrying export-control eligibility wording (`test_export_control_eligibility_is_escalated`, evaluation case S06). Wrong version WV13 (uncertain authorization proposed instead) is caught.

**Where this differs from APPROVAL.md §6:** the evaluation table lists "HISTORICAL: JS4's 3 OpenAI export-control postings" under *Authorization uncertain → escalate*. Under the fixed order, the agent **skips** them, as not target roles.
- **My expected label for each case decides what counts as correct** (APPROVAL.md §6). If I label them `escalate`, the evaluation reports three disagreements.
- **Needs my dated entry in APPROVAL.md §8?** Only if I want §6's table to say this. Suggested wording, for me to accept, change or reject: *"2026-12-12: the evaluation table's export-control row applies to roles JS3 keeps. JS3 runs first, so a non-target role with export-control wording is skipped on relevance (review/IMPLEMENTATION-NOTES.md, note 1)."*

## Note 2: the evaluation's LIVE cases are chosen by a fixed rule

`evaluation_set.py build --live-run <id>` adds, after the run:
- the **first 5 proposed** items (review order);
- **up to 3 escalated** items;
- **5 seeded-random skipped** items (seed: the observation date).

This keeps the choice from favoring easy cases. It is my proposed rule, not a decision in APPROVAL.md. **Needs my acceptance**, or a different rule, before the LIVE cases are labeled.

## Note 3: the HISTORICAL "top of the queue" cases

The evaluation also includes the **10 items the agent put in batch 1 of the HISTORICAL dry run** on JS4's Day 2 data (`checks/build-2026-12-12/historical-dry-run.txt`, committed in `8a946392`). This is also a fixed rule: all ten, none picked by hand. It asks whether the agent's own top proposals are ones I would actually review for Priya. That is where a keyword-only match can embarrass the proposal, for example "Recruiting Analytics Data Engineer".

## Note 4: tests cannot reach the network

The tests are isolated by two independent layers:
- **The Python guard.** `tests/netguard/sitecustomize.py` blocks every socket connection, DNS lookup and `create_connection`. It is loaded into the test process by `tests/helpers.py`, under its own module name, because Anaconda's Python preloads another `sitecustomize`. It reaches every child Python process through `PYTHONPATH`, including workers a deliberately broken copy might start. Blocked attempts are logged.
- **The OS sandbox.** Verification runs use macOS `sandbox-exec`, denying all outbound network for the whole process tree.

**Why both:** in the first `wrong_versions.py` run (2026-12-12), WV9, the pause failing open, let a live run start worker processes. They stopped before any request only because the copy had no memory. The folder guard in `run_js5.live` (WV16) now prevents that, and these two layers block it even if that guard is broken.

**Needs my dated entry?** No. These are tests and tooling only.
