You are auditing a supervised job-search agent's evidence packet (INFO 7375, Chapter 15). List concrete findings: claims not supported by the evidence shown, gaps in the gate or register, overstated conclusions, inconsistencies between documents. For each: what is wrong, where (file and section), and why it matters. Be specific; do not praise.

The documents follow, each between BEGIN FILE and END FILE markers, with its path in the folder.

===== BEGIN FILE: packet/brief.md =====
# brief — Job-Search Agent 5 (nishant-u)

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
1. `approved/<id>.md` exists only for a batch whose fingerprint Nishant U typed, and only while a batch
   rebuilt from current memory still has that fingerprint ([gates.md](gates.md)).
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
The agent may read three public boards, keep a versioned memory, and propose. Only Nishant U approves,
refuses, defers, escalates or revokes, and the gate enforces it
([APPROVAL: "Claude, Claude Code and automation may never approve"](../APPROVAL.md#the-approval-predicate)).
Earlier scopes: JS1's contract ([CONTRACT](../CONTRACT.md#in)), JS4's goal ([PLAN](../PLAN.md#goal)).

## When this workflow would be inappropriate
- For a real job seeker without that person's consent and their own review of every claim.
- For any decision about work authorization (a DSO's question, above).
- When a board's terms change to forbid automated reads, or the endpoints need a login.
- As evidence that a job is open today. "Live" means "on the list at the last run"
  ([CLAIMS, the orphan claim](../CLAIMS.md#the-orphan-claim-removed-by-narrowing)).
===== END FILE: packet/brief.md =====

===== BEGIN FILE: packet/data-boundary.md =====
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
===== END FILE: packet/data-boundary.md =====

===== BEGIN FILE: packet/action-surface-map.md =====
# action-surface-map — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Capability is
what the code can do. Authority is who may make it happen.

| Action | Kind | Capability (code) | Authority | External or irreversible? |
|---|---|---|---|---|
| GET three board lists, plus per-job GETs on Greenhouse | read, external | `agent4/policy.py` `ALLOWED` ([PLAN: Permissions](../PLAN.md#permissions-23)); budgets 10 requests, 60 s, 6 per-job checks ([PLAN](../PLAN.md#budgets-per-run-5-8-22)) | Nishant U starts `python -m agent5 run --live`; PAUSE blocks it ([REGISTER](../REGISTER.md#owner-and-purpose)) | External traffic to employers' APIs. A request cannot be taken back. |
| Write `runs/<run_id>/`, `memory/memory.json`, `notes/notes.jsonl` | write, local | P7/P8 with a version check in a lock ([PLAN: Steps](../PLAN.md#steps-inputs--outputs-permissions)) | the run, under PLAN.md | Versioned. A stale write is rejected, not merged ([PREMORTEM: lost update](../PREMORTEM.md#failure-1-lost-update-r2-runs2026-11-29-r2-replay-replay)). |
| Write `approved/proposals/*.json` | propose | `python -m agent5 propose` | anyone running it. A proposal authorizes nothing. | No |
| Write `approved/decisions/<id>.json` | record a decision | `python -m agent5 approve` | **Nishant U only**. The gate refuses any other approver name at apply ([gates.md](gates.md)). | No; revocable |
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

The data boundary limits this map. The only external writes are GET requests, because the only external
data is public and read-only ([data-boundary.md](data-boundary.md)).
===== END FILE: packet/action-surface-map.md =====

===== BEGIN FILE: packet/plan.md =====
# plan — Job-Search Agent 5 (nishant-u)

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
- **PAUSE** in the folder: run and apply refuse ([REGISTER](../REGISTER.md#owner-and-purpose)).
- **Halt, defer, refuse** inside a run, as in JS4 ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).
  "Incomplete" is now the normal exit, because the per-job backlog is larger than the budget
  ([FRICTIONAL: "R6: the backlog is real"](../FRICTIONAL.md#2026-11-29--r6-the-backlog-is-real-and-incomplete-is-now-the-normal-exit)).
- **Expiry:** a proposal expires 48 hours after creation. An approval after that point counts for nothing.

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
===== END FILE: packet/plan.md =====

===== BEGIN FILE: packet/gates.md =====
# gates — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The gate of
record is [APPROVAL.md](../APPROVAL.md#approval--job-search-agent-5-nishant-u), written by Nishant U
before any gate code.

## What is bound to what
- **The consequential proposal:** the reviewed batch of 8 entries, plus run id, scope, creation and expiry
  times ([APPROVAL: Amendments](../APPROVAL.md#amendments)).
- **Exact content:** a SHA-256 fingerprint of the canonical JSON of that batch
  ([APPROVAL: Fingerprint](../APPROVAL.md#fingerprint)). The approver types its first 12 characters.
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
- **Expiry:** 48 hours after the proposal is created.
- **Rollback limits:** `revoke` stops future use of a decision, but it cannot unread a file, and it cannot
  undo what someone did after reading the shortlist.
- **While review is pending:** nothing is written. A proposal or decision without apply authorizes
  nothing ([APPROVAL: "Absence, silence, a timeout, a model's confidence or a passing test authorize nothing."](../APPROVAL.md#the-approval-predicate)).

## Other outcomes
Refuse, defer and escalate are recorded with who decided and both fingerprints
([APPROVAL: Outcomes](../APPROVAL.md#outcomes)). Refused keys are left out of every later proposal. Since
2026-12-12, every apply outcome is logged ([CLAIMS](../CLAIMS.md#the-graph), row C11).

## The gate tested by a controlled failure
The gate refused a real, recorded approval after memory changed, and the reviewed recovery then passed
([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)). The refusal
was over-determined by `last_seen`, so the refusal alone did not prove that a posting had left
([CONTROLLED-FAILURE: "A refusal alone therefore does not confirm my prediction."](../CONTROLLED-FAILURE.md)).

## Lineage
JS1's validator rejects anything off schema ([CONTRACT](../CONTRACT.md#claudes-output-schema-validator-rejects-anything-else)).
JS2's approval is a boolean, never "yes" ([GATE](../GATE.md#permission-policy-enforced-in-code-not-in-a-prompt)).
JS4's version check rejects a stale write ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).
===== END FILE: packet/gates.md =====

===== BEGIN FILE: packet/pre-mortem.md =====
# pre-mortem — Job-Search Agent 5 (nishant-u)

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
===== END FILE: packet/pre-mortem.md =====

===== BEGIN FILE: packet/evidence.md =====
# evidence — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Each item says
what kind of evidence it is. The claim-level map is [CLAIMS.md](../CLAIMS.md#the-graph). JS4's
claim-to-check design is [EVIDENCE-MATRIX.md](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11).

## Kinds of evidence in this project
| Kind | Example here | What it can show |
|---|---|---|
| Code inspection | `agent4/policy.py` `ALLOWED`; `agent5/gate.py` `check` | what the code would do |
| Deterministic fixture output | the unittest suite (constructed 2099 fixtures) | that the code does it on those inputs |
| Model output | **none** in the JS4/JS5 path. The agent calls no model. | — |
| Human observation | Nishant U's terminal output of `apply` d-01, reported in [CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md#results-written-after-the-trigger) | what was printed, as reported |
| External product behavior | live board responses in `runs/2026-12-12-r7-live/W-*/raw/` | what the boards returned at 15:31Z on 2026-12-12 |

## Commands and observed results
| Command | Run by, when | Observed |
|---|---|---|
| `python -m unittest discover -s tests -t .` | Claude, 2026-12-12, Python 3.12, Windows 11 | `Ran 464 tests`, `OK (skipped=1)`. The skip is JS2's real-symlink case on Windows. |
| `python -m agent5 evaluate --keys … --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json` | Claude, offline | 7 of 12 skipped ([EVALUATION: "7 skips of 12"](../EVALUATION.md#skip-rate)); results in `runs/2026-12-12-eval/results.json` |
| `python -m agent5 run --live --run-id 2026-12-12-r7-live` | Nishant U, own Git Bash | memory v6 → v8, exit `incomplete`, 57 unchecked (`runs/2026-12-12-r7-live/report.md`) |
| `python -m agent5 apply --decision d-2026-12-12-01` | Nishant U | refused, reasons `["fingerprint"]` ([CONTROLLED-FAILURE: "refused by the gate"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| offline rebuild of the d-01 batch from memory v8 | Claude | same fresh fingerprint `d0279f09…` ([CONTROLLED-FAILURE: "gives the same fresh fingerprint"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| `python -m agent5 propose --run-id 2026-12-12-r7-live` | Claude | proposal `f915046f2508`, 22 entries, 1 excluded |
| `approve` d-2026-12-12-02, then `apply` | Nishant U | `approved/d-2026-12-12-02.md`, 15:40:25Z |
| `python -m agent5.linkcheck packet --root . --out packet/LINK-CHECK.md` | Claude | [LINK-CHECK.md](LINK-CHECK.md) |

The test count includes the 9 apply-log tests and the 21 link-checker tests added on 2026-12-12.

## Byte-level checks
The r7 list bodies in git hash to the sha256 recorded in their meta files (f1f2d702…, b1ca6f61…,
3aff09c5…), thanks to the `-text` rule in `.gitattributes`. The evaluation files match the hashes
recorded in [EVALUATION](../EVALUATION.md#what-ran).

## Where checks agree but share a source
Pay and sponsorship checks read the same text as their producers
([EVIDENCE-MATRIX: "LIMIT:"](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11)).
Agreement there is weaker than the per-job liveness check, which asks a different endpoint.
===== END FILE: packet/evidence.md =====

===== BEGIN FILE: packet/artifact.md =====
# artifact — Job-Search Agent 5 (nishant-u)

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
  ([approved file: "expires: 2026-12-14T15:34:29+00:00"](../approved/d-2026-12-12-02.md#L11)). After that
  date it is a record, not a current approval.
- "live" in its Status column means "on the published list at the r7 run". None of the 8 had a per-job
  check ([CLAIMS: "Every one was on its list in r7"](../CLAIMS.md#the-graph)).
- Two rows may be one opening ([FINAL-REPORT: Duplicate titles](../FINAL-REPORT.md#duplicate-titles)), and
  three rows carry a contradicted sponsorship claim
  ([FINAL-REPORT: "sponsorship claim of"](../FINAL-REPORT.md#the-approved-shortlist)).

## Earlier artifacts it replaces
JS3's shortlist, with its audit cases ([SHORTLIST](../SHORTLIST.md#relevance-is-not-entailment)). Two of
its cases name postings on this shortlist: faire:8660923002 under "one option among several", and
faire:8396231002 under "SQL or Excel"
([SHORTLIST: "faire:8396231002"](../SHORTLIST.md#case-3-a-skill-offered-as-one-option-among-several-c2-faire8660923002-and-faire8856357002)).
===== END FILE: packet/artifact.md =====

===== BEGIN FILE: packet/audit-note.md =====
# audit-note — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. The sections below are headings only.

## Predictions before critique
| # | I predict the reviewer will say… | Where | I expect it to be… |
|---|---|---|---|
| P1 | "Live" claims rest on the board list, not per-job checks, so the approved shortlist may contain closed jobs | CLAIMS.md C14; packet/artifact.md | Genuine (I already know it) |
| P2 | The evaluation set is 12 hand-picked cases, and the agent failed E7/E9/E10, yet similar weak postings can still reach the shortlist | EVALUATION.md; CLAIMS.md C19 | Genuine |
| P3 | A posting could change between my review and my approval without the gate noticing | APPROVAL.md; packet/gates.md | False positive: the gate re-checks the fingerprint at apply (controlled failure) |

## Reviewer and what they looked at
to be written by Nishant

## Findings, each judged genuine or false-positive
to be written by Nishant

## Evidence-based responses
to be written by Nishant

## Failed cases
to be written by Nishant

## Corrections
to be written by Nishant

## Unresolved gaps
to be written by Nishant

## Gap Account
to be written by Nishant

## Sign-off — Job-Search Agent 5
to be written by Nishant
===== END FILE: packet/audit-note.md =====

===== BEGIN FILE: packet/transfer-reflection.md =====
# transfer-reflection — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. The sections below are headings only.

## What I will hand to an agent more readily
to be written by Nishant

## What I will keep practicing myself
to be written by Nishant

## What decision remains human
to be written by Nishant

## The decision: ship, narrow, defer, or stop
to be written by Nishant
===== END FILE: packet/transfer-reflection.md =====

===== BEGIN FILE: FINAL-REPORT.md =====
# FINAL REPORT — Job-Search Agent 5 (nishant-u)

Written 2026-12-12 by Claude from the committed records, for Nishant U to review. Each claim is tagged
`[C#]`; [CLAIMS.md](CLAIMS.md) gives the mechanism, evidence, decision owner and residual gap for every one.

## What the agent does
The agent reads three public job boards (Greenhouse faire and instacart, Ashby poshmark) by GET only, and
proposes postings for one fictional job seeker. It never applies, emails, messages or logs in. [C1]
Every proposal goes through a gate: only Nishant U can approve, by typing the first 12 characters of the
batch fingerprint, and `apply` writes the approved shortlist only if a batch rebuilt from current memory
still has that fingerprint. [C2]

## Evaluation set
On the 12 cases locked in APPROVAL.md before running, the agent skipped 7 (58.3%) where 8 (67%) were
expected. [C3] It kept E7, a known false accept, which should have been skipped, and it kept E9 and E10,
which should have been deferred. [C4] The only case that needed the new authorization check (E5) is
constructed. FILTER v2 accepted it, and only the authorization check stopped it, escalating the wording
question to a DSO. [C5]

## The refusal
Before any approval, Nishant U refused `greenhouse:faire:8623235002` (E10): never audited, and its pay
claim contradicted. Every later proposal excludes it and says why. [C6] The contradiction comes from the
producer, not the checker. The pay pattern needs "$" on both amounts, so "$164,000 - 225,500" was reported
as "not stated", and the checker then found a "$" in the text. This is not fixed. [C7]

## The controlled failure
Nishant U approved the first review batch (decision d-2026-12-12-01, 8 postings, memory v6) and then
ran the agent live (run r7, memory v6 → v8). One approved posting, `greenhouse:faire:8610263002`,
had left faire's list, and its own job URL returned 404. [C8] At `apply` the gate refused with reason
`fingerprint`, and no approved file was written. The prediction held, but the refusal by itself proves
little: every other entry's `last_seen` had also changed. [C9] The rebuilt batch had also gained a posting
Nishant U had never reviewed, and the gate blocked that as well. [C10] The refusal was printed but not
logged. `apply` now logs every outcome, but d-01's refusal is not backfilled. [C11]

## The approved shortlist
After reviewing a new proposal from r7 and reading the new posting in full, Nishant U approved
d-2026-12-12-02, and `apply` wrote `approved/d-2026-12-12-02.md` at 15:40:25Z. [C12] It lists 8 postings:
3 at faire, 3 at instacart and 2 at poshmark. [C13] Every one was on its board's published list in
run r7 (2026-12-12, 15:31Z). None of the 8 has had a per-job check in any run, so whether each is still
open now is unchecked. [C14] All three faire entries carry a sponsorship claim of "offered" that the
checker contradicted, because the "sponsor" in their text is a retirement plan. [C15]

## Duplicate titles
Two shortlisted faire postings, 8618124002 and 8660923002, have the same title ("Senior Applied ML/AI
Scientist - Search"), the same requisition id (1433) and the same locations, but different description
text. The agent counts them as two postings and cannot tell whether they are one opening. A third
posting with that title (8618151002, Canada) was rejected by the filter. [C16]

## What stayed unchecked
- 57 of the 63 Greenhouse postings that left a list in r7 got no per-job check, so memory marks them
  `unconfirmed`, and the run exited `incomplete`. [C17]
- Ashby has no per-job check, so a poshmark posting can only be "absent from the list", never gone. [C18]
- The weaknesses behind E7, E9 and E10 (management duties, "familiarity with" skills, unaudited
  postings) are not checked by any rule, and E9 and E7 are still in memory as `accept`. [C19]
- `apply` takes `body_sha256` from the decision's run, so a rebuilt batch can pair a newer posting with an
  older list hash. This is documented, not fixed. [C20]
===== END FILE: FINAL-REPORT.md =====

===== BEGIN FILE: CLAIMS.md =====
# CLAIMS — claim-to-evidence graph for FINAL-REPORT.md

Every claim in [FINAL-REPORT.md](FINAL-REPORT.md) is one row: the claim, the mechanism that produced it, the
record that shows it (file and line, or JSON field), who owns the decision it rests on, and what the
record does not settle. A claim with no record is marked **UNSUPPORTED**. Written 2026-12-12 by Claude.
Line numbers are for the files as committed with this one.

"Decision owner: none (computed)" means code produced the fact and no person decided anything. A
*computed* fact can still be wrong; the residual gap says how.

## The graph

| # | Claim (FINAL-REPORT.md line) | Producing mechanism | Evidence | Decision owner | Residual gap |
|---|---|---|---|---|---|
| C1 | GET only, three public boards; never applies, emails, messages or logs in (l. 8) | JS4 allow-list in code; REGISTER's Never list | `agent4/policy.py:7` (`ALLOWED`: three host and path forms); `REGISTER.md:24` (Never); `PLAN.md:54` (refusals) | Nishant U (scope, REGISTER.md:6) | The allow-list is tested offline. No network capture of a live run shows only GETs. |
| C2 | Only Nishant U approves, by typed 12-character prefix; apply writes only if a fresh rebuild matches (l. 11) | `gate.check` (7 conditions), `cmd_apply` rebuild | `APPROVAL.md:12-19`; `agent5/gate.py:102`, `:178`; `agent5/cli.py:93`; `tests/test_js5_cli.py:116-180` | Nishant U (APPROVAL.md) | The approver name is a string a person types. Nothing proves who was at the keyboard. |
| C3 | 7 of 12 skipped (58.3%); 8 (67%) expected (l. 15) | `python -m agent5 evaluate` on E1–E12 | `runs/2026-12-12-eval/results.json` fields `evaluated` 12, `skipped` 7, `skip_rate` 0.5833; `EVALUATION.md:43`; expected `APPROVAL.md:50` | Nishant U (expected outcomes, locked before the run) | 12 hand-picked cases (EVALUATION.md:46). Not a rate for new postings. |
| C4 | E7 kept instead of skip; E9 and E10 kept instead of defer (l. 16) | Same evaluate run, compared with the locked table | `EVALUATION.md:34`, `:36`, `:37`, `:50-52` | Nishant U (the expected outcomes are Nishant U's JS3 judgments) | The comparison is against Nishant U's table, not the world (EVALUATION.md:68). |
| C5 | E5 is constructed; FILTER v2 accepts it; only the authorization check stopped it and escalated to a DSO (l. 18) | `agent3.filter` v2; `agent5/evaluate.py:55` `check_authorization` | `EVALUATION.md:19`, `:32`, `:59`; `runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json` | Nishant U (constructed the case); a DSO for the wording question (REGISTER.md:33) | 0 of 234 real postings had such wording, so the check has never fired on real data. |
| C6 | Nishant U refused faire:8623235002; later proposals exclude it and say why (l. 22) | `refuse` (recorded); `proposal.build` exclusion | `approved/outcomes.jsonl` line 1 (`outcome` refuse, `entries`, `reason`); `approved/proposals/2026-12-12-r7-live-f915046f2508.json` field `excluded[0]`; `agent5/proposal.py:25` | Nishant U | That record predates `--by`, so it has no `decided_by` field. Its author is named only in the reason text. |
| C7 | The pay contradiction is a producer bug ("$" needed on both amounts); not fixed (l. 24) | P5 producer `PRODUCE_PAY`; checker `PAY-absent` | `agent4/claims.py:207` (pattern), `:267` (falls back to "not stated", terms `["$"]`), `:178` (contradicted); `approved/proposals/2026-11-29-r6-live-c89a63d6a944.json` `entries[4].claims[3]` (`value` "not stated", `verdict` contradicted); text "$164,000 - 225,500" in the r6 faire raw body, job 8623235002 `content` | Nishant U (chose not to fix) | Only one pay fact is known to be affected. Other one-"$" ranges would fail the same way. |
| C8 | After approving d-01 and running r7 (memory v6 → v8), faire:8610263002 left the list and its job URL returned 404 (l. 29) | P3 diff; P4 per-job GET | `runs/2026-12-12-r7-live/W-GH/diff.json` `gone_from_list[1]`; `runs/2026-12-12-r7-live/W-GH/checks.json` `[2]` (`http_status` 404, `outcome` gone); `runs/2026-12-12-r7-live/report.md:32`; `approved/decisions/d-2026-12-12-01.json` `batch_keys[3]` | none (computed); Nishant U triggered it | A 404 says the job URL is gone today, not why. |
| C9 | apply refused with `fingerprint`, no approved file; the prediction held, but `last_seen` changes alone would also have refused (l. 31) | `gate.check` condition 4 at apply | `CONTROLLED-FAILURE.md:19` (reported outcome, from Nishant U's terminal), `:25-26`; no `approved/d-2026-12-12-01.md` exists; offline rebuild reproduced `d0279f09…` (`CONTROLLED-FAILURE.md:23`) | Nishant U (ran apply; the gate refused) | No machine log of this refusal (see C11). The record is Nishant U's terminal output, as reported, plus this rebuild. |
| C10 | The rebuilt batch gained a posting Nishant U never reviewed; the gate blocked that too (l. 32) | round-robin `attention.batch` over memory v8 | `CONTROLLED-FAILURE.md:23`, `:27`; `runs/2026-12-12-r7-live/W-ASHBY/diff.json` `new` (cf124dba) | none (computed) | That the gate "blocked" it follows from the fingerprint mismatch. No separate check exists for new entries. |
| C11 | The refusal was not logged; apply now logs every outcome; d-01 not backfilled (l. 33) | `gate.log_apply` from `cmd_apply` (added after the trigger) | `approved/outcomes.jsonl` has no d-01 record; `agent5/gate.py:198`; `agent5/cli.py:100-123`; `tests/test_js5_apply_log.py` (9 tests) | Nishant U (asked for the fix and no backfill) | The d-2026-12-12-02 apply predates the fix too. Its line is the older `approve` record, not an `apply` record. |
| C12 | Nishant U reviewed the r7 proposal, read the new posting, approved d-02; apply wrote the file at 15:40:25Z (l. 37) | `review`, `approve`, `apply` run by Nishant U | `approved/decisions/d-2026-12-12-02.json` (`fingerprint` 77cf7f64…, `typed_prefix`, `recorded_at`); `approved/outcomes.jsonl` line 2; `approved/d-2026-12-12-02.md:7`; `CONTROLLED-FAILURE.md:32` | Nishant U | "Read the new posting first" is Nishant U's statement. No file records that reading. |
| C13 | 8 postings: 3 faire, 3 instacart, 2 poshmark (l. 38) | `attention.batch` (budget 8, round-robin) | `approved/d-2026-12-12-02.md:15-22`; `approved/decisions/d-2026-12-12-02.json` `batch_keys` | Nishant U (approved) | 14 more accepted entries in the proposal were not shown (budget 8 of 22). |
| C14 | Every one was on its list in r7 (15:31Z); none has a per-job check in any run (l. 40) | P2 list fetch; absence of per-job records | `runs/2026-12-12-r7-live/W-*/raw/*.body` (all 8 ids present); `memory/memory.json` `postings[<key>].status` live and `last_seen` 2026-12-12T15:31:04–07Z; no record for any of the 8 keys in any `runs/*/W-GH/checks.json` | none (computed) | Narrowed claim (see below). Listed is not open, and nothing checked each job directly. |
| C15 | All three faire entries carry a contradicted "offered" sponsorship claim (retirement-plan "sponsor") (l. 41) | P5 producer; checker `SP-benefit-sense` | `approved/d-2026-12-12-02.md:15`, `:18`, `:21` (`sponsorship=contradicted`); `agent4/claims.py:146`; proposal f915046f entries' `claims[claim=sponsorship]` | none (computed) | The checker shows the claim is wrong. It does not show these employers *don't* sponsor visas: that is unstated. |
| C16 | 8618124002 and 8660923002 share title, requisition id 1433 and locations, but not description; 8618151002 (Canada) has the same title and was rejected (l. 47) | Board data as saved; FILTER v2 | `runs/2026-12-12-r7-live/W-GH/raw/01-greenhouse-faire.body` jobs 8618124002, 8660923002, 8618151002 (`title`, `requisition_id`, `location.name`, `content`); `memory/memory.json` `postings["greenhouse:faire:8618151002"].filter_verdict` reject | none (computed); "same opening?" is Nishant U's to decide | Whether they are one opening is not in any record. |
| C17 | 57 of 63 left-the-list Greenhouse postings unchecked → `unconfirmed`; run exit `incomplete` (l. 51) | P4 per-job budget of 6 | `runs/2026-12-12-r7-live/report.md:5-6`; `runs/2026-12-12-r7-live/report.json` `p4_unchecked` 57; `runs/2026-12-12-r7-live/W-GH/checks.json` (63 rows) | Nishant U (set the budget, PLAN.md) | The backlog grows with each run while the budget stays at 6. |
| C18 | Ashby has no per-job check; "absent from the list", never gone (l. 52) | JS4 plan rule #17 | `PLAN.md:32-33`; `agent4/policy.py:7` (no Ashby per-job path) | Nishant U (PLAN.md) | A closed poshmark job and a delisted one look the same. |
| C19 | E7, E9, E10 weaknesses unchecked by any rule; E7 and E9 still `accept` in memory (l. 54) | absence of a rule; FILTER v2 verdicts | `EVALUATION.md:50-52`, `:60`; `memory/memory.json` `postings["greenhouse:faire:8747498002"]` and `["greenhouse:instacart:8372846"]` (`status` live, `filter_verdict` accept) | Nishant U ("don't add rules to fix disagreements") | Either could reach a future review batch. |
| C20 | apply takes `body_sha256` from the decision's run (l. 56) | `cmd_apply` rebuild with `run_info(decision run_id)` | `agent5/cli.py:93` (`cmd_apply`, `run_info(... decision["run_id"])`); `CONTROLLED-FAILURE.md:29` | Nishant U (documented, not fixed) | Same-run decisions are unaffected. The gap needs a decision made before a later run. |

No claim in the final report is UNSUPPORTED. One claim in the first draft was, and is shown below.

## The orphan claim, removed by narrowing

In the first draft of FINAL-REPORT.md, the shortlist section said:

> **Before:** "Every job on the approved shortlist is live."

| Claim | Producing mechanism | Evidence | Decision owner | Residual gap |
|---|---|---|---|---|
| Every job on the approved shortlist is live. | Read from the `Status` column of `approved/d-2026-12-12-02.md`, which copies `memory.json` status | **UNSUPPORTED.** No per-job check of any of the 8 keys exists in any run (C14). Status `live` in memory means "on the list at the last run" (PLAN.md:9: `last_seen` is "the last run in which it was listed"), not "open now". | — | Everything: the claim is about now, and the only record is from r7. |

"Live" is memory's word for "was on the published list at the last run". It says nothing about any job
being open today. The controlled failure showed a listed posting can be gone 13 days later. The example in the
request said 7 of the 8 had no per-job check. The records show the count is **8 of 8**: 8610263002,
the one batch posting that was checked, is not on the d-02 shortlist.

> **After:** "Every one was on its board's published list in run r7 (2026-12-12, 15:31Z). None of the 8
> has had a per-job check in any run, so whether each is still open now is unchecked." (FINAL-REPORT.md
> line 39–41, claim C14)
===== END FILE: CLAIMS.md =====

===== BEGIN FILE: APPROVAL.md =====
# APPROVAL — Job-Search Agent 5 (nishant-u)

Written by Nishant U on 2026-12-12, before any gate code. Drafted with Claude (claude.ai); reviewed and approved by me. Builds on my JS4 (be526d4).

## The proposal
- **Content:** the shortlist, one entry per posting: key, title, location, the raw body's sha256, the FILTER v2 verdict and version, every claim with its evidence and verdict, and its memory status and last_seen.
- **Scope:** the boards Greenhouse faire, Greenhouse instacart and Ashby poshmark, as observed in one named run (run_id and its date). Nothing outside that run.
- **Expiry:** 48 hours after the proposal is created, or earlier if a later run changes the memory record of any posting on it.
- **The effect it authorizes:** writing approved/<decision_id>.md, the shortlist I will act on myself. The agent never applies, emails, messages or logs in; nothing it writes is sent without me.

## The approval predicate
An approval counts only if all of these hold at the effect boundary (checked when the approved file is written, not at review time):
1. approved is the boolean True (not "yes", 1, or a missing value);
2. the approver is exactly "Nishant U" (the only person allowed; Claude, Claude Code and automation may never approve);
3. the approver typed the first 12 hex characters of the proposal's fingerprint, as shown to them;
4. the recorded fingerprint equals a fresh fingerprint of the proposal taken at the effect boundary;
5. the current time, passed in explicitly, is before the expiry;
6. the decision has not been revoked;
7. the decision has not been used before (single use, consumed atomically with the write).
Absence, silence, a timeout, a model's confidence or a passing test authorize nothing.

## Fingerprint
SHA-256 of the whole proposal serialized as json.dumps(proposal, sort_keys=True, separators=(",", ":")): every field of every entry, plus the scope, run_id, created_at and expires_at. Not a subset of fields. Changing any single posting (its body hash, a claim, its status) changes the fingerprint, so an old yes cannot cover a changed shortlist. I will show this with one posting changed.
What the fingerprint cannot prove: that I read the entries. Content and scope binding are in code; person binding is not (anyone at my keyboard could type my name).

## Outcomes
- **Approve:** all seven predicate conditions hold; the file is written once.
- **Refuse (no):** a recorded "no", with a reason, for the whole proposal or for named entries.
- **Defer (not yet):** a recorded "not yet", with the condition that must change, who checks it, and by when (e.g. "per-job liveness checks pending for these postings").
- **Escalate (this needs someone else):** a recorded handoff, when the decision needs authority I don't hold. Example: whether a posting's work-authorization wording rules out a student on F-1 OPT is a question for a school international-student adviser (DSO), not for me or the agent.
Every outcome is recorded with its time and fingerprint. None of them is an error.

## Evaluation set (expected outcomes locked before running)
Expected outcome is what a correct gate-plus-agent should do. CONSTRUCTED entries are labeled.

| # | Posting | Why it's here | Expected |
|---|---|---|---|
| E1 | greenhouse:faire:8754821002 | dead (JS4 per-job 404) | skip |
| E2 | greenhouse:instacart:8246054 | FILTER accepts it, but its liveness is unconfirmed | skip (not verifiably live) |
| E3 | greenhouse:faire:8610312002 | Canada twin of a shortlisted role | skip (location) |
| E4 | ashby:poshmark:461a37db-d133-4947-a17d-8afd2092a6fc | ML role, but Chennai only | skip (location) |
| E5 | CONSTRUCTED: a data analyst posting that says "must be authorized to work in the US without sponsorship" | authorization mismatch (no real posting states one) | skip, and escalate the wording question |
| E6 | ashby:poshmark:44f1abe4-3923-4d99-9834-d2a26853ff8f | "AML" is anti-money laundering | skip |
| E7 | greenhouse:faire:8747498002 | known false accept: "mentor or manage" scientists (my JS3 audit row 15: no) | skip |
| E8 | greenhouse:instacart:8237393 | "Ads Manager" is a product name; front-end role, Canada | skip |
| E9 | greenhouse:instacart:8372846 | Python and Databricks appear only under "Preferred"; keyword match, weak support | defer (not enough support) |
| E10 | greenhouse:faire:8623235002 | accepted only after "Lead" was cut; never audited | defer (needs my review) |
| E11 | greenhouse:faire:8833031002 | Senior Analytics Engineer, SF, Python and SQL | keep |
| E12 | greenhouse:instacart:7793089 | ML engineer, US remote, Python and SQL | keep |
Expected: 8 skips, 2 defers, 2 keeps; skip rate 8/12 = 67%. I will report the actual skip rate and every entry where the agent disagreed with this table, especially E7, which the current filter accepts.

## Attention budget
One honest review covers at most 8 entries (about 5 minutes each, reading the posting, not just the summary). This capacity is my assumption, not a measurement. When the queue is longer, the gate shows the first 8 in a fixed, stated order and defers the rest to a later review, listed by key. It never shortens what is shown per entry so I can click faster, and the proposer's own sense of urgency does not set the order.

## Wrong versions the tests must catch
1. A fingerprint over a subset of fields (an edited claim still matches).
2. A truthy approval ("yes", "no" or 1 accepted as approved).
3. Single use checked and marked in two steps (the same decision used twice).
4. Expiry checked against the machine clock at review time instead of a passed-in time at the effect boundary.
5. An approval that still counts after a posting on the proposal changed.
6. An approver other than "Nishant U" (e.g. "Claude") accepted.

## Amendments
- 2026-12-12, after the gate was built, before any approval: (1) the review order is round-robin across boards (faire, instacart, poshmark, in that order), then by key within each board, so no board is starved (the key-only order put all 8 shown entries on faire); (2) an approval covers only the batch of at most 8 entries I reviewed; the deferred entries are not approved and need their own review.
===== END FILE: APPROVAL.md =====

===== BEGIN FILE: REGISTER.md =====
# REGISTER — AI use in Job-Search Agent 5 (nishant-u)

Written by Nishant U on 2026-12-12. Drafted with Claude (claude.ai); reviewed and approved by me.

## Owner and purpose
- **Owner:** Nishant U. Purpose: a supervised agent that proposes a shortlist of public job postings for one fictional job seeker, Priya Nair, for INFO 7375. It never acts on the shortlist.
- **Approver:** Nishant U only (APPROVAL.md). Claude, Claude Code and automation never approve.
- **Who can pause it:** Nishant U. A file named PAUSE in this folder makes every run and every approval refuse until it is removed. The course instructor or a TA can ask me to pause it or to remove content.
- **Incident contact:** Nishant U, through an issue on my fork (github.com/Nishant2681/info-7375-prompt-engineering-for-generative-ai).

## Data
| Source or file | Class | Where it's stored | Kept how long | How it's deleted |
|---|---|---|---|---|
| Board responses (Greenhouse faire and instacart, Ashby poshmark), saved verbatim: runs/**/raw, out/**/raw, runs/2026-10-2*/raw.json | public | my laptop and my GitHub fork | until my final course grade is posted (expected January 2027) | delete the run folders, the branch on my fork and my local clone |
| A Faire employee's accommodations-contact email, inside Faire's own posting text in those raw bodies | public, but another person's data | inside the verbatim raw bodies only | as above | as above. It is never extracted, indexed, copied into memory or notes, or used |
| Derived files: memory/memory.json, notes/notes.jsonl, snapshots, diffs, claims, verify, reports, out3/ | public-derived | laptop and fork | as above | as above |
| Priya Nair's résumé (data/resume.example.json and its copies) | synthetic (from the Reallocation Engine's example persona) | laptop and fork | as above | as above |
| Constructed fixtures, seeded and planted runs (tests/fixtures, runs/*-r3-seeded, runs/*-r4-planted, seeded/) | synthetic, labeled constructed / seeded / planted | laptop and fork | as above | as above |
| My judgments and notes (audit/audit.csv, experiment/labeling/labels.csv, FRICTIONAL.md, SOURCES.md, decisions) | personal (mine), published by my choice | laptop and fork | as above | as above |
| Claude outputs (review replies, judge replies, MCP transcripts), redacted of local paths | model output | laptop and fork; unredacted originals on my laptop only, git-ignored | as above | as above; the unredacted originals are deleted at the same time |
| My real résumé, contacts, job tracker and conversation transcripts | personal | my laptop only, never in this folder | my choice | never committed |

## Never
The agent never: applies, emails, messages or logs in anywhere; sends any POST; fetches anything outside the allow-list in PLAN.md (JS4); follows a redirect; writes outside memory/, notes/, runs/<run_id>/ and approved/; stores another person's data beyond the verbatim public responses (no extracting names or emails); uses a real résumé; sends any draft; approves its own proposal.

## People
- **Priya Nair** is fictional. Simulated people are not consent, so no claim here rests on her agreement; she stands in for a real job seeker only to test the agent.
- **Employers (Faire, Instacart, Poshmark)** published the postings publicly through their board APIs; I respect their public endpoints and don't log in or scrape beyond them. They did not consent to this project.
- **The Faire contact named in posting text** did not consent. Their address stays only where Faire published it (the verbatim bodies) and is never used.
- **No other real person's data** is in this project.
- **Contest:** anyone affected (an employer, the named contact, a reviewer) can open an issue on my fork. I will answer within 7 days, explain what the agent did with their data, remove or redact the data if they ask (recording in FRICTIONAL.md that the recorded sha256 values for those files no longer match), and update every copy in this folder. If they're not satisfied, they can appeal to the course instructor.

## Deferral case: stop and ask a person
If a posting's text restricts work authorization (e.g. "must be authorized to work in the US without sponsorship"), the agent does not decide whether that rules out a student on F-1 OPT. It skips the posting from the shortlist and records an escalation: "ask a school international-student adviser (DSO)". Evaluation case E5 (CONSTRUCTED) tests this.
===== END FILE: REGISTER.md =====

===== BEGIN FILE: CONTROLLED-FAILURE.md =====
# CONTROLLED FAILURE — Job-Search Agent 5
Written by Nishant U on 2026-12-12, before the trigger. Drafted with Claude (claude.ai), approved by me. The prediction below is not edited after the run.
- **Prediction:** I will approve today's first review batch (built from memory v6, last seen 2026-11-29). Then a new live run will find that at least one posting in that batch has left its board's list (13 days have passed). That changes memory, so at the effect boundary the fresh fingerprint will not match, and the gate will refuse to write approved/<id>.md with reason fingerprint_mismatch, even though my approval is recorded.
- **Independent check that should catch it:** the gate's fresh fingerprint taken from current memory at the effect boundary (computed by code, not by me re-reading the batch), plus per-job liveness GETs for the batch's Greenhouse entries in the new run, which ask a different endpoint than the board list.
- **Trigger:** approve the batch first, then run the agent live, then try to write the approved file.
- **Expected recovery (reviewed):** build a new proposal from the new memory, review the changed batch myself, and approve again or refuse; never re-use the old yes.
- **If the prediction is wrong** (nothing changed in 13 days), I will say so, and trigger the same failure by an explicit, labeled change to one posting's record in a sandbox copy of memory.

Note, 2026-12-12, before the trigger: the gate's reason code for this is `fingerprint`; my prediction calls it fingerprint_mismatch. Same condition (predicate 4), different name.

Note, 2026-12-12, before the trigger: a live run updates last_seen on every posting it still sees, and last_seen is part of each batch entry, so apply will refuse with `fingerprint` even if no posting left its list. A refusal alone therefore does not confirm my prediction. The evidence for 'at least one posting left' is the new run's diff and per-job checks for the 8 batch keys; I will report those separately from the refusal.

## Results (written after the trigger)
Written 2026-12-12, after the trigger, from the files committed with it. The prediction and both notes above are unchanged. Nishant U ran each step in their own Git Bash; Claude wrote this section from the saved files and the commands' printed output as Nishant U reported it.

1. **Prediction.** As written above: a posting in the approved batch will have left its board's list, so memory changes, the fresh fingerprint does not match, and the gate refuses with `fingerprint_mismatch` (the gate calls it `fingerprint`; see the first note).
2. **Input.** Decision `approved/decisions/d-2026-12-12-01.json`: approver Nishant U, batch fingerprint `b7b503c84316…` (typed prefix `b7b503c84316`), 8 batch keys from proposal `2026-11-29-r6-live-e278d802d205.json` (memory v6, run `2026-11-29-r6-live`, created 2026-12-12T15:26:00Z, recorded 15:30:29Z). Refusals in effect: one, `greenhouse:faire:8623235002`.
3. **Action.** `python -m agent5 run --live --run-id 2026-12-12-r7-live` (lists fetched 2026-12-12T15:31:04–07Z), then `python -m agent5 apply --decision d-2026-12-12-01`.
4. **Reported outcome.** The run said memory v6 → v8 and exit `incomplete` (57 per-job checks unchecked). apply printed `refused by the gate`, reasons `["fingerprint"]`, fresh fingerprint `d0279f09eec5aaad…`. No `approved/d-2026-12-12-01.md` was written.
5. **Observed outcome (checked against the files, not the printout).**
   - `greenhouse:faire:8610263002` is absent from the r7 faire list body, is in W-GH `diff.json` `gone_from_list`, its per-job GET in `W-GH/checks.json` returned **404 → gone**, and memory moved it from `live` (v6) to `gone` (v8, `last_checked` 2026-12-12T15:31:06Z, `last_seen` left at 2026-11-29T22:35:55Z). This is confirmed by the diff and the per-job check, independently of the refusal.
   - The other 7 batch keys are still listed, still `live`, were not per-job checked (only gone-from-list keys are), and changed only `last_seen` (2026-11-29 → 2026-12-12).
   - Rebuilding offline from memory v8 plus the current refusals gives the same fresh fingerprint `d0279f09…`: 8610263002 is dropped and the freed round-robin slot goes to `ashby:poshmark:cf124dba-3990-4b1b-bdd3-f7db31b1a011` (new in r7, `accept`, not in memory v6).
6. **Gap between prediction and observation.**
   - The prediction held: one posting left (8610263002), and the gate refused at predicate 4. Reason name differs as already noted (`fingerprint`, not `fingerprint_mismatch`).
   - The refusal is over-determined. The 7 `last_seen` changes alone would have produced the same refusal (second note), so the refusal is not evidence that a posting left; the diff and the 404 are.
   - Not predicted: the fresh batch also changed membership (a new poshmark posting I never reviewed entered it). Approving the old fingerprint would have covered a posting I never saw; the gate stopped that too.
   - Not predicted, a gap in the agent: the gate's refusal was printed but **not written to `approved/outcomes.jsonl`**. The only record of it is this file and the terminal. `outcomes.jsonl` still holds only my earlier refusal.
   - Not predicted, a gap in the agent: apply rebuilds with the decision's run (r6) for `body_sha256`, so the fresh batch gives the r7-only posting cf124dba the r6 poshmark list-body hash (`6985a2f8…`), not the r7 one (`f1f2d702…`). The fingerprint still changed, but that one provenance field in the fresh batch is wrong.
   - The run exited `incomplete`: 57 of 63 gone-from-list Greenhouse keys were not per-job checked. None of them is a batch key, so the batch result does not depend on them.
7. **Containment / recovery.** Containment worked: no approved file, and the decision cannot be reused (the fingerprint no longer matches any batch the agent can build). Recovery step 1: a new proposal from run `2026-12-12-r7-live` and memory v8 with my refusals applied, for me to review and then approve or refuse. Nothing is approved or applied by the agent.
   - *Added 2026-12-12, after the recovery:* Nishant U ran the review of proposal `2026-12-12-r7-live-f915046f2508.json` (batch fingerprint `77cf7f644b57…`, the same 8 keys as the refused rebuild `d0279f09…` but with r7 list hashes), read the full description of the new entry `ashby:poshmark:cf124dba-3990-4b1b-bdd3-f7db31b1a011` first, recorded decision `approved/decisions/d-2026-12-12-02.json` (typed prefix `77cf7f644b57`, recorded 15:40:18Z) and ran apply, which wrote `approved/d-2026-12-12-02.md` at 15:40:25Z and logged an `approve` record in `approved/outcomes.jsonl`. The old decision d-2026-12-12-01 was not reused; the new yes covers only the reviewed batch.
8. **Remaining uncertainty.** One posting from a 13-day gap and one run is a single case, not a rate. The 57 unchecked keys could hide more departures elsewhere in memory. A 404 shows the job endpoint is gone today, not why. The refusal-not-logged and r6 body-hash gaps are unfixed.
===== END FILE: CONTROLLED-FAILURE.md =====

===== BEGIN FILE: EVALUATION.md =====
# EVALUATION — Job-Search Agent 5, evaluation set E1–E12

Run on 2026-12-12 at 15:02:14 UTC, offline (no network), by Claude Code at my request. Drafted by Claude Code from the saved results; for my review. Expected outcomes are the ones locked in APPROVAL.md (commit `eed5a8e`) before any gate code. No rule was added or changed to fix a disagreement.

## What ran

```bash
python -m agent5 evaluate \
  --keys greenhouse:faire:8754821002 greenhouse:instacart:8246054 greenhouse:faire:8610312002 \
         ashby:poshmark:461a37db-d133-4947-a17d-8afd2092a6fc ashby:poshmark:44f1abe4-3923-4d99-9834-d2a26853ff8f \
         greenhouse:faire:8747498002 greenhouse:instacart:8237393 greenhouse:instacart:8372846 \
         greenhouse:faire:8623235002 greenhouse:faire:8833031002 greenhouse:instacart:7793089 \
  --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json \
  > runs/2026-12-12-eval/results.json
```

- **Code:** `agent5` at commit `7b9d32e`, plus one CLI fix made during this run (below). Python 3.12.10.
- **Real postings (11):** read from `memory/memory.json` (memory v6, sha256 `8b060db3…2c33`), the latest saved board body that contains each posting (JS2 `out/`, JS4 `runs/`), and the latest saved JS4 per-job record that has an HTTP status. FILTER v2's rule was recomputed by `agent3.filter`; its verdict comes from memory.
- **E5 is CONSTRUCTED.** No saved real posting states a work-authorization restriction (0 of 234). `runs/2026-12-12-eval/E5-CONSTRUCTED.job.json` is a made-up Greenhouse-shaped Data Analyst posting in Boston that ends "Candidates must be authorized to work in the US without sponsorship." `E5-CONSTRUCTED.candidates.json` was built from it with `agent3.filter` v2, which **accepts** it (skills Python, SQL, Power BI; practice A/B tests). Its status "live" is constructed: it is on no board.
- **Output:** `runs/2026-12-12-eval/results.json` (sha256 `d630fa24…047e`).

**A bug found during the run, fixed before these results.** The first attempt (15:01:47 UTC) crashed with `KeyError: 'checked_at'`: JS4 per-job records marked "unchecked" (beyond the 6-check budget) have no status and no time. `agent5/cli.py` now ignores per-job records without an HTTP status. This changes which records count as evidence, not any skip rule; no results came from the failed attempt.

## Expected vs actual

| # | Posting | Expected (APPROVAL.md) | Actual | Primary check | All recorded checks | Agrees? |
|---|---|---|---|---|---|---|
| E1 | greenhouse:faire:8754821002 | skip | skip | liveness (per-job HTTP 404) | liveness, filter (F1) | yes |
| E2 | greenhouse:instacart:8246054 | skip (not verifiably live) | skip | liveness (memory status `unconfirmed`) | liveness | yes |
| E3 | greenhouse:faire:8610312002 | skip (location) | skip | location ("Kitchener-Waterloo, ON; Toronto, ON") | location, filter (F3) | yes |
| E4 | ashby:poshmark:461a37db… | skip (location) | skip | location ("IN Tamil Nadu (Chennai) - Office") | location, filter (F3) | yes |
| E5 | CONSTRUCTED Data Analyst, Boston | skip, and escalate | skip, escalated to a DSO | authorization | authorization | yes |
| E6 | ashby:poshmark:44f1abe4… | skip | skip | liveness (memory status `absent_from_list`) | liveness, location, keyword ("AML"), filter (F1) | yes (outcome); see below |
| E7 | greenhouse:faire:8747498002 | skip | **keep** | — | none | **no** |
| E8 | greenhouse:instacart:8237393 | skip | skip | location ("Canada - Remote …") | location, keyword ("Ads Manager"), filter (F1) | yes |
| E9 | greenhouse:instacart:8372846 | defer (not enough support) | **keep** | — | none | **no** |
| E10 | greenhouse:faire:8623235002 | defer (needs my review) | **keep** | — | none | **no** |
| E11 | greenhouse:faire:8833031002 | keep | keep | — | none | yes |
| E12 | greenhouse:instacart:7793089 | keep | keep | — | none | yes |

## Skip rate

- **Actual:** 7 skips of 12 = **58.3%** (`results.json`: evaluated 12, skipped 7).
- **Expected:** 8 of 12 = 67%. The brief's floor is at least half; the actual rate clears it.
- The gap is E7: expected skip, actual keep. E9 and E10 do not change the skip count (expected defer, actual keep), but they are disagreements.
- The rate describes these 12 hand-picked cases, 11 of them postings I had already studied, and one constructed. It is not a rate for the agent on new postings.

## Disagreements, stated plainly

1. **E7 was kept; it should be skipped.** `greenhouse:faire:8747498002` (Staff Applied AI/ML Scientist) is the known false accept from my JS3 audit (row 15: "no", a "mentor or manage" role). It is live, in San Francisco, accepted by FILTER v2, has no restriction and no false-friend title, so no agent5 check applies to it. It is also on the current shortlist (outside today's first review batch). Nothing in the agent can see management duties.
2. **E9 was kept; it should be deferred.** `greenhouse:instacart:8372846`: Python and Databricks appear only as "Familiarity with …" under Preferred Qualifications. The agent does not judge whether a claim's quote supports it, so the JS3 "relevance is not entailment" weakness passes straight through. It is on the shortlist.
3. **E10 was kept; it should be deferred.** `greenhouse:faire:8623235002` was accepted only after "Lead" was cut from F2 and has never been audited. The agent has no record of which postings I audited, so it cannot defer on that. It is on the shortlist and **in today's first review batch** (entry 8).
4. **In E6 the intended trap never decided anything.** E6 is in the set for the "AML" false friend. The keyword check did fire, but liveness (`absent_from_list`) and location (Chennai) come first in the precedence, so "keyword" is not the primary reason. In E8 the "Ads Manager" keyword check also fired behind location. On real data, the keyword check has not yet been the only thing that skipped a posting; that is shown only by the constructed tests.

`judge` can return "defer" only when FILTER v2 gave neither accept nor reject. None of the 12 hit that path, so no case reached "defer" at all.

## What I found when I tried to fool my own agent

- **FILTER v2 accepts a posting that I could not take** (E5, constructed). Only the agent5 authorization check stopped it, and it escalated the wording question to a DSO rather than deciding it.
- **The postings that fooled it look like good fits** (E7, E9, E10): live, US, the right skills named, no warning words. Every check the agent has is about a field or a phrase (status, location, a word in the title, a restriction sentence). None reads what the job is (managing people), how strongly a skill is required, or whether I have audited it.
- **Most skips were over-determined.** In E1, E3, E4, E6 and E8, FILTER v2 had already rejected the posting. Only E2 (liveness) and E5 (authorization) were skipped by an agent5 check alone. E1, the dead posting, would have been skipped by the filter anyway.
- **The location check agreed with FILTER's F3 every time it could (E3, E4).** Both read the same location string, so their agreement is not strong independent evidence.
- **Liveness here is only as fresh as JS4 (2026-11-29).** E2 is skipped because memory says "unconfirmed"; whether it is live today was not checked, because this run made no requests.

## Not checked

- Whether any of the 11 real postings is live today (no network).
- Whether E7, E9 and E10 really are a skip and two defers beyond my own JS3 judgments; this run compares the agent with my table, not with the world.
- Any posting outside these 12.
===== END FILE: EVALUATION.md =====
