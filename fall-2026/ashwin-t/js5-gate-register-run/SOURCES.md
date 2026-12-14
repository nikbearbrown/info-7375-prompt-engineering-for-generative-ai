# SOURCES: Job-Search Agent 5

Exact credit for data, code and words in this folder, as recorded in the files and the git history (checked
2026-12-13).

## Data

| Source | What | When observed | Where |
|---|---|---|---|
| Greenhouse Job Board API, list endpoint `https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` | klaviyo and hubspotjobs board lists | live, 2026-12-13 18:56:41 and 19:14:09 UTC | `runs/2026-12-13T18-56-41Z-live/raw/list__*`, `runs/2026-12-13T19-14-09Z-live/raw/list__*` |
| Greenhouse per-job endpoint `https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}` | liveness and absence rechecks; the release recheck | live, 2026-12-13 | `runs/*/raw/job__*`, `runs/2026-12-13T19-14-09Z-live/release-2026-12-13T19-21-31Z/raw/` |
| My JS4 memory (earlier assignment) | the committed memory of the real JS4 live run of 2026-12-06 | 2026-12-06 18:57:28 UTC | `state/` (byte copy, `state/PROVENANCE.md`) |
| My JS4 Dec 6 recheck of klaviyo 7517734003 | one HTTP 404 check, for evaluation item E4 | 2026-12-06 18:57:30 UTC | `eval/inputs/js4-dec6-7517734003.json` (copied with its sha256 and source path) |
| My JS1 klaviyo ids | 156 ids, historical memory | 2026-10-31 | `historical/` (copied from JS4, which copied it from JS1) |
| My JS3 filter v1.1 | the inherited filter, unchanged | approved 2026-11-25 | `config/filter.json`, `FILTER.md` (copied from JS4) |

The persona Supriya Sharma is fictional. No real résumé is used. PLANTED and SIMULATED items are labeled where
they appear (`eval/`, `failure/`, `evidence/`).

## Code

- **Starting point:** my JS4 agent (`../js4-plan-evidence-memory/agent4/` at `f0f08dda`), copied to `agent5/` by
  Claude Code on 2026-12-10 (`8c3f3c5a`). JS4's code was written by Claude Code (see JS4's SOURCES.md), with
  `fetch.py`, `filter.py` and `textnorm.py` carried from JS1–JS3.
- **New in JS5, written by Claude Code** (Claude Opus 5.5, `claude-opus-5-5`) at Ashwin's request, each following
  rules Ashwin wrote first:
  - by a Claude Code subagent: `agent5/gate.py`, `agent5/evalset.py`, `tests/test_gate.py`, `tests/test_eval.py`
    (from APPROVAL.md A1–A7), and the review fixes F1–F8 and F13 (`agent5/evalset2.py`, changes to `gate.py`,
    `checks.py` and tests), following Ashwin's rulings;
  - by Claude Code itself: `agent5/failure.py` (from CONTROLLED-FAILURE.md F1–F5 and the change demo),
    `agent5/claimcheck.py`, `tests/test_failure.py`, `tests/test_claimcheck.py`, the F9 fix, the R5 location
    deferral, `__main__.py` changes, and small fixes (`f1176bef`, `7ef88450`).
- **Ashwin did not write code or tests.** He ran the suite himself on 2026-12-13 at `6fa98d85` (73 tests, OK;
  `evidence/tests-run-by-ashwin-2026-12-13/output.txt`), and he ran the live collections, every `gate show`
  command, the SIMULATED trigger, both live releases, and typed the third approval himself (23:05:41Z).

## Words and judgments

| File or part | Written by |
|---|---|
| `MY-WORDS.md` §1 (day prediction) | Ashwin, verbatim |
| `APPROVAL.md` A1–A6, A7 (G1–G4) | Ashwin, verbatim; G1–G4 answer questions Claude Code asked (question text in brackets) |
| `eval/LABELS.md` labels, `eval/LABELS-P4.md` | Ashwin, blind, verbatim; Claude Code chose the 14 candidates to fit his A5 categories and designed the planted copies P1–P4 |
| `eval/v4/LABELS-v4.md` (the 10 postings and their labels) | Ashwin, verbatim; on 2026-12-13 he stated in chat that he chose the postings and wrote the labels himself ("I chose them myself"). Claude Code generated `eval/v4/CANDIDATES.md` (all 177 postings, without the agent's decisions) and ran v4 after the labels were committed |
| `REGISTER.md` versions 1, 2 and 3 (with its added rows) | Ashwin, verbatim; Claude Code gave him the list of files to classify |
| `CONTROLLED-FAILURE.md` F1–F5 and "My review of the recovery" | Ashwin, verbatim |
| `CONTROLLED-FAILURE.md` "What happened" and its corrections | Claude Code, from the saved records |
| `eval/MY-FINDINGS.md` | Ashwin, verbatim |
| `packet/audit-note.md` §1 predictions, §3 rulings and the F12 correction, the R5 decision, §5 Gap Account | Ashwin, verbatim; Claude Code gave a one-line summary of each finding |
| `packet/transfer-reflection.md` decision and transfer | Ashwin, verbatim |
| Approval statements in `approvals/gate-log.jsonl` | Ashwin. Claude Code ran the first two `approve` commands (19:13:11Z, 19:20:56Z) at his instruction, with his statements unchanged; Ashwin typed the third himself at his own terminal (23:05:41Z), after `gate approve` became interactive-only |
| `FRICTIONAL.md` entries | Ashwin, verbatim; Claude Code added only date lines and evidence pointers |
| `SIGNOFF.md` | Ashwin |
| `README.md`, `SOURCES.md`, `state/PROVENANCE.md`, packet documents 1–8, `packet/README.md`, `packet/LINKS-READ.md` (Claude Code's part), `claims/claims.json`, `review/…/README.md`, the questions Claude Code asked | Claude Code |
| `review/2026-12-13-claude-review/reply.md` | Claude (`claude-opus-5-5`), a fresh headless call with read-only tools, 2026-12-13 19:24:59–19:28:26 UTC; prompt by Claude Code; saved unedited |
| Generated results (`eval/RESULT*.md`, `claims/CHECK.md`, run reports) | the agent's code |

Ashwin stated on 2026-12-13 that every text of his listed above is his own, with no ChatGPT help ("All me"); his
correction to the F12 ruling is quoted in `packet/audit-note.md`. Apart from the tool-assisted verification below
(tool not named here), no Codex was used in JS5.

## Checks and reviews

Who checked what. Ashwin's own checks are listed first; the two reviews are kept apart from them.

| Check | Who | At | Record |
|---|---|---|---|
| Review of the recovery, evaluation findings | Ashwin | `951b9e6c` | `CONTROLLED-FAILURE.md` "My review of the recovery", `eval/MY-FINDINGS.md` |
| Rulings on the 15 Claude review findings | Ashwin | `cfc5249f` | `packet/audit-note.md` §3 |
| Full test suite: 73 tests OK, exit 0 (Python 3.9.6) | Ashwin, in his own terminal | `6fa98d85` | `evidence/tests-run-by-ashwin-2026-12-13/output.txt` |
| Full test suite: 75 tests OK, exit 0 (Python 3.9.6) | Ashwin, in his own terminal | `e351de9f` | `evidence/tests-run-by-ashwin-2026-12-13-final/output.txt` |
| Full test suite: 85 tests OK, exit 0 (Python 3.9.6) | Ashwin, in his own terminal | `907231c5` | `evidence/tests-run-by-ashwin-2026-12-13-final-2/output.txt` |
| Full test suite: 86 tests OK, exit 0 (Python 3.9.6) | Ashwin, in his own terminal | `03cade4e` | `evidence/tests-run-by-ashwin-2026-12-13-final-3/output.txt` |
| Final full test suite: 92 tests OK, exit 0 (Python 3.9.6) | Ashwin, in his own terminal | `b908de36` | `evidence/tests-run-by-ashwin-2026-12-13-final-4/output.txt` |
| Link reads (five targets, opened himself) and sign-off | Ashwin | 2026-12-13, about 17:00 ET | `packet/LINKS-READ.md`, `SIGNOFF.md` |
| Claude review: 15 findings | Claude (`claude-opus-5-5`), headless, read-only tools; started by Claude Code | `11ab4839` | `review/2026-12-13-claude-review/` (saved unedited) |
| Independent tool-assisted verification, read-only | relayed to Claude Code by Ashwin on 2026-12-13; tool not named here | `56f280f9` | `review/2026-12-13-independent-verification/report.md` (the text as relayed) |
| Test runs and the claim check during the build | Claude Code | throughout | commit messages, `claims/CHECK.md` |

The verification at `56f280f9` reported that all 74 tests passed there and asked for ten documentation corrections.
It wrote no code, tests or documents in this folder. Claude Code made the corrections it asked for in `9724594c`
and `6095081e`, and recorded this section; the REGISTER classifications it asked for are Ashwin's to write. The
original evidence, evaluation results, historical test counts and review findings were kept unchanged. Ashwin's
words, 2026-12-13: "I personally take responsibility for the review findings and have accepted the corrections."

## Course material

- The assignment brief: `assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md` in this repository.
- The course AI policy and the policy video linked from the brief.
