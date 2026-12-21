# Final Project: a supervised job-board agent with a human gate (nishant-u)

*Drafted by Claude Code on 2026-12-18 from the records in this folder, for Nishant U to review. Nishant U's
own words are quoted and marked "(Nishant U, 2026-12-18)". The JS5 README is in commit `58329bed`
(branch `nishant-u-js5`).*

## What it is

An agent watches three public job boards for a fictional data-analytics graduate, Priya Nair
(synthetic résumé, `data/resume.example.json`): Faire and Instacart on Greenhouse, and Poshmark on Ashby.
It keeps a versioned memory of every posting, records every claim with the posting text behind it, and
proposes a shortlist. One effect is possible: writing an approved shortlist, `approved/<id>.md`. That
happens only after Nishant U approves the exact batch they reviewed, and only if every posting in it is
still live and unchanged at that moment, by a live re-check. An apply whose re-check is served from a
replay manifest (`--recheck-replay`) is labelled SIMULATED in its outcome and shortlist (final audit A5,
2026-12-18). The agent sends GET requests only, to allow-listed URLs. It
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
| A recomputable rule verdict "beside Claude's judgment" | JS1 had a Claude judge (`agent/claude_judge.py`). The JS4/JS5/final runtime path calls **no model**: filter and claim checks are rule code. Claude Code built and documented the project. Why it changed: "A model judging postings can't be audited as easily as written rules." (Nishant U, 2026-12-18) |
| Claims labelled supported / contradicted / insufficient | Claims carry the verdicts `verified` or `contradicted`, with a quote or trace reference. Memory (version 8) holds 100 `verified` and 18 `contradicted` claims, counted on 2026-12-18 with `python -c "import json,collections;m=json.load(open('memory/memory.json'));print(collections.Counter(f.get('verdict') for p in m['postings'].values() for f in p.get('facts',[])))"`. No claim in memory has the label "insufficient" *(Revised 2026-12-18 (final audit D8, Nishant U's verdict: genuine, revise))* |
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
  before the code for features A–E (the held-out capture and kit code and the redaction fix came earlier).
  *(Revised 2026-12-18 (final audit A4, Nishant U's verdict: genuine, revise). Before: "committed before any new code.")*
- **A. Live re-check at apply** (`agent5/recheck.py`): any approved posting that is gone, changed or
  unverified refuses the apply with "The approved batch is no longer valid. Require a fresh review and
  approval." A whitespace bug in it was found and fixed on 2026-12-18 (commits `da8b26a1`, `a39506ca`).
- **B. Authorization at propose**: postings whose text matches one of 8 work-authorization wording patterns
  (`agent5/evaluate.py` `AUTHORIZATION`) are skipped, with a note to ask a school international-student
  adviser (DSO). At propose it is tested on one wording only, the contract's "must be authorized to work in
  the US without sponsorship" (`tests/test_final_propose_authorization.py`, DELIBERATE-FAILURES F5); other
  wordings are not shown. *(Revised 2026-12-18 (final audit C6, Nishant U's verdict: genuine, revise). Before: "postings that require US work authorization without
  sponsorship are skipped")*
- **C. Local review page** (`python -m agent5 review-page`): 127.0.0.1 only. It shows location,
  seniority/years, sponsorship text and skills for each posting, and records which postings were opened and
  for how long, as information only. Every real decision record so far has empty `views` and `opened_keys`,
  so duration capture has not been shown on real use. *(Revised 2026-12-18 (final audit B7, Nishant U's verdict: genuine, revise))*
- **D. Deliberate failures**: 10 cases, expected results committed before running. 7 of 10 matched
  ([DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md)).
- **E. Held-out evaluation**: 20 postings captured on 2026-12-17 and labelled by Nishant U without posting
  ids, URLs or the agent's verdicts. Not hidden: each posting's company name; group C came from Instacart
  postings in the development memory; Claude Code had built and scanned the superseded 35-posting kit that
  contains the 20 *(Revised 2026-12-18 (final audit A8, Nishant U's verdict: genuine, revise). Before: "labelled blind by Nishant U")*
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

Tested from a clean clone by Claude Code on 2026-12-18, at `824aaa5a` and again at `e7076fd7` after the final
audit, and by Nishant U on 2026-12-18 ([STRANGER-RUN.md](STRANGER-RUN.md)). Not a stranger run.

```bash
# The fork that holds the nishant-u-final branch
git clone -c core.longpaths=true --branch nishant-u-final https://github.com/Nishant2681/info-7375-prompt-engineering-for-generative-ai.git info7375
cd info7375/fall-2026/nishant-u/final-project

# 1. All tests (JS1 to final), offline
#    The output prints some "usage: ... error:" lines; they come from tests that check wrong commands
#    are refused, and are expected.
python -m unittest discover -s tests -t .

# 2. The held-out labels are complete (20 of 20 labelled; reads heldout/kit-20/answers.csv)
python -m heldout.kit check

# 3. The held-out evaluation runs once. It already ran, so this refuses. The sealed mapping was
#    local until the run; it is committed since 2026-12-18 (final audit D6), its sha256 equal to
#    heldout/kit-20/SEAL.json. The result is EVALUATION-FINAL.md and heldout/evaluation-final.json.
#    (Revised 2026-12-18, final audit B9: --labels-commit added, as in the recorded run.)
python -m heldout.evaluate_final --guess 2 --labels-commit 37d9ce5c

# 4. The deliberate-failure cases, offline. This rewrites runs/2026-12-17-deliberate/results.json;
#    `git diff` then shows the ran_at line and, on F10, "simulated": true and "recheck_mode": "replay"
#    (added to replayed applies by final audit A5 after the recorded run). Restore with git checkout.
python runs/2026-12-17-deliberate/run_cases.py
git diff --stat -- runs/2026-12-17-deliberate/results.json

# 5. A scratch root (git-ignored: runs/scratch-*/), so nothing below touches the real memory or approved/
mkdir -p runs/scratch-final/runs
cp -r memory approved data config PLAN.md runs/scratch-final/
cp -r runs/2026-12-12-r7-live runs/scratch-final/runs/

# 6. A proposal from the Dec 12 run (16 entries since Nishant U's refusals of 2026-12-18), and its review
#    batch (8 entries and the 12 characters to type)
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
  git-ignored snapshot `runs/scratch-cf-fallback/`; their records are committed in
  `runs/2026-12-18-controlled-failure-SIMULATED/` (*Revised 2026-12-18 (final audit B6, Nishant U's verdict: genuine, revise). Before: "the git-ignored snapshot
  (`runs/2026-12-18-controlled-failure-SIMULATED/`"*;
  [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)).
- Full test suite and packet link check (counts in [packet/evidence.md](packet/evidence.md#final-project-update-2026-12-18)).
- Clean-clone test by Claude Code ([STRANGER-RUN.md](STRANGER-RUN.md)).
- From JS5 (2026-12-12): the live run r7, the JS5 controlled failure, decisions d-01 (refused by the gate,
  revoked) and d-02 (applied), the first audit.

**Did not run (yet):**
- A real closure caught live: no approved posting had closed, so the refusal exists only SIMULATED.
- A stranger run.
- *(The demo recording was listed here as not run. It was recorded on 2026-12-18 (4:05); link, filename and
  SHA-256 in [DEMO-SCRIPT.md](DEMO-SCRIPT.md) and the table below.)*
- *(The final-project audit review was listed here as not run. It ran on 2026-12-18 after Nishant U's
  predictions (`b2ab7d50`): [packet/audit-note.md](packet/audit-note.md#final-project-audit-2026-12-18). Revised 2026-12-18 (final audit B5, Nishant U's verdict: genuine, revise).)*
- No live **run** (`agent5 run --live`) since 2026-12-12, so memory is still at version 8. Live GETs did go
  out since: the held-out capture (2026-12-17, 5 list GETs) and the apply re-check (2026-12-18, 2 per-job
  GETs). The re-check writes nothing to memory, so `last_seen` still says 2026-12-12 for the two postings
  confirmed live on 2026-12-18. *(Revised 2026-12-18 (final audit F3, Nishant U's verdict: genuine, revise). Before: "No live run since 2026-12-12. Memory is at version 8.")*

## Where each required artifact is

| Brief item | File |
|---|---|
| README | this file |
| The ten-document packet | [packet/](packet/): [brief](packet/brief.md), [data-boundary](packet/data-boundary.md), [action-surface-map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit-note](packet/audit-note.md), [transfer-reflection](packet/transfer-reflection.md); [LINK-CHECK](packet/LINK-CHECK.md) |
| The gate (contract and tests before code) | [CONTRACT-FINAL.md](CONTRACT-FINAL.md), [APPROVAL.md](APPROVAL.md); the commit list below |
| Held-out evaluation | [EVALUATION-FINAL.md](EVALUATION-FINAL.md); [heldout/RULES.md](heldout/RULES.md); [RUBRIC.md](RUBRIC.md) |
| Deliberate failures | [DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md) |
| Controlled failure | [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md) (ran 2026-12-18; real trigger approved, failure shown SIMULATED; *Revised 2026-12-18 (final audit B1, Nishant U's verdict: genuine, revise). Before: "(not yet run)"*); JS5's: [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) |
| Stranger run | [STRANGER-RUN.md](STRANGER-RUN.md) |
| Demo | [DEMO-SCRIPT.md](DEMO-SCRIPT.md); recording [Upadhyay_Nishant_INFO7375_FinalProject_demo.mp4](https://1drv.ms/v/c/2e64315a14d61ea9/IQDAbYDF2_U5S4IfpSVnLQVSAdYqdEsC9UONcR4oemS-dPc?e=SaWGRd) (OneDrive, anyone with the link can view; not in GitHub), 4:05, SHA-256 `921b45ecaf706127abdb06311b9ecf12e092d726730a84c62a3c25f0320309ba` |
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

*Nishant U's sign-off, 2026-12-18. Checked, Cleared by, Not checked and Not claiming were drafted by Claude Code
from the records at Nishant U's request; the "by hand" line and the signature are Nishant U's.*

```text
Sign-off — Final Project
Checked:      the live re-check at apply refuses gone, changed or unverified postings, after the gate and
              never before it (tests/test_final_apply_recheck.py); "same" requires a text comparison when a
              saved body exists (tests/test_final_recheck_text_compared.py); a replayed re-check is labelled
              SIMULATED (tests/test_final_replay_labelled.py); whitespace-only differences are not changes
              (tests/test_final_recheck_whitespace.py); the authorization skip at propose with a DSO note
              (tests/test_final_propose_authorization.py); the review page (tests/test_final_review_page.py);
              the allow-list amendment (tests/test_final_allowlist.py); the held-out kit, seal and one-run
              evaluation (tests/test_final_heldout_kit.py, tests/test_final_evaluate_heldout.py). Full suite:
              610 tests, OK, 1 skipped, at e7076fd7 in a clean clone. 10 deliberate failure cases, 7 as
              expected (DELIBERATE-FAILURES.md). Held-out: 20 of 20 agree, re-derived identically from the
              committed sealed mapping (STRANGER-RUN.md). Live: apply --live on d-2026-12-17-01, approved,
              2 per-job GETs, both unchanged (CONTROLLED-FAILURE-FINAL.md). Packet links: 196 of 196.
How:          by hand: my rubric, my 20 blind labels, my expectations in CONTRACT-FINAL, my controlled-failure
              prediction, my refusals and approvals on the review page, and my verdicts on the 41 audit
              findings.
              by a test written before the code: the test files above, except
              tests/test_final_recheck_text_compared.py (written after the code, to pin it) and 51db9ed4
              (test and code in one commit); Claude Code wrote them from CONTRACT-FINAL.md.
              by recomputation (run by Claude Code): the held-out re-derivation, the A3 years text from the
              page's own code, the D1 history search, the memory claim counts.
              with Claude's help: all code and tests, the packet drafts, the fresh audit review (a Claude
              session), and a grouping of my audit verdicts suggested by claude.ai.
Cleared by:   CONTRACT-FINAL.md and RUBRIC.md written by Nishant U before the feature code and the sample;
              the held-out labels committed by Nishant U before unsealing (37d9ce5c); decision
              d-2026-12-17-01 approved by Nishant U on the review page and cleared by the gate and the live
              re-check at apply; the final audit by a fresh Claude session, every finding judged by
              Nishant U; tests and code by Claude Code.
Not checked:  (1) the agent has no seniority rule and reads people-manager words only in titles (F6, F8,
                  F9; 7 wrong keeps among the relabelled known cases, EVALUATION-FINAL.md);
              (2) the held-out labels are all "not fit", so the set cannot show missed fits (E1, E2);
              (3) the failure was shown only SIMULATED; no real closure was caught live;
              (4) the approver name is typed, not authenticated;
              (5) no real stranger has run the README; only Claude Code's clean-clone test;
              (6) a default 8-entry, Greenhouse-heavy batch exceeds the re-check budget and is refused (C1);
              (7) PAUSE does not stop approve, the review page or the held-out capture (C5);
              (8) no network capture shows the agent sends only GETs;
              (9) the pay and sponsorship producer bugs are not fixed;
              (10) the review-page records show no opens, so what was read is not recorded.
Not claiming: that any shortlisted job is open today; that any employer sponsors visas; that the agent
              judges which jobs are worth Priya's time; that 20 of 20 on the held-out set estimates a rate
              beyond those 20; that the gate authenticates a person; that I read every posting in full.
Signed or withheld: Signed: Nishant U, 2026-12-18
```

Facts collected earlier, kept for reference. The JS5 sign-off (2026-12-12) is in commit `58329bed`. Facts Claude Code collected that may help, none of
them decided for you:

- Tests: the full suite count is in [packet/evidence.md](packet/evidence.md#final-project-update-2026-12-18).
  Features A–E, the replay fallback, the whitespace fix, `--nothing-gone` and the audit revisions had
  their tests committed before their code (commit list above). Exception: `51db9ed4` (redaction fallout)
  changed a test and code in one commit. Claude Code wrote all of those tests from your CONTRACT-FINAL.md.
  *(Revised 2026-12-18 (final audit F2, Nishant U's verdict: genuine, revise). Before: "Every final-project feature had its tests committed before its code")*
- Checks no longer open from the JS5 list: (1) authorization now runs at propose (B); (5) apply now
  re-reads the boards (A). The Faire address is now redacted in this folder, but not in older branches.
- Still open from the JS5 list: (3) the approver name is typed, not authenticated; (7) no network capture
  shows GET only; (8) the pay and sponsorship producer bugs; (4) the old list hashes at apply; (6) the 57
  r7 postings left unconfirmed by the per-job budget; (9) E7 (faire 8747498002) and E9 (instacart 8372846),
  known false accepts, still eligible, and in the default 8-entry recovery batch the packet offered.
  Updated: (2) 2 of the 8 d-02 postings (faire 8618124002, instacart 7793089) now have a live per-job check
  (200, unchanged, 2026-12-18). *(Revised 2026-12-18 (final audit D2, Nishant U's verdict: genuine, revise): (6), (9) and (2) added.)*
- New: no saved per-job body exists to check the live per-job text against offline; the live per-job text
  was compared with the saved list text for 2 postings on 2026-12-18 and matched (tests
  `tests/test_final_recheck_text_compared.py`); the agent
  has no seniority rule (F6, F8) and reads people-manager words only in titles (F9); the held-out labels
  are all "not fit".

## The driver's seat

What Claude did and what Nishant U did is listed in [SOURCES.md](SOURCES.md). Approving the shortlist and
judging fit stay mine: "Only I know Priya's priorities and what I'd accept as fit; approving is accountability,
and a tool can't be accountable; whether a check is truly independent is a judgment about shared assumptions."
(Nishant U, 2026-12-18)
