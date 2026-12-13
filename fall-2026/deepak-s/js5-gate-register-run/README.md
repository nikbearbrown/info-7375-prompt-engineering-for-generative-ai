# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

INFO 7375 Prompt Engineering and Agentic AI, fall 2026. Student: Deepak Kumaran T S. Fictional persona: Riley Okafor (@example.com).

Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every number below comes from the file named beside it.

**Started from:** my JS4 agent, personal repo commit 0791f57 (folder fall2026/deepak-kumaran-ts/js4-plan-evidence-memory/).
- Code, tests, scripts and the files the tests read were imported with `git archive`: 201 files, cmp identical (evidence/import/js4_import_0c.txt, commit 8d93248). 797 tests passed after the import (commit message of 8d93248).
- The day-2 run, datasets, state, notes and JS4 evidence followed: 38 files, cmp identical (evidence/import/js4_import_0d.txt, commit 52c5396).
- Madison and the Reallocation Engine were not used.

## Language and toolchain
- Python 3.15.0 on macOS 26.6.2, arm64. Standard library urllib, fcntl and hashlib.
- requirements.txt, pinned:
  - anthropic 2.3.0 (imported by JS1 and JS3 code; JS5 calls no model);
  - jsonschema 4.26.0;
  - pytest 9.2.0.
- git 2.51.2.
- Claude Code 2.1.346, model claude-opus-5-5. It was used to build, and as the documentation-only reviewer (`claude -p`). The agent calls no model, and there is no API key.

## Commands (run from this folder; one per line)

Set up and test:

    python3.15 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python -m pytest -q

Re-check the committed results offline. Everything passes from a clone of the personal repository (DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI), which holds the earlier commits these checks read.

From the zip (no .git), or from the class-repo copy (which lacks the personal-repo commits), some checks fail (found by TA reviews 1 and 2):
- two tests fail: test_link_check_personal_repo_permalink and test_claims_git_show_marker;
- claims_check reports two claims as UNSUPPORTED: the red-then-green commits, and the JS3 audit read with `git show`;
- link_check fails the personal-repo permalinks.

Note that link_check rewrites packet/LINKS.md each time it runs.

The commands:

    python3 scripts/claims_check.py REPORT.md
    python3 scripts/link_check.py
    python3 scripts/email_scan.py
    .venv/bin/python scripts/mutation_check.py

The pre-submit check needs a git clone with history. It cannot run from the zip, which has no .git:

    bash scripts/presubmit_check.sh

A new supervised day uses the network (GET only, allow-listed hosts) and writes new files. Replace R with the new run's id and P with the new proposal's path:

    .venv/bin/python -m jobwatch loop --config config/boards.json
    .venv/bin/python -m jobwatch dataset --run runs/R
    .venv/bin/python -m jobwatch filter --dataset data/postings-R.jsonl --version v1
    mv data/filter-v1.jsonl data/filter-v1-R.jsonl
    .venv/bin/python -m jobwatch propose --run runs/R
    .venv/bin/python -m jobwatch lookup --proposal P
    .venv/bin/python -m jobwatch gate --proposal P --fresh

An approval is recorded only from my own answer, and the gate is then re-run before acting:

    .venv/bin/python -m jobwatch approve --proposal P --approver "Deepak Kumaran T S" --verdict APPROVE --reason-file REASON.txt
    .venv/bin/python -m jobwatch gate --proposal P --fresh --after-approval

To pause everything: create the file config/PAUSE. The loop, lookup, gate and evaluate then exit 5 before any fetch.

## What ran (all on 2026-12-13; every item is a committed file)
1. **Documents before code.** APPROVAL.md, REGISTER.md and the failure prediction in CONTROLLED_FAILURE.md were committed in be66970. GATE_API.md came in 530b4f2, and my gate test, red, in 1774de8. All three came before the first gate code, 52dbb42.
2. **The gate and its tests.**
   - jobwatch/gate.py and jobwatch/js5cli.py;
   - a sponsorship false positive fixed red then green (81e0860, afe6335);
   - 17 wrong versions of the gate (9 from the brief, 8 added after the TA reviews), each caught (evidence/mutants/mutation_check.txt);
   - full suite: 889 passed (evidence/phase4/pytest_full.txt).
3. **Day 3, a real collection run** 20261213T205808Z: exit 3 INCOMPLETE, because only the deliberate 404 board failed. 1247 postings; filter v1 kept 3 (evidence/phase3/day3_commands.txt, evidence/phase3/filter_v1_20261213T205808Z.txt).
4. **The proposal** has 3 items, fingerprint d050bba1…. Fresh lookups at each posting's own endpoint returned 3 × HTTP 200 (proposals/20261213T205808Z-v1.json, proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json).
5. **My gate decision.** APPROVE, recorded from my AskUserQuestion answer (approvals/approvals.json; evidence/clearances/gate_clearances.md). The gate run at 21:02 reused the lookups taken before the approval and was not an after-approval check. The real pre-action check (`gate --fresh --after-approval`) ran later, at 22:09:02Z, with 3 fresh lookups taken after the approval, and returned APPROVE (proposals/20261213T205808Z-v1/gate-after-approval-check.json; proposals/20261213T205808Z-v1/gate-pre-action-fresh.json; found by TA review 1).
6. **Fingerprint demonstration (SEEDED).** One title was changed, giving a new fingerprint, and my old approval was refused with "fingerprint mismatch" (evidence/phase3/fingerprint_demo.txt).
7. **Evaluation set.** 10 real items with real fresh lookups: 7 of 10 skipped (evaluation/day3-real.md). That rate follows from how the set was built (APPROVAL.md, Errata). My adversarial item (SEEDED) was skipped by filter v1 (evaluation/adversarial-seeded.md).
8. **Controlled failure.** The closure of an approved item was SEEDED, replaying a real 404 body. The pre-action check refused with "closed after approval". The recovery was staged and I accepted it; the 2-item recovery proposal has no approval (CONTROLLED_FAILURE.md; evidence/phase3/controlled_failure_trigger.txt).
9. **DEFER and ESCALATE** from the gate, on SEEDED proposals of real postings with real lookups (evidence/phase4/verdicts_demo.json).
10. **Claim graph.** 35 claims, 0 UNSUPPORTED (evidence/claims/claims_check_final.txt). One orphan was removed in 6b93e11 (CLAIMS.md, evidence/claims/).
11. **Packet.** packet/01-10; every link was opened and its phrase found (packet/LINKS.md).
12. **Audit.** Predictions were committed (28f6a02) before a documentation-only `claude -p` review (2fbf2b7, evidence/audit-review/). I judged all 12 findings genuine, and the fixes went in one commit each (packet/09-audit-note.md).
13. **Decision:** narrow (packet/10-transfer-reflection.md). Sign-off: SIGNOFF.md.
14. **Independent TA reviews.** Two fresh Claude agents (claude-opus-5-5) graded a `git archive` copy against the brief; the reports are kept private. The first found three gate defects:
    - an approval for one proposal made every other proposal a "fingerprint mismatch";
    - approval timestamps were not checked;
    - an after-approval check accepted lookups taken before the approval.

    Each was fixed test-first: red in 0e8628c, green in 8b294ca (evidence/phase5/). The real pre-action check then ran with fresh lookups (d6f6edc, evidence/phase5/pre_action_fresh.txt).

    The second review found six more holes:
    - an unknown recorded verdict passed through;
    - a proposal could raise the budget above 5;
    - expiry was not bounded;
    - items outside the scope, or from another run, were accepted;
    - lookups dated in the future were trusted;
    - a malformed record crashed the gate.

    These were fixed test-first too (red 9ad3d24, green c6d98fe), and the mutation check grew to 17 wrong versions.

## Contents
- APPROVAL.md: what a yes means (proposal, predicate, fingerprint, verdicts, evaluation set, attention budget), plus errata after the review.
- REGISTER.md: data, owners and pause, never-list, people and consent, deferral case, plus errata.
- CONTROLLED_FAILURE.md: prediction, triggered, caught by, recovery, reviewed by.
- REPORT.md, CLAIMS.md, evidence/claims/: the supervised run and its claim-to-evidence graph.
- packet/01-10 and packet/LINKS.md: the ten Chapter 15 documents.
- SIGNOFF.md, FRICTIONAL.md, SOURCES.md.
- jobwatch/gate.py, jobwatch/js5cli.py, jobwatch/evaluation.py; tests/js5/; scripts/ (claims_check, link_check, email_scan, mutation_check, trigger_closure, verdicts_demo, presubmit_check.sh).
- runs/, data/, proposals/, approvals/, evaluation/, evalset/, evidence/: the committed records.

## Disclosures
- The closure in the controlled failure, the fingerprint change and the two verdict-demo proposals are SEEDED and labeled.
- The `approve` command was run by Claude Code, only from my AskUserQuestion answers. The approver is a name in config/approvers.json, not authentication (SIGNOFF.md, Not checked).
- Partway through Phase 3, I told Claude Code to stop asking questions continuously. After that:
  - my remaining parts were collected in batches;
  - Frictional for Phases 3 to 6 is one combined entry;
  - two mismatches in my answers are stated in the documents rather than asked again (packet/09-audit-note.md section 3; SIGNOFF.md, Not checked item 7).
- The raw board bodies, datasets and some lookup bodies keep two employers' role mailboxes verbatim (REGISTER.md, Errata).

## Credits
- **Claude Code (claude-opus-5-5, Claude Code 2.1.346), 2026-12-13:**
  - wrote the code, the tests and the scripts;
  - wrote the code of my gate test, from my description;
  - drafted the documents and the options I chose from.
- **The reviewer** was a separate `claude -p` session, claude-opus-5-5.
- **Mine**, through AskUserQuestion answers recorded verbatim with provenance:
  - every decision and gate clearance;
  - the audit predictions and judgments, and the Gap Account;
  - the decision and its reasons, and the transfer reflection;
  - the sign-off and FRICTIONAL.md;
  - each "(my words)" sentence.
