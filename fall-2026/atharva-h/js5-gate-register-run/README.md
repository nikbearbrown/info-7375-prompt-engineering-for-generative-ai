# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

**Status: 2026-12-13.**
- **Built:** the gate code and its tests. `APPROVAL.md` (decided at v1.2 before any code; now v1.4) came first.
- **Done:**
  - the gate evaluation: `runs/2026-12-06T220346Z_eval`, against Atharva's frozen labels (`eval/FINDINGS.md`)
  - the live proposal: `runs/2026-12-06T220746Z_proposal`
  - Atharva's three sittings, which decided all 7 offers. The record is local; the redacted summary is `runs/2026-12-06T224233Z_redacted/decisions.json`.
  - `REGISTER.md` v1.1
- **The controlled failure** (`FAILURE.md`): a forged approval, predicted and committed first, triggered by Atharva on a copy, and caught. Recovery: a revised `status()` fix with regression tests, accepted by Atharva on 2026-12-08.
- **The claim-to-evidence graph** (`CLAIMS.md`): 26 claims, 0 contradicted, one orphan removed by Atharva.
- **The packet** (`packet/`): documents 1–8 assembled; every link checked by `check_packet.py`.
- **Written by Atharva (2026-12-13):** the audit note and Gap Account (packet 9), the decision (narrow) and transfer reflection (packet 10), and the sign-off ([SIGNOFF.md](SIGNOFF.md), signed).

- **Due:** Sunday, December 13, 2026, 11:59 pm ET (Chapters 13–15)
- **Builds on:** JS4 at commit `b9d74894` (`../js4-plan-evidence-memory/`), which builds on JS1–JS3
- **Persona:** Riley Navarro, who is fictional (`../js1-contract-and-watch/persona/resume.json`)
- **Language and toolchain:** Python 3.14 standard library only, on macOS; `unittest`. JS5 makes no Claude calls in code. (`claims_step.py` is copied only because `checks.py` imports its quote matcher.)

## Commands (run from this folder)

| Command | What it does | Network | Who runs it |
|---|---|---|---|
| `python3 -m unittest discover -s tests` | 69 offline tests | none | anyone |
| `python3 eval/build_cases.py` | rebuilds the 22 evaluation cases from JS4's committed raw files | none | done once |
| `python3 evaluate.py` | runs the cases through filter v1.2 and the gate at the replay clock (the saved 2026-11-30 fetch), compared with `eval/labels.md`. `--today` judges them at today's date instead, when every window has expired. **Refuses to run until the labels are frozen.** | none | after Atharva freezes the labels |
| `python3 propose.py` | one fresh collection of the 14 boards, then the fingerprinted proposal in `runs/<UTC>_proposal/` | GET, 3 allow-listed hosts | after Atharva's go-ahead |
| `python3 gate.py review runs/<UTC>_proposal` | one sitting: re-check the boards, show up to 10 items, record Atharva's decisions | GET, same hosts | **Atharva only, in a real terminal** |
| `python3 gate.py revoke runs/<UTC>_proposal KEY` | revoke one approval | none | Atharva only |
| `python3 gate.py status runs/<UTC>_proposal` | which recorded approvals still authorize action; flags log or tracker lines the gate didn't write | none | anyone (read-only) |
| `python3 redact.py runs/<UTC>_proposal` | writes the redacted, publishable decision summary | none | anyone with the local records |
| `python3 crosscheck.py [ROOT]` | the independent check: the decision log against each sitting's record; doesn't import `gate.py` | none | anyone (read-only) |
| `python3 failure.py setup / forge / replay-status / replay-status-fixed / remove-forged` | the controlled failure, on a copy in `failure_workspace/` only (`FAILURE.md`) | none | Atharva |
| `touch state/PAUSED` / `rm state/PAUSED` | pause / resume collection and tracker writes | none | Atharva |

## Files

| File | What it is |
|---|---|
| `APPROVAL.md` | The gate's rules, v1.4. Every rule is Atharva's. |
| `gate.py` | The fingerprint, the offer/refuse/defer rules, the sitting-start check, the sitting, revoke, and status |
| `propose.py` | The collection and the proposal |
| `evaluate.py` | The evaluation harness |
| `eval/` | `build_cases.py`, `cases.json`, `CASES.md`, `full_text/`, and `labels.md` (**Atharva's**, frozen and evaluated; its own status line still says "filled in", and it is left unedited because its SHA-256 is the evidence that the labels haven't changed since the evaluation) |
| `config/boards.json` | JS4's 14 boards, unchanged |
| `config/reference_counts.json` | Postings per board in JS4's last live run, used for the suspect rule on a proposal |
| `config/approver.json` | The accepted typed names. **Personal and local** (`.gitignore`); copy `config/approver.example.json` to create it. |
| `tests/test_gate.py` | The tests |
| `state/approvals.jsonl`, `state/tracker.jsonl` | Written only by an interactive sitting. **Personal and local** (`.gitignore`; REGISTER.md). |
| `REGISTER.md` | The AI-use register |
| `CLAIMS.md`, `check_claims.py` | The claim-to-evidence graph, and the script that recomputes each claim from its record |
| `packet/`, `check_packet.py` | The ten-document packet (Chapter 15), and the script that opens every link and checks its quote |
| `redact.py` | Writes the publishable decision summary to `runs/<UTC>_redacted/` |
| `FAILURE.md`, `crosscheck.py`, `failure.py`, `failure_evidence/` | The controlled failure: prediction, independent check, trigger tooling, and the saved outputs. `failure_workspace/` (the copy) is **local** (`.gitignore`). |
| `state/PAUSED` | Create it (any content) to pause: nothing is collected and nothing enters the tracker until it is deleted |
| `.gitignore` | Keeps the personal gate records, sitting summaries, and `state/PAUSED` out of GitHub |
| Copied from JS4 at `b9d74894` | `adapters.py`, `text.py`, `policy.py`, `filter.py` (v1.2, frozen), `snapshot.py`, `diff.py`, `checks.py`, `claims_step.py`, and `tracing.py`, unchanged. `tools.py` changes only its User-Agent. `loop.py` has **one change** (below). |

## The gate's rules as implemented (gate v1.0)
APPROVAL.md section 4 says *what* the gate refuses and defers. These phrase lists are *how* `gate.py` decides it. Claude wrote them, and they are open to Atharva's review.

**When a sponsorship line counts:** only when it, or the sentence before it, has a visa or work-authorization word. This is JS4 v1.3's rule, extended to the sentence before, so that "…right to work in the United States. Veeva will not provide sponsorship at this time" counts.

**Refuses sponsorship:** a clear negative, such as:
- "do / does / will / can not sponsor"
- "not provide / offer / support … sponsorship"
- "unable to / not able to / cannot … sponsor(ship)"
- "sponsorship is not available / offered / provided"
- "not eligible for … sponsorship"
- "no … sponsorship"
- "without (current or future) … sponsorship"

**Ambiguous, so deferred:**
- "does not anticipate providing sponsorship"
- "may / might … sponsor"
- "case-by-case"
- "limited … sponsor"
- "aren't able to … sponsor … every / all"
- a refusal and an offer in the same posting

**Offers:** "we (do) sponsor visas", "will sponsor", or "sponsorship (is) available". This is labeled "not a promise for Riley", and it doesn't change the gate's output.

**Silence:** "unknown". Silence is never read as "will sponsor".

**Escalation:** a posting that names STEM OPT, OPT, CPT, F-1, TN, E-3, EAD, H-1B transfer, or cap-exempt, without clearly refusing, is deferred with a note to ask a DSO or an immigration attorney.

**Automatic refusals:**
- a suspect board
- absent from a successful response
- a saved 404 fixture
- C1 failing (the id isn't in the raw response)
- C3 failing (a quote isn't in the text)
- the text rules out sponsorship

**Deferrals:**
- no US location established from the location fields
- ambiguous sponsorship wording
- escalation

**What never causes a deferral:** pay that isn't stated is shown as "not stated", and that alone doesn't defer.

**Filter rejects:** a posting filter v1.2 rejects is never offered, because it isn't in the proposal. The gate's own rules still run on it, and are reported as "gate rules alone". This shows what the gate would do without the filter.

## The change to `gate.status()` after the controlled failure
`status()` now calls an approve line authorizing only if a tracker line's hash matches it, and its sitting record agrees on the sitting id, proposal run, proposal fingerprint, and exactly one "approve" (`FAILURE.md` section 5a). This is evidence that the local files are consistent, not proof of who wrote them. Atharva accepted it on 2026-12-08, after one revision. The decision rules and `GATE_VERSION` are unchanged.

## The one change to inherited code
`loop.py` (JS3's loop, as copied into JS4) saved a retry's error response under the same filename as the first attempt's.
- **What went wrong:** a board answering 5xx twice made the no-overwrite rule refuse the second write, and the run stopped. JS4's `collect.py` would have ended a whole run as `error: policy`.
- **How it was found:** a JS5 test on 2026-12-06. It never happened in a JS3 or JS4 live run.
- **The fix:** the retry's error response now gets its own file (`….attempt2.http503.txt`). Test: `Proposal.test_a_board_failing_twice_is_failed_not_a_crash`.

## How the tests were checked
- **The tests themselves:** the table in `FAILURE.md` section 5a shows which tests fail on the gate before and after the fix. `check_claims.py` (claim F4) rebuilds both earlier versions of `gate.py` from the committed diffs and re-runs the tests on each.
- **An earlier claim here was removed as an orphan** (Atharva, 2026-12-10). It said seven deliberate breaks of the gate were each caught. The script that showed this was a scratch file and its output was never saved, so no record supports it (`CLAIMS.md`, T2).
