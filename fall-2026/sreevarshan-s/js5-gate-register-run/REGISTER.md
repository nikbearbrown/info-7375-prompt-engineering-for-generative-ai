# REGISTER.md — Data governance register, Job-Search Agent 5

- **Status:** drafted by Claude (Claude Code) on 2026-12-07 during the offline implementation the author authorized. **PENDING the author's review.** Retention periods marked *proposed* are Claude's proposals, not the author's decisions.
- **Basis:** the author's list of required contents for the Chapter 14 register (classification, ownership, forbidden actions, people and consent, responsible deferral). The chapter text itself was not available in this project's files; the author should compare this register with it.
- **Current-status note (2026-12-13).** Claude corrected the rows below against the files and code, after a read-only check on 2026-12-13. Section 6 separates what the code does from the policies that are still proposals. The current specification is APPROVAL.md v0.7, the decision is NARROW, and rule 16 refuses every production approval record.
- **Enforcement:** `tests/test_register.py` checks that every stored data file under `inputs/`, `eval/`, `output/`, `tests/fixtures/`, `approvals/`, `evidence/` and `packet/` matches a row in Section 1, that the code's permissions match Section 3, and that the privacy rules hold for every tracked file.

## 1. Data classification

Classes: **public** (published by an employer on a public job-board API), **synthetic** (made up for testing; describes no real person or posting), **personal** (identifies a real person), **derived** (computed by this project from the rows above it; inherits their class).

| Path (glob) | Class | Origin | Purpose | Retention | Deletion | Access | Provenance |
|---|---|---|---|---|---|---|---|
| `inputs/js2_raw/*.json` | public | JS2 fetch of the public Greenhouse (databricks, stripe) and Lever (spotify) APIs, 2026-11-06 | Titles, locations, URLs, Lever text for the 47 postings | *Proposed:* until the course's final grades, then delete | Delete the file and its manifest entry, then rebuild with `python3 -m js5.bundle_inputs` | Local disk, read-only to the code | `inputs/MANIFEST.json` (original sha256 9d0adfcd…, 70f13f47…, 96d8afe3…) |
| `inputs/js3/filter_results_passed.json` | derived (public) | JS3 filter, 2026-11-24 | Which 47 postings are evaluated | *Proposed:* as above | As above | Read-only | Manifest (original d29347de…) |
| `inputs/js3/claim_labels.json` | derived (public text) + **personal** (the author's name in the packet status line; the labels are the author's judgments) | JS3 shortlist packet; JS3 records the labels as reviewed by the author 2026-11-24 (not verified in JS5) | Evidence for checks E3–E8 | *Proposed:* as above | As above | Read-only | Manifest (original 2dcc7b38…); `source.status` keeps the attribution (decision Q4) |
| `inputs/js3/scorer.py` | code | JS3, weights hand-set by the author according to JS3's record (not verified in JS5) | Queue order only | With the code | — | Read-only | Manifest (sha256 6f069bc7…) |
| `inputs/js4/liveness_results.json` | public (an observation of public endpoints) | JS4 live run, 2026-11-30T16:59:42Z | Liveness evidence (stale) | *Proposed:* as above | As above | Read-only | Manifest (sha256 28cb4a75…) |
| `inputs/candidate_scope.json` | synthetic | Four fields of the fictional persona Priya Nair (JS1 → JS2 copy) | `needs_sponsorship`, visa status, excluded roles, remote preference | With the code | Delete and rebuild | Read-only | Manifest; no contact details, résumé, dates or location bundled |
| `inputs/MANIFEST.json` | metadata | `js5.bundle_inputs` | Hashes and provenance of `inputs/` | With the code | Rebuilt by the bundler | Read-only | Itself; `--verify` |
| `eval/cases.json` | synthetic + references to public postings | APPROVAL.md 7.1/7.3, written before code | Expected outcomes of the evaluation set | With the code | *Proposed:* delete with the repository | Read-only | `tests/test_evaluate.py::test_cases_file_matches_the_spec_table` |
| `tests/fixtures/*` | synthetic | Claude, 2026-12-07 | Golden fingerprint vector | With the code | *Proposed:* delete with the repository | Read-only | `tests/test_canonical.py` |
| `output/eval/*` | derived | `python3 -m js5.evaluate` | Evaluation records and report | Regenerated each run; committed copy kept for review | Delete; rerun to regenerate | Local | Each file names its clock and inputs |
| `output/runs/**` | derived (public posting data). A run that built a proposal would name the configured approver (**personal**); the four committed runs built none and contain no personal data | `python3 -m js5.offline_run` | Actual offline gate + supervised run on the bundled data, real clock | *Proposed:* as for inputs | Delete the run folder; `output/audit.jsonl` lines are never edited (append-only) | Local | Run folder records clock, input hashes and commands |
| `output/audit.jsonl` | derived; may contain the author's name (approver list in rule details) | `js5.supervised_run` in production mode | Append-only record of every production-mode run | *Proposed:* kept with the project for its lifetime | Only by the author, deleting the whole file; never edited line by line | Local | Each line records proposal and record sha256. **8 lines, all `not_executed`.** Lines 1 and 6–8 are the four real offline runs. Lines 2–5 were written by test runs on 2026-12-07 during the R14 work (proposal `x.json`, and two pytest temporary paths with the injected clock 2026-12-01T13:00:00Z). They are not real runs. They are kept because the log is append-only (finding R16 in `packet/audit-note.md`) |
| `output/approved_shortlist.json` | derived (public posting data) | `js5.supervised_run`, only after a valid real approval, which cannot happen under NARROW (rule 16) | Local list for manual review | *Proposed:* as for inputs | Delete the file | Local | Each entry names its fingerprint; **does not exist yet** (no real approval) |
| `output/refresh/**` | derived from public ATS responses (posting id, board, title, URL, check URL, HTTP status, error detail, check time; no response bodies) | `python3 -m js5.refresh_liveness --live`, run only on the author's explicit yes | Fresh liveness evidence for a real supervised run | *Proposed:* as for inputs | Delete the folder | Local | Each file records its start time, requests made and limits. **None exists** (never run live) |
| `output/demo/**` | synthetic TEST + derived; the R1 demonstration's production-shaped proposal and audit line name the configured approver (**personal**: the author's name), but no record file is kept | `python3 -m js5.demo` | Labelled demonstrations with TEST approval records | Regenerated | Delete the folder | Local | Every file is labelled TEST or SEEDED |
| `output/controlled_failure/**` | synthetic TEST + derived | `python3 -m js5.controlled_failure` | Controlled-failure trace | Kept as evidence | Delete the folder | Local | `CONTROLLED_FAILURE.md` |
| `approvals/*.json` | **personal** (the author's name, decision and timestamp) | Only `python3 -m js5.approve`, run by the author in a terminal | Real approval records. Under NARROW, rule 16 refuses every one, so none can act | *Proposed:* kept with the project; committed by the author | Only the author | Local; to be created by the author only (not enforced by code: R1) | Git commit by the author. **None exists** |
| `evidence/*` | derived (project files and Git metadata; no names or emails) | `js5.evidence_graph`; `evidence/git_history_controlled_failure.json` was exported on 2026-12-13 with read-only `git` commands | Claim-to-evidence graph; Git ordering evidence for the controlled failure | With the code | Regenerate (the graph) or re-derive from `.git` (the export) | Local | `EVIDENCE_GRAPH.md` |
| `packet/*` | documents; refer to "the author" (no name, checked with `git grep` on 2026-12-13) | Claude drafts, author review pending | Chapter 15 packet | With the code | *Proposed:* delete with the repository |
| `*.md` | documents. APPROVAL.md, REGISTER.md and SOURCES.md contain the author's name (**personal**) | Claude drafts; the author's decisions are quoted as their statements | Specification, register, decisions, sign-off, review | With the code | *Proposed:* delete with the repository |
| `js5/*.py`, `tests/*.py` | code. `js5/gate.py` and four test files contain the author's name as the configured approver (**personal**) | Claude (Claude Code) | The agent and its tests | With the code | *Proposed:* delete with the repository | Local | Links checked by `js5.check_links` |
| `.git/` (not in the ZIP) | **personal** (commit author name and email) | git | History | With the repository | *Proposed:* delete the repository folder | Local; **excluded** from the submission ZIP | — |

Not stored anywhere in this project: the author's résumé, contact details, credentials, tokens, cookies, conversation transcripts, and the fictional persona's contact details (`tests/test_bundle_privacy.py`, `tests/test_register.py::test_no_private_data_in_tracked_files`). The JS1–JS4 folders are read only by `js5.bundle_inputs --check` and are never written.

Note: the bundled Lever records contain each posting's public `applyUrl`. No JS5 code reads it (`tests/test_register.py::test_no_code_reads_apply_urls`).

## 2. Ownership

| Who | May | How |
|---|---|---|
| The author (Sreevarshan Sathiyamurthy), the only authorized approver (decision Q5) | Approve, refuse, defer or escalate a proposal | `python3 -m js5.approve <proposal>` in their own terminal. The command records a decision, but under NARROW (kept by D5) rule 16 refuses every production record. No real approval can act until a verifiable authorship mechanism exists and the author lifts rule 16 |
| The author | Authorize any live network request (liveness refresh) | Explicit instruction in chat before the run; nothing runs it automatically |
| The author | Pause the agent | Create a file named `PAUSE` in the project root (APPROVAL.md C15). The supervised run, in production or test mode, then records `defer` with the reason `paused (PAUSE file present)`, appends one audit line and writes nothing else. The repository's PAUSE applies whatever `--root` says (C20). The gate, `offline_run`'s gate step, the demos, the evaluation and the refresh module do not check PAUSE. Remove the file to resume |
| The author | Change restrictions (rules, patterns, budgets, expiry) | A new APPROVAL.md version, committed before any code that relies on it. Claude may draft; the author decides |
| The author | Delete data | Section 1 "Deletion" column |
| Claude / the agent | Build proposals, recommend, run offline checks, draft documents | Never approve, never sign, never run the approval CLI, never create a real approval record |

## 3. Forbidden actions

The agent must never do any of the following. Each is enforced by the code's structure and checked by a test.

| Forbidden | Enforcement | Test |
|---|---|---|
| Apply to a job, fill in or submit a form | The only action is `shortlist_for_manual_review` (local file); no code reads `applyUrl` | `tests/test_canonical.py::test_malformed_proposals_are_refused` (action `apply`), `tests/test_register.py::test_no_code_reads_apply_urls`, `tests/test_register.py::test_allowed_actions_match_register` |
| Send an email, message, DM or draft | No mail, chat or HTTP-client import anywhere in `js5/` except the refresh module | `tests/test_register.py::test_network_and_messaging_imports` |
| Log in anywhere, store credentials | No credential fields; privacy rules forbid credential keys | `tests/test_bundle_privacy.py`, `tests/test_register.py::test_no_private_data_in_tracked_files` |
| Unauthorized scraping or any live request | Only `js5/refresh_liveness.py` may use the network, only to the two allow-listed ATS API hosts, and only when the author runs it; no other module imports a network library | `tests/test_register.py::test_network_and_messaging_imports`, `tests/test_refresh_liveness.py` |
| Store unnecessary personal information | Minimal bundle (decision Q4); privacy scan | `tests/test_bundle_privacy.py` |
| Create or simulate a real approval | Test records are `fixture: true` with reviewer `TEST-FIXTURE-NOT-A-HUMAN` and never validate in production. Production records are meant to come from the TTY CLI, but the code cannot tell who wrote a record file (R1). Under the author's NARROW decision every production record therefore fails rule 16 and authorizes nothing (C22). That is fail-closed, not authentication. Claude does not write production records; the R1 demonstration's fabricated record lived only in a temporary folder | `tests/test_narrow_r1_r9_r10.py::test_fabricated_record_cannot_write_the_shortlist`, `tests/test_approval.py::test_fake_approval_fixture_rejected_in_production`, `tests/test_approve_cli.py` |
| Write outside `output/`, `approvals/`, (bundler only) `inputs/` and (evidence graph only) `evidence/graph.json` and `EVIDENCE_GRAPH.md` | Only listed modules write files. By default `offline_run`, `demo`, `evaluate` and `controlled_failure` write under `output/`; `approve` writes `approvals/`; `make_zip` writes only outside the repository | `tests/test_register.py::test_only_listed_modules_write_files` |

## 4. People and consent

- **Real people with personal information in the system:** only the author: their name (documents, the JS3 packet status line, the configured approver, audit lines) and, outside the ZIP, their git commit identity. Any future real approval record will hold their name, decision and time.
- **The candidate is fictional.** Priya Nair is a fictional persona from JS1. A fictional candidate cannot consent, and using one is not consent from any real person. Nothing here was tested with, or on behalf of, a real job seeker.
- **Synthetic test records are not consent or approval.** TEST approval records and synthetic postings describe no one.
- **Employers and posting authors:** the postings are public employer content. A scan of the bundled Lever text found no named hiring managers or recruiters (Claude, 2026-12-07); Greenhouse records carry no text. No consent from employers was sought. Whether the ATS terms of service allow this use was **not checked** (carried over from JS4).
- **Challenging an outcome:** the system produces no decision about a real person. If it were used for a real job seeker, that person could challenge an outcome by asking the author to (1) open the audit line and gate record for the posting, which name the failing check and the label used; (2) correct a wrong label, which means a new label version, a rebuilt bundle and a new proposal (the old approval becomes invalid by design); or (3) escalate the posting for a human decision. No legal right or process is claimed here.

## 5. Responsible deferral

**Concrete case: the real run on 2026-12-07.** The only liveness evidence is from 2026-11-30T16:59:42Z, more than 72 hours old. The system must stop and ask a human, because:

- it cannot know whether the six postings that pass every content check (stripe 8222149, 8346831, 8224915, 8197886, 8243617, 7983456) are still live or still gone;
- getting fresh evidence needs live requests, which only the author can authorize;
- it must not substitute a seeded clock or a guess.

What it does: every one of the six is `defer stale_evidence`, no proposal file is written, the supervised run records `defer`, and the report says "nothing proposed". The question for the author is: *"Approve a live liveness refresh of the 47 postings (47 GET requests to boards-api.greenhouse.io and api.lever.co)?"* (`output/runs/`, `output/eval/EVAL_REPORT.md`).

**A second case, for each future proposal:** stripe 8224915 would be proposed with `sponsorship_unverified`. The system has no evidence either way about sponsorship and must not say the role is open to the candidate. The reviewer must acknowledge the flag by typing it; the shortlist entry carries `not_an_eligibility_claim: true`. JS5 does not invent any employer's sponsorship policy, any legal authorization, or anyone's consent.

## 6. Implementation facts and proposed policies (added 2026-12-13)

**Facts: what the code does now.** Each has a test or an output behind it.

- **No outgoing actions.** The agent cannot apply, email, message or log in. Section 3 lists the tests.
- **Network.**
  - Only `js5/refresh_liveness.py` may use the network, and only with `--live`.
  - It contacts only `boards-api.greenhouse.io` and `api.lever.co`, over https with no redirects, at most 100 requests and 120 s per run.
  - It has never been run live. No live request has been authorized, and the author decided against further Greenhouse requests now (D5).
- **Rule 16.** It refuses every production approval record. This is a refusal, not authentication (`tests/test_narrow_r1_r9_r10.py`).
- **PAUSE.** It stops the supervised run only (Section 2).
- **Missing Greenhouse descriptions.**
  - The 33 databricks and stripe postings have no description text.
  - Their sponsorship and clearance requirements are not screened. Records say `text_screen: unavailable…`, and both `*_unverified` flags are always set (C24).
- **Uncertain work authorization.**
  - Generic wording such as "must be authorized to work" sets `sponsorship_unverified` and goes to human review (D5, C25). It never means eligibility, and it is no longer a skip.
  - Explicitly incompatible wording is a skip.
  - Shortlist entries carry `not_an_eligibility_claim: true`.
- **No consent claimed.** No consent is claimed from the fictional candidate, from employers or from anyone else (Section 4).

**Proposed policies: Claude's proposals, not accepted by the author.**

| Policy | Proposal | Author decision |
|---|---|---|
| Retention | Inputs, runs and outputs are kept until the course's final grades, then deleted. The audit log is kept for the project's lifetime | PENDING |
| Deletion | Delete files as in Section 1, never edit the audit log line by line, and delete the whole repository after grading | PENDING |
| Contest process | The three steps in Section 4, "Challenging an outcome". No legal right or process is claimed | PENDING |
| Ownership and pause | Section 2 as written. The author is the only approver (Q5, the author's decision), and the other rows are Claude's proposals | PENDING (Q5 decided) |
| Test residue in the audit log | Keep lines 2–5 and document them, without deleting or editing them (R16) | PENDING |

