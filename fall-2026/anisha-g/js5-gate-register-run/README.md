# Job-Search Agent 5: The Gate, the Register, and the Supervised Run
**Anisha Gaikar · INFO 7375 · `fall-2026/anisha-g/js5-gate-register-run/`**

**GitHub folder:** https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/main/fall-2026/anisha-g/js5-gate-register-run · **The final commit** is the one named in Canvas.

## Who did what
- **I wrote, in these files, before the part each one controls was built or run:**
  - my 20 blind labels (`eval/candidates.md`);
  - `APPROVAL.md`;
  - my expected gate answers (`eval/gate_scenarios.md`), which became the tests' expected values;
  - `REGISTER.md`;
  - `FAILURE_PREDICTION.md`;
  - my review prediction, judgments, Gap Account and prediction-vs-findings (`packet/09-audit-note.md`);
  - after a self-audit: my plan (`packet/04-plan.md`) and premortem (`packet/06-premortem.md`), both written after the runs and labelled so; my review of the recovery (FAILURE_PREDICTION.md §6); my register changes (REGISTER.md §6); what NARROW means;
  - my attempts to fool my own agent (`eval/fool_attempts.md`);
  - the brief (`packet/01-brief.md`) and the decision and transfer reflection (`packet/10-transfer-reflection.md`);
  - `FRICTIONAL.md`, after each sitting;
  - the sign-off below.
- **I ran the key commands myself:**
  - the evaluation;
  - both approvals;
  - the changed-posting check;
  - the draft and final reports with the claim check;
  - the failure trigger and the recovery.
- **Claude Code (Opus 5.5) did the rest:**
  - the code and tests (built from my answers);
  - the live collection;
  - the 7 factual packet documents and the link checker;
  - this README and SOURCES.md.

  Each commit says which part is mine. Details are in SOURCES.md.

## What I started from
- **My JS4 agent** (`../js4-plan-evidence-memory/`): `js4/` copied unchanged; memory v3 (2026-11-30) carried over as the memory this run read.
- **The boards and filter:** the same 5 boards and filter v1.2, and the fictional persona Nadia Okafor.
- **Not used:** the Reallocation Engine and Madison.

## Language and toolchain
- **Python 3.14.7, standard library only** (macOS; `fcntl`, so macOS or Linux). Nothing to install.
- **Claude Code 2.1.333:** the `claude` CLI, used only for the review (`claude -p`).
- `git`, `shasum`.

## Exact commands (inside this folder)
```bash
python3 -m unittest discover -s tests -t .              # 18 tests: 14 for the gate (expected values = my answers), 4 for the claim check
shasum -a 256 -c tests.frozen.sha256                    # test files unchanged since frozen
python3 tools/run_wrong_versions.py                     # 10 deliberate bugs in the gate; each must fail a test

python3 -m js4.run --run dec13 --no-claude              # the live collection (run once, 2026-12-13 ET; see "What ran")
python3 tools/recount_files.py dec13                    # that run's S11 recount, from saved files
python3 -m js5.evaluate --run dec13                     # the agent against my frozen blind labels (no network)
python3 -m js5.approve --run dec13 --approver Anisha    # proposal, live check now, approval, gate decision
python3 -m js5.approve --run dec13 --approver Anisha --only greenhouse:stripe:8194291   # my narrowed proposal
python3 tools/change_one_posting.py                     # what one changed posting does to my approval (copies)
python3 -m js5.report --run dec13 --draft && python3 -m js5.claimcheck   # the draft report, with an orphan claim planted by Claude Code
python3 -m js5.report --run dec13 && python3 -m js5.claimcheck           # the final report: claim-to-evidence graph
python3 tools/trigger_failure.py                        # my controlled failure (constructed, copies only)
python3 tools/recover_failure.py                        # my recovery
python3 tools/check_links.py                            # every packet link opened and checked
claude -p "$(cat review/prompt.txt)" --model opus --output-format json --tools ""   # the review (run once)
python3 tools/fool_agent.py  # three constructed attempts to fool the filter
```
- **Commands that write `state/` or `out/` have already been run.** Running `js5.approve` again appends a new approval with a new time.
- **The live checks are time-sensitive:** my rule trusts one for 2 hours, so a re-run later gives DEFER. That is correct behaviour, not a bug.

## What ran (2026-12-14 IST, which is 2026-12-13 evening ET, from `git log`)
| Commit | IST | What |
|---|---|---|
| `b000b81` | 02:24 | the folder from JS4; **EMPTY** APPROVAL.md |
| `e80bd05` | 02:26 | **live run:** 5/5 boards ok; 1,717 listed, 233 new; 35 gone by HTTP 404; memory v3 → v4. The run's own shortlist (filter v1.2 on the **233 new** postings) was **empty**. The proposal my gate judged is filter v1.2's keeps over **all 1,717 listed** postings: 3 jobs (built by `js5/approve.py`). **The run stopped at its last step (S11)**: see `logs/run_dec13_STOPPED_AT_S11.txt` |
| `6645bcb` | 02:40 | **my 20 blind labels, frozen by sha256** |
| `3d39dec` | 02:48 | **my APPROVAL.md, before any gate code** |
| `2fcbd65` | 02:55 | **my expected answers for 11 gate scenarios** |
| `5a225b4` | 02:56 | tests from my answers (`logs/01`: 13/13 fail, no code yet) |
| `f1421b9` | 02:58 | the gate: 13/13 pass; 9/9 wrong versions caught |
| `2bb5c0c` | 03:00 | **my runs:** evaluation (agent 85%, me 90%, 17/20 agree); approval: **REFUSE** |
| `61a53cb` → `bde292e` | 03:07 | **my answer for #12** (a false alarm my run found), then its test, then the fix: 14/14, 10/10 |
| `8699f18` | 03:11 | **my narrowed approval: APPROVE** |
| `1143cb9` | 03:12 | **my changed-posting check:** location or requirement changed → REFUSE; spaces only → APPROVE |
| `e49f6f5` | 03:22 | **my REGISTER.md and FAILURE_PREDICTION.md, before the trigger** |
| `841a9e5` | 03:24 | report, claim checker, trigger and recovery, built from my prediction |
| `879c109` | 03:25 | **my runs:** the orphan claim (planted by Claude Code with `--draft`) flagged UNSUPPORTED and left out of the final report; failure triggered (1 mismatch, as I predicted); recovery |
| `7054acc` | 03:27 | every JS5 write now goes through the policy; outputs re-checked byte-identical |
| `9e3a4ce` | 03:29 | the S11 stop explained and its recount run on the saved files; the 10-document packet |
| `f81bb31` | 03:31 | **my review prediction, before the review** |
| `4837b53` | 03:33 | the review (`claude -p`, opus, $0.393), saved raw |
| `4f99b64` | 03:38 | **my judgments of the 10 findings and my Gap Account** |
| `f8d421e` → `7cd5a53` | 03:41 | **findings #3 and #4, which I chose to fix:** tests first (4 fail), then the fix: a "live" claim must state its time, and a record older than 2 hours is contradicted. 18/18, 10/10 |
| `d94aea4` | 03:43 | **my re-runs:** final report 12/12 ("live as of 03:11 IST"); failure still caught; recovery 12/12 |
| `02bc359` | 03:48 | **my brief, decision (NARROW), transfer reflection and sign-off** |
| `4110171` | 03:58 | a strict self-audit (by a separate Claude Code agent); Claude Code's fixes: labels, the planted orphan named, SOURCES discloses the steering |
| `9c705fd` → `69ef3ae` | 04:11 | **my answers after the self-audit:** my plan (04) and premortem (06), both written after the runs and labelled so; my review of the recovery; register changes; what NARROW means; prediction vs findings; sign-off |
| `6945522` → `ca8d9bc` | 04:18–04:19 | **I tried to fool my agent:** 3 constructed postings and my predictions, committed before I ran them; 0 of 3 fooled it, and 2 of my predictions were wrong |
| `21f8f3a` → `edbb31a` | 04:23–04:29 | **my last fixes:** honest deletion in the register, my 03:00 approval in "Cleared by", a concrete Gap Account, FRICTIONAL sitting 7 |
| *(final)* | | commit hashes updated after rebasing onto the class repo ([COMMIT_MAP.md](COMMIT_MAP.md) lists old → new); the hash named in Canvas |

## Where each requirement is
| Brief | File |
|---|---|
| The gate: proposal, predicate, fingerprint, refuse/defer/escalate, evaluation set, skip rate, attention budget | [APPROVAL.md](APPROVAL.md), [eval/](eval/), [js5/gate.py](js5/gate.py), [tests/](tests/), [out/eval/result.md](out/eval/result.md), `out/dec13/gate_decision*.json`, [out/dec13/change_one_posting.json](out/dec13/change_one_posting.json) |
| The register | [REGISTER.md](REGISTER.md) |
| The controlled failure | [FAILURE_PREDICTION.md](FAILURE_PREDICTION.md), [tools/trigger_failure.py](tools/trigger_failure.py), [out/failure/](out/failure/), my review of the recovery in [FAILURE_PREDICTION.md](FAILURE_PREDICTION.md) §6 (written 04:11, after a self-audit question) and [FRICTIONAL.md](FRICTIONAL.md) Sitting 3 |
| The claim-to-evidence graph, with the orphan removed | [out/claims/graph.md](out/claims/graph.md), [out/draft/claims_draft/graph.md](out/draft/claims_draft/graph.md) |
| The ten-document packet, links checked | [packet/](packet/), [out/packet_links.md](out/packet_links.md) |
| The audit note and Gap Account | [packet/09-audit-note.md](packet/09-audit-note.md), [review/](review/) |
| The decision and transfer reflection | [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md) |
| Sign-off | below |
| Sources, honest log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |
| Trying to fool my own agent | [eval/fool_attempts.md](eval/fool_attempts.md), [out/fool/result.md](out/fool/result.md) |

## Sign-off: Job-Search Agent 5
*Written by me.*
```text
Sign-off — Job-Search Agent 5

Checked: I checked scenarios 1–11 in tests/test_gate.py, scenario 12 in tests/test_gate_regression.py, and the four claim-check tests in tests/test_claimcheck.py. The final results were 18/18 tests passed and 10/10 wrong versions caught. I also checked the 20 blind labels, changed-posting results, claim-to-evidence graph, controlled failure and recovery. I also reviewed three constructed attempts to fool the agent. None fooled it, and two of my three predictions were wrong.

How: I wrote my job labels, approval rules, expected gate answers and failure prediction before seeing the results. Claude Code wrote the code and tests based on my expected answers. I reviewed the results, compared them with my predictions and checked the saved evidence. I did not write the test code myself. I wrote the expected answers before the test code existed, and Claude Code built the tests based on those answers.

Cleared by: I approved the narrowed Stripe Data Analyst Intern shortlist at 03:11 IST. The gate refused the original three-job shortlist. No escalation was cleared. At 03:00 IST, I first approved the agent's three-job shortlist, but the gate refused it because two jobs were on my must-skip list.

Not checked: Identity verification of the approver, all possible work authorization requirements, personal names in job postings, filter accuracy on a larger evaluation set, and complete enforcement of the privacy rules.

Not claiming: I am not claiming that the agent finds every relevant job, understands every requirement, guarantees eligibility or can make safe application decisions without human review.

Signed or withheld: Signed, Anisha Gaikar, 2026-12-14. My decision is NARROW. I would only use the agent to collect, filter and organize jobs, with human review and approval required.
```

## Privacy and boundaries
- **Persona:** fictional (Nadia Okafor, example.com, 555). No real résumé, contacts, tracker or transcripts are in this folder.
- **Network:** public endpoints only, behind the allow-list in `js4/policy.py`, GET only. The agent never applies, emails, messages or logs in, and nothing it writes is sent anywhere.
- **Not committed** (`.gitignore`): the raw board responses (20 MB) and lock files.
