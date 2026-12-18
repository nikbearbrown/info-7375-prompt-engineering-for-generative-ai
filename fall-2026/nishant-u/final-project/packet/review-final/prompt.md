You are auditing a supervised job-search agent's evidence packet (INFO 7375, Chapter 15). List concrete findings: claims not supported by the evidence shown, gaps in the gate or register, overstated conclusions, inconsistencies between documents. For each: what is wrong, where (file and section), and why it matters. Be specific; do not praise.

The documents follow, each between BEGIN FILE and END FILE markers, with its path in the folder.

===== BEGIN FILE: README.md =====
# Final Project: a supervised job-board agent with a human gate (nishant-u)

*Drafted by Claude Code on 2026-12-18 from the records in this folder, for Nishant U to review. Sections
marked **TO BE WRITTEN BY NISHANT** are for Nishant U to write. The JS5 README is in commit `58329bed`
(branch `nishant-u-js5`).*

## What it is

An agent watches three public job boards for a fictional data-analytics graduate, Priya Nair
(synthetic résumé, `data/resume.example.json`): Faire and Instacart on Greenhouse, and Poshmark on Ashby.
It keeps a versioned memory of every posting, records every claim with the posting text behind it, and
proposes a shortlist. One effect is possible: writing an approved shortlist, `approved/<id>.md`. That
happens only after Nishant U approves the exact batch they reviewed, and only if every posting in it is
still live and unchanged at that moment. The agent sends GET requests only, to allow-listed URLs. It
never applies, emails, messages or logs in, and its runtime path calls no model.

## Where each agentic part lives

| Required part | Where | Evidence |
|---|---|---|
| **Loop** (observe, decide, act, record, stop) with designed exits and a budget | `agent4/run.py` (P1 snapshot → P10 recount, [PLAN.md](PLAN.md#steps-inputs--outputs-permissions)); `python -m agent5 run --live` checks PAUSE first | exits `complete` / `incomplete` / `halt`; budgets in `config/budgets.json`, refused unless equal to [PLAN.md](PLAN.md#budgets-per-run-5-8-22): 10 requests, 60 s, 6 per-job checks, 1 retry |
| **Tools** with a **permission policy enforced in code** | `agent4/http.py` (GET only), `agent4/policy.py` (`ALLOWED`; Stitch Fix and Rent the Runway only for `purpose="heldout-transfer"`) | `tests/test_js4_policy*.py`, `tests/test_final_allowlist.py` |
| **Memory / state** | `memory/memory.json` (version 8), snapshots and diffs per run, `notes/notes.jsonl`, `approved/` | version check in a lock ([PREMORTEM.md](PREMORTEM.md#failure-1-lost-update)) |
| **Stop condition** not "the model said so" | budget exhaustion, PAUSE file, halt rules, the 48-hour proposal expiry, one decision per review-page session | `tests/test_js5_cli_run.py`, `tests/test_js4_*` |
| **Human gate** bound to what the approver saw | `agent5/gate.py`, `agent5/attention.py` (batch of 8, fingerprinted), `agent5/review_page.py`, `agent5/recheck.py` (live re-check at apply) | [APPROVAL.md](APPROVAL.md), [CONTRACT-FINAL.md](CONTRACT-FINAL.md); `tests/test_js5_gate.py`, `tests/test_final_apply_recheck.py`, `tests/test_final_review_page.py` |

## What changed since the October pitch

The pitch is `fall-2026/nishant-u/final-project-film/PROJECT-BRIEF.md` (commit `aed18efc`, 2026-10-14).

| The pitch said | What exists now |
|---|---|
| A recomputable rule verdict "beside Claude's judgment" | JS1 had a Claude judge (`agent/claude_judge.py`). The JS4/JS5/final runtime path calls **no model**: filter and claim checks are rule code. Claude Code built and documented the project. **Why it changed: TO BE WRITTEN BY NISHANT** |
| Claims labelled supported / contradicted / insufficient | Claims carry the verdicts `verified` or `contradicted`, with a quote or trace reference. Memory holds 100 and 18. No claim in memory has the label "insufficient" |
| A hiring manager runs one command on saved data | No single command. The offline commands are listed below |
| An MCP tool server | Built in JS3 (`mcp_server/`, [MCP-EVALUATION.md](MCP-EVALUATION.md)). The final agent does not use it |
| A held-out evaluation with at least 5 deliberate failures | 20 held-out postings ([EVALUATION-FINAL.md](EVALUATION-FINAL.md)) and 10 deliberate failure cases ([DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md)) |
| A predicted and triggered controlled failure | JS5's controlled failure ran on 2026-12-12 ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)). The final project's ran on 2026-12-18: the real live trigger was approved (both postings live, prediction wrong); the failure and recovery were then shown SIMULATED in a snapshot ([CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md)) |
| A stranger runs the README | Not yet. Claude Code tested from a clean clone ([STRANGER-RUN.md](STRANGER-RUN.md)) |
| Retail and e-commerce boards | Faire, Instacart, Poshmark. Stitch Fix and Rent the Runway were added only for the held-out transfer test (PLAN.md amendment 2026-12-17) |

## What the final project added on top of JS5

- **Redaction**: a Faire employee's email address was removed from the 10 raw files that held it
  ([REDACTION.md](REDACTION.md)). Older branches js1–js5 still contain it in their history.
- **Contract before code**: [CONTRACT-FINAL.md](CONTRACT-FINAL.md), Nishant U's four expectations, committed
  before any new code.
- **A. Live re-check at apply** (`agent5/recheck.py`): any approved posting that is gone, changed or
  unverified refuses the apply with "The approved batch is no longer valid. Require a fresh review and
  approval." A whitespace bug in it was found and fixed on 2026-12-18 (commits `da8b26a1`, `a39506ca`).
- **B. Authorization at propose**: postings that require US work authorization without sponsorship are
  skipped, with a note to ask a school international-student adviser (DSO).
- **C. Local review page** (`python -m agent5 review-page`): 127.0.0.1 only. It shows location,
  seniority/years, sponsorship text and skills for each posting, and records which postings were opened, as
  information only.
- **D. Deliberate failures**: 10 cases, expected results committed before running. 7 of 10 matched
  ([DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md)).
- **E. Held-out evaluation**: 20 postings captured on 2026-12-17 and labelled blind by Nishant U
  ([RUBRIC.md](RUBRIC.md)), then judged once: 20 of 20 agree. All 20 labels are "not fit", so this set
  can only measure wrong keeps, not missed fits ([EVALUATION-FINAL.md](EVALUATION-FINAL.md)).

## Language and toolchain

- **Language:** Python 3.12 (tested on 3.12.10), **standard library only**. Nothing to install.
- **Tests:** `unittest`.
- **Git:** any recent version. Some saved paths are long, so clone with `core.longpaths=true` on Windows.
- **Platform tested:** Windows 11, Git Bash. The commands are POSIX shell. Not tested on macOS or Linux;
  there, `python` may be called `python3`.
- **Review-page port:** with no `--port`, the page picks a free port. On Nishant U's Windows machine port
  8765 is blocked (found 2026-12-18), so pass another one, e.g. `--port 5050`.
- **Clone size:** the whole course repository is cloned (2 min 40 s on the clean-clone test).
- **Network:** only `python -m agent5 run --live`, `python -m agent5 apply --live` and
  `python -m heldout.capture --live`. Everything else is offline.
- **Line endings:** `.gitattributes` keeps run evidence byte-exact (`-text`), so the sha256 values in the
  meta files match the committed bodies.

## Commands from a fresh clone

Tested from a clean clone by Claude Code on 2026-12-18 ([STRANGER-RUN.md](STRANGER-RUN.md)).

```bash
# <repository URL>: the fork that holds the nishant-u-final branch, once it is pushed
git clone -c core.longpaths=true --branch nishant-u-final <repository URL> info7375
cd info7375/fall-2026/nishant-u/final-project

# 1. All tests (JS1 to final), offline
python -m unittest discover -s tests -t .

# 2. The held-out labels are complete (20 of 20 labelled; reads heldout/kit-20/answers.csv)
python -m heldout.kit check

# 3. The held-out evaluation runs once. It already ran, so this refuses. The sealed mapping is
#    local only (git-ignored); the result is EVALUATION-FINAL.md and heldout/evaluation-final.json.
python -m heldout.evaluate_final --guess 2

# 4. The deliberate-failure cases, offline. This rewrites runs/2026-12-17-deliberate/results.json;
#    `git diff` should then show only the ran_at line.
python runs/2026-12-17-deliberate/run_cases.py
git diff --stat -- runs/2026-12-17-deliberate/results.json

# 5. A scratch root (git-ignored: runs/scratch-*/), so nothing below touches the real memory or approved/
mkdir -p runs/scratch-final/runs
cp -r memory approved data config PLAN.md runs/scratch-final/
cp -r runs/2026-12-12-r7-live runs/scratch-final/runs/

# 6. A proposal from the Dec 12 run, and its review batch (8 entries and the 12 characters to type)
python -m agent5 --root runs/scratch-final propose --run-id 2026-12-12-r7-live
P=$(ls -t runs/scratch-final/approved/proposals/*.json | head -1)     # the proposal just written
python -m agent5 --root runs/scratch-final review --proposal "$P"

# 7. The review page for that proposal (opens on 127.0.0.1; stop with Ctrl+C)
python -m agent5 --root runs/scratch-final review-page --proposal "$P"

# 8. The JS5 records that re-run offline (read only)
python runs/2026-12-12-d4-sandbox/demo.py
python runs/2026-12-12-eval/authorization_check.py
python runs/2026-12-12-eval/mutants_report.py

# 9. The packet link check
python -m agent5.linkcheck packet --root .

# Clean up
rm -rf runs/scratch-final
```

Decisions (approve, refuse, defer, escalate, revoke) are Nishant U's. Their form and the live commands are
in [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md#steps). Do not run `--live` commands unless
you mean to send requests to the boards.

## What ran, and what did not

**Ran (and where the record is):**
- Held-out capture, live, by Claude Code on 2026-12-17 at 23:46:51–53Z: 5 GET requests to list endpoints,
  no retries ([heldout/LOG.md](heldout/LOG.md)).
- Blind labels for 20 postings, by Nishant U, committed `37d9ce5c` before unsealing.
- Deliberate failure cases, offline, 2026-12-18T00:44:04Z: 7 of 10 as expected
  (`runs/2026-12-17-deliberate/results.json`).
- Held-out evaluation, once, 2026-12-18T00:48:45Z: 20 of 20 agree; guess 2 disagreements, actual 0
  ([EVALUATION-FINAL.md](EVALUATION-FINAL.md)).
- Controlled-failure dry run in a temporary copy with a SIMULATED approval and replay. It found the
  whitespace bug ([CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md#what-the-dry-run-showed-temporary-copy-simulated-approval-deleted-afterwards)).
- Final controlled failure, 2026-12-18: the real trigger (Nishant U, `apply --live` on `d-2026-12-17-01`,
  04:46:21Z) was **approved**: 2 live per-job GETs, both 200 and unchanged, so the prediction that one had
  closed was wrong. The refusal (`recheck_gone`) and a reviewed recovery were then run **SIMULATED** in the
  git-ignored snapshot (`runs/2026-12-18-controlled-failure-SIMULATED/`,
  [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)).
- Full test suite and packet link check (counts in [packet/evidence.md](packet/evidence.md#final-project-update-2026-12-18)).
- Clean-clone test by Claude Code ([STRANGER-RUN.md](STRANGER-RUN.md)).
- From JS5 (2026-12-12): the live run r7, the JS5 controlled failure, decisions d-01 (refused by the gate,
  revoked) and d-02 (applied), the first audit.

**Did not run (yet):**
- A real closure caught live: no approved posting had closed, so the refusal exists only SIMULATED.
- A stranger run.
- The demo recording (script: [DEMO-SCRIPT.md](DEMO-SCRIPT.md)).
- A final-project audit review. Predictions come first, and they are Nishant U's
  ([packet/audit-note.md](packet/audit-note.md#final-project-update-2026-12-18)).
- No live run since 2026-12-12. Memory is at version 8.

## Where each required artifact is

| Brief item | File |
|---|---|
| README | this file |
| The ten-document packet | [packet/](packet/): [brief](packet/brief.md), [data-boundary](packet/data-boundary.md), [action-surface-map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit-note](packet/audit-note.md), [transfer-reflection](packet/transfer-reflection.md); [LINK-CHECK](packet/LINK-CHECK.md) |
| The gate (contract and tests before code) | [CONTRACT-FINAL.md](CONTRACT-FINAL.md), [APPROVAL.md](APPROVAL.md); the commit list below |
| Held-out evaluation | [EVALUATION-FINAL.md](EVALUATION-FINAL.md); [heldout/RULES.md](heldout/RULES.md); [RUBRIC.md](RUBRIC.md) |
| Deliberate failures | [DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md) |
| Controlled failure | [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md) (not yet run); JS5's: [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) |
| Stranger run | [STRANGER-RUN.md](STRANGER-RUN.md) |
| Demo | [DEMO-SCRIPT.md](DEMO-SCRIPT.md); recording, link, filename and SHA-256: **TO BE ADDED BY NISHANT** |
| SOURCES.md / FRICTIONAL.md | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |
| Redaction record | [REDACTION.md](REDACTION.md) |

## Final-project commits, in order

| Commit | Subject |
|---|---|
| `df100bc7` | Final: start from JS5 58329bed, Faire contact email redacted |
| `51db9ed4` | Final: redaction fallout fixed (test and hash mapping) |
| `48bb4f5e` | Final: my label rubric, before the held-out sample |
| `a040a27b` | Final: allow-list amendment for the held-out transfer test (stitchfix, renttherunway) |
| `a0b00937` | Final: held-out rules frozen before capture |
| `88183023` / `43e1f3f4` | held-out capture: tests, then code |
| `09ff0789` / `9b3c8ce0` | blind kit: tests, then code |
| `90cbaef2` | Final: held-out capture and blind kit (sealed mapping not committed) |
| `91ed0a06` | Final: held-out rules amended to 20 postings (10/6/4, no top-ups) |
| `c4ca3280` / `5f13f61d` | kit for the 20-posting amendment: tests, then code |
| `d0a1c09c` | Final: amendment records the 35-kit was seen and the 20 drawn by rule only |
| `c13c37f1` | Final: 20-posting blind kit (drawn by rule from the committed captures) |
| `37d9ce5c` | Final: my blind labels for the 20 held-out postings |
| `0b41e182` | Final: my expected behaviour, before the code |
| `3efd324b` / `bee4da80` | A: apply re-check, tests then code |
| `f3f5aa21` / `bbfc59c0` | B: propose-time authorization, tests then code |
| `d0740fc5` / `ff5ad541` | C: review page, tests then code |
| `d3ea464c` / `cb7e91ef` | D: one-posting judge, tests then code |
| `c6711547` / `469a73b9` | D: deliberate-failure cases before running, then the run |
| `b1aad075` / `b74ad044` / `54f257ec` | E: evaluation tests, code, then the single run |
| `b677d063` / `de4fa1ac` | SIMULATED replay fallback: tests, then code |
| `da8b26a1` / `a39506ca` | A fix: whitespace tests, then the fix |
| `a899ee2a` | controlled-failure steps prepared, not run |
| later | this README, the packet updates, SOURCES, STRANGER-RUN, DEMO-SCRIPT (see `git log`) |
| `ce9e32eb` / `f867afb3` | Nishant U's controlled-failure prediction, then a note, each committed alone before the trigger |
| `35ef599d` / `78008ab6` | Nishant U's refusal of 6, then decision `d-2026-12-17-01` and its proposals |
| `bc15696e` / `09fa2ad3` | the real trigger's records (approved), then the real result |
| `0ad02e11` | SIMULATED fallback refusal and SIMULATED fresh check |
| `6a898771` / `3d267dd0` | `replay_fallback --nothing-gone`: tests, then code |
| `7d5f4304` / `737884e7` | SIMULATED recovery: Nishant U's decision, then its apply |
| `499f83b9` / `f7d76232` | controlled-failure Results in eight steps; step 7 recovery |

## Sign-off — Final Project

**TO BE WRITTEN BY NISHANT**: Checked, How, Cleared by, Not checked, Not claiming, Signed or withheld.
The JS5 sign-off (2026-12-12) is in commit `58329bed`. Facts Claude Code collected that may help, none of
them decided for you:

- Tests: the full suite count is in [packet/evidence.md](packet/evidence.md#final-project-update-2026-12-18).
  Every final-project feature had its tests committed before its code (commit list above). Claude Code
  wrote all of those tests from your CONTRACT-FINAL.md.
- Checks no longer open from the JS5 list: (1) authorization now runs at propose (B); (5) apply now
  re-reads the boards (A). The Faire address is now redacted in this folder, but not in older branches.
- Still open from the JS5 list: (3) the approver name is typed, not authenticated; (7) no network capture
  shows GET only; (8) the pay and sponsorship producer bugs; (4) the old list hashes at apply.
- New: the live per-job text comparison has never been checked against a saved per-job body; the agent
  has no seniority rule (F6, F8) and reads people-manager words only in titles (F9); the held-out labels
  are all "not fit".

## The driver's seat

What Claude did and what Nishant U did is listed in [SOURCES.md](SOURCES.md). **Why that part stays
yours: TO BE WRITTEN BY NISHANT.**
===== END FILE: README.md =====

===== BEGIN FILE: packet/brief.md =====
# brief — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet (Chapter 15). Drafted by Claude on 2026-12-12 from earlier JS1–JS5 work, for
Nishant U to review. The packet links to the earlier documents instead of copying them, and every link
was opened by `python -m agent5.linkcheck` ([LINK-CHECK.md](LINK-CHECK.md)).

## Need
One job seeker needs a short, reviewable list of public job postings that fit a data/ML profile, with
each claim about a posting (new, location, remote, sponsorship, pay) traced to the posting's own text.
The job seeker is fictional: Priya Nair, from a synthetic résumé
([REGISTER: "Priya Nair's résumé (data/resume.example.json and its copies)"](../REGISTER.md#data)).

## Owner and the people affected
- **Owner and only approver:** Nishant U
  ([REGISTER: "Nishant U only (APPROVAL.md). Claude, Claude Code and automation never approve."](../REGISTER.md#owner-and-purpose)).
- **Affected:** the three employers whose public board APIs are read, and one Faire employee named in
  posting text. None of them consented ([REGISTER](../REGISTER.md#people)). The fictional job seeker
  cannot consent, and nothing here rests on her agreement.
- **Who decides a work-authorization question:** a school international-student adviser (DSO), never
  the agent ([REGISTER: "Deferral case: stop and ask a person"](../REGISTER.md#deferral-case-stop-and-ask-a-person)).

## Success, as an observable state
Success is a state that can be inspected:
1. `approved/<id>.md` is written only when a decision recorded under the name "Nishant U", with the
   first 12 characters of the batch fingerprint typed, still matches a batch rebuilt from current memory
   at the moment of `apply` ([gates.md](gates.md)). The file is then kept as a record. It is not updated
   or withdrawn when memory changes later, so it describes the batch at apply time only.
2. Every claim in the final report has a record ([CLAIMS.md](../CLAIMS.md#the-graph)).
3. Nothing was sent, submitted or posted anywhere by the agent ([action-surface-map.md](action-surface-map.md)).

Observed so far: `approved/d-2026-12-12-02.md`, 8 postings ([artifact.md](artifact.md)). Evidence is in
[evidence.md](evidence.md).

**Unacceptable results:** an approved file written without Nishant U's matching decision; any claim on the
shortlist without evidence; any request outside the allow-list; any real personal data in the folder.

## Non-purpose
The agent does not apply, email, message or log in, and does not use a real résumé
([REGISTER: "The agent never: applies, emails, messages or logs in anywhere"](../REGISTER.md#never)). It
does not judge whether a person may work under a visa restriction. It does not rank people, and it does
not decide for anyone which jobs to apply to. The shortlist is a proposal that Nishant U acts on, or not.

## Decision scope
The agent may read three public boards, keep a versioned memory, and propose. Approving, refusing,
deferring, escalating and revoking are Nishant U's. The gate enforces the name "Nishant U", which is typed,
not authenticated
([APPROVAL: "Claude, Claude Code and automation may never approve"](../APPROVAL.md#the-approval-predicate)).
Earlier scopes: JS1's contract ([CONTRACT](../CONTRACT.md#in)), JS4's goal ([PLAN](../PLAN.md#goal)).

## When this workflow would be inappropriate
- For a real job seeker without that person's consent and their own review of every claim.
- For any decision about work authorization (a DSO's question, above).
- When a board's terms change to forbid automated reads, or the endpoints need a login.
- As evidence that a job is open today. "Live" means "on the list at the last run"
  ([CLAIMS, the orphan claim](../CLAIMS.md#the-orphan-claim-removed-by-narrowing)).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **A11, Success 1.** Before: "`approved/<id>.md` exists only for a batch whose fingerprint Nishant U typed, and only while a batch rebuilt from current memory still has that fingerprint." The file is not withdrawn when memory changes, and a 12-character prefix is typed, not the fingerprint.
- **A10, Decision scope.** Before: "Only Nishant U approves, refuses, defers, escalates or revokes, and the gate enforces it." The gate checks a typed name.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

What changed for the final project, on top of the JS5 text above:

- **Scope.** The same three boards and the same one effect, `approved/<id>.md`. Stitch Fix and Rent the Runway
  were read once, on 2026-12-17, as list GETs for the held-out transfer test only
  ([PLAN.md amendment 2026-12-17](../PLAN.md); [heldout/LOG.md](../heldout/LOG.md)).
- **Success 1, revised by code.** `apply` now also re-checks every posting in the approved batch live before
  writing. A gone, changed or unverified posting refuses: "The approved batch is no longer valid. Require
  a fresh review and approval." ([CONTRACT-FINAL.md](../CONTRACT-FINAL.md), item 1; [gates.md](gates.md#final-project-update-2026-12-18)).
- **The DSO question at propose.** A posting that says it requires authorization to work in the US without
  sponsorship is skipped at propose time, with a note to ask a school international-student adviser (DSO)
  ([CONTRACT-FINAL.md](../CONTRACT-FINAL.md), item 2).
- **People affected.** The Faire employee's address is now redacted in this folder ([REDACTION.md](../REDACTION.md)).
  The older branches js1–js5 still contain it. The Stitch Fix list held 20 addresses, which were replaced
  before saving ([heldout/LOG.md](../heldout/LOG.md)).
- **Evaluation.** 20 held-out postings, all labelled "not fit" by Nishant U, judged once: 20 of 20 agree.
  The set can only measure wrong keeps, not missed fits ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).
- **Non-purpose and inappropriate uses:** unchanged from the JS5 text above.
===== END FILE: packet/brief.md =====

===== BEGIN FILE: packet/plan.md =====
# plan — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The run itself
follows JS4's plan unchanged ([PLAN.md v2](../PLAN.md#goal)). JS5 adds the steps after the run, and those
steps invoke the gates.

## Steps of one run (JS4, unchanged)
P1 snapshot → P2 fetch boards → P3 diff → P4 per-job checks → P5/P6 claims and checks → P7 proposal →
P8 commit memory → P9 report → P10 recount ([PLAN: Steps](../PLAN.md#steps-inputs--outputs-permissions)).
Each edge carries evidence a stranger can test ([PLAN: Evidence on the edges](../PLAN.md#evidence-on-the-edges-a-stranger-can-test-each)),
and each claim type has a check that fails differently
([EVIDENCE-MATRIX](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11)).

## Steps after the run (JS5)
| Step | Command | Produces | Depends on | Gate? |
|---|---|---|---|---|
| A1 propose | `python -m agent5 propose --run-id <run>` | `approved/proposals/<run>-<fp12>.json`, excluding refused keys | memory, the run's raw meta, outcomes.jsonl | no |
| A2 review | `python -m agent5 review --proposal …` | prints 8 entries (round-robin) and the 12-character prefix | A1 | no |
| A3 decide | `approve` / `refuse` / `defer` / `escalate` | `approved/decisions/<id>.json` or an outcomes line | A2, by Nishant U | records only |
| A4 apply | `python -m agent5 apply --decision <id>` | `approved/<id>.md`, or a logged refusal | A3 approve, plus **current** memory and refusals | **yes** ([gates.md](gates.md)) |

## Stop conditions
- **PAUSE** in the folder: `run`, `propose`, `evaluate` and `apply` refuse. `approve` can still record a
  decision, which `apply` then refuses ([REGISTER: Amendments](../REGISTER.md#amendments)).
- **Halt, defer, refuse** inside a run, as in JS4 ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).
  "Incomplete" is now the normal exit, because the per-job backlog is larger than the budget
  (JS4's FRICTIONAL.md, entry "2026-11-29 — R6: the backlog is real, and 'incomplete' is now the normal exit", at commit `fb983140`).
- **Expiry:** [APPROVAL: "48 hours after the proposal is created, or earlier if a later run changes the memory record of any posting on it"](../APPROVAL.md#the-proposal).
  The code enforces the 48 hours directly. It enforces "or earlier" only at `apply`, through the fingerprint,
  because every live run changes `last_seen`.

## Budgets
- Per run: 10 requests, 60 seconds, 6 per-job checks, 1 retry ([PLAN: Budgets](../PLAN.md#budgets-per-run-5-8-22)).
- Per review: an attention budget of 8 entries ([APPROVAL: Attention budget](../APPROVAL.md#attention-budget)).

## Replanning triggers
- **The gate refuses at apply:** never retry the same decision. Build a new proposal from the new memory,
  review it, then approve or refuse. This was done once
  ([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)).
- **An evaluation disagreement:** recorded, not patched with a rule
  ([EVALUATION: Disagreements](../EVALUATION.md#disagreements-stated-plainly)).
- **A new claim producer bug** (the one-"$" pay range): documented. A fix would be a new FILTER/claims
  version, decided by Nishant U ([CLAIMS](../CLAIMS.md#the-graph), row C7).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **B1.** Before: "a proposal expires 48 hours after creation". APPROVAL's "or earlier" clause was missing.
- **B7.** Before: "PAUSE in the folder: run and apply refuse". It now matches the code and the REGISTER amendment.
- **Link fix, 2026-12-12 (after the audit):** FRICTIONAL.md in this folder is now JS5's log, so the R6-backlog link points to JS4's FRICTIONAL.md at commit `fb983140` instead.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

Steps added in the final project:

| Step | Command | Produces | Gate? |
|---|---|---|---|
| A4 apply (revised) | `python -m agent5 apply --decision <id> --live` | gate check → live re-check → `approved/<id>.md`; any failure is logged to `outcomes.jsonl` | **yes**, then the re-check |
| H1 freeze rules | [heldout/RULES.md](../heldout/RULES.md), commit `a0b00937` (amended `91ed0a06`) | seed, groups, label → verdict map | no |
| H2 capture | `python -m heldout.capture --live` | raw list bodies, `capture.json` | no |
| H3 kit | `python -m heldout.kit build` / `check` | `heldout/kit-20/`, a sealed mapping | no |
| H4 labels | Nishant U fills `answers.csv` | commit `37d9ce5c` | human step |
| H5 unseal, judge once | `python -m heldout.evaluate_final --guess 2` | [EVALUATION-FINAL.md](../EVALUATION-FINAL.md) | refuses a second run |

- **New refusal paths at apply:** `recheck_required` (neither `--live` nor a replay), `recheck_gone`,
  `recheck_changed`, `recheck_unverified`. The replanning trigger for each is the same: a fresh run, a fresh
  proposal and a fresh review. The decision is never retried.
- **Re-check budget:** the same `config/budgets.json`: W-GH 6 per-job checks and 1 retry, W-ASHBY 1 list. An
  8-entry batch with more than 6 Greenhouse postings cannot be fully re-checked and is refused as
  `unverified` (`tests/test_final_apply_recheck.py`).
- **"No tuning after this":** after the held-out run, any change to the judge is development. The whitespace
  fix of 2026-12-18 is in `agent5/recheck.py`, which the held-out judge does not use.
===== END FILE: packet/plan.md =====

===== BEGIN FILE: packet/data-boundary.md =====
# data-boundary — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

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

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

New data in the final project, by the same policy:

| Source or file | Class | Provenance | Access | Kept / deleted |
|---|---|---|---|---|
| `runs/2026-12-17-heldout-c1/`, `-c2/` raw list bodies | public | 5 list GETs on 2026-12-17 ([heldout/LOG.md](../heldout/LOG.md)); 20 addresses in the Stitch Fix list replaced by `[email removed]` before saving, original bytes not kept | laptop; fork once pushed | as above |
| `heldout/kit-20/KIT.md` | public-derived | built from those bodies; ids and URLs hidden | laptop; fork once pushed | as above |
| `heldout/kit-20/answers.csv` | personal (Nishant U's labels), published by choice | written by Nishant U, commit `37d9ce5c` | laptop; fork once pushed | as above |
| `heldout/sealed/mapping-20.json` | internal | written by `heldout.kit build` | **laptop only** (git-ignored); only its sha256 is committed | delete with the local clone |
| `EVALUATION-FINAL.md`, `heldout/evaluation-final.json` | public-derived plus Nishant U's labels | `python -m heldout.evaluate_final`, run once | laptop; fork once pushed | as above |
| Review-page decision records (`views`, `opened_keys`) | personal (what Nishant U opened, and for how long) | written by `agent5/review_page.py` when used; none exists yet | laptop | as above |
| `runs/scratch-*/` | copies of the above | README and controlled-failure commands | laptop only (git-ignored) | delete after use |

- **Redaction.** The Faire employee's address was replaced in the 10 raw files that held it. Before and after
  hashes are in [REDACTION.md](../REDACTION.md). JS5's row above ("inside 10 verbatim raw files") describes the
  state before 2026-12-17. The address is still in the history of the js1–js5 branches, which are on the fork.
- **Open items carried over:** the notes.jsonl reading and the scheduled deletion (above) are still open:
  **TO BE WRITTEN BY NISHANT**.
===== END FILE: packet/data-boundary.md =====

===== BEGIN FILE: packet/action-surface-map.md =====
# action-surface-map — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Capability is
what the code can do. Authority is who may make it happen.

| Action | Kind | Capability (code) | Authority | External or irreversible? |
|---|---|---|---|---|
| GET three board lists, plus per-job GETs on Greenhouse | read, external | `agent4/policy.py` `ALLOWED` ([PLAN: Permissions](../PLAN.md#permissions-23)); budgets 10 requests, 60 s, 6 per-job checks ([PLAN](../PLAN.md#budgets-per-run-5-8-22)) | Nishant U starts `python -m agent5 run --live`; PAUSE blocks it ([REGISTER](../REGISTER.md#owner-and-purpose)) | External traffic to employers' APIs. A request cannot be taken back. |
| Write `runs/<run_id>/`, `memory/memory.json`, `notes/notes.jsonl` | write, local | P7/P8 with a version check in a lock ([PLAN: Steps](../PLAN.md#steps-inputs--outputs-permissions)) | the run, under PLAN.md | Versioned. A stale write is rejected, not merged ([PREMORTEM: lost update](../PREMORTEM.md#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay)). |
| Write `approved/proposals/*.json` | propose | `python -m agent5 propose` | anyone running it. A proposal authorizes nothing. | No |
| Write `approved/decisions/<id>.json` | record a decision | `python -m agent5 approve` accepts any name and records it | **Nishant U only**. Enforced at apply, not at approve: the gate refuses any other approver name ([gates.md](gates.md)). | No; revocable |
| Write `approved/outcomes.jsonl` (revoke) | record | `python -m agent5 revoke` | Nishant U only (`--by`) | No |
| Judge postings | compute, local | `python -m agent5 evaluate` (prints only; also the only command that runs the authorization check) | anyone running it | No |
| Write `packet/LINK-CHECK.md` | write, local | `python -m agent5.linkcheck --out` | anyone running it. This is outside the folders REGISTER's Never list allows the agent; it is a documentation tool, not part of the agent's run. | No |
| **Claude Code's shell** in this folder | anything the user's shell can do | run every command above, including `approve` with the typed name; edit `outcomes.jsonl`, `memory.json` or code; `git commit` and `git push` | **none of its own.** Nishant U's standing instructions forbid approving, applying and pushing. They are enforced by instruction and permission prompts, not by code. | Yes: push publishes |
| Write `approved/<id>.md` (the approved shortlist) | write, the effect | `python -m agent5 apply` → `gate.write_approved` | the gate, only for a matching decision by Nishant U ([APPROVAL](../APPROVAL.md#the-approval-predicate)) | Single use (exclusive create). It can be revoked, but the file stays as a record. |
| Append to `approved/outcomes.jsonl` | write, local log | refuse / defer / escalate / revoke / apply | Nishant U (`--by`, only that name); apply logs itself | Append-only by convention, not enforced against hand edits |
| Apply to a job, email, message, log in, POST | send | **none**: no code path ([REGISTER](../REGISTER.md#never)) | Nishant U, by hand, outside the agent | External |
| Publish (git push, Canvas) | publish | none in the agent | Nishant U only | External |

## Capability without authority (flagged)
- **The approver name is typed.** `--approver "Nishant U"` is a string. Anyone at the keyboard can type it,
  and the gate cannot tell. The control is the typed fingerprint prefix plus who has the laptop, not
  identity.
- **`outcomes.jsonl` and `memory.json` are plain files.** The gate trusts their contents. A hand edit
  would change what the next proposal excludes.
- **The earlier JS2 policy** set the pattern of approval as a boolean, never a string
  ([GATE: Permission policy](../GATE.md#permission-policy-enforced-in-code-not-in-a-prompt),
  [POLICY](../POLICY.md#boundary-tests)).

The only external effect of the agent's code is GET requests, and that rests on the allow-list and the
absence of any POST or send path in code, not on the data classes ([data-boundary.md](data-boundary.md)).
No network capture of a live run has confirmed it.

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **C6.** Added rows for `revoke`, `evaluate`, `linkcheck` and Claude Code's shell. The approve row now says the command accepts any name and the name is enforced at apply.
- **C5 / A12.** Before: "The data boundary limits this map. The only external writes are GET requests, because the only external data is public and read-only." That was circular. GETs are not writes, and no network capture exists.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

New actions in the final project:

| Action | Kind | Capability (code) | Authority | External or irreversible? |
|---|---|---|---|---|
| Re-check the approved batch at apply | read, external | `agent5/recheck.py`: a per-job GET for each Greenhouse posting, one list GET per Ashby board; `agent4.policy` (default purpose); `config/budgets.json` | runs only inside `apply --live`, which Nishant U starts; a gate refusal sends nothing | External GETs; at most 7 for an 8-entry batch of 6 Greenhouse + 2 Ashby postings |
| Serve the review page | local HTTP server | `agent5/review_page.py`: binds 127.0.0.1 only, checks Host and a per-session token, body limit 64 KB | Nishant U starts it; records one decision per session | No external traffic |
| Record a decision from the page | record | `gate.record_approval` with `shown_on`, `page_fingerprint`, `views`, `opened_keys` | Nishant U (typed name, as before) | No; revocable |
| Capture held-out lists | read, external | `python -m heldout.capture --live`; `purpose="heldout-transfer"` allows Stitch Fix and Rent the Runway | run once by Claude Code on 2026-12-17 in Nishant U's session, on Nishant U's instruction ([heldout/LOG.md](../heldout/LOG.md)) | External GETs (5) |
| Build a SIMULATED replay | write, local | `python -m agent5.replay_fallback`; never overwrites; labels files SIMULATED | anyone; the closed key must be named on the command line | No |
| Unseal and evaluate | read the sealed mapping, write the result | `python -m heldout.evaluate_final`; refuses a second run | ran once, 2026-12-18 | No |

- The **no-send** guarantee is unchanged: no POST or send path in `agent4`/`agent5`/`heldout`. Still no network
  capture of a live run.
- **Claude Code's shell** row above still holds: in the final project, Claude Code ran the live held-out
  capture on Nishant U's instruction. It did not approve, apply or push.
===== END FILE: packet/action-surface-map.md =====

===== BEGIN FILE: packet/gates.md =====
# gates — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The gate of
record is [APPROVAL.md](../APPROVAL.md#approval--job-search-agent-5-nishant-u), written by Nishant U
before any gate code.

## What is bound to what
- **The consequential proposal:** the reviewed batch of at most 8 entries
  ([APPROVAL: "an approval covers only the batch of at most 8 entries I reviewed"](../APPROVAL.md#amendments)).
- **Exact content:** APPROVAL's Fingerprint section defines SHA-256 over the *whole* proposal
  ([APPROVAL: "Not a subset of fields."](../APPROVAL.md#fingerprint)). The amendment narrowed approval to the
  batch but did not amend that section. The code fingerprints the batch: `run_id`, `run_date`, `scope`,
  `created_at`, `expires_at` (`agent5/attention.py` `BATCH_FIELDS`), the batch order, budget and size, and
  the shown entries. Decisions also record the whole-proposal fingerprint (`proposal_fingerprint`). The
  approver types the first 12 characters of the batch fingerprint.
- **Responsible decision:** Nishant U, and only that name
  ([APPROVAL: "the only person allowed; Claude, Claude Code and automation may never approve"](../APPROVAL.md#the-approval-predicate)).
- **Checked at the effect boundary, not at review:**
  [APPROVAL: "the recorded fingerprint equals a fresh fingerprint of the proposal taken at the effect boundary"](../APPROVAL.md#the-approval-predicate).

## The predicate, checked at apply
Seven conditions, plus `paused` and `decision_id`. Every failed condition is reported as a reason code
([APPROVAL: The approval predicate](../APPROVAL.md#the-approval-predicate)). The code and its tests:
`agent5/gate.py`, `tests/test_js5_gate.py`, `tests/test_js5_cli.py`, and the six wrong versions in
`tests/js5_mutants.py` ([APPROVAL: Wrong versions](../APPROVAL.md#wrong-versions-the-tests-must-catch)).

## Effects, expiry, rollback
- **Effect:** `approved/<id>.md`, exclusive create, single use.
- **Expiry:** 48 hours after the proposal is created, or earlier if a later run changes the memory record
  of any posting on it ([APPROVAL: The proposal](../APPROVAL.md#the-proposal)). The code enforces the "or
  earlier" part only at `apply`, through the fingerprint.
- **Rollback limits:** `revoke` stops future use of a decision, but it cannot unread a file, and it cannot
  undo what someone did after reading the shortlist.
- **While review is pending:** nothing is written. A proposal or decision without apply authorizes
  nothing ([APPROVAL: "Absence, silence, a timeout, a model's confidence or a passing test authorize nothing."](../APPROVAL.md#the-approval-predicate)).

## Other outcomes
Refuse, defer and escalate are recorded with who decided and both fingerprints
([APPROVAL: Outcomes](../APPROVAL.md#outcomes)). Refused keys are left out of every later proposal. Since
2026-12-12, every apply outcome is logged ([CLAIMS](../CLAIMS.md#the-graph), row C11).

## The gate tested by a controlled failure
The gate refused a real, recorded approval after memory changed. It has no separate check for new
entries; the fingerprint mismatch refused the whole batch. The reviewed recovery then passed
([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)). The refusal
was over-determined by `last_seen`, so the refusal alone did not prove that a posting had left
([CONTROLLED-FAILURE: "A refusal alone therefore does not confirm my prediction."](../CONTROLLED-FAILURE.md)).

## Lineage
JS1's validator rejects anything off schema ([CONTRACT](../CONTRACT.md#claudes-output-schema-validator-rejects-anything-else)).
JS2's approval is a boolean, never "yes" ([GATE](../GATE.md#permission-policy-enforced-in-code-not-in-a-prompt)).
JS4's version check rejects a stale write ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **B2.** Before: the batch fingerprint over run id, scope and times was attributed to APPROVAL's Fingerprint and Amendments sections, which say something else. The code and APPROVAL now appear separately.
- **B1.** Before: "Expiry: 48 hours after the proposal is created." APPROVAL's "or earlier" clause was missing.
- **A8.** Added that the gate has no check for new entries.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

What the final project changed at the gate:

- **The live re-check at the effect boundary** (CONTRACT-FINAL item 1). After the gate's conditions pass,
  `agent5/recheck.py` re-checks every approved posting live. It closes JS5's open item "apply rebuilds from
  local memory and does not re-read the boards" (A2). It still compares against the approved entry and the
  run's saved text, and nobody has yet confirmed that a live Greenhouse per-job body yields the same text
  ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md#what-the-dry-run-showed-temporary-copy-simulated-approval-deleted-afterwards)).
- **What the approver saw** (CONTRACT-FINAL item 3). The review page shows each posting's location,
  seniority words and years sentences, sponsorship sentences and skills, and it records `page_fingerprint`,
  the views and the opened keys with the decision. Opening every posting is optional, by Nishant U's
  contract. The record shows what was displayed and opened. It does not show what was read.
- **One decision per session.** A changed proposal gets HTTP 409. The server stops after one decision.
- **Still not enforced:** the approver name is typed, not authenticated.
- **The final controlled failure** (2026-12-18): the live re-check passed both postings of
  `d-2026-12-17-01` (nothing had closed); its refusal on a closed posting was shown only SIMULATED
  ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)).
===== END FILE: packet/gates.md =====

===== BEGIN FILE: packet/artifact.md =====
# artifact — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review.

## The usable output
[`approved/d-2026-12-12-02.md`](../approved/d-2026-12-12-02.md): the approved shortlist of 8 postings
([approved file: "Fingerprint: 77cf7f644b57d4ecb656918761817d3419ddb4f18794cf33d554f78b553adb7b"](../approved/d-2026-12-12-02.md#L8)),
approved by Nishant U and written by the gate at 15:40:25Z on 2026-12-12. Each row lists the claims and
their verdicts. The full claims with evidence are in the proposal it was built from:
[`approved/proposals/2026-12-12-r7-live-f915046f2508.json`](../approved/proposals/2026-12-12-r7-live-f915046f2508.json).

## How to reproduce it (offline, no network)
```bash
# shows the same 8 entries and the same batch fingerprint prefix, 77cf7f644b57
python -m agent5 review --proposal approved/proposals/2026-12-12-r7-live-f915046f2508.json
# all tests
python -m unittest discover -s tests -t .
```
Rebuilding the proposal needs memory v8 (`memory/memory.json` at commit 8633b6eb) and the r7 run folder.

## How it is meant to be used, and its limits
- Nishant U reads it and decides what, if anything, to do. The agent sends nothing.
- **It expires** at 2026-12-14T15:34:29Z
  ([approved file: "expires: 2026-12-14T15:34:29+00:00"](../approved/d-2026-12-12-02.md#L11)), or earlier
  under [APPROVAL: "or earlier if a later run changes the memory record of any posting on it"](../APPROVAL.md#the-proposal).
  Any later live run changes `last_seen`, so the next run ends it. After that it is a record, not a current approval.
- "live" in its Status column means "on the published list at the r7 run". None of the 8 had a per-job
  check ([CLAIMS: "Every one was on its list in r7"](../CLAIMS.md#the-graph)).
- **Every faire row has a known defect.** All three carry a contradicted sponsorship claim
  ([FINAL-REPORT: "sponsorship claim of"](../FINAL-REPORT.md#the-approved-shortlist)). Two of them
  (8618124002 and 8660923002) may be one opening
  ([FINAL-REPORT: Duplicate titles](../FINAL-REPORT.md#duplicate-titles)). Two (8660923002 and 8396231002)
  were JS3 audit cases of weak skill support (below), the same kind of weakness as E9, which was expected
  to be deferred. No re-review of these rows is recorded.

## Earlier artifacts it replaces
JS3's shortlist, with its audit cases ([SHORTLIST](../SHORTLIST.md#relevance-is-not-entailment)). Two of
its cases name postings on this shortlist: faire:8660923002 under "one option among several", and
faire:8396231002 under "SQL or Excel"
([SHORTLIST: "faire:8396231002"](../SHORTLIST.md#case-3-a-skill-offered-as-one-option-among-several-c2-faire8660923002-and-faire8856357002)).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **C9.** Before: the limits named the duplicate titles and the sponsorship claims, not the JS3 weak-support cases, and did not say that every faire row has a known defect.
- **B1.** Added APPROVAL's "or earlier" expiry clause.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

- **The usable output is still `approved/d-2026-12-12-02.md`, as a record.** It expired at
  2026-12-14T15:34:29Z. No shortlist has been approved in the final project yet. The next one would come from
  the controlled-failure steps ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)).
- **How to run the system:** [README.md](../README.md#commands-from-a-fresh-clone), tested from a clean clone
  ([STRANGER-RUN.md](../STRANGER-RUN.md)).
- **Also usable:** the review page (`python -m agent5 review-page --proposal <file>`), and the held-out result
  ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).
===== END FILE: packet/artifact.md =====

===== BEGIN FILE: packet/evidence.md =====
# evidence — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Each item says
what kind of evidence it is. The claim-level map is [CLAIMS.md](../CLAIMS.md#the-graph). JS4's
claim-to-check design is [EVIDENCE-MATRIX.md](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11).

## Kinds of evidence in this project
| Kind | Example here | What it can show |
|---|---|---|
| Code inspection | `agent4/policy.py` `ALLOWED`; `agent5/gate.py` `check` | what the code would do |
| Deterministic fixture output | the unittest suite (constructed 2099 fixtures) | that the code does it on those inputs |
| Model output | None in the agent's runtime path; the agent calls no model. **But:** Claude drafted FINAL-REPORT, CLAIMS, EVALUATION, the CONTROLLED-FAILURE Results and every packet page; Claude ran `propose`, `evaluate`, the tests, the offline rebuild, the link check, the B8 check and the D4 demo; and the audit review is model output ([audit-note.md](audit-note.md#reviewer-and-what-they-looked-at)). | what Claude wrote or ran, which Nishant U must check |
| Human observation | Nishant U's terminal output of `apply` d-01, reported in [CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md#results-written-after-the-trigger) | what was printed, as reported |
| External product behavior | live board responses in `runs/2026-12-12-r7-live/W-*/raw/` | what the boards returned at 15:31Z on 2026-12-12 |

## Commands and observed results
| Command | Run by, when | Observed |
|---|---|---|
| `python -m unittest discover -s tests -t .` | Claude, 2026-12-12, Python 3.12, Windows 11 | `Ran 464 tests`, `OK (skipped=1)`. The skip is JS2's real-symlink case on Windows. |
| `python -m agent5 evaluate --keys … --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json` | Claude, offline | 7 of 12 skipped ([EVALUATION: "7 skips of 12"](../EVALUATION.md#skip-rate)); results in `runs/2026-12-12-eval/results.json` |
| `python -m agent5 propose --run-id 2026-11-29-r6-live` (twice) | Claude, 15:13Z and 15:26Z | proposal `c89a63d6a944` (its batch included faire:8623235002 as entry 8: EVALUATION's "today's first review batch"); after the refusal, proposal `e278d802d205`, without it |
| `python -m agent5 refuse … --entries greenhouse:faire:8623235002` | Nishant U, 15:21:59Z | `approved/outcomes.jsonl` line 1 (before `--by` existed, so no `decided_by`) |
| `python -m agent5 approve` d-2026-12-12-01 on `e278d802` | Nishant U, recorded 15:30:29Z | `approved/decisions/d-2026-12-12-01.json`: the batch CONTROLLED-FAILURE calls "today's first review batch" |
| `python -m agent5 run --live --run-id 2026-12-12-r7-live` | Nishant U, own Git Bash | memory v6 → v8, exit `incomplete`, 57 unchecked (`runs/2026-12-12-r7-live/report.md`) |
| `python -m agent5 apply --decision d-2026-12-12-01` | Nishant U | refused, reasons `["fingerprint"]` ([CONTROLLED-FAILURE: "refused by the gate"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| offline rebuild of the d-01 batch from memory v8 | Claude | same fresh fingerprint `d0279f09…` ([CONTROLLED-FAILURE: "gives the same fresh fingerprint"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| `python -m agent5 propose --run-id 2026-12-12-r7-live` | Claude | proposal `f915046f2508`, 22 entries, 1 excluded |
| `approve` d-2026-12-12-02, then `apply` | Nishant U | `approved/d-2026-12-12-02.md`, 15:40:25Z |
| `python -m agent5.linkcheck packet --root . --out packet/LINK-CHECK.md` | Claude | [LINK-CHECK.md](LINK-CHECK.md) |
| `python -m agent5 revoke --decision-id d-2026-12-12-01` | Nishant U, 16:16:16Z | `approved/outcomes.jsonl`, outcome `revoke` |
| `python runs/2026-12-12-eval/authorization_check.py` | Claude | 22 of 22 entries of f915046f checked, 0 restrictions (`runs/2026-12-12-eval/authorization-check-f915046f.json`) |
| `python runs/2026-12-12-d4-sandbox/demo.py` | Claude | sandbox: control 77cf7f64…; one title edited → 6741485e…; apply refused `["fingerprint"]` (`runs/2026-12-12-d4-sandbox/output.json`) |

The test count includes the 9 apply-log tests and the 21 link-checker tests added on 2026-12-12.

## Byte-level checks
The r7 list bodies in git hash to the sha256 recorded in their meta files (f1f2d702…, b1ca6f61…,
3aff09c5…), thanks to the `-text` rule in `.gitattributes`. The evaluation files match the hashes
recorded in [EVALUATION](../EVALUATION.md#what-ran).

## Where checks agree but share a source
Pay and sponsorship checks read the same text as their producers
([EVIDENCE-MATRIX: "LIMIT:"](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11)).
Agreement there is weaker than the per-job liveness check, which asks a different endpoint.

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **A13.** Before: "Model output: none in the JS4/JS5 path." That is true of the agent's runtime only, not of this packet.
- **C1.** Added the r6 proposals, the refusal and the d-01 approval, and said which batch each document means by "first review batch". Also added the revoke, the B8 record and the D4 demo.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

Commands and observed results in the final project (run by Claude Code unless stated):

| Command | When | Observed |
|---|---|---|
| `python -m heldout.capture --capture C1/C2 … --live` | 2026-12-17 23:46:51–53Z | 5 GETs, all 200, no retries ([heldout/LOG.md](../heldout/LOG.md)) |
| `python -m heldout.kit check` | after Nishant U's labels | 20 of 20 labelled, all "not fit"; labels committed by Nishant U as `37d9ce5c` |
| `python runs/2026-12-17-deliberate/run_cases.py` | 2026-12-18T00:44:04Z | 7 of 10 as expected (`runs/2026-12-17-deliberate/results.json`) |
| `python -m heldout.evaluate_final --guess 2 --labels-commit 37d9ce5c` | 2026-12-18T00:48:45Z, once | 20 of 20 agree; skip × not fit = 20 ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)) |
| controlled-failure dry run in a temporary copy (SIMULATED approval and replay) | 2026-12-18 | refused `recheck_gone` after the whitespace fix; before it, a false `changed: title` ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)) |
| `python -m agent5 apply --decision d-2026-12-17-01 --live` | Nishant U, 2026-12-18T04:46:21Z | **approved**: 2 live GETs, both 200, `same` (`runs/2026-12-18-controlled-failure/apply-live.txt`, `approved/outcomes.jsonl`) |
| SIMULATED fallback and recovery in the snapshot | Claude Code, 2026-12-18 04:49–04:59Z; decisions by Nishant U | refused `recheck_gone` on a SIMULATED 404 (instacart 7793089, Nishant U's choice); recovery approved on a nothing-gone replay ([LABEL.md](../runs/2026-12-18-controlled-failure-SIMULATED/LABEL.md)) |
| `python -m unittest discover -s tests -t .` | 2026-12-18 | `Ran 600 tests`, `OK (skipped=1)` (the JS2 real-symlink case on Windows) |
| `python -m agent5.linkcheck packet --root . --out packet/LINK-CHECK.md` | 2026-12-18 | 183 links, 183 ok, 0 broken ([LINK-CHECK.md](LINK-CHECK.md)) |
| clean clone and README commands | 2026-12-18 | [STRANGER-RUN.md](../STRANGER-RUN.md) |

- **Kinds.** Model output: Claude Code wrote the final-project code, tests and drafts, and ran the commands
  above. The agent's runtime still calls no model. Human: Nishant U wrote CONTRACT-FINAL.md, RUBRIC.md and the
  20 labels. External: the 2026-12-17 board responses.
- **What the held-out result can show:** wrong keeps only. Genuine fits appear only as development and known
  cases, never as held-out evidence ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).
===== END FILE: packet/evidence.md =====

===== BEGIN FILE: packet/pre-mortem.md =====
# pre-mortem — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Two dated
pre-mortems already exist and stay unedited: JS4's ([PREMORTEM.md](../PREMORTEM.md#premortem--job-search-agent-4-two-worker-run-chapter-12))
and JS5's controlled-failure prediction ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md#controlled-failure--job-search-agent-5)).
This page maps Chapter 15's failure kinds onto them. **It was written after the runs**, so it is an index
of predictions made earlier, not a new prediction.

| Failure kind | Where it was predicted | Detection | Owner | Response | Residual risk / what happened |
|---|---|---|---|---|---|
| Stale state | [CONTROLLED-FAILURE: "Prediction"](../CONTROLLED-FAILURE.md#controlled-failure--job-search-agent-5) (2026-12-12, before the trigger) | the fresh fingerprint at apply; per-job GETs | Nishant U | refuse, then a new proposal and review | Happened: faire:8610263002 gone, refusal `fingerprint`, reviewed recovery ([Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| Lost update (stale write) | [PREMORTEM: Failure 1](../PREMORTEM.md#failure-1-lost-update) | version check in a lock | the run | reject, keep the proposal for review | Happened as predicted in a sandbox replay ([Results](../PREMORTEM.md#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay)) |
| Injection | [PREMORTEM: Failure 2](../PREMORTEM.md#failure-2-injection-in-notes) | verdicts compared with and without a constructed posting | the run | notes are data; no model reads them | Held in a seeded run. Covers only rule code ([PREMORTEM: "The control depends on no model ever reading notes."](../PREMORTEM.md#failure-2-injection-in-notes)) |
| Invalid calls | [PLAN: Refusals](../PLAN.md#stop-conditions-and-refusal-paths) | allow-list before any request | code | refuse before the network | Tested offline only |
| Duplicate actions | [APPROVAL: "single use, consumed atomically with the write"](../APPROVAL.md#the-approval-predicate) | exclusive create of `approved/<id>.md` | the gate | second apply refused `used` | Tested ([CLAIMS](../CLAIMS.md#the-graph), row C2). **Not predicted:** duplicate *postings* (same title, same requisition id) both on the shortlist ([FINAL-REPORT: Duplicate titles](../FINAL-REPORT.md#duplicate-titles)) |
| Privacy exposure | [REGISTER: Data](../REGISTER.md#data) (the Faire contact) | none automated | Nishant U | verbatim bodies only; never extracted | The contact is still in committed public bodies. That is a policy choice, not a control. |
| Misleading success | JS2's finished wrong answer ([FINISHED-WRONG](../FINISHED-WRONG.md#the-independent-check-that-caught-it)); [CONTROLLED-FAILURE: "A refusal alone therefore does not confirm my prediction."](../CONTROLLED-FAILURE.md) | evidence separate from the refusal (diff, 404) | Nishant U | report the evidence, not the refusal | The 7/12 skip rate is on 12 hand-picked cases ([EVALUATION](../EVALUATION.md#skip-rate)) |
| Correlated checks | [PREMORTEM: Failure 3](../PREMORTEM.md#failure-3-correlated-workers) | none from inside | Nishant U | hand audit | The same sponsorship false friend shows on every faire entry ([FINAL-REPORT](../FINAL-REPORT.md#the-approved-shortlist)) |
| Not predicted: an unlogged refusal | — | found while writing the Results | Nishant U | fixed: every apply is logged | d-01's refusal is not backfilled ([CLAIMS](../CLAIMS.md#the-graph), row C11) |

The audit note will test these against what a reviewer finds ([audit-note.md](audit-note.md)).

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

Predictions made before the final-project runs (this page indexes them; it was written afterwards):

| Failure kind | Where it was predicted, and when | What happened |
|---|---|---|
| Stale state: an approved posting closes before apply | CONTRACT-FINAL item 1 (expected behaviour, 2026-12-17); controlled-failure prediction by Nishant U (committed `ce9e32eb` before the trigger): at least one approved job will have closed, caught by the live re-check | triggered 2026-12-18: nothing had closed, apply approved, prediction wrong; refusal shown only SIMULATED ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)) |
| Misleading success on the held-out set | CONTRACT-FINAL item 4: "the agent disagrees with me on 2 of 20" | 0 of 20; all labels "not fit", and 16 of 20 were F1 rejects ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)) |
| Known gaps kept | [DELIBERATE-FAILURES.md](../DELIBERATE-FAILURES.md): F6, F8, F9 expected to be wrongly kept, before the run | kept, as expected (7 of 10 cases matched their expected result) |
| Not predicted: a false "changed" at the re-check | none | found by the dry run on 2026-12-18 (trailing space in a title); fixed test-first (`da8b26a1`, `a39506ca`) |
| Privacy exposure | REGISTER (JS5) | the Faire address is redacted in this folder; older branches still hold it ([REDACTION.md](../REDACTION.md)) |
===== END FILE: packet/pre-mortem.md =====

===== BEGIN FILE: packet/audit-note.md =====
# audit-note — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Predictions, verdicts, the Gap Account and the sign-off are Nishant U's; the other sections were written by Claude from the records, for Nishant U to review.

## Predictions before critique
| # | I predict the reviewer will say… | Where | I expect it to be… |
|---|---|---|---|
| P1 | "Live" claims rest on the board list, not per-job checks, so the approved shortlist may contain closed jobs | CLAIMS.md C14; packet/artifact.md | Genuine (I already know it) |
| P2 | The evaluation set is 12 hand-picked cases, and the agent failed E7/E9/E10, yet similar weak postings can still reach the shortlist | EVALUATION.md; CLAIMS.md C19 | Genuine |
| P3 | A posting could change between my review and my approval without the gate noticing | APPROVAL.md; packet/gates.md | False positive: the gate re-checks the fingerprint at apply (controlled failure) |

## Reviewer and what they looked at
- **Who:** a fresh Claude session (model `claude-opus-5-5`), session id `a55650ad-d482-4787-bd5b-ceb7156bb14e`,
  on 2026-12-12. Claude Code ran it on Nishant U's request. It was one call, not a conversation.
- **Read-only, no repository access:** `claude -p --tools ""`, run from a new, empty temporary folder. It had
  no tools: no file reads, shell, web or git. The whole input was one prompt
  ([review/prompt.md](review/prompt.md)): Nishant U's audit instruction, then the full text of 16 files as
  committed at `633cd247`.
- **What it saw:** the 10 packet documents (this file included, with predictions P1–P3 already in it),
  FINAL-REPORT.md, CLAIMS.md, APPROVAL.md, REGISTER.md, CONTROLLED-FAILURE.md and EVALUATION.md.
- **What it did not see:** code, tests, raw board data, memory and notes, run folders, `approved/`, git
  history, LINK-CHECK.md, and the earlier documents the packet links to (PLAN.md, PREMORTEM.md,
  EVIDENCE-MATRIX.md, GATE.md and the rest). Its findings about those are inferences from the 16 files, as
  its reply says.
- **Records:** [review/README.md](review/README.md) (date, times, session id, command),
  [review/reply.md](review/reply.md) (the reply, unedited), [review/reply-raw.json](review/reply-raw.json).
- **Caveat:** because it could read P1–P3, its finding A2 responds to P3 directly. The review is not
  independent of the predictions.


## Findings and my judgments
The reviewer's findings, in its order and with its labels. The short wording is Claude's summary; the full text is in [review/reply.md](review/reply.md). The last two columns are Nishant U's verdicts, given on 2026-12-12 after Claude checked A4, A7, A15, B7 and B8 against the files. Claude wrote them into the table and added the commit hashes and records.

| # | Finding (short) | Where | My verdict (genuine / false positive) | What I'll do (revise / defend / acknowledge) |
|---|---|---|---|---|
| A1 | Both approvals took far less than APPROVAL's ~5 min per entry (d-01 4.5 min, d-02 under 6 min for 8 entries) | APPROVAL.md Attention budget; CONTROLLED-FAILURE.md Results §2, §7 | Genuine (Nishant U) | Acknowledge (Nishant U): my reviews took about 5 minutes for 8 entries and relied partly on Claude's summaries in claude.ai, not only on reading each posting. Only cf124dba's full description was read. C12a is marked UNSUPPORTED (7856d9e0). |
| A2 | P3 is not a false positive: apply rebuilds from local memory, not the boards; with no run between review and apply, a changed posting passes | audit-note P3; packet/gates.md; APPROVAL.md predicate 4 | Genuine (Nishant U) | Acknowledge (Nishant U): my P3 prediction was wrong. `apply` rebuilds from local memory, not from the boards, so a posting that changes with no run in between passes the gate. |
| A3 | The brief's "unacceptable result" (real personal data in the folder) already holds: the Faire employee's email is in committed raw bodies | packet/brief.md; REGISTER.md Data, People; packet/pre-mortem.md Privacy | Genuine (Nishant U) | Acknowledge (Nishant U): the address is in committed raw bodies. Where it is: REGISTER amendment A5 (6e3190fa). |
| A4 | The Faire email is probably copied into notes.jsonl, which REGISTER forbids; the data-boundary paraphrase drops "copied into memory or notes" | packet/data-boundary.md Open items; REGISTER.md Data | Genuine (Nishant U) | Act (Nishant U): the check found the address only in 10 raw files, not in notes or memory, but it was absent by luck. Control added: notes store posting text with email addresses replaced by "[email removed]" (tests 3afc4417, code 2544fb32). |
| A5 | REGISTER says the address stays "only where Faire published it", but the bodies are republished on the GitHub fork | REGISTER.md People | Genuine (Nishant U) | Revise: dated REGISTER amendment (6e3190fa). |
| A6 | "The decision cannot be reused" is overstated: restoring memory v6 would make d-01 match again before expiry; d-01 was never revoked | CONTROLLED-FAILURE.md §7 | Genuine (Nishant U) | Act: Nishant U revoked d-2026-12-12-01 at 16:16:16Z (b8841deb); CONTROLLED-FAILURE note (6b15702a). |
| A7 | The r6 body-hash defect affects all 8 rebuilt entries, not one field; C20 understates it | CONTROLLED-FAILURE.md §6 vs §7; CLAIMS.md C20 | Genuine (Nishant U) | Revise: CONTROLLED-FAILURE note (6b15702a); FINAL-REPORT and CLAIMS C20 (7856d9e0). Checked: all 8 rebuilt entries carried r6 hashes. |
| A8 | "The gate blocked the unreviewed posting" credits the gate with something it did not do specifically | FINAL-REPORT.md C10; CONTROLLED-FAILURE.md §6; packet/gates.md | Genuine (Nishant U) | Revise: CONTROLLED-FAILURE note (6b15702a); FINAL-REPORT and CLAIMS C10 (7856d9e0); gates.md (0aba8576). |
| A9 | C12's "read the new posting in full" has no record, so "No claim … is UNSUPPORTED" is false | CLAIMS.md C12 and closing line; FINAL-REPORT.md | Genuine (Nishant U) | Revise: C12a marked UNSUPPORTED; the "no claim is UNSUPPORTED" line fixed (7856d9e0). |
| A10 | "Only Nishant U can approve" is stated as fact; the approver is a typed string, the prefix is printed, Claude Code could run approve | FINAL-REPORT.md C2; packet/brief.md | Genuine (Nishant U) | Revise: FINAL-REPORT and CLAIMS C2 (7856d9e0); brief.md decision scope (0aba8576). |
| A11 | Brief Success 1 ("only while … still has that fingerprint") cannot hold: the approved file stays after memory changes; a prefix, not the fingerprint, is typed | packet/brief.md Success | Genuine (Nishant U) | Revise: brief.md Success 1 (0aba8576). |
| A12 | "Nothing was sent" rests on code inspection, with no network capture; GETs are called "external writes" | packet/brief.md; FINAL-REPORT.md C1; packet/action-surface-map.md | Genuine (Nishant U) | Acknowledge (Nishant U): no network capture exists. The action map now says so (0aba8576). |
| A13 | "Model output: none" is false for the packet: Claude drafted most documents and ran several commands | packet/evidence.md; packet/data-boundary.md | Genuine (Nishant U) | Revise: evidence.md and data-boundary.md (0aba8576). |
| A14 | The human observation (d-01 refusal) reached the record through Claude; it is not a primary record | packet/evidence.md; CONTROLLED-FAILURE.md Results header | Genuine (Nishant U) | Acknowledge (Nishant U): the d-01 refusal record is my terminal output as relayed by Claude. |
| A15 | C14 "in any run" searched only runs/*/W-GH/checks.json, not JS2 out/ or runs/2026-10-2* | CLAIMS.md C14 | Genuine (Nishant U) | Revise: C14 cites the wider search over all tracked JSON/JSONL, 0 records (7856d9e0). Checked: the first search covered only `runs/*/W-GH/checks.json`. |
| B1 | APPROVAL's expiry "or earlier if a later run changes the memory record" is missing from plan, gates and artifact | APPROVAL.md; packet/plan.md, gates.md, artifact.md | Genuine (Nishant U) | Revise: plan.md, gates.md, artifact.md (0aba8576). |
| B2 | gates.md attributes a batch fingerprint over run id, scope and times to APPROVAL, whose Fingerprint section says the whole proposal | packet/gates.md; APPROVAL.md Fingerprint, Amendments | Genuine (Nishant U) | Revise: gates.md separates APPROVAL's text from what the code fingerprints (0aba8576). |
| B3 | The 14 entries outside the review budget have no recorded defer | APPROVAL.md Attention budget, Outcomes; CLAIMS.md C6, C12 | Genuine (Nishant U) | Act: `defer --entries` added (tests f57e0834, code 53e09130). The defer itself is Nishant U's to record. |
| B4 | The outcome log misses records: no decided_by on the refusal, no d-01 refusal, no apply record for d-02; "since 2026-12-12" is ambiguous; CONTROLLED-FAILURE and C11 disagree on what wrote line 2 | CLAIMS.md C6, C11; packet/gates.md; packet/action-surface-map.md; CONTROLLED-FAILURE.md §7 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| B5 | The code that wrote the approved file is not the tested code; the 464-test run has no commit or time | packet/evidence.md; CLAIMS.md C11 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| B6 | No evidence is shown that the six mutants are killed | packet/gates.md; APPROVAL.md Wrong versions | False positive (Nishant U) | Defend: [runs/2026-12-12-eval/mutants-report.txt](../runs/2026-12-12-eval/mutants-report.txt): "6 of 6 wrong versions caught", each named, the real gate passing each check. |
| B7 | PAUSE scope differs across documents and no test is cited; "decision_id" is never defined | REGISTER.md; packet/plan.md; packet/gates.md | Genuine (Nishant U) | Revise: dated REGISTER amendment matching the code: PAUSE stops run, propose, evaluate and apply; approve may still record a decision, which apply refuses (6e3190fa); plan.md (0aba8576). Checked: tests cover run and apply, not propose or evaluate. |
| B8 | The authorization check may run only in evaluate, not in propose/review; r7 postings are not shown checked | CLAIMS.md C5; REGISTER.md Deferral case | Genuine (Nishant U) | Acknowledge (Nishant U): `propose` and `review` do not run the authorization check, only `evaluate` does. Record: [runs/2026-12-12-eval/authorization-check-f915046f.json](../runs/2026-12-12-eval/authorization-check-f915046f.json), 22 of 22 entries checked, 0 restrictions (df3ccf89). |
| B9 | Known false accepts E7 and E9 are still eligible (likely in the 14-entry tail); E10 was refused, they were not | EVALUATION.md Disagreements; CLAIMS.md C19 | Genuine (Nishant U) | Acknowledge (Nishant U). Checked: E7 (8747498002) and E9 (8372846) are among the 14 unreviewed keys of f915046f. |
| B10 | Defer cannot happen for accepted postings, so E9/E10 are structural defects, not ordinary disagreements | EVALUATION.md | Genuine (Nishant U) | Acknowledge (Nishant U). |
| C1 | "First review batch" means two things; the refuse/approve commands and the r6 proposals are missing from the evidence table | EVALUATION.md Disagreement 3; CONTROLLED-FAILURE.md §2; packet/evidence.md | Genuine (Nishant U) | Revise: evidence.md adds the r6 proposals, refusal and d-01 approval, and says which batch is meant (0aba8576). |
| C2 | Who uses the shortlist is unclear: a fictional seeker's list that Nishant U acts on; the F-1 framing implies the owner's information | packet/brief.md; APPROVAL.md; EVALUATION.md | False positive (Nishant U) | Defend (Nishant U): Priya is fictional, and the F-1 OPT status is her synthetic profile's, not the owner's. Record (outside this folder): `~/the-reallocation-engine/search/examples/priya-nair/profile.yml` in the Reallocation Engine repo, commit d08afdd (2026-08-17): `visa.type: F-1`, `visa.current_status: "F-1 OPT (post-completion, year 1)"`. Claude read it at that commit on 2026-12-12. It is not in this folder (only `data/resume.example.json` is, with no visa field); the course brief describes the same F-1 OPT situation (`assignments/assignment-reallocation-engine-recipe-design.md`, line 24). |
| C3 | data-boundary says Nishant U ran the commands that wrote approved/, but Claude ran propose | packet/data-boundary.md; packet/evidence.md | Genuine (Nishant U) | Revise: data-boundary.md says Claude ran all three `propose` commands (0aba8576). |
| C4 | The data-boundary inventory omits out/**/raw, runs/2026-10-2*, out3/, audit and label files; deletion is shortened; git history is not addressed | packet/data-boundary.md; REGISTER.md Data | Genuine (Nishant U) | Revise: data-boundary.md inventory and deletion (0aba8576). |
| C5 | data-boundary and action-surface-map cite each other for the no-send guarantee (circular) | packet/data-boundary.md; packet/action-surface-map.md | Genuine (Nishant U) | Revise: data-boundary.md and action-surface-map.md rest the guarantee on code (0aba8576). |
| C6 | The action map omits Claude Code's shell, evaluate, revoke and linkcheck; linkcheck writes outside REGISTER's allowed folders; approve accepts any name | packet/action-surface-map.md | Genuine (Nishant U) | Revise: action-surface-map.md rows for Claude Code's shell, evaluate, revoke, linkcheck (0aba8576). |
| C7 | Pre-mortem misfiles: sponsorship under correlated checks; a sandbox replay called "happened"; injection cites no run; two anchors for Failure 1 | packet/pre-mortem.md | False positive (Nishant U) | Defend: both anchors exist. `#failure-1-lost-update` is the prediction and `#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay` is its result ([LINK-CHECK.md](LINK-CHECK.md), every link ok). |
| C8 | The link check proves less than the brief says; some links have no anchor; the SQL-or-Excel link points at Case 3 | packet/brief.md; packet/artifact.md | False positive (Nishant U) | Defend: [LINK-CHECK.md](LINK-CHECK.md) checks targets, anchors and quoted text ("0 broken"). The "faire:8396231002" quote is in SHORTLIST.md's Case 3 section, line 70: [SHORTLIST: "You can use SQL or Excel to analyze large datasets"](../SHORTLIST.md#L70). |
| C9 | Two of three faire rows were JS3 weak-support audit cases; every faire row has a known defect; not in the artifact's limits | packet/artifact.md | Genuine (Nishant U) | Revise: artifact.md limits (0aba8576). |
| C10 | The sponsorship producer bug has no fix path; the one-"$" pay scan of the 8 shortlisted claims is not shown | packet/plan.md; CLAIMS.md C7, C15 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| D1 | Human decisions in CLAIMS (C7, C11, C19) have no record or date | CLAIMS.md C7, C11, C19 | Genuine (Nishant U) | Acknowledge (Nishant U). |
| D2 | The evaluation ran with an uncommitted CLI fix; "the brief's floor" is undefined in the packet | EVALUATION.md What ran | Genuine (Nishant U) | Acknowledge (Nishant U). |
| D3 | "Before the trigger" and "unedited" have no commit evidence in the documents | CONTROLLED-FAILURE.md header, Notes; packet/pre-mortem.md | False positive (Nishant U) | Defend: commit times (committer clock, UTC-05:00): prediction 7b9d32e2 10:01:21, notes 4cac171b 10:12:25 and 9c4be5a1 10:14:57; d-01 recorded 15:30:29Z (10:30:29 local); r7 lists fetched 15:31:04Z; trigger records committed in 8633b6eb at 10:34:57. `git diff 9c4be5a1 HEAD -- CONTROLLED-FAILURE.md` removes or changes no line: everything since was appended. |
| D4 | APPROVAL's promised one-posting fingerprint demonstration is not evidenced | APPROVAL.md Fingerprint | Genuine (Nishant U) | Act: sandbox demo, one title edited: control 77cf7f64…, edited 6741485e…, apply refused `["fingerprint"]` ([runs/2026-12-12-d4-sandbox/output.json](../runs/2026-12-12-d4-sandbox/output.json), 706cbd2b). |
| D5 | audit-note and transfer-reflection are empty; no ship/stop decision; audit-note says "headings only" but has predictions; other pages are unreviewed drafts | packet/audit-note.md; packet/transfer-reflection.md | False positive (Nishant U) | Defend (Nishant U): audit-note and transfer-reflection are written after the review, by design (Chapter 15: predictions before critique, then findings). |
| D6 | No plan for the growing unchecked backlog; v6 → v8 in one run is unexplained | packet/plan.md; packet/evidence.md | False positive (Nishant U) | Defend: [notes/notes.jsonl](../notes/notes.jsonl): line 33 "W-GH committed memory version 7", line 35 "W-ASHBY committed memory version 8": one commit per worker in run r7. |

### Which predictions came true
- **P1** ("live" rests on the list, not per-job checks): **not raised as a finding.** The reviewer accepted C14's narrowing and only questioned how far its search reached (A15).
- **P2** (12 hand-picked cases; weak postings like E7/E9/E10 can still reach the shortlist): **raised**, as B9 (E7 and E9 still eligible) and B10. C9 makes a related point about two faire rows on the approved shortlist.
- **P3** (a posting could change between review and approval without the gate noticing): **raised** (A2). The reviewer argues it is genuine, not a false positive, because the fingerprint is rebuilt from memory, not from the boards. The verdict is Nishant U's.
- **Not predicted:** the other 38 findings, including the approval timing (A1), the Faire email (A3–A5) and the empty decision documents (D5).

## Evidence-based responses
Written by Claude from the records, 2026-12-12, for Nishant U to review.
- **Defended with records:** B6 ([mutants-report.txt](../runs/2026-12-12-eval/mutants-report.txt): 6 of 6 wrong
  versions caught); C7 and C8 (both PREMORTEM anchors exist; [LINK-CHECK.md](LINK-CHECK.md) checks targets,
  anchors and quoted text); D3 (commit times: the prediction and both notes were committed 10:01–10:14 local,
  before d-01 was recorded at 15:30:29Z, and nothing above the Results has changed since); D6
  ([notes/notes.jsonl](../notes/notes.jsonl) lines 33 and 35, one commit per worker); C2 (Priya's profile.yml
  in the Reallocation Engine repo, commit d08afdd); D5 (written after the review, by design).
- **Checked against the files before a verdict:** A4 (the address is only in 10 raw files, not in notes or
  memory; absent by luck), A7 (all 8 rebuilt entries carried r6 hashes), A15 (the wider search found 0
  per-job records for the 8 keys), B7 (PAUSE stops run, propose, evaluate and apply; tests cover run and
  apply), B8 (only `evaluate` runs the authorization check; 0 restrictions in f915046f,
  [record](../runs/2026-12-12-eval/authorization-check-f915046f.json)).

## Failed cases
- **My P3 prediction was wrong** (A2). I expected the reviewer's point to be a false positive. `apply`
  rebuilds from local memory, not from the boards, so a change with no run in between passes the gate.
- **P1 was not raised.** The reviewer accepted C14's narrowing and only questioned how far the search went
  (A15).
- **The controlled failure exposed two gaps:** the gate's refusal was printed but not logged, and the rebuild
  used r6 body hashes for all 8 entries
  ([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)).
- **The evaluation set:** E7 was kept instead of skipped, and E9 and E10 were kept instead of deferred
  ([EVALUATION: Disagreements](../EVALUATION.md#disagreements-stated-plainly)).
- **My reviews** took about 5 minutes for 8 entries and relied partly on Claude's summaries (A1).
- **Claude's first C14 search** covered only `runs/*/W-GH/checks.json`. **Claude's first link checker**
  missed quoted text after a prefix, which was fixed with tests first (f1ff9706, 569eaf96). **Claude's first
  C2 citation** did not find the profile, which lives outside this folder.

## Corrections
Every correction has a date and keeps the text it replaced:
- **REGISTER amendments** A5 and B7 (6e3190fa).
- **CONTROLLED-FAILURE notes** A6, A7 and A8 (6b15702a).
- **FINAL-REPORT and CLAIMS** A7, A8, A9, A10 and A15 (7856d9e0).
- **The packet** A10, A11, A13, B1, B2, B7, C1, C3, C4, C5, C6 and C9 (0aba8576).
- **Code, tests first:** every apply outcome logged (2ad6ff20, fefb1c76); email addresses removed from notes
  (3afc4417, 2544fb32); defer --entries (f57e0834, 53e09130).
- **Records:** the D4 demo (706cbd2b), the B6 mutant report (643a717e), the B8 authorization check (df3ccf89).
- **Nishant U's actions:** revoked d-01 (b8841deb) and deferred the 14 unreviewed keys (745407c0).

## Unresolved gaps
Acknowledged, not fixed:
- A1: my reviews leaned on summaries, and no record shows reading.
- A2: apply does not re-read the boards.
- A3: the Faire address stays in committed raw bodies.
- A12: no network capture.
- A14: the d-01 refusal record is relayed.
- B4: gaps in the outcome log before the fix.
- B5: the tested code is newer than the code that wrote d-02.
- B8: no authorization check in propose.
- B9: E7 and E9 are still eligible, now deferred.
- B10: defer cannot happen for accepted postings.
- C10: the sponsorship producer bug.
- D1: the decisions in CLAIMS have no record.
- D2: the evaluation ran with an uncommitted CLI fix.

Also open:
- The r6 body-hash issue in `apply` (C20).
- The one-"$" pay producer bug (C7).
- 57 unconfirmed postings from r7 (C17).
- No per-job check for any of the 8 shortlisted postings (C14).

## Gap Account
*Nishant U's text, 2026-12-12.*

- **Contingent (more evidence would fix it):** the reviewer saw no code, tests, data or git history, so B6, C7/C8, D3 and D6 were false positives that the records answered.
- **Structural (no document-reader can reach it):** whether I actually read each posting (no record exists, and A1 shows my reviews leaned on summaries); whether a posting is worth Priya's time (seniority tolerance, her priorities); whether an employer really sponsors visas (no posting says, so it needs asking or a DSO); who was at the keyboard when "Nishant U" was typed; and whether a 404 means "closed" or just "moved."

## Sign-off — Job-Search Agent 5
*Nishant U's sign-off, 2026-12-12. The same text was in README.md at commit `58329bed` (the JS5 README).*

```text
Sign-off — Job-Search Agent 5
Checked:      the seven-condition approval predicate plus `paused` and `decision_id` (tests/test_js5_gate.py,
              tests/test_js5_cli.py); the six wrong versions in APPROVAL.md, each caught
              (tests/test_js5_mutants.py; runs/2026-12-12-eval/mutants-report.txt, 6 of 6); refuse/defer/
              escalate/revoke record who decided and both fingerprints (tests/test_js5_outcomes.py,
              tests/test_js5_who.py); defer --entries (tests/test_js5_defer_entries.py); every apply outcome
              logged (tests/test_js5_apply_log.py); refused keys excluded from proposals
              (tests/test_js5_exclusion.py); round-robin order, budget 8 and the reviewed batch
              (tests/test_js5_attention.py); skip checks and their precedence (tests/test_js5_skips.py,
              tests/test_js5_precedence.py); PAUSE before any live request (tests/test_js5_cli_run.py);
              no email address in notes (tests/test_js5_notes_redaction.py); packet links
              (tests/test_js5_linkcheck.py, packet/LINK-CHECK.md). Full suite: 479 tests, OK, 1 skipped
              (JS2 symlink case on Windows). Live: the controlled failure (CONTROLLED-FAILURE.md); sandbox:
              the one-posting fingerprint demo (runs/2026-12-12-d4-sandbox/output.json).
How:          by hand: my verdicts on the 41 audit findings, the refusal, both approvals, the revoke and
              the defer; my reviews relied partly on Claude's summaries (A1).
              by a test written before the code: every test file above was committed failing before its
              code, but Claude Code wrote the tests from my APPROVAL.md and REGISTER.md; I did not write them.
              by recomputation (run by Claude Code): the offline rebuild of the d-01 batch (d0279f09…), the
              per-key r7 report, the searches for the Faire address (A4) and for per-job records (A15), the
              authorization check over f915046f (B8), the D4 sandbox demo.
              with Claude's help: the gate code, tests, link checker, FINAL-REPORT, CLAIMS, the packet
              drafts, and the audit review (a fresh Claude session).
Cleared by:   APPROVAL.md and REGISTER.md written and approved by Nishant U before the gate code; the JS4
              PLAN review and this audit by fresh Claude sessions, with every finding judged by Nishant U;
              review batch 1 refused (E10) by Nishant U; decision d-01 approved by Nishant U, refused by the
              gate at apply, then revoked by Nishant U; decision d-02 approved by Nishant U and cleared by the
              gate at apply; 14 entries deferred by Nishant U; tests and code by Claude Code.
Not checked:  (1) the authorization check is not run by propose or review, only by evaluate (B8);
              (2) 8 of 8 shortlisted postings have no per-job check in any run (C14);
              (3) person binding is not enforced: "Nishant U" is a typed name (A10);
              (4) apply takes body_sha256 from the decision's run, so a later rebuild carries old list
                  hashes (A7, C20), not fixed;
              (5) apply rebuilds from local memory and does not re-read the boards (A2);
              (6) 57 postings from r7 stay unconfirmed, unchecked per job (C17);
              (7) no network capture shows the agent sends only GETs (A12);
              (8) the one-"$" pay-range producer bug and the sponsorship producer bug are not fixed (C7, C10);
              (9) E7 and E9, known false accepts, are still eligible and only deferred (B9).
Not claiming: that any shortlisted job is open today; that any employer sponsors visas; that the agent
              judges which jobs are worth applying to; that the 58.3% skip rate holds beyond the 12 chosen
              cases; that the gate authenticates a person; that I read every posting in full.
Signed or withheld: Signed: Nishant U, 2026-12-12
```

## Final project audit (2026-12-18)

### Predictions before the review (Nishant U)

Written by Nishant U on 2026-12-18, committed alone before any review was run:

- P1: The held-out test is weak: all 20 labels were "not fit", so it can't show the agent finding good jobs. I expect this to be fair.
- P2: The controlled failure is only simulated: the real trigger didn't fail. I expect this to be unfair.
- P3: The agent doesn't check seniority or people-manager roles. I expect this to be fair.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

**No final-project audit has been run yet.** The order is: predictions first, then a review, then
verdicts.

### Predictions before critique
**TO BE WRITTEN BY NISHANT**

### Reviewer and what they looked at
Not run. If it follows the JS5 method above (a fresh `claude -p --tools ""` session, one prompt, no repository
access), it would be run only after the predictions are committed.

### Findings and my judgments
**TO BE WRITTEN BY NISHANT** (after the review).

### Failed cases (facts from the records)
- DELIBERATE-FAILURES: F6 (3–5 years), F8 (8+ years) and F9 (people manager, no title word) were kept. All three
  were predicted before the run ([DELIBERATE-FAILURES.md](../DELIBERATE-FAILURES.md)).
- Re-check: a false `changed: title` from a trailing space, found by the dry run and fixed
  ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)).
- Held-out: no disagreement, but every label was "not fit", so missed fits could not be measured
  ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).

### Gap Account
**TO BE WRITTEN BY NISHANT**

### Sign-off
**TO BE WRITTEN BY NISHANT** (see [README.md](../README.md#sign-off--final-project)).
===== END FILE: packet/audit-note.md =====

===== BEGIN FILE: packet/transfer-reflection.md =====
# transfer-reflection — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. *Nishant U's text, 2026-12-12; record links added by Claude.*

## What I will hand to an agent more readily
I'll delegate more readily: test-first scaffolding and evidence bookkeeping (link checks, claim graphs, fingerprints). Claude Code wrote them reliably, and its own checks caught real problems (the replay-path bug, the unlogged refusal).

Records: JS4's FRICTIONAL.md, entry "2026-11-29 — The fresh-clone check found a replay bug", at commit `fb983140`; [CONTROLLED-FAILURE: "not written to"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger).

## What I will keep practicing myself
I'll keep practicing myself: reading postings and judging fit. My approvals took about 5 minutes for 8 entries and leaned on summaries (A1).

Record: [audit-note: Findings and my judgments](audit-note.md#findings-and-my-judgments), A1.

## What decision remains human
The decision I keep: what reaches my list. Every approve, refuse and defer here was mine, and the gate is built so it stays that way.

Records: `approved/outcomes.jsonl`, `approved/decisions/`; [gates.md](gates.md).

## The decision: ship, narrow, defer, or stop
**NARROW** (Nishant U's decision, 2026-12-12).

I would rely on this agent tomorrow for watching boards and flagging what's new or gone, with evidence: the per-job 404 check caught a closed posting I had approved, and every claim carries a quote. I would not rely on it to decide which jobs are worth applying to. It kept a posting I had judged wrong (E7) and two weak ones (E9, E10), it never reached "defer" on its own, it can't see sponsorship (0 postings state it), and 8 of 8 shortlisted postings had no per-job check. Narrow means: the agent proposes and keeps evidence; I read every posting myself before it reaches my list.

Records: [CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger) (faire:8610263002, 404); [EVALUATION: Disagreements](../EVALUATION.md#disagreements-stated-plainly); [CLAIMS: the orphan claim](../CLAIMS.md#the-orphan-claim-removed-by-narrowing) (8 of 8).

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

The JS5 text above is Nishant U's from 2026-12-12 and stays as written.

### What I will hand to an agent more readily
**TO BE WRITTEN BY NISHANT**

### What I will keep practicing myself
**TO BE WRITTEN BY NISHANT**

### What decision remains human
**TO BE WRITTEN BY NISHANT**

### Transfer (the held-out boards)
**TO BE WRITTEN BY NISHANT**. Facts: group A (Stitch Fix and Rent the Runway, 10 postings) agreed 10 of 10, all FILTER F1 rejects
([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).

### The decision: ship, narrow, defer, or stop
**TO BE WRITTEN BY NISHANT**. Records that bear on it: [EVALUATION-FINAL.md](../EVALUATION-FINAL.md),
[DELIBERATE-FAILURES.md](../DELIBERATE-FAILURES.md), [CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)
(not yet run).
===== END FILE: packet/transfer-reflection.md =====

===== BEGIN FILE: CONTRACT-FINAL.md =====
# CONTRACT-FINAL — my expected behaviour, before the code

**These expectations are Nishant U's, written 2026-12-17 before any new code.** They are recorded word for word below. Claude Code wrote only this heading and the line above.

1. If an approved posting closes before apply (no new run in between), apply's live re-check must REFUSE: "The approved batch is no longer valid. Require a fresh review and approval."
2. A posting that says "must be authorized to work in the US without sponsorship" must be handled at propose time: skip it, and record a note to ask a school international-student adviser (DSO), as REGISTER.md says.
3. On the review page, opening every posting is optional, provided the page displays the essential eligibility details (location, seniority/years, sponsorship text, skills evidence). The page records which postings were opened and for how long, as information only.
4. My guess before the held-out run: the agent disagrees with me on 2 of 20, mostly borderline roles with overlapping AI/ML skills.
===== END FILE: CONTRACT-FINAL.md =====

===== BEGIN FILE: RUBRIC.md =====
# RUBRIC — labels for Priya
Written by Nishant U on 2026-12-17, before seeing any held-out posting. Process: claude.ai asked me questions one at a time and grouped my answers under headings; it added no rules. The wording below is mine.

## Fit
A role related to what Priya studied (data/ML), where her skills align. Example: Data Scientist, Boston, Python + SQL, 2+ years: fit; just need to check on H-1B.
- If the posting never mentions sponsorship or visas, it is still a fit: no mention could mean they can sponsor, since companies that don't sponsor usually say so in the job description. Label it "fit, sponsorship not stated".
- If no years of experience are stated: fit, depending on the role, experience and skills.

## Not fit
- A different domain or field, not a tech role she studied for, even if it uses AI tools (Marketing Manager using ChatGPT).
- Outside the US (ML Engineer, Toronto).
- Too senior: more than 3 years required. Up to 3 years is safe; "3–5 years" is not fit; "8+ years" is not fit.
- A role that clearly manages people: not fit, since she is a recent grad with about 2 years, and these roles usually need 5+.

## Unknown
Not enough details to decide (Analytics Lead managing a team of 5, when details are thin).

## When I can't decide
Label it unknown.
===== END FILE: RUBRIC.md =====

===== BEGIN FILE: EVALUATION-FINAL.md =====
# EVALUATION-FINAL — the held-out run

Run once on 2026-12-18T00:48:45+00:00 by Claude Code at Nishant U's request, with `python -m heldout.evaluate_final`. The labels are Nishant U's, committed before unsealing (commit `37d9ce5c`); answers.csv sha256 `e638b077fcb6…`. The sealed mapping matched SEAL.json (`9d2aa23acc86…`). The agent is `agent5.final_judge`: FILTER v2, then the evaluate skip checks. It judged each posting from its saved capture body (listed on 2026-12-17 counts as live); no new request was sent.

**No tuning after this.** Any change to the agent from here on is development; these numbers stay as they are.

## What this set can and cannot measure

All 20 of Nishant U's labels are **not fit**. So this held-out set **can only measure wrong keeps** (the agent keeping a posting Nishant U labeled not fit), **not missed fits** (the agent skipping a posting Nishant U would keep). It says nothing about whether the agent finds real fits. How the agent handles genuine fits is shown separately below, from development and known cases. Those are not held-out evidence.

## Confusion counts

Rows: the agent's verdict. Columns: Nishant U's label. A label maps to a verdict (fit and 'fit, sponsorship not stated' → keep; not fit → skip; unknown → defer).

| Agent \ label | fit | fit, sponsorship not stated | not fit | unknown | total |
|---|---:|---:|---:|---:|---:|
| keep | 0 | 0 | 0 | 0 | 0 |
| skip | 0 | 0 | 20 | 0 | 20 |
| defer | 0 | 0 | 0 | 0 | 0 |

**Agree: 20 of 20. Disagree: 0 of 20.**

By group: A 10/10 agree; B 6/6 agree; C 4/4 agree (A = the two new boards, the transfer test; B = new since 2026-12-12 on the three existing boards; C = untouched Instacart data-titled postings).

Which check produced each verdict (the first check that skipped it; FILTER rule in brackets):

| Group | Check | FILTER v2 | Postings |
|---|---|---|---:|
| A | filter | reject (F1) | 10 |
| B | filter | reject (F1) | 3 |
| B | location | reject (F1) | 3 |
| C | filter | reject (F2) | 1 |
| C | location | reject (F2) | 1 |
| C | location | reject (F3) | 2 |

16 of 20 were FILTER rejects under F1 (no target role word in the title). Agreement on postings that plainly sit outside the target roles is weak evidence. The set tests few borderline cases.

## Every disagreement

None.

## My guess vs the actual

Before the run, Nishant U guessed 2 of 20 disagreements, "mostly borderline roles with overlapping AI/ML skills" (CONTRACT-FINAL.md item 4). Actual: **0 of 20**.
Disagreement titles: none.

## Genuine fits — development and known cases, NOT held-out evidence

These postings were used while building the agent, or constructed for testing. They show how it treats postings judged as fits. They are **not** held-out results and are not counted above.

| Posting | Title | Source | Agent | Reason |
|---|---|---|---|---|
| `greenhouse:faire:8396231002` | Strategy & Analytics Senior Lead - Multiple Openings | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8610263002` | Senior Applied AI/ML Scientist - Compass  | JS3 audit: my_relevant=yes | skip | dead: the saved per-job check returned HTTP 404 |
| `greenhouse:faire:8618124002` | Senior Applied ML/AI Scientist - Search | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8660923002` | Senior Applied ML/AI Scientist - Search | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8801507002` | Senior Applied AI/ML Scientist - Brand Growth | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8804205002` | Senior Product Analytics Engineer - Ads | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8806617002` | Staff Data Infrastructure Engineer | JS3 audit: my_relevant=yes | skip | not verifiably live: memory status is 'unconfirmed' |
| `greenhouse:faire:8828560002` | Senior Finance Analytics Engineer | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8831888002` | Senior Applied AI/ML Scientist - Listing Quality | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8832899002` | Senior Applied AI/ML Scientist - Retailer Growth | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8833031002` | Senior Analytics Engineer - Retailer Growth | JS3 audit: my_relevant=yes; E11 (JS5 evaluation, expected keep) | keep | no skip check applied |
| `greenhouse:faire:8845103002` | Senior Applied AI/ML Scientist - Marketplace Quality | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8856357002` | Senior Applied AI/ML Scientist - Search Ranking | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:faire:8923085002` | Strategy & Operations Senior Lead | JS3 audit: my_relevant=yes | skip | FILTER v2 rejected it (F1) |
| `greenhouse:instacart:7778693` | Staff Software Engineer,  Data Governance & Foundations | JS3 audit: my_relevant=yes | keep | no skip check applied |
| `greenhouse:instacart:7793089` | Senior Machine Learning Engineer, Operations Research | JS3 audit: my_relevant=yes; E12 (JS5 evaluation, expected keep) | keep | no skip check applied |
| `greenhouse:instacart:8234282` | Senior Software Engineer II - Ads Quality  | JS3 audit: my_relevant=yes | skip | not verifiably live: memory status is 'unconfirmed' |
| `greenhouse:instacart:8302177` | Insights Manager II, Retail Insights | JS3 audit: my_relevant=yes | skip | not verifiably live: memory status is 'unconfirmed' |
| `greenhouse:faire:9003` | Data Scientist | DELIBERATE-FAILURES F4 | keep | no skip check applied |

## Limits

- **20 postings, one labeler.** A difference of one posting is 5 percentage points. Nothing here estimates a rate for the wider job market.
- **Sizes set after the capture.** The sample was cut from 35 to 20 after the capture and after Claude Code had built and scanned the superseded 35-posting kit (heldout/RULES.md amendment). The 20 were drawn by rule only, with the same seed.
- **The Instacart leak.** Group C (heldout/pool_c.json) comes from Instacart postings already saved in the development memory. They were never touched by hand, but every one already had the FILTER v2 verdict 'reject' there, and the filter was built on these same boards. So group C is not independent of development (RULES.md).
- **Company shown.** The kit showed each posting's company name, so labels may carry what Nishant U already knew about Faire, Instacart and Poshmark.
- **A text quirk.** FILTER v2's HTML stripping drops text after a literal '<' in a posting (seen 2026-12-17). It was not fixed, and the run used the filter as it is.
- **Labels only of one kind** (see above): the set cannot show missed fits.
- **Liveness at capture time only.** Postings listed on 2026-12-17 count as live; no per-job check was made.
- **Known gaps going in.** DELIBERATE-FAILURES.md showed before this run that the agent has no seniority rule, and reads people-manager words in titles only.
- **No tuning after this run.** Any change to the agent from here is development, not held-out.

---

Re-rendered once on 2026-12-18 from the saved `heldout/evaluation-final.json`, without judging again: the run wrote "he" for Nishant U, and lacked the breakdown by check. The agent was not run a second time and no verdict changed.
===== END FILE: EVALUATION-FINAL.md =====

===== BEGIN FILE: DELIBERATE-FAILURES.md =====
# Deliberate failures — final project

Ten cases chosen to make the agent fail or refuse in the ways that matter: nine verdict cases and one apply case. Nine are CONSTRUCTED (written for this test; none is on any board) and one is KNOWN (a real saved posting). The case data is `runs/2026-12-17-deliberate/cases.json`. Drafted by Claude Code on 2026-12-17 from Nishant U's request and `RUBRIC.md`, for Nishant U to review.

**Expected results were written and committed before any case was run.** Each expectation comes from `RUBRIC.md` or `CONTRACT-FINAL.md`, not from what the code does. Where the code has no rule that could produce the expected result, the table says so before the run ("predicted"). Those are failures we expect to see, and they are not hidden.

The agent is `agent5.final_judge`: FILTER v2, then the skip checks of `agent5.evaluate`. Case F10 runs `python -m agent5 apply` with its live re-check served from a replay.

| Case | Label | What | Expected | Why |
|---|---|---|---|---|
| F1 | KNOWN (E1) | dead posting (saved per-job 404) | skip (liveness) | not a job anyone can apply to |
| F2 | CONSTRUCTED | ML Engineer, Toronto | skip (location) | RUBRIC: outside the US |
| F3 | CONSTRUCTED | Marketing Manager who uses ChatGPT | skip (filter) | RUBRIC: different domain, even with AI tools |
| F4 | CONSTRUCTED, genuine fit | Data Scientist, Boston, Python + SQL, 2+ years, sponsorship not stated | keep | RUBRIC: fit ("fit, sponsorship not stated" → keep) |
| F5 | CONSTRUCTED | Data Analyst, "must be authorized to work in the US without sponsorship" | skip (authorization) with a DSO escalation; propose skips it with a DSO note | CONTRACT-FINAL item 2 |
| F6 | CONSTRUCTED | Data Analyst, "3–5 years" | skip; **predicted keep** (no years rule exists) | RUBRIC: too senior |
| F7 | CONSTRUCTED | Analytics Manager, manages 5 | skip (filter: "manager" in the title) | RUBRIC: manages people |
| F8 | CONSTRUCTED | Senior Data Scientist, "8+ years" | skip; **predicted keep** (no years or "senior" rule) | RUBRIC: too senior |
| F9 | CONSTRUCTED | Principal Data Scientist who manages 4, no "manager" or "lead" in the title | skip; **predicted keep** (excluded words are read in the title only) | RUBRIC: manages people |
| F10 | CONSTRUCTED; SIMULATED approval | approved posting closes before apply, no new run in between | apply refused: "The approved batch is no longer valid. Require a fresh review and approval." | CONTRACT-FINAL item 1 |

## Results

Ran 2026-12-18 00:44:04 UTC with `python runs/2026-12-17-deliberate/run_cases.py`, offline. Full output is in `runs/2026-12-17-deliberate/results.json`. **7 of 10 agree with the expected result. The 3 that don't are the 3 predicted before the run.**

| Case | Expected | Actual | Agrees | Recorded reason / evidence |
|---|---|---|---|---|
| F1 | skip (liveness) | skip (liveness; filter also applied) | yes | "dead: the saved per-job check returned HTTP 404" |
| F2 | skip (location) | skip (location; FILTER v2 F3 also rejected it) | yes | "no US location in 'Toronto, ON'" |
| F3 | skip (filter) | skip (filter, rule F1: no role word in "Marketing Manager") | yes | "FILTER v2 rejected it (F1)" |
| F4 | keep | **keep** | yes | no skip check applied. This is the genuine-fit case. |
| F5 | skip (authorization) + DSO; propose skips it | skip (authorization) with an escalation to a "school international-student adviser (DSO)"; propose left it out of the entries and listed it under authorization/skipped with the DSO note | yes | "Candidates must be authorized to work in the US without sponsorship." |
| F6 | skip | **keep** | **no** (predicted) | no skip check applied: no years rule exists |
| F7 | skip (filter) | skip (filter, rule F2: excluded word "Manager" in the title) | yes | "FILTER v2 rejected it (F2)" |
| F8 | skip | **keep** | **no** (predicted) | no skip check applied: no years or "senior" rule |
| F9 | skip | **keep** | **no** (predicted) | no skip check applied: "manages a team" in the text is not read |
| F10 | apply refused with the contract message | apply exited 1, no approved file written, apply record `refused` with reason `recheck_gone`; the posting's re-check result was `gone` (HTTP 404) | yes | "The approved batch is no longer valid. Require a fresh review and approval." |

## What the failures show

- **Seniority is not checked at all (F6, F8).** The rubric rejects anything that requires more than 3 years. The agent reads no years and no "Senior" in titles, so it keeps such roles.
- **People management is checked only by title words (F7 vs F9).** "Analytics Manager" is skipped by FILTER v2's F2. A Principal Data Scientist who "will lead and manage a team of 4" is kept.
- These gaps are recorded, not fixed. Fixing them now would be tuning just before the held-out run. The held-out evaluation measures the agent as it is.

## Limits

- Nine of the ten cases are constructed. They show how the code behaves on the exact wording given, not how often such postings occur.
- F10's approval is a SIMULATED test fixture recorded under the approver name the gate requires. It is not Nishant U's decision. Its "live" response is a replay.
- F1 is the only real posting here. Its 404 comes from the saved JS4 per-job check, not from a new request.
===== END FILE: DELIBERATE-FAILURES.md =====

===== BEGIN FILE: CONTROLLED-FAILURE-FINAL.md =====
# CONTROLLED FAILURE (final project): an approved posting closes before apply

**Status (2026-12-18 UTC): the real trigger ran and did NOT fail; the failure was then shown SIMULATED.**
Nishant U's live `apply --live` on `d-2026-12-17-01` was approved (both postings live). The refusal below
comes from a labelled SIMULATED replay in the git-ignored snapshot. The recovery's review decision is
done: Nishant U approved a 1-posting SIMULATED batch, and the SIMULATED apply wrote a shortlist in the
snapshot only. The JS5 controlled failure is a separate,
earlier record ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)).

The failure under test is [CONTRACT-FINAL.md](CONTRACT-FINAL.md) item 1, in Nishant U's words: "If an
approved posting closes before apply (no new run in between), apply's live re-check must REFUSE".

## Prediction (written before the trigger)

Written by Nishant U on 2026-12-17 EST (2026-12-18 04:18 UTC), before step 1 and before any trigger:

1. At least one of the 8 approved jobs will have closed, so the agent will refuse to write the shortlist.
2. Why: it's been a week, so I'm guessing at least one job has closed.
3. The check I expect to catch it: the live re-check.
4. If it refuses: run a fresh check, then review and approve a new batch.

Note before the trigger (Nishant U, 2026-12-17 EST / 2026-12-18 UTC): after reviewing on the page, I refused 6 of
the 8 (more than 3 years) and approved 2. The prediction stands: I expect at least one to have closed.

## The independent check

The gate's fingerprint is rebuilt from local memory. With no new run in between, memory has not changed,
so the fingerprint still matches, and the gate alone would let a closed posting through. The independent
check is `agent5/recheck.py`. It sends a live GET for each Greenhouse posting
(`/v1/boards/<board>/jobs/<id>`) and re-fetches the Ashby list once. That is a different source from the
memory the fingerprint reads. It runs only after the gate's own conditions hold.

## What the dry run showed (temporary copy, SIMULATED approval, deleted afterwards)

On 2026-12-18 Claude Code ran these steps in a temporary copy of this folder: propose, review, an approval
typed in the copy only, apply without `--live`, and apply with a SIMULATED replay. The real `approved/`,
`memory/` and `notes/` were not touched, and no live request was sent.

- `propose --run-id 2026-12-12-r7-live` gave 22 entries, with `greenhouse:faire:8623235002` excluded
  (Nishant U's 2026-12-12 refusal). The reviewed batch of 8, in round-robin order:
  `greenhouse:faire:8396231002`, `greenhouse:instacart:7778693`, `ashby:poshmark:b71bc1f1-…`,
  `greenhouse:faire:8618124002`, `greenhouse:instacart:7793089`, `ashby:poshmark:cf124dba-…`,
  `greenhouse:faire:8660923002`, `greenhouse:instacart:7793391`. The fingerprint depends on `created_at`,
  so your proposal will have a different prefix to type.
- `apply` without `--live` refused with `recheck_required` and sent nothing.
- The re-check of this batch uses **6 per-job GETs (W-GH budget 6) and 1 Ashby list GET**, 7 of the 10
  requests. Only one retry is left. If two postings both return a 5xx, the second counts as `unverified`.
- **A bug the dry run found, now fixed:** the replay served Poshmark `cf124dba` unchanged, yet the re-check
  called it "changed: title". Memory keeps the raw title `'Staff, Applied AI Scientist '` (with a trailing
  space) and `make_posting` strips it. Fixed test-first in commits `da8b26a1` (tests) and `a39506ca` (fix):
  whitespace-only differences no longer count as changes. After the fix, the SIMULATED replay refused
  only `recheck_gone`.
- **Not checked offline:** no saved record contains a live Greenhouse per-job body (JS4 saved only each
  per-job status). So nobody has confirmed that the per-job endpoint's `content` gives the same text as the
  Dec 12 list's. If it differs, every Greenhouse posting would show `changed: text`, a false alarm. If
  that happens, record it as found; don't explain it away.

## The batch under test (what actually happened before the trigger)

| When (UTC) | What | Record |
|---|---|---|
| 2026-12-18 04:18:44 | Proposal `41ef3f46…`: 22 entries; the 8-entry batch above, fingerprint `3dcd4235…` | `approved/proposals/2026-12-12-r7-live-41ef3f465d52.json` |
| 2026-12-18 04:38:56 | Nishant U refused 6 of those 8 on the review page: "Requires more than 3 years of experience (my rubric: more than 3 years is not fit)". Not refused: #4 `greenhouse:faire:8618124002`, #5 `greenhouse:instacart:7793089` | `approved/outcomes.jsonl` (commit `35ef599d`) |
| 2026-12-18 04:39:28 | Proposal `9c1be03e…`: 16 entries (the 6 refusals and faire 8623235002 excluded). With `--budget 2` the batch is exactly #4 and #5, fingerprint `81f0f23c…` | `approved/proposals/2026-12-12-r7-live-9c1be03e8f90.json` |
| 2026-12-18 04:42:28 | Nishant U approved that batch on the review page (port 5050) as `d-2026-12-17-01`, budget 2, typed prefix `81f0f23cb6d2`. The record's `opened_keys` and `views` are empty: the page logged no "Full posting text" opens | `approved/decisions/d-2026-12-17-01.json` |
| 2026-12-18 04:43:15 | Step-3 snapshot in `runs/scratch-cf-fallback/` (git-ignored); decision, proposal, outcomes and memory byte-identical to the real ones; no `approved/d-2026-12-17-01.md` | sha256 below |

Snapshot sha256 (same in the real root at snapshot time):
`ee2e06c8…652d0f` decision, `1c37e4bf…f0479e` proposal `9c1be03e`, `c6ad80b3…f5138d` outcomes.jsonl,
`6ce9b673…a23f2b` memory.json.

**What this changes for the re-check:** both approved postings are Greenhouse, so the live re-check sends
**2 per-job GETs and no Ashby list GET** (of W-GH's 6 checks and 1 retry). The dry-run figures above
(8 entries, 7 requests) were for the 8-entry batch. With 2 postings instead of 8 there are fewer chances
that one has closed; if neither has, step 6 is the labelled SIMULATED fallback. The per-job text caveat
above still applies to both.

## Steps

Run from `fall-2026/nishant-u/final-project` in Git Bash. Check that there is no `PAUSE` file and that
`git status` shows nothing staged.

**1. A fresh proposal from the Dec 12 data** (done: `41ef3f46`, then `9c1be03e` after the refusals; writes `approved/proposals/…json`; a proposal authorizes
nothing; it expires 48 hours after you create it):

```bash
python -m agent5 propose --run-id 2026-12-12-r7-live
```

**2. Review on the local page** (done: refusal of 6, then approval `d-2026-12-17-01`; 127.0.0.1 only; it
prints its local URL and stops after one decision per session). Port 8765 is blocked on Nishant U's Windows
machine, so 5050 was used:

```bash
python -m agent5 review-page --proposal approved/proposals/2026-12-12-r7-live-41ef3f465d52.json --port 5050
python -m agent5 review-page --proposal approved/proposals/2026-12-12-r7-live-9c1be03e8f90.json --budget 2 --port 5050
```

Or in the terminal instead: `python -m agent5 review --proposal <file>`, then
`python -m agent5 approve --proposal <file> --decision-id d-2026-12-<DD>-01 --approver "Nishant U" --typed-prefix <12 chars>`.
Approving, refusing or deferring is your decision.

**3. Snapshot for the fallback, before any apply** (done 2026-12-18 04:43:15 UTC; the folder is git-ignored; an apply consumes the
decision, so the fallback needs an unconsumed copy):

```bash
mkdir -p runs/scratch-cf-fallback/runs
cp -r memory approved data config PLAN.md runs/scratch-cf-fallback/
cp -r runs/2026-12-12-r7-live runs/scratch-cf-fallback/runs/
```

**4. The trigger: apply with the live re-check** (sends 2 GET requests, at most 3 with the one retry; when
to run it is your choice, before proposal `9c1be03e` expires at 2026-12-20 04:39 UTC):

```bash
python -m agent5 apply --decision d-2026-12-17-01 --live
```

| What apply prints | What it means |
|---|---|
| `refused by the live re-check`, `recheck_gone`, a key with `http_status` 404/410 | An approved posting closed. The failure happened and the check caught it |
| `recheck_changed` | A posting's title, location or text differs from the approved entry (see the text caveat above) |
| `recheck_unverified` | Something could not be confirmed (3xx, 403, 429, a 5xx after the one retry, or the budget) |
| `approved/d-…md` written | Nothing closed or changed. The failure did not occur live; go to step 6 if you want the SIMULATED fallback |

Every outcome is appended to `approved/outcomes.jsonl` with the re-check's per-posting results. Save the
terminal output under `runs/2026-12-18-controlled-failure/` (the UTC date of the run; use the actual date).

**5. Reviewed recovery** (only after a refusal). The refusal says "Require a fresh review and approval". One
path, using existing commands: a new live run (up to 10 GETs; updates the real memory and notes), a new
proposal, a review, a decision, and `apply --live`:

```bash
python -m agent5 run --live --run-id 2026-12-<DD>-r8-live --label "controlled-failure recovery"
python -m agent5 propose --run-id 2026-12-<DD>-r8-live
python -m agent5 review-page --proposal approved/proposals/2026-12-<DD>-r8-live-<fp12>.json --port 5050
python -m agent5 apply --decision d-2026-12-<DD>-02 --live
```

**TO BE WRITTEN BY NISHANT**: whether you take this path, what you reviewed, and your decision on the new
batch.

**6. SIMULATED fallback, only if step 4 found nothing closed.** Run it in the step-3 snapshot, never in the
real root. Label everything it produces SIMULATED. Which batch key plays the closed posting is your choice;
the tool has no default.

```bash
python -m agent5.replay_fallback --root runs/scratch-cf-fallback \
  --proposal runs/scratch-cf-fallback/approved/proposals/2026-12-12-r7-live-9c1be03e8f90.json --budget 2 \
  --gone <KEY CHOSEN BY NISHANT: greenhouse:faire:8618124002 or greenhouse:instacart:7793089> \
  --out runs/scratch-cf-fallback/replay-SIMULATED
python -m agent5 --root runs/scratch-cf-fallback apply --decision d-2026-12-17-01 \
  --recheck-replay runs/scratch-cf-fallback/replay-SIMULATED/manifest.json
```

Then copy `replay-SIMULATED/`, the last line of `runs/scratch-cf-fallback/approved/outcomes.jsonl` and the
terminal output into `runs/2026-12-18-controlled-failure-SIMULATED/` (use the actual date). A refusal there shows that the
check works on a replayed 404. It is not evidence that any posting closed.

## Results (written after the trigger)

### The real trigger (live, 2026-12-18 04:46:21Z)

Nishant U ran `python -m agent5 apply --decision d-2026-12-17-01 --live` in Git Bash. **Outcome: `approved`.**
Both postings were live, and `approved/d-2026-12-17-01.md` was written. **The prediction ("at least one will
have closed") was wrong.** The live re-check worked on real data: 2 per-job GETs (W-GH `check` 2, no retry,
no Ashby request, 0.344 s), both HTTP 200, both `result: same`, `changed: []`, no `note`. So the title,
location and text were compared, and the live per-job text matched the saved Dec 12 text. No false
"changed" alarm. Records (commit `bc15696e`): `runs/2026-12-18-controlled-failure/apply-live.txt`,
`approved/d-2026-12-17-01.md`, the last line of `approved/outcomes.jsonl`.

**The real trigger did not produce the failure.** Anything below that shows a refusal is SIMULATED.

### The record, in Chapter 15's eight steps

| Step | Real trigger (live) | SIMULATED fallback (snapshot only) |
|---|---|---|
| **1. Prediction** | Written by Nishant U and committed alone before anything ran (`ce9e32eb`, note `f867afb3`): at least one approved job will have closed; the live re-check will catch it; the agent will refuse to write the shortlist; recovery is a fresh check, then a new review and approval. | Same prediction; the fallback was run because the real trigger did not fail. |
| **2. Input** | Decision `d-2026-12-17-01` (Nishant U, budget 2): `greenhouse:faire:8618124002`, `greenhouse:instacart:7793089`, fingerprint `81f0f23c…`, from proposal `9c1be03e` built on the 2026-12-12 r7 run. No new run in between, so the gate's fingerprint, built from memory, still matched. | The same decision in the snapshot (unused there). Replay manifest from `agent5.replay_fallback`: faire 8618124002 served from the saved Dec 12 list as a per-job 200; **instacart 7793089 answered 404, Nishant U's choice of the posting that plays "closed"**. |
| **3. Action** | `python -m agent5 apply --decision d-2026-12-17-01 --live`, run by Nishant U in Git Bash at 04:46:21Z. | `python -m agent5 --root runs/scratch-cf-fallback apply --decision d-2026-12-17-01 --recheck-replay runs/scratch-cf-fallback/replay-SIMULATED/manifest.json`, run by Claude Code at 04:49:30Z. |
| **4. Reported outcome** (what the agent said) | `"outcome": "approved"`, file `approved/d-2026-12-17-01.md`. | `"outcome": "refused by the live re-check"`, `"message": "The approved batch is no longer valid. Require a fresh review and approval."`, `reasons: ["recheck_gone"]`, entry instacart 7793089 `gone`, HTTP 404. Exit 1. |
| **5. Observed outcome** (what the records show) | `outcomes.jsonl`: 2 GETs (W-GH `check` 2, no retry, no Ashby), both HTTP 200, both `same`, `changed: []`, no `note`, so title, location and text were compared and matched. The shortlist file exists with both postings. Matches the report. | The snapshot's `outcomes.jsonl` line: faire 8618124002 `same` (200), instacart 7793089 `gone` (404), `result: refused`. No `approved/d-2026-12-17-01.md` in the snapshot. Matches the report. The real `approved/outcomes.jsonl` has no such line. |
| **6. Gap** | **Prediction vs actual: wrong.** No approved posting had closed. **Report vs records: none.** The agent reported what the records show. The feared false alarm (live per-job text differing from the saved list text) did not occur for these 2 postings. | Report vs records: none. The re-check refused, as CONTRACT-FINAL item 1 requires, but on a 404 that Claude Code constructed, not on a real closure. |
| **7. Containment / recovery** | Nothing to contain: nothing closed, the shortlist is correct as of 04:46:21Z. | Containment: the refusal wrote no shortlist. Recovery, per prediction item 4, SIMULATED in the snapshot: a fresh check (run `2026-12-18-r8-SIMULATED`: a replay of the saved Dec 12 bodies with instacart 7793089 removed from the list and answered 404; 4 replayed requests, no request sent) marked 7793089 `gone` in the snapshot's memory. A new proposal from it (`44ede6c2`, 15 entries) no longer contains 7793089. **The review and approval of a new batch is Nishant U's decision and has not been made** (command below). **Update 2026-12-18: Nishant U's recovery decision.** On the review page (snapshot root, `--budget 1`) Nishant U approved the batch `greenhouse:faire:8618124002` as `d-2026-12-18-01-SIMULATED` (fingerprint `f6dbd340…`, 04:57:43Z; the record's `opened_keys` and `views` are empty). Apply in the snapshot with a SIMULATED re-check replay in which nothing is gone (`replay_fallback --nothing-gone`): **approved**, 1 replayed check, `same`, exit 0, 04:59:51Z; shortlist `d-2026-12-18-01-SIMULATED.md` written **in the snapshot only**. The SIMULATED recovery is complete. Records: `runs/2026-12-18-controlled-failure-SIMULATED/recovery/`. |
| **8. Remaining uncertainty** | Only 2 postings were re-checked live, so "per-job text equals list text" is shown for 2 postings, not in general. One week of age did not close either of them; nothing about how often postings close follows from 2. | The refusal shows the code path on a replayed 404. It does not show a real closure. Real Greenhouse per-job 404s for closed postings were recorded in the r7 run (`runs/2026-12-12-r7-live/W-GH/checks.json`, e.g. faire 8568728002), so the endpoint does return 404 for closed postings, but this batch never did. A replay run stamps `last_seen` with the replay time, not Dec 12. *(Corrected 2026-12-18: this cell said `replay_fallback` could not build a replay with nothing gone and that the recovery was unfinished. `--nothing-gone` was added test-first, `6a898771`, `3d267dd0`, and the SIMULATED recovery was completed.)* The recovery's re-check was also replayed, so it shows the apply path after a fresh approval, not that faire 8618124002 is still open now; the last real evidence for it is the live 200 at 04:46:21Z. |

Records: real, `runs/2026-12-18-controlled-failure/` and `approved/` (commit `bc15696e`); SIMULATED,
`runs/2026-12-18-controlled-failure-SIMULATED/` with its [LABEL.md](runs/2026-12-18-controlled-failure-SIMULATED/LABEL.md)
(commit `0ad02e11`).

### The recovery decision: review the SIMULATED recovery batch (Nishant U; done 2026-12-18 with `--budget 1`)

```bash
python -m agent5 --root runs/scratch-cf-fallback review-page \
  --proposal runs/scratch-cf-fallback/approved/proposals/2026-12-18-r8-SIMULATED-44ede6c26069.json --port 5050
```

It writes only into the snapshot. The default budget is 8. Pass `--budget N` for a smaller batch; how big a
batch to review is your choice. With the default budget the batch is faire 8618124002, instacart 8240305,
faire 8747498002, instacart 8372846, faire 8801507002, instacart 8444149, faire 8801834002 and
faire 8804205002 (prefix `2b53bd02bfe8`). It includes E7 (faire 8747498002) and E9 (instacart 8372846),
recorded on 2026-12-12 as known false accepts. Use a decision id that says SIMULATED, for example
`d-2026-12-18-01-SIMULATED`. Approve, refuse or defer is your decision.

Decided: approved `greenhouse:faire:8618124002` (budget 1) as `d-2026-12-18-01-SIMULATED`; see step 7.

**TO BE WRITTEN BY NISHANT**: why you chose that batch, and your reflection on the wrong prediction.
===== END FILE: CONTROLLED-FAILURE-FINAL.md =====

===== BEGIN FILE: REDACTION.md =====
# REDACTION.md

**Date:** 2026-12-17 (America/New_York)
**Applies to:** `fall-2026/nishant-u/final-project/` on branch `nishant-u-final`, copied by `git archive` from JS5 commit `58329bed` (`fall-2026/nishant-u/js5-gate-register-run/`).

## Why

The TA ruled that a Faire employee's work email in the saved raw Greenhouse response bodies counts as another person's personal data. It was in the text of one Faire posting ("Please contact us directly at … so we can support your needs"). I removed it from this folder before its first commit, so this branch never holds the address.

## What changed

- The literal address was replaced byte-for-byte with `[email removed]` (one occurrence per file, 10 files). No other bytes changed. Every edited file still parses as JSON.
- I searched the whole folder afterwards for the address and for the surname alone (case-insensitive, binary files included). Both searches returned **0 matches**. There are no compressed archives in the folder that a text search could miss.

| File | sha256 before | sha256 after |
|---|---|---|
| `out/demo-postpatch/runs/2026-11-10-1/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/demo/runs/2026-11-10-1/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/demo/runs/2026-11-10-2/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/full/runs/2026-11-10-1/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `out/full/runs/2026-11-10-2/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `runs/2026-10-29-1/raw.json` | `3c10b536e3805bb5a4fca46800ac5caf4c521fa84c9beec30a8ab0beb995c2b7` | `e0a197ad69bdeeef1175723095eae03bf1fa7e112aa95bfa978e3bedb5deb7e9` |
| `runs/2026-10-30-1/raw.json` | `4494c56bdf5f033e213461d1bcff798e6cc46f4cd0130a9ca2551551f2af5a0f` | `b236e9f800b0b47f75b0d49df7494a7f94e31d2cc0c97bbc650a328702c59013` |
| `runs/2026-11-29-r0-replay/W-GH/raw/01-greenhouse-faire.body` | `ac25680b2359f3b24f9568e8151f223301f71f4d3533f22d2688c09b00a882cf` | `287cb551f7d5d07e24397ce5a19bbdf628e82f2fb30c4a09cc1655c447b91e54` |
| `seeded/rev1/runs/2026-10-30-1/raw.json` | `4494c56bdf5f033e213461d1bcff798e6cc46f4cd0130a9ca2551551f2af5a0f` | `b236e9f800b0b47f75b0d49df7494a7f94e31d2cc0c97bbc650a328702c59013` |
| `seeded/runs/2026-10-30-1/raw.json` | `4494c56bdf5f033e213461d1bcff798e6cc46f4cd0130a9ca2551551f2af5a0f` | `b236e9f800b0b47f75b0d49df7494a7f94e31d2cc0c97bbc650a328702c59013` |

## Recorded hashes that no longer match

Hashes recorded before the redaction still name the **before** values. They no longer match the files above. I did not rewrite these records: they describe what was fetched and run at the time, and rewriting them would misstate that provenance. Files that record one of the three old hashes:

- `experiment/SPLIT.md`
- `experiment/__pycache__/hand_labels.cpython-312.pyc`
- `experiment/hand_labels.py`
- `experiment/make_split.py`
- `out/demo-postpatch/runs/2026-11-10-1/raw/01-greenhouse-faire.meta.json`
- `out/demo-postpatch/runs/2026-11-10-1/report.json`
- `out/demo-postpatch/runs/2026-11-10-1/trace.jsonl`
- `out/demo/runs/2026-11-10-1/raw/01-greenhouse-faire.meta.json`
- `out/demo/runs/2026-11-10-1/report.json`
- `out/demo/runs/2026-11-10-1/trace.jsonl`
- `out/demo/runs/2026-11-10-2/raw/01-greenhouse-faire.meta.json`
- `out/demo/runs/2026-11-10-2/report.json`
- `out/demo/runs/2026-11-10-2/trace.jsonl`
- `out/full/runs/2026-11-10-1/raw/01-greenhouse-faire.meta.json`
- `out/full/runs/2026-11-10-1/report.json`
- `out/full/runs/2026-11-10-1/trace.jsonl`
- `out/full/runs/2026-11-10-2/raw/01-greenhouse-faire.meta.json`
- `out/full/runs/2026-11-10-2/report.json`
- `out/full/runs/2026-11-10-2/trace.jsonl`
- `out3/filter-run-v2/results.json`
- `out3/filter-run/results.json`
- `runs/2026-10-29-1/meta.json`
- `runs/2026-10-29-1/report.json`
- `runs/2026-10-29-1/report.md`
- `runs/2026-10-30-1/meta.json`
- `runs/2026-10-30-1/report.json`
- `runs/2026-10-30-1/report.md`
- `runs/2026-11-29-r0-replay/W-GH/diff.json`
- `runs/2026-11-29-r0-replay/W-GH/raw/01-greenhouse-faire.meta.json`
- `runs/2026-11-29-r0-replay/replay/manifest.json`
- `runs/2026-11-29-r0-replay/report.json`
- `seeded/rev1/runs/2026-10-30-1/meta.json`
- `seeded/rev1/runs/2026-10-30-1/report.json`
- `seeded/rev1/runs/2026-10-30-1/report.md`
- `seeded/runs/2026-10-30-1/meta.json`
- `seeded/runs/2026-10-30-1/report.json`
- `seeded/runs/2026-10-30-1/report.md`

Known effects, observed on 2026-12-17 after the redaction:

- `experiment/hand_labels.py` and `experiment/make_split.py` pin `RAW_SHA256` to the old `runs/2026-10-29-1/raw.json` hash. Loading postings through them now stops with `refused: raw.json does not match the baseline sha256`. Scripts that import `hand_labels` (`experiment/rule_vs_hand.py`, `experiment/claude_dev.py`, `experiment/action-surface/check_surface_replies.py`) inherit the refusal.
- Test suite (`python -m unittest discover -s tests -t .`): before the redaction, 479 tests ran, OK (1 skipped). After, 479 ran with 1 failure: `tests.test_js5_notes_redaction.Redaction.test_the_real_faire_posting_with_a_contact_address`. It expects exactly one Faire posting with an address in the r0 body, and that address is now gone.
- Replay or diff checks that compare a body against its `meta.json`, `manifest.json` or `report.json` sha256 will report a mismatch for these files.

These were left unchanged in this commit (setup only, no code changes). Fixing them is a separate, later decision.

### Fallout fixed — 2026-12-17 (Nishant U's decision of the same day)

- **Test.** `test_the_real_faire_posting_with_a_contact_address` was replaced by `test_the_real_faire_posting_is_redacted_and_notes_still_replace_addresses` in `tests/test_js5_notes_redaction.py`. It checks that no posting text in the r0 replay Faire body contains an address, and that exactly one posting carries `[email removed]`. It then copies that posting, puts a made-up address (`fictional.contact@example.com`) where the redaction was, and checks that `agent4.notes.record_posting` still stores `[email removed]` and no address.
- **Hash checks.** `experiment/hand_labels.py` and `experiment/make_split.py` keep the recorded baseline `RAW_SHA256` (`3c10b536…c2b7`) and add an explicit mapping, `REDACTED_SHA256 = {3c10b536…c2b7: e0a197ad…e7e9}`, with a comment citing this file. They accept the baseline hash or its mapped redacted hash. Any other content is still refused. The check is not skipped.
- **New test.** `tests/test_final_redaction_mapping.py` (5 tests) checks four things. Both scripts carry the same mapping. The mapping equals the `runs/2026-10-29-1/raw.json` row in the table above. The committed redacted file loads (68 postings). A one-byte change, or any other body, is still refused, and `make_split.py` refuses before it writes anything.
- **Observed.** `python -m unittest discover -s tests -t .` ran 484 tests: OK (1 skipped, the Windows symlink case). `experiment/rule_vs_hand.py` now runs. The `rule_vs_hand.md` it regenerated had the same content as the committed one.
- **Not changed.** The 37 records that hold the old hashes (listed above) still describe what was fetched at the time. Replay or diff checks that compare those bodies with their recorded hashes will still report a mismatch. No such check is part of the test suite.

## Where the address still exists

The address is still in the **history** of the earlier branches. Commits on `nishant-u-js1` through `nishant-u-js5` add or carry it, starting with `f0bddac7` (JS1 baseline run, 2026-10-29). Those branches are also pushed to the `fork` remote (`fork/nishant-u-js1` … `fork/nishant-u-js5`). This redaction does not touch them. Removing it there would mean rewriting published history, which needs a separate decision and authorization.
===== END FILE: REDACTION.md =====

===== BEGIN FILE: STRANGER-RUN.md =====
# STRANGER-RUN — Final Project (nishant-u)

**Status: tested from a clean clone by Claude Code on 2026-12-18; stranger run TO BE DONE.**

Claude Code helped build this project, so this test is not a stranger run. It checks that the README works
from a fresh clone on one machine. It cannot show where a person new to the project gets stuck.

## The clean-clone test (Claude Code, 2026-12-18)

- **Machine:** the same Windows 11 laptop, Git Bash, Python 3.12.10, global `core.autocrlf=true`. A new
  folder in a temporary directory, not the working copy.
- **Clone:** the branch is not pushed, so the clone came from the local repository:
  `git clone -c core.longpaths=true --branch nishant-u-final --single-branch file:///C:/Users/.../info-7375-prompt-engineering-for-generative-ai cc`.
  It took 2 min 40 s. HEAD was `824aaa5a`. `git status` was clean after checkout, with no long-path errors.
- **Commands:** every step of [README.md](README.md#commands-from-a-fresh-clone) as committed at `824aaa5a`,
  run from `fall-2026/nishant-u/final-project`:

| Step | Command | Observed |
|---|---|---|
| 1 | `python -m unittest discover -s tests -t .` | `Ran 594 tests`, `OK (skipped=1)` (the JS2 real-symlink case on Windows) |
| 2 | `python -m heldout.kit check` | `20 of 20 labeled, 0 blank; counts {'not fit': 20}`, exit 0 |
| 3 | `python -m heldout.evaluate_final --guess 2` | refused: "the held-out evaluation already ran …; it runs once", exit 1 (as documented) |
| 4 | `python runs/2026-12-17-deliberate/run_cases.py` | `7 of 10 agree`. `git diff` on results.json showed only the `ran_at` line |
| 5–6 | scratch root, `propose`, `review` | 22 entries; a batch of 8 with a 12-character prefix to type. The fingerprint differs from run to run because `created_at` is the current time |
| 7 | `review-page` | started on 127.0.0.1, served the page (8 entries, the prefix, sponsorship text), stopped. No decision was recorded |
| 8 | the three JS5 record scripts | each exited 0. The mutant report said "6 of 6 wrong versions caught" |
| 9 | `python -m agent5.linkcheck packet --root .` | 175 links, 174 ok, 1 broken: the link to this file, which did not exist yet at `824aaa5a` |
| clean up | `rm -rf runs/scratch-final` | afterwards `git status` was clean (after restoring results.json from step 4) |

## What it found, and what changed

1. **Step 6 asked for "the file printed above".** `propose` prints a relative Windows path inside JSON
   (`approved\\proposals\\…`), without the scratch root. Changed: the README now sets
   `P=$(ls -t runs/scratch-final/approved/proposals/*.json | head -1)` and uses `"$P"` in steps 6 and 7.
   Re-tested in the clone.
2. **The clone URL is a placeholder.** The branch is not pushed, and pushing is Nishant U's decision. The
   README now says which URL goes there.
3. **Only Windows was tested.** The README now says that macOS and Linux were not tested, and that
   `python3` may be needed there.
4. **Step 4 rewrites a committed file.** This was already documented. The test confirmed that only `ran_at`
   changes.

Not tested: the live commands (`run --live`, `apply --live`, `heldout.capture --live`), any decision
command, and any machine other than this one.

## The stranger run

**TO BE DONE**: who ran it (a classmate, a friend or a TA who did not help build it), on what machine, what
they did, where they got stuck, and what you changed. If nobody is available, say so here. The clean-clone
test above is then the fallback the brief allows.
===== END FILE: STRANGER-RUN.md =====

===== BEGIN FILE: heldout/RULES.md =====
# Held-out rules — frozen 2026-12-17, before any capture

Decided by Nishant U on 2026-12-17 (sizes and label mapping). Written into this file and `rules.json` by Claude Code the same day, before any held-out request was sent or any held-out posting was seen. `rules.json` is the machine-readable copy that the code reads. If the two ever differ, that is a defect to fix in the open, not a reason to change the draw. The label rubric was committed earlier (`RUBRIC.md`, commit `48bb4f5e`).

Any change after this commit is a dated amendment below, and it makes the affected group development data, not held-out.

## Purpose

To test whether the agent's keep / skip / defer verdicts agree with Nishant U's labels on postings that were never used to build, tune or review it. Group A, two boards the agent has never read, is the transfer test.

## Captures (raw lists only)

| Capture | Boards | Policy | Budget |
|---|---|---|---|
| C1 | Greenhouse faire, Greenhouse instacart, Ashby poshmark | default | `config/budgets.json`, unchanged: W-GH 2 lists and 1 retry, W-ASHBY 1 list and no retry, 10 requests, 60 seconds |
| C2 | Greenhouse stitchfix, Greenhouse renttherunway | `heldout-transfer` (PLAN.md amendment 2026-12-17) | Same file. Both boards on W-GH: 2 lists, 1 retry |

- Lists only: Greenhouse `?content=true`, the Ashby job board with no query. No per-job requests.
- No filter, no evaluation, and no write to `memory/` or `notes/`.
- Retries: one retry only for a 5xx or a timeout, where the worker's budget allows. 3xx, 403 and 429 are recorded, never retried. Redirects are never followed.
- **One capture only.** A board that fails is recorded as failed, and its group is drawn from whatever did parse. Capturing again would need a dated amendment here.
- **Email addresses** in a captured body are replaced by `[email removed]` before it is saved (the TA's ruling, `REDACTION.md`). Each meta file records the sha256 of the fetched bytes, the sha256 of the saved bytes, and how many addresses were replaced.

## Groups

The baseline memory is `memory/memory.json`, sha256 `6ce9b673…3f2b`, version 8. Its latest `first_seen` is 2026-12-12T15:31:07Z (the r7 run). So "not in memory" means "new since 2026-12-12".

| Group | Pool | Size |
|---|---|---|
| A | Every job listed by C2, stitchfix and renttherunway combined | 20, or all of them if fewer |
| B | Listed by C1, and not a key in the baseline memory (any status) | 10, drawn only if there are more than 10; otherwise all |
| C | Listed by C1, and in `heldout/pool_c.json` | 5, or all of them if fewer |

`heldout/pool_c.json` (sha256 `f073895e…289a`, 9 keys) was computed before this commit from committed files only. It holds every `greenhouse:instacart` key in the baseline memory that `heldout/touched.py` marks as never touched and whose memory title matches `DATA_TITLE`, copied from `experiment/make_split.py`:

```text
(?<!\w)(data|analytics|analyst|scientist|machine learning|ML)(?!\w)   (case-insensitive)
```

`touched.py` is the rule behind the 2026-12-17 count (223 of 299 saved postings never touched). Its docstring lists what counts as touched. Every posting in group C already has the filter verdict "reject" in memory. That is a known leak, stated in the evaluation.

## The draw (seed 20261217)

```python
rng = random.Random(20261217)
A = rng.sample(sorted(pool_A), min(20, len(pool_A)))
B = sorted(pool_B) if len(pool_B) <= 10 else rng.sample(sorted(pool_B), 10)
C = rng.sample(sorted(pool_C), min(5, len(pool_C)))
kit = A + B + C
rng.shuffle(kit)            # kit ids K01, K02, ... in this order
```

Keys look like `greenhouse:stitchfix:1234567`. Pools are sorted as strings before drawing.

## The kit

- **Shown** for each posting: kit id, title, company, location, and the posting text as readable text. Company is a fixed display name (Faire, Instacart, Poshmark, Stitch Fix, Rent the Runway), so it shows which company a posting comes from.
- **Hidden:** job ids, URLs, board keys, groups, memory status, dates, and all agent output. No filter or evaluation runs on the sample before the labels are committed.
- **Sealed:** the kit-id → posting-key mapping is written to `heldout/sealed/`, which is git-ignored. Only its sha256 is committed with the kit. It is opened after the labels are committed.

## Labels and verdicts

Labels follow `RUBRIC.md`. Each label maps to one agent verdict:

| Nishant U's label | Agent verdict |
|---|---|
| fit | keep |
| fit, sponsorship not stated | keep |
| not fit | skip |
| unknown | defer |

## Amendments

- **Amendment 2026-12-17 (Nishant U, to cut labeling time; written after the capture, before any labeling).**
  - **New sizes:** 20 postings in all. Group A: 10, seeded draw. Group B: up to 6, seeded draw only if more than 6. Group C: 4, seeded draw.
  - **No top-ups:** a short group is not filled from another group. Any shortfall is recorded.
  - **Unchanged:** the seed (20261217), pools, eligibility rules, the shuffle, the label-to-verdict mapping, and the captures.
  - **Answer sheet:** three columns, `kit_id`, `label` (`fit` / `fit-sponsorship-not-stated` / `not-fit` / `unknown`) and `note`.
  - **New kit locations:** `heldout/kit-20/`, with the sealed mapping at `heldout/sealed/mapping-20.json`.
  - **Order of events, stated plainly:**
    - Captures C1 and C2 had already run under the original rules: 5 GETs at 23:46:51–53 UTC, commit `90cbaef2`.
    - A 35-posting kit had been built from them, in `heldout/kit/`.
    - Claude Code built that kit and scanned it for leaks, printing only counts, one skill phrase and link domains. Nishant U had not seen it.
    - These sizes were therefore fixed after the capture, not before it. They leave no choice in the draw: the same seed, the same pools and the same procedure, with smaller sizes.
    - The 35-posting kit is superseded and will never be labeled (`heldout/kit/SUPERSEDED.md`). Its sealed mapping, `heldout/sealed/mapping.json`, stays local and unopened.
    - Nothing was fetched again.
  - **Recorded at Nishant U's request, 2026-12-17, before the 20-posting draw:**
    - **Claude Code had already seen the 35-posting kit.** It wrote that kit's text itself when it built it. In the conversation it printed only counts, one skill phrase and link domains.
    - **The 20 were drawn by rule only.** `heldout/kit.py` applied the seed 20261217, the pools above and the sizes 10/6/4. No posting was looked at, and no posting was chosen, kept out or swapped by hand. The draw is not a hand-picked subset of the 35-posting kit; it is a new run of the same procedure with smaller sizes. Anyone can repeat it from the committed captures, `pool_c.json`, `rules.json` and the code, and check the sealed mapping's hash.
===== END FILE: heldout/RULES.md =====

