# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run (nishant-u)

## What this is
JS4's supervised job-board agent (three public boards, a versioned memory, evidence on every claim), with
a human approval gate in front of its one effect: writing an approved shortlist. Built for Chapters 13–15.

- **The gate** ([APPROVAL.md](APPROVAL.md), `agent5/`): a proposal is fingerprinted, Nishant U types its
  first 12 characters to record a decision, and `apply` writes `approved/<id>.md` only if a batch rebuilt
  from current memory still matches. The record is single use and expires, and refuse, defer, escalate and
  revoke are recorded.
- **The register** ([REGISTER.md](REGISTER.md)): data classes, owner, PAUSE, the Never list, people, and
  the deferral case.
- **The supervised run:** a controlled failure, triggered live and recovered after review
  ([CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md)); an evaluation set ([EVALUATION.md](EVALUATION.md)); the
  final report and claim-to-evidence graph ([FINAL-REPORT.md](FINAL-REPORT.md), [CLAIMS.md](CLAIMS.md)); the
  ten-document packet ([packet/](packet/)), including an audit by a fresh Claude session.
- **The decision:** NARROW ([packet/transfer-reflection.md](packet/transfer-reflection.md)).

The agent sends GET requests only, to five URL forms on two public board APIs. It never applies, emails,
messages or logs in, and its runtime path calls no model.

## What I started from
My JS4 agent, branch `nishant-u-js4`, commit `be526d4`, copied unchanged into this folder (commit
`fb983140`). The JS4 README, FRICTIONAL and sign-off are in that commit. JS1–JS4 documents in this folder
(CONTRACT, GATE, POLICY, FILTER, SHORTLIST, PLAN, EVIDENCE-MATRIX, PREMORTEM and others) are earlier
assignments' work, which the packet links to.

## Language and toolchain
- **Language:** Python 3.12 (tested on 3.12.10), standard library only. Nothing to install.
- **Tests:** `unittest`.
- **Platform:** Windows 11 with Git Bash. Some saved paths are long, so clone with
  `git clone -c core.longpaths=true …`.
- **Network:** only `python -m agent5 run --live` (and JS4's `python -m agent4 run --live`). Everything
  else is offline.
- **Line endings:** `.gitattributes` keeps run evidence byte-exact (`-text`), so sha256 values in the
  meta files match the committed bodies.

## Commands
Run from this folder. The scratch commands use `--root runs/scratch-js5`, a git-ignored copy
(`runs/scratch-*/`), so they never touch the real memory, notes or `approved/`. Delete it when you are done.

```bash
# All tests (JS1–JS5): 479 tests, OK, 1 skipped on Windows (the JS2 real-symlink case)
python -m unittest discover -s tests -t .

# A scratch root with copies of memory, approved/, data and the r7 run
mkdir -p runs/scratch-js5/runs
cp -r memory approved data runs/scratch-js5/
cp -r runs/2026-12-12-r7-live runs/scratch-js5/runs/

# Rebuild the r7 proposal (refusals applied). With this created-at it reproduces f915046f2508.
python -m agent5 --root runs/scratch-js5 propose --run-id 2026-12-12-r7-live --created-at 2026-12-12T15:34:29+00:00
# The review batch: 8 entries and the prefix to type (77cf7f644b57)
python -m agent5 --root runs/scratch-js5 review --proposal runs/scratch-js5/approved/proposals/2026-12-12-r7-live-f915046f2508.json

# Decisions are Nishant U's. Their form (in the scratch root only, if you are trying the flow):
#   python -m agent5 --root runs/scratch-js5 approve --proposal <file> --decision-id <id> --approver "Nishant U" --typed-prefix <12 chars>
#   python -m agent5 --root runs/scratch-js5 apply --decision <id>
#   python -m agent5 --root runs/scratch-js5 refuse|defer|escalate ... --by "Nishant U"     (defer: --entries K1 K2 ...)
#   python -m agent5 --root runs/scratch-js5 revoke --decision-id <id> --by "Nishant U" --reason "..."

# The evaluation set, E1–E12 (see EVALUATION.md "What ran" for the exact keys)
python -m agent5 --root runs/scratch-js5 evaluate --keys greenhouse:faire:8747498002 --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json

# Records that re-run offline against the real folder (they read only; the demo uses its own temp sandbox)
python runs/2026-12-12-d4-sandbox/demo.py            # one-posting fingerprint demo (D4)
python runs/2026-12-12-eval/authorization_check.py   # authorization check over f915046f (B8)
python runs/2026-12-12-eval/mutants_report.py        # the six wrong versions (B6)

# The packet link check
python -m agent5.linkcheck packet --root .

# A live run (sends at most 10 GET requests). Without --root it updates the real memory and notes.
# For a scratch live run, also copy config/ and PLAN.md into the scratch root. A PAUSE file in the root refuses it.
python -m agent5 --root runs/scratch-js5 run --live --run-id scratch-live-1 --label "scratch live"
```

## What ran
- **Live runs:** `runs/2026-12-12-r7-live/`, run by Nishant U in Git Bash. This is the controlled-failure
  trigger (memory v6 → v8, exit `incomplete`). The earlier live runs are JS4's.
- **Decisions by Nishant U:**
  - refusal of faire:8623235002 at 15:21:59Z
  - d-2026-12-12-01, approved at 15:30:29Z; the gate refused it at apply, and it was revoked at 16:16:16Z
  - d-2026-12-12-02, approved at 15:40:18Z and applied at 15:40:25Z
  - defer of the 14 unreviewed keys at 16:31:23Z
  - All are in `approved/`.
- **Offline, by Claude Code:** the evaluation set, the three proposals, the per-key r7 report, the D4
  sandbox demo, the B8 and B6 records, the audit review (session `a55650ad-…`, `packet/review/`) and the
  link check.

### Every JS5 commit, in order (through `402b4205`; later commits add this README, FRICTIONAL and the final checks)
| # | Commit | Subject |
|---|---|---|
| 1 | `fb983140` | JS5: start from JS4 be526d4 (unchanged copy) |
| 2 | `eed5a8ea` | JS5: APPROVAL.md, before any gate code |
| 3 | `70e2ac08` | JS5: REGISTER.md (data, owners, never, people, deferral) |
| 4 | `3480aacd` | JS5: gate tests from APPROVAL and REGISTER, before the gate |
| 5 | `b34e183f` | JS5: test for skip precedence |
| 6 | `a299a595` | JS5: gate implementation (all tests pass) |
| 7 | `331b386f` | JS5: APPROVAL amendment (round-robin order; approval covers the reviewed batch only) |
| 8 | `7b9d32e2` | JS5: controlled-failure prediction, before the trigger |
| 9 | `2210cdc3` | JS5: evaluation set run (E1–E12), skip rate |
| 10 | `1f436a09` | JS5: tests for split approval (approve records, apply runs the gate), before the code |
| 11 | `c81b3e8a` | JS5: split approval: approve records the decision, apply runs the gate |
| 12 | `d31110e8` | JS5: python -m agent5 run --live (through agent5.run.run, PAUSE checked first) |
| 13 | `4cac171b` | JS5: CONTROLLED-FAILURE note on the reason code name, before the trigger |
| 14 | `f97e3787` | JS5: .gitattributes keeps runs/2026-12-*/** byte for byte, like JS4's runs |
| 15 | `9c4be5a1` | JS5: CONTROLLED-FAILURE note on last_seen and what a refusal shows, before the trigger |
| 16 | `c86d112e` | JS5: tests for who decided (--by, Nishant U only) and both fingerprints, before the code |
| 17 | `2bf99625` | JS5: refuse/defer/escalate/revoke record who decided (Nishant U only) and both fingerprints |
| 18 | `e00867e5` | JS5: tests for propose excluding refused keys, before the code |
| 19 | `f893562f` | JS5: propose excludes refused keys and records why; apply rebuilds with the same refusals |
| 20 | `8633b6eb` | JS5: r7 live run (controlled-failure trigger), memory v6 -> v8, exit incomplete |
| 21 | `927a346f` | JS5: approved/ records: r6 proposals, decision d-2026-12-12-01, refusal, r7 proposal |
| 22 | `0ac3234a` | JS5: CONTROLLED-FAILURE results, written after the trigger (prediction and notes unedited) |
| 23 | `c7854f3d` | JS5: reviewed recovery, decision d-2026-12-12-02 approved and applied |
| 24 | `20416292` | JS5: CONTROLLED-FAILURE step 7, the reviewed recovery (appended) |
| 25 | `2ad6ff20` | JS5: tests for logging every apply outcome to outcomes.jsonl, before the code |
| 26 | `fefb1c76` | JS5: apply logs every outcome (approved or refused, reasons, both fingerprints) to outcomes.jsonl |
| 27 | `3454c750` | JS5: FINAL-REPORT.md, what the agent did and found (claims tagged C1-C20) |
| 28 | `a7552874` | JS5: CLAIMS.md, claim-to-evidence graph for every report claim; orphan 'every job is live' narrowed |
| 29 | `be6b1c85` | JS5: tests for the packet link checker, before the code |
| 30 | `861f9e12` | JS5: packet link checker (files, anchors, lines, quoted text; all tests pass) |
| 31 | `f1ff9706` | JS5: tests for link checker quoted parts of a label (DOC: "words"), before the code |
| 32 | `569eaf96` | JS5: link checker checks every quoted part of a label (all tests pass) |
| 33 | `91368ec9` | JS5: the ten-document packet (Chapter 15 names), linking earlier work; audit-note and transfer-reflection are headings only |
| 34 | `ac12f0f7` | JS5: packet/LINK-CHECK.md, 100 links, 100 ok, 0 broken |
| 35 | `633cd247` | JS5: audit-note predictions, before the review |
| 36 | `3f689410` | JS5: first audit review (fresh Claude session) |
| 37 | `3afc4417` | JS5: tests for removing email addresses from notes posting text (audit A4), before the code |
| 38 | `2544fb32` | JS5: notes store posting text with email addresses replaced by [email removed] (audit A4) |
| 39 | `f57e0834` | JS5: tests for defer --entries naming unreviewed keys (audit B3), before the code |
| 40 | `53e09130` | JS5: defer --entries names the keys it defers; each must be in the proposal (audit B3) |
| 41 | `df3ccf89` | JS5: record of check_authorization over the 22 entries of proposal f915046f: 0 restrictions (audit B8) |
| 42 | `b8841deb` | JS5: Nishant U revoked d-2026-12-12-01 (audit A6), recorded 16:16:16Z |
| 43 | `706cbd2b` | JS5: D4 one-posting fingerprint demo in a sandbox copy: one title edited, fingerprint changes, gate refuses |
| 44 | `6e3190fa` | JS5: REGISTER amendments after the audit: where the Faire address is (A5), what PAUSE stops (B7) |
| 45 | `6b15702a` | JS5: CONTROLLED-FAILURE dated notes after the audit: all 8 r6 hashes (A7), no new-entry check (A8), d-01 revoked (A6) |
| 46 | `7856d9e0` | JS5: FINAL-REPORT and CLAIMS revised after the audit (A7, A8, A9, A10, A15), dated, before/after kept |
| 47 | `0aba8576` | JS5: packet revised after the audit (A10, A11, A13, B1, B2, B7, C1, C3, C4, C5, C6, C9), dated, before text kept |
| 48 | `643a717e` | JS5: record that each of the six wrong versions is caught, 6 of 6 (audit B6) |
| 49 | `c40545f7` | JS5: audit-note verdicts and actions (Nishant U's), with records and commits; LINK-CHECK 124 ok |
| 50 | `745407c0` | JS5: Nishant U deferred the 14 unreviewed keys of proposal f915046f (audit B3), recorded 16:31:23Z |
| 51 | `6e2950c5` | JS5: audit-note C2 defense cites Priya's profile.yml (Reallocation Engine d08afdd, visa.current_status F-1 OPT) |
| 52 | `402b4205` | JS5: audit-note completed (responses, failed cases, corrections, gaps, Gap Account, sign-off) and transfer-reflection (NARROW), Nishant U's text marked |

## Where each required artifact is
| Brief item | File |
|---|---|
| README (language, toolchain, commands, what ran) | this file |
| APPROVAL.md and the gate code and tests | [APPROVAL.md](APPROVAL.md); `agent5/gate.py`, `agent5/cli.py`, `agent5/proposal.py`, `agent5/attention.py`, `agent5/evaluate.py`, `agent5/run.py`; `tests/test_js5_*.py`, `tests/js5_mutants.py` |
| REGISTER.md | [REGISTER.md](REGISTER.md) (with its 2026-12-12 amendments) |
| The controlled-failure record | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md); `runs/2026-12-12-r7-live/`; `approved/` |
| The claim-to-evidence graph | [CLAIMS.md](CLAIMS.md) for [FINAL-REPORT.md](FINAL-REPORT.md), with the orphan claim |
| The ten-document packet | [packet/](packet/): brief, data-boundary, action-surface-map, plan, gates, pre-mortem, evidence, artifact, audit-note, transfer-reflection; [packet/LINK-CHECK.md](packet/LINK-CHECK.md) |
| The audit note with the Gap Account | [packet/audit-note.md](packet/audit-note.md); the review itself in `packet/review/` |
| The decision and transfer reflection | [packet/transfer-reflection.md](packet/transfer-reflection.md) |
| The sign-off | below, and in [packet/audit-note.md](packet/audit-note.md) |
| SOURCES.md | [SOURCES.md](SOURCES.md) (JS5; JS4's is in commit `fb983140`) |
| FRICTIONAL.md | [FRICTIONAL.md](FRICTIONAL.md) |
| Evaluation set | [EVALUATION.md](EVALUATION.md); `runs/2026-12-12-eval/` |
| The approved shortlist | `approved/d-2026-12-12-02.md` (see [packet/artifact.md](packet/artifact.md)) |

## Sign-off — Job-Search Agent 5
*Nishant U's sign-off, 2026-12-12.*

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
