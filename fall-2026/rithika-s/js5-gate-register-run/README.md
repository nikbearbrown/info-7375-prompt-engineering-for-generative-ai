# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

INFO 7375, Prompt Engineering and Agentic AI (Prof. Nik Bear Brown), Northeastern University, Fall 2026.
Student: Rithika Sankar Rajeswari (GitHub `rithika-sr`, course folder `fall-2026/rithika-s/`).
Persona: **Priya Nair is fictional** (`data/profile.example.yml`). No real resume is in this repo.

## Language, toolchain, setup

- Python, standard library only for everything in JS5. Tests ran on **Python 3.14.10** (macOS arm64). Python 3.11 is
  the course minimum; I did not run the JS5 suite on 3.11 (CLAIMS.md, O2).
- Git; Claude Code CLI 2.1.332 was used for building and for the audit review (not needed to run anything).
- No API key, no third-party package, no network needed to run the tests or any check below.

    git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
    cd info-7375-prompt-engineering-for-generative-ai/fall-2026/rithika-s/js5-gate-register-run

## Exact commands (run from this folder)

    python3 -m unittest discover -s tests                 # full suite: 421 tests (393 inherited + 28 gate)
    PYTHONPATH=. python3 -m unittest tests.test_js5_gate -v   # the 28 gate tests
    PYTHONPATH=. python3 tools/run_eval.py --out-dir /tmp      # evaluation set: filter v1.1, then G1-G4
    PYTHONPATH=. python3 tools/controlled_failure.py           # controlled failure (SIMULATED data)
    python3 tools/check_claims.py                         # claim-to-evidence check (exit 0 = no unsupported claim)
    python3 tools/check_links.py                          # opens every packet link and checks its text
    python3 checks/verify_approval.py --proposal P --approval A --root R   # independent verifier

Approving for real goes through `python3 -m js5.approve --proposal P --approver rithika-s --confirm <first 12 hex
of the fingerprint> --approve ID ... --refuse ID=REASON ...`. No real approval was given in this assignment:
on the real Dec 6 board every kept posting was ESCALATE.

## What ran, and how it is labelled

| Run | Data | Label | Record |
|---|---|---|---|
| Scale AI board fetch | 160 postings, 2026-12-06 | **LIVE** (JS4 run) | `out/raw/20261206T213058Z-live_scaleai.json` |
| OpenAI board fetch | 886 postings, 2026-12-08 | **LIVE** | `out/raw/20261208T161424Z_openai_a1.json` |
| Filter over the Dec 6 board | 7 of 160 kept | real data | `evidence/js5/board-scores-20261206.txt` |
| Evaluation set | 17 real postings | real data; expected outcomes mostly rule-derived (AUDIT finding 3) | `evidence/js5/eval-run-20261213T214544Z.txt` |
| Controlled failure | edited copies of the Dec 6 file | **SIMULATED** | `evidence/js5/controlled-failure/` |
| Audit review | this folder, read-only | Claude Code's judgment, 2026-12-13 | `evidence/js5/audit/` |

## Where each deliverable is

| Brief item | File |
|---|---|
| Gate spec, written before the code | `APPROVAL.md` (sections 1-9; section 10 fixed before code; section 11 gaps from the audit) |
| Gate code and tests | `js5/`, `checks/verify_approval.py`, `tests/test_js5_gate.py` |
| Register | `REGISTER.md` |
| Controlled-failure record | `evidence/js5/controlled-failure/` (PREDICTION, RUN, RUN2, RESULT) |
| Claim-to-evidence graph | `CLAIMS.md`, `claims/claims.json`, `tools/check_claims.py` |
| Ten-document packet | `packet/` (links checked by `tools/check_links.py`) |
| Audit note and Gap Account | `AUDIT.md` |
| Decision and transfer reflection | `DECISION.md` |
| Sign-off | below |
| What Claude did | `SOURCES.md` |
| Honest log | `FRICTIONAL.md` |
| Earlier assignments' versions of README, SOURCES, FRICTIONAL, SIGNOFF | `js4-inherited/`, `js2-inherited/` |

## Sign-off: Job-Search Agent 5

    Checked:
      - Fingerprint binding: T1, T2, test_stale_fingerprint_refuses_and_all_failures_reported; and end to end in
        the controlled failure (gate failed [2, 7]; verifier predicate 2 FAIL; RUN2-20261213T215346Z.txt).
      - Expiry (T3, test_s10_7 at exactly 48 h), approver list (T4), pause (T5, and the verifier with
        config/PAUSE: evidence/js5/pause-check-verifier.txt), revocation (T6).
      - Attention budget and deferral (T7, test_s10_1, test_s10_2), unreviewed approvals (T11), reasons
        required (test_s10_6, test_s10_8), malformed decisions (both test_s10_9 tests).
      - Pre-screen: dead posting (T8), clearance (T9), sponsorship wording (T10, G4 test), location rules
        (G2 test, test_s10_3, test_s10_5); filter-then-pre-screen in the evaluation (test_s10_11).
      - The verifier imports only the standard library (T12).
      - Every claim in my report has a record (tools/check_claims.py, exit 0); every packet link says what it
        claims (tools/check_links.py, 30 of 30, and a negative run that fails).
    How:
      - Tests: written by Claude Code from my APPROVAL.md before any gate code (df17a5b6 before c202585b), and
        shown failing first; I reviewed and committed them. Later tests (items 5-11) were also shown failing
        against the older code (evidence/js5/tests-before-items-8-11.txt, by git stash on 2026-12-13).
      - By recomputation: claim checker, link checker, evaluation run, git ancestry of predictions.
      - By hand: the 7 fit labels (2 changed after checking resume dates), the controlled-failure recovery,
        and each of the 8 audit findings.
      - With Claude's help: Claude (claude.ai) drafted most documents and scripts; Claude Code wrote js5/ and
        the tests; a separate read-only Claude Code run reviewed it all (SOURCES.md).
    Cleared by:
      - APPROVAL.md and every section 10 interpretation: Rithika, by commit, before the matching code.
      - The Dec 6 real proposal: nobody approved anything; all 7 kept postings were ESCALATE (to the candidate).
      - The controlled-failure approvals: written by a script under the name rithika-s on SIMULATED data;
        the recovery was reviewed by Rithika (RESULT.md, with the correction about who wrote its reason).
      - The audit verdicts and the decision: Rithika.
    Not checked:
      - Whether a posting is live when it is approved: there is no live check (AUDIT finding 5).
      - A forged or hand-edited proposal file: the gate trusts its stored pre-screen (finding 1).
      - That an approval really came from me: the approver is an unauthenticated string (finding 2).
      - A rule change voiding an existing approval: the fingerprint does not cover config/gate.json (finding 7).
      - A change to updated_at alone, end to end (finding 8); the JS5 suite on Python 3.11 (O2).
      - The gate on the OpenAI and Databricks boards: only the Scale AI board went through the gate.
    Not claiming:
      - That any posting is a good fit, that an employer is hiring or would sponsor, that a reviewer read
        carefully, or that results for the fictional Priya say anything about a real candidate.
    Signed or withheld: SIGNED, scoped to the Checked list above and nothing more: Rithika Sankar Rajeswari, 2026-12-13

Final commit for this sign-off: see the Canvas submission (the commit that adds this README follows 9df6d07d).
License: MIT for my code in this folder; course materials belong to their authors.
