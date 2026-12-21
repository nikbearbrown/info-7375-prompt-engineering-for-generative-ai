# Final project: a job-search agent with a signed human gate

Siddi Kommuri · INFO 7375 · December 2026. The agent watches three public job boards for a fictional job-seeker,
Jordan Lee (`data/persona_resume.json`, synthetic). It proposes a short list to one person, Siddi, who approves,
refuses, defers, escalates or revokes it with a signature from Siddi's own SSH key. Nothing is released without a
signature that counts for exactly the evidence Siddi saw. The agent never applies, emails, messages or logs in.

**How this changed from the October pitch.** In Siddi's words (D1 in [DECISIONS.md](DECISIONS.md "expects: My original October pitch, Sponsor Triage")):
"My original October pitch, Sponsor Triage, focused on helping F-1 students identify relevant job opportunities based
on sponsorship history, posting availability, and OPT timelines. However, as I progressed through the course, I became
more interested in how an agent makes decisions, handles uncertainty, and earns human trust."

**Status (2026-12-20).** Claude wrote this README during the review fixes (D22–D26). All ten packet documents now
exist ([packet/audit-note.md](packet/audit-note.md "expects: written before the reviewer looked") and the nine
others). Siddi's decision is NARROW ([transfer-reflection.md](packet/transfer-reflection.md "expects: My final decision is NARROW")).
Siddi signed off on the final submission on 2026-12-20 at 20:54 ET: "I am signing off on the final submission"
([D33](DECISIONS.md "expects: ## D33 · 2026-12-20, 20:54 ET"); it had been withheld in D24 and D29). Siddi's own
clean-clone verification is recorded in STRANGER-RUN.md §2, the demo is recorded (below), and a stranger's run is
recorded in [STRANGER-RUN.md](STRANGER-RUN.md "expects: ## 1. The stranger run") §1 with Siddi's account of it. Siddi's
[FRICTIONAL.md](FRICTIONAL.md "expects: Why I changed my mind about the same job") is saved as Siddi wrote it.

## The demo recording

Siddi recorded and narrated the demo on 2026-12-20. The MP4 is not in this folder or on GitHub; it stays on Siddi's
machine, and a copy is shared through the link below.

| | |
|---|---|
| File | `Final_Project_Agent.mp4` |
| SHA-256 | `F3885AE3D304BE1D4275A9DB22ABB1796FF39CC1B6209A27F9A442709DA781E3` |
| Size and length | 458,365,388 bytes; 6:34.8 (394.77 s); H.264 video at 1918×1132, AAC audio |
| Link | <https://drive.google.com/file/d/1UzVwzRHAQR-6U1AUymCCQckCVOnsMIZl/view?usp=sharing> |

Claude computed the hash with PowerShell's `Get-FileHash -Algorithm SHA256` at 15:59:16 ET, and read the length and
streams with `ffprobe`, from the file on Siddi's machine (last written 15:40:58 ET). Claude has not watched the
recording and has not opened the link. Siddi checked that the link works (D32, 2026-12-20 20:40 ET): "I verified the google drive
link its working". To check a downloaded copy:
`Get-FileHash .\Final_Project_Agent.mp4 -Algorithm SHA256` should print the hash above.

The brief asks for five minutes or less; this recording is 6:34. Siddi (D27, 2026-12-20 15:58 ET): "I've already
discussed the duration with my instructor, so I'm keeping the current recording."

## What's in this folder

**The ten-document packet**, in its evidence order, each linking to the next:
[brief](packet/brief.md "expects: # brief") ·
[data-boundary](packet/data-boundary.md "expects: # data-boundary") ·
[action-surface map](packet/action-surface-map.md "expects: # action-surface map") ·
[plan](packet/plan.md "expects: # plan") ·
[gates](packet/gates.md "expects: # gates") ·
[premortem](packet/premortem.md "expects: # premortem") ·
[evidence](packet/evidence.md "expects: # evidence") ·
[artifact](packet/artifact.md "expects: # artifact") ·
[audit-note](packet/audit-note.md "expects: # Audit note") ·
[transfer-reflection](packet/transfer-reflection.md "expects: # transfer-reflection").

**The records**

| File | What it holds |
|---|---|
| [CONTRACT.md](CONTRACT.md "expects: # The contract and its tests (written before implementation)") | the contract from Siddi's D3–D8, written before the implementation, and an inventory of every test |
| [DECISIONS.md](DECISIONS.md "expects: # Siddi's decisions") | Siddi's decisions D1–D28, verbatim, each with its time |
| [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md "expects: # Controlled failure") | the predicted failure, the trigger, the independent check that caught it, and the recovery |
| [STRANGER-RUN.md](STRANGER-RUN.md "expects: # STRANGER-RUN") | the stranger run, Siddi's own clean-clone test, and Claude's pre-release checks, kept apart |
| [SOURCES.md](SOURCES.md "expects: # Sources and AI assistance") | what was used, who wrote what, Claude's part, licences |
| [FRICTIONAL.md](FRICTIONAL.md "expects: Why I changed my mind about the same job") | Siddi's log |

**The code and its evidence**

| Folder | What is in it |
|---|---|
| `js4/` | the watch run (S0–S9), the permission policy, memory and the versioned store |
| `js5/` | the gate: proposal, signing, checks, release, reconsidering deferred postings, earlier decisions, evaluation |
| `check/` | the independent check |
| `tests/` | the contract tests, the JS5 baseline, and the tests added for each fix |
| `tools/` | `review_sheet.py`, which lays a proposal's claims beside their saved sources for review |
| `config/`, `prompts/`, `data/` | budgets, filter, gate and board settings; the judge prompt; the persona and collections |
| `eval/` | the frozen development and held-out sets ([eval/README.md](eval/README.md "expects: # Evaluation sets")) |
| `runs/`, `state/`, `notes/` | each run's evidence; memory and notes with their versions |
| `evidence/` | approvals, the controlled failure, the review, the evaluations, and the implementation log ([ISSUES.md](evidence/implementation/ISSUES.md "expects: # Implementation record")) |
| `inherited/` | JS3–JS5 records the code cites, copied with provenance |
| `reports/` | the generated link and claim reports |

## Where each agentic part lives

| Part the brief asks for | Where |
|---|---|
| A loop that observes, decides, acts, records and stops, with a budget | `js4/run.py` (steps S0–S9, one evidence file per step under `runs/<run>/`); budgets in [config/budgets.json](config/budgets.json "expects: claude_calls_per_run") |
| Tools, with a permission policy enforced in code | board collection `js4/collect.py`, `js4/http.py`; liveness `js4/liveness.py`; Claude `js4/claude_cli.py`; the policy [js4/policy.py](js4/policy.py "expects: ALLOWED_HOSTS") (https GET to three hosts only; reads only inside this folder; history never overwritten or deleted; every refusal logged) |
| Memory or state | `js4/memory.py`, `js4/notes.py`, `js4/store.py` (versioned, append-only history in `state/versions/`, `notes/versions/`) |
| A stop condition that is not "the model said it was done" | the budgets above, and fixed exits in `js4/run.py` (for example S8 stops the run if a planted error is not caught) |
| A human gate bound to what the approver saw | [js5/gate.py](js5/gate.py "expects: FINGERPRINT_FIELDS") (17 signed fields per posting), `js5/signing.py` (`ssh-keygen -Y sign`), `js5/__main__.py` (`sign`, `check`, `release`); the independent check [check/fingerprint_check.py](check/fingerprint_check.py "expects: imports nothing") |

## Language and toolchain

- **Python 3** (tested with Python 3.13.2; a stranger's run also passed with 3.12.10), standard library only. No
  packages to install.
- **OpenSSH `ssh-keygen`** for signed decisions and for the tests that sign with throwaway keys. Tested with
  OpenSSH_9.8p1 (Git for Windows' Git Bash) and OpenSSH_for_Windows_9.5p2 (Windows' built-in, used by PowerShell).
- **Claude Code CLI**, logged in, only for live runs (`python -m js4 run`, `python -m js5 propose`, a live
  `evalset`). The agent calls model `claude-sonnet-5-5` with its tools turned off (`js4/claude_cli.py`). Set
  `CLAUDE_BIN` to the `claude` executable if it is not on `PATH`. The tests and the offline commands below need no
  Claude access.
- **Network**, only for live runs: GET requests to `boards-api.greenhouse.io`, `api.ashbyhq.com` and
  `api.smartrecruiters.com`.
- Run every command from this folder (`fall-2026/siddi-k/final-project/`).

## First run on a clean machine

For someone who did not build this (the brief's stranger run). Run on Windows only: by Claude and Siddi on Windows 11,
and by a stranger on his own Windows computer. An attempt on macOS stopped (STRANGER-RUN.md §1); Linux has not been
tried.

**1. Install, or check you have:**
- **Python 3.13:** `python --version` should print `Python 3.13.x`. On Windows, if it says "Python was not found", that
  is the Microsoft Store stub: install Python from python.org and tick "Add python.exe to PATH". A stranger's run
  passed every step with Python 3.12.10; versions before 3.12 were not tested. On macOS or Linux, type `python3`
  wherever this README says `python`.
- **OpenSSH `ssh-keygen`:** `ssh-keygen -?` should print its usage (it may begin with `unknown option -- ?`). Windows
  10/11 include it; so does Git for Windows. On macOS, type `ssh-keygen '-?'` with the quotes: without them the Mac's
  shell (zsh) answers `no matches found`, as it did in a stranger's attempt. The quoted form has not been tried on a
  Mac.
- **Nothing else** for steps 3–9. Claude Code is needed only for the optional live run in step 10.

**2. Get the folder:**
- **From the submitted zip:** extract `Kommuri_Siddi_INFO7375_FinalProject.zip` and open a terminal in the
  `final-project` folder it contains.
- **Or from GitHub**, once it is pushed: a sparse clone fetches only this folder.

```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git info7375
cd info7375
git sparse-checkout set fall-2026/siddi-k/final-project
cd fall-2026/siddi-k/final-project
```

**3. The tests** (offline, about a minute): `python -m unittest discover -s tests`
Expect `OK` on the last line (`Ran 218 tests` when this README was last updated). With Windows' built-in ssh-keygen
first on PATH, expect `OK (skipped=2)`: those two
tests need Git for Windows' ssh-agent. Some tests print lines such as `APPROVAL COUNTS: approved (test fixture)` or
`released 1 postings -> runs/R/...` along the way. Those come from synthetic proposals in temporary folders and are
expected; nothing is written to your copy's `runs/`.

**4. The supervised run's proposal:** `python -m js5 show 2026-12-20T02-52-00Z`
Expect 15 postings: 1 proposed, 3 refused, 11 deferred, and a RECONSIDERED list.

**5. Does an approval count?** `python -m js5 check 2026-12-20T02-52-00Z`
Expect `NO VALID APPROVAL` and exit code 1. Until 2026-12-21 02:54 UTC (21:54 ET on 12-20) the reason is "no approve
decision for this run": Siddi refused this proposal. After that, the reason is that the proposal expired, 24 hours
after it was built (D4: "Any changes or expiration should invalidate it"). Either way, nothing can be released.

**6. The independent check:** `python check/fingerprint_check.py runs/2026-12-20T02-52-00Z/js5/proposal.json`
Expect `NO APPROVAL names this proposal` and exit code 1.

**7. The gate refusing a release:** `python -m js5 release 2026-12-20T02-52-00Z`
Expect `release refused`. A new line appears in `evidence/refusals.jsonl` in your copy.

**8. The development set, with saved Claude judgments (no live calls):**
`python -m js5 evalset --set dev --replay evidence/evalset/dev-development-20261220T001847Z`
Expect `recall 1.00` and `correct 10/10`. It writes a new folder under `evidence/evalset/` in your copy.

**9. The documents' links and claims:** `python -m js5 links` then `python -m js5 claims`
Expect `0 not OK`, then every claim `SUPPORTED`.

**10. Optional: a live run** (needs Claude Code installed and logged in, and network access). It calls the three job
boards and makes up to 200 Claude calls, which use your Claude Code usage:
- if `claude` is not on PATH, set `CLAUDE_BIN` to the full path of the `claude` executable;
- run `python -m js4 run`, and note the run id it prints;
- then `python -m js5 propose <that run id>`.

You cannot sign: only Siddi's key is in `config/allowed_signers`. A signature from any other key is refused and
logged.

Note what you ran, what you saw, and where you got stuck: Siddi writes that up in STRANGER-RUN.md.

## Commands

Offline (no network, no Claude); these work from a fresh clone:

```bash
python -m unittest discover -s tests -v          # the whole suite; needs ssh-keygen on PATH
python -m js5 show 2026-12-20T02-52-00Z           # the supervised run's proposal and its evidence
python -m js5 check 2026-12-20T02-52-00Z          # does an approval count right now? (exits 1: refused, then expired)
python check/fingerprint_check.py runs/2026-12-20T02-52-00Z/js5/proposal.json    # the independent check
python -m js5 evalset --set dev --replay evidence/evalset/dev-development-20261220T001847Z   # dev set, saved judgments
python -m js5 links                               # opens every local link in the packet and the records
python -m js5 claims                              # checks every claim in evidence/claims.json
```

The tests must be run with discovery (`-s tests`): the contract tests import `tests/contract_helpers.py` as a plain
module, so naming one module by its dotted path fails with "No module named 'contract_helpers'".

Live (network and Claude):

```bash
python -m js4 run                                 # one supervised watch run; prints its run id
python -m js5 propose <run_id>                    # build runs/<run_id>/js5/proposal.json
python -m js5 propose <run_id> --reconsider <earlier_run_id>   # also look again at what the earlier run deferred
```

Replace `<run_id>` with the id the run printed, for example `2026-12-20T02-52-00Z`.

Decisions (Siddi only, in Siddi's own terminal). `sign` takes exactly one of `approve|refuse|defer|escalate|revoke`,
and ssh-keygen asks for the key's passphrase:

```bash
python -m js5 sign <run_id> refuse --key "$HOME/.ssh/info7375_approval_key" --note "why, in your words"
python -m js5 hold <run_id> --note "why"          # an UNSIGNED revoke: holds release until a later signed approval
python -m js5 release <run_id>                    # writes the shortlist only if a signed approval counts now
```

Write the decision word itself: `approve`, not `DECISION` or `<decision>` (ISSUES 16 records a placeholder run as
written). `sign` refuses a key without a passphrase, a key whose protection cannot be established, and an expired
proposal; nothing is signed in those cases.

The held-out set has one purpose, a final run, and it has already been used once (D13). Do not run
`python -m js5 evalset --set heldout --final` again: Siddi decided against another held-out run (D14).

## What ran

All times ET. Commits are on branch `siddi-k/final-project`. The details are in
[evidence/implementation/ISSUES.md](evidence/implementation/ISSUES.md "expects: before any implementation"), [eval/README.md](eval/README.md "expects: Evaluation sets") and
[CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md "expects: Siddi's prediction").

| When | What | Commit |
|---|---|---|
| 12-17 18:41–20:23 | contract tests from Siddi's D3–D8, before any implementation | `ca6a3979`, `f8368cf1`, `45f59457` |
| 12-19 18:24–18:39 | the implementation against those tests | `c2f820a4` … `9e8974cd` |
| 12-19 19:20 | development set with live Claude calls, before tuning | `94fa3070` |
| 12-19 21:19–21:23 | D07 regression test, filter v1.3 fix, dev set rerun (live recall 0.67; replay of saved judgments 1.00) | `4ed99010`, `44212669`, `5b9e71e0` |
| 12-19 21:40–21:41 | implementation record, then the held-out set's single final run (10/10; H10 missed by both judges) | `e0ffdc8a`, `b49bde1c` |
| 12-19 21:57 | supervised run `2026-12-20T02-52-00Z` and its proposal | `318d80e6` |
| 12-19 23:00 | Siddi's signed refusal of that proposal | `ce47fdb4` |
| 12-19 23:11–23:45 | controlled failure: seeded R1, run B, seeded R3, the trigger caught, recovery released only into `evidence/controlled-failure/` | `77887b27` … `c62ff99a` |
| 12-20 00:52 | independent review by a separate Claude session: 14 findings | `673d3534` |
| 12-20 04:10–04:25 | Priority 1 fixes (findings 1, 2, 4, 6, 10a), each test-first; 154 tests pass | `63fa6d6e` … `49546a47` |
| 12-20 06:26–06:53 | Priority 2 fixes (findings 5, 3, 7, 8, 11, and a follow-up to 2), each test-first; 191 tests pass with both ssh-keygen builds | `92919772` … `e8eaf222` |
| 12-20 06:54–07:10 | Priority 3 (findings 9, 13, 12; 10b reproduced; 14 documented) and two privacy follow-ups, each test-first | `8a14ac39` … `505ee22d` |
| 12-20 07:13–07:20 | the ten packet documents, the claim file, and the records the code cites copied into `inherited/` | `0a587a3c`, `16620ba6` |
| 12-20 07:24–07:28 | Siddi's D24; 10b fixed (signing reaches no ssh-agent) and finding 12 corrected to D24's wording, each test-first | `25a4c385` … `4fd9d7af` |
| 12-20 08:11–08:19 | Siddi's D25; README's first-run steps, checked by Claude in a clean extraction of a pre-release zip (evidence 63) | `067d194b` … `b125ec63` |
| 12-20 08:53–08:59 | Siddi's D26; a missing title or location deferred, test-first; 218 tests pass with both ssh-keygen builds; a second clean extraction (evidence 66) | `1c06048e` … `50c946b4` |
| 12-20 09:09–09:11 | README: what `check` prints after the proposals expire; the clone uses the default branch | `8be86473`, `a6286ac0` |
| 12-20 11:18–11:28 | Siddi's own clean-clone verification (STRANGER-RUN.md §2, evidence 67) | `d78f5e66`, `6ec9117e` |
| 12-20 15:58–16:02 | the demo recording named by file, SHA-256 and link (D27) | `2705ca3f` |
| 12-20 17:29–17:32 | a stranger's run of steps 1–9 on Windows with Python 3.12.10, from a zip of `2705ca3f` (times from his output; STRANGER-RUN.md §1, evidence 68) | recorded after the README change it led to |

## What did not run

- The job boards' terms of use were checked on 2026-12-20, after every collection. For SmartRecruiters (Canva),
  compliance could not be established ([SOURCES.md](SOURCES.md "expects: ## The job boards' terms of use and API documentation")).
- No stranger ran step 10, the live run. A stranger ran steps 1–9 on Windows; an attempt on macOS stopped, and the
  quoted `ssh-keygen '-?'` has not been tried on a Mac (STRANGER-RUN.md §1).
- A live `python -m js4 run` has not been run from a fresh clone; only the offline commands were.
- The held-out set has not been run again, by Siddi's decision (D14).
- Every review finding is fixed or documented (10b was fixed after Siddi's D24); see
  [packet/audit-note.md](packet/audit-note.md "expects: How each finding is addressed (D22)").

## Data

- `data/js3-day1/`: JS3's saved collection of 2026-11-26, copied byte for byte with its provenance
  ([data/js3-day1/PROVENANCE.md](data/js3-day1/PROVENANCE.md "expects: Where it came from")). Public postings.
- `data/collections/`: the agent's own collections from public board APIs.
- `eval/`: the frozen development and held-out sets (real postings copied unaltered, and synthetic ones).
- No personal data, credentials or private keys are in this folder. Siddi's private key stays in `~/.ssh/`; only its
  public half is in `config/allowed_signers`.

## Who wrote what

Every judgment is Siddi's, saved verbatim with its time in [DECISIONS.md](DECISIONS.md "expects: D22"). Claude
(Claude Code, `claude-opus-5-5`) wrote the code, the tests and this README under those decisions. Which decisions an
assistant helped draft, in Siddi's words, is in [SOURCES.md](SOURCES.md "expects: Who helped draft Siddi's decisions").
FRICTIONAL.md is Siddi's own, saved unchanged from Siddi's message of 2026-12-20 18:44 ET; its closing paragraph says
how Siddi used ChatGPT and Claude.
