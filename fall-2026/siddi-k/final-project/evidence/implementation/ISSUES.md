# Implementation record: changes, failed runs, unexpected issues

Siddi asked (D10, 2026-12-19 18:21 ET): "Please preserve evidence of failed
tests, implementation changes and any unexpected issues encountered along the
way." Claude adds to this file in order and never rewrites earlier entries.
Each step's full test run is saved next to it (`NN-*.txt`). Times are US
Eastern, from the system clock.

## 00 · 18:22 ET · before any implementation

Run `00-before-implementation.txt`, on commit `b010a97e` (the freeze): 55 run,
38 pass, 18 errors. This is the expected starting point.

## 01 · 18:24 ET · permissions (D5, D8)

**Changed:**
- `js4/policy.py`:
  - a refusal log, with one line per refusal, written before the exception
  - history roots that can't be overwritten or deleted
  - `write_new`, `append_line`, `remove`, `replace_file`
  - reads of `private/` and of credential-like names refused
  - `reports/` added as a write root
  - a redirect refusal
- `js4/http.py`: redirects are logged through the policy.
- `js4/store.py`, `js4/notes.py`: the three file moves and deletes go through
  the policy.
- Regenerated reports now go to `reports/` instead of `evidence/`:
  `js5/claims.py`, `js5/links.py`, `tools/review_sheet.py`.

**Run** `01-permissions.txt`:
- The whole suite still shows 55 run and 18 errors, because the D5 file
  imports `js5.reconsider` (not built yet), so it can't load.
- Run alone with that module stubbed, D5 gives 19 run and 18 pass. The one
  error is the recheck test, which needs `reconsider.recheck_liveness`.
- The 37 inherited JS5 tests pass.

**Design choice to note:** if writing the refusal log itself fails (for
example, the disk is full), the action is still refused, but that line is
lost.

## 02 · 18:28 ET · signed approvals (D4, D7 item 1, reading 8)

**Changed:**
- New `js5/signing.py`:
  - `unsigned_record`, `payload` (canonical JSON of the 9 signed fields)
  - `sign` (refuses a key with no passphrase; takes no passphrase argument)
  - `verify` (`ssh-keygen -Y verify` against `allowed_signers`)
- `js5/gate.py`:
  - `content_sha256` added to `FINGERPRINT_FIELDS`.
  - `approval_counts(records, proposal, cfg, ...)` now takes the config. It
    counts only verified signatures, for the same proposal (fingerprint and
    creation time), within 24 h and not dated in the future.
  - A signed revoke is permanent. An unsigned revoke is a hold that only a
    later signed approval releases.
- `tests/test_gate.py` (JS5) converted from typed-name records to real
  signatures. All 18 assertions are unchanged.

**Run** `02-signed-approvals.txt`: 78 run, 4 failures, 19 errors.
- **D4: 24 of 24 pass. `test_gate.py`: 18 of 18 pass.**
- **Expected, not yet fixed:** `tests/test_fingerprint_check.py` (JS5) now
  has 2 failures and 4 errors. Two causes:
  - Its check (`check/fingerprint_check.py`) still recomputes the fingerprint
    without `content_sha256`, so it no longer agrees with the gate.
  - Its gate assertions call the old `approval_counts(records, prop, [names])`
    with typed-name records.
  Both change in step 04, where the check gets its new options.
- D3, D5 and D6 still can't import (`js5.reconsider` missing). The D7
  scoring and freeze tests wait for step 05.

**Unexpected:**
- Running one test module by dotted name (`python -m unittest
  tests.test_contract_d4_signed_approval`) fails with "No module named
  'contract_helpers'". The contract tests import their helper as a plain
  module, so they need test discovery (`-s tests`), which puts `tests/` on
  the import path. This is not a code fault. The README must give the
  discovery command.
- The D4 run takes about 9.5 s, because every verification starts
  `ssh-keygen`.
- My first conversion of `test_gate.py` wrote nothing: my own check
  rejected the new docstring, which mentioned "gate.record". The rerun with a
  narrower check wrote the file.

## 03 · 18:29 ET · reconsidering deferred postings (D3)

**Changed:**
- New `js5/reconsider.py`:
  - `carry_forward` carries every deferred posting into the fresh run, with
    its original reason, a before → after change list, whether the fresh run
    had evidence for it, and whether it was deferred only for the budget.
  - `decide` returns the gate's status for a reconsidered posting.
  - `recheck_liveness` looks again at deferred postings through the existing
    release recheck, using only the three hosts.
- `js5/gate.py`: `build_proposal` calls `reconsider.decide` for carried
  postings.
- `js5/__main__.py`: `show` prints a RECONSIDERED section.

**Run** `03-reconsider.txt`: 113 run, 6 failures, 16 errors.
- **D3: 11 of 11 pass. D5: 19 of 19 pass** (its recheck test can now load).
- **D6:** the four gate tests pass. Two of the three independent-check tests
  fail because the check isn't updated yet (step 04). The relabelled-approval
  test already exits 1, but under the old check that is only because the
  old check finds no approval at all. It counts only once the check verifies
  signatures.
- **`test_fingerprint_check.py` (JS5):** 6 still fail, as recorded in 02.
- **D7:** 13 errors plus 1 setUpClass error. These wait for step 05.

**Unexpected:**
- `reconsider` imports `gate`, and `gate.build_proposal` needs
  `reconsider.decide`. To avoid a circular import, `gate` imports it inside
  the function. `signing` does the same with `gate`.

## 04 · 18:32 ET · independent check (D6)

**Changed:** `check/fingerprint_check.py` was rewritten. It still imports
nothing from js4 or js5. It now:
- adds `content_sha256` to its own copy of the field list
- verifies every approval's signature itself with `ssh-keygen -Y verify`
- takes `--approvals`, `--snapshots` and `--allowed-signers` options
- indexes snapshots by their recomputed fingerprint, not by file name
- when nothing authorizes the proposal, names earlier-run approvals that
  covered its postings, with every changed field ("reuse risk")

`tests/test_fingerprint_check.py` (JS5) was converted to signed records, and
2 of its assertions changed because of D4:
- The false-alarm replay sorts by `signed_at` (formerly `at`).
- The older-records test now expects records written before `seeded`
  existed to be **refused** (they were unsigned), while still reading their
  kind from the snapshot.

**Output** `04-check-output-d6-scenarios.txt` (seeded test data, throwaway
key):
- R1's approval offered for R3: exit 1. It names R1, `stripe:101` and
  `content_sha256` aaaa… → cccc….
- The relabelled approval: exit 1, because its signature doesn't verify.
- A fresh signed approval: exit 0, with the R1 history shown.

**Run** `04-independent-check.txt`:
- D6: 8 of 8 pass. `test_fingerprint_check.py`: 6 of 6 pass.
- What fails now is D7 only (step 05).

**Note:** in scenario 1 the change list shows no liveness change. That is
correct: R1's snapshot had the posting live, and R3 has it live. The deferral
happened in R2, which R1's approval never saw.

## 04a · 18:33 ET · correction: one D5 test failed after step 04, and two contract tests conflicted

**Correction to entry 04.** Entry 04 says "What fails now is D7 only." That
was wrong. The run saved with it (`04-independent-check.txt`) also shows **1
D5 failure**: `test_no_code_can_send_mail_post_forms_or_open_a_browser`,
with "check/fingerprint_check.py imports subprocess". Commit `c558fa1f` went
in with that failure. Claude wrote entry 04 before reading the failure list.

**Cause: a conflict between two contract tests.** Claude wrote both, on
2026-12-17.
- D6 requires the independent check to verify signatures itself with
  ssh-keygen, while importing nothing from js4 or js5. So it can't use
  `js5/signing.py` and must start `ssh-keygen` itself.
- D5's source scan allowed `subprocess` in only three agent files.
- Both can't pass as written.

**Change made:** `check/fingerprint_check.py` was added to D5's
`subprocess` list, with a comment pointing here. The check's only program
call is `ssh-keygen -Y verify` (line 86). This is a change to a test Siddi
approved on 2026-12-19 18:21. **It needs Siddi's confirmation.**

**Considered and not done:** verifying the signature format and ed25519 in
pure standard-library Python, so the check needs no program. That would leave
the D5 test untouched, but it would be new cryptographic code, written in a
hurry, for the check that is supposed to be the trustworthy one.

**Run after the fix:** D5 19 of 19 pass. The next full run is saved with step
05.

## 05 · 18:35 ET · evaluation (D7, D8)

**Changed:**
- `js5/evalset.py` gained:
  - `expected_outcome` and `score`: found, incorrectly rejected, held for a
    person (reported by ID), recall, false-rejection rate, false keeps
  - `parse_labels` and `verify_frozen`
  - `load_set`: refuses held-out except for "final", and logs that refusal;
    each final load is appended to `evidence/evalset/heldout-runs.jsonl` with
    the configuration hashes, flagged if anything changed since the first one
  - `run_set`: rules, then a live Claude judgment (or a labelled replay of
    saved ones), then the set's fixed liveness, then the gate; results are
    created once under `evidence/evalset/`
- JS5's `run()` is kept unchanged.
- `js4/policy.py`: `log_refusal` split out of `_refuse`, so a refusal
  that raises its own exception type can still be logged.

**Run** `05-evaluation.txt`: **120 run, OK.** That is the 37 inherited JS5
tests plus all 83 contract tests, including the checks on Siddi's real frozen
sets.

**Unexpected:** the first D7 run gave 4 errors because `Path` wasn't imported
in the appended code. Fixed with one import line.

**Not run:** `run_set` makes live Claude calls, and nothing in this step
called it. The held-out set has not been loaded for a final run, and
`evidence/evalset/heldout-runs.jsonl` doesn't exist.

## 06–07 · 18:38 ET · command line wired; smoke test in a throwaway copy

**Changed:**
- `js5/__main__.py`:
  - `sign` records a signed decision. ssh-keygen asks for the passphrase,
    and the signature is checked against `config/allowed_signers` before
    anything is recorded.
  - `hold` records an unsigned revoke.
  - `decide` (the typed name) is removed.
  - `check` and `release` verify signatures.
  - `propose --reconsider PREV_RUN` carries deferred postings forward.
  - `evalset --set dev|heldout [--final] [--replay DIR]` replaces JS5's
    command, which is kept as `evalset-js5`.
- `js5/proposal.py`: each candidate carries `content_sha256`, and a
  proposal file is created once and never overwritten.
- `config/gate.json`: approver is now the principal `siddi-kommuri`, plus
  an `allowed_signers` path.
- New `config/allowed_signers`: comments only. No approval can count until
  Siddi adds a public key.

**Smoke test** `06-cli-smoke.txt` (seeded run SMOKE, throwaway keys, a copy
in the scratchpad):
- no decision → exit 1
- hold → recorded
- signed approval after the hold → APPROVAL COUNTS, "which it releases"
- independent check with its default paths → PASSED
- held-out without `--final` → refused

**Two issues it found, both fixed** (`06b-cli-smoke-after-fix.txt`):
1. Signing with a key that has no passphrase was refused, but the refusal
   came out as a raw Python traceback, after a message saying ssh-keygen
   would ask for the passphrase. Now the key is checked first and refused
   with a plain message (exit 1).
2. The held-out refusal was printed by the command line before reaching
   `load_set`, so it never reached the refusal log, against D5's "blocked
   and logged". The command line now goes through `load_set`, and the
   refusal log gets a line (action "load", target "eval/heldout").

**Run** `07-all-wired.txt`: **120 run, OK.**

**Not tested here:** the interactive passphrase prompt of a real `sign`
(Claude cannot type a passphrase), and `release`, which contacts the job
boards to recheck liveness. Both belong in Siddi's supervised run.

**Privacy point for Siddi:** test output saved before 06 contains full
Windows paths in tracebacks, and those paths include this machine's account
name. The files are the three in `evidence/contract-tests/` and `00`–`04`
here. The two smoke-test files had it removed before they were committed.
The earlier files are already committed and are not rewritten. Whether to
redact them before anything is published is Siddi's decision.

## 07b · 18:39 ET · the same suite from PowerShell, with Windows' own OpenSSH

From Git Bash, Python finds Git's `ssh-keygen`. From PowerShell, which is
Siddi's terminal, it finds `C:\Windows\System32\OpenSSH\ssh-keygen.EXE`
(OpenSSH_9.5p2 for Windows), a different program.

**Run** `07b-all-wired-powershell-windows-openssh.txt`: **120 run, OK** with
that one too.

In that file, `<home>` replaces the home folder path. Lines reading
"System.Management.Automation.RemoteException" are blank lines that Windows
PowerShell 5.1 wraps when it captures a program's stderr; they aren't errors.

Also checked: an `allowed_signers` file with Windows (CRLF) line endings
still verifies with Git's ssh-keygen (exit 0), so a CRLF checkout of
`config/allowed_signers` doesn't break verification.

## 08 · 19:18 ET · Siddi confirms the D5 change (D11), limited to signature verification

Siddi (D11, 2026-12-19 19:16 ET): "Yes, I approve allowing the independent
checker to run ssh-keygen directly, strictly for signature verification. I
want the original failure and the reason for this change preserved in the
evidence."

**Kept as they were:**
- the failure: `04-independent-check.txt`, with "check/fingerprint_check.py
  imports subprocess"
- the wrong claim in entry 04, and the correction and reason in entry 04a
- the commit with the failure (`c558fa1f`) and the commit with the change
  (`b7ee49d3`)

**Added, to hold the check to "strictly for signature verification":** a new
D5 test, `test_the_independent_check_starts_only_ssh_keygen_verify`. It
requires exactly one program call in the check, whose command is
`ssh-keygen -Y verify`, never `sign`. Contract tests: 83 → 84. D5: 20 of
20 pass.

## 09 · 19:20 ET · development-set evaluation (live), before any tuning

Siddi approved it in D11: "Yes, proceed with all 10 live Claude calls."

**Command:** `python -m js5 evalset --set dev`, with `CLAUDE_BIN` set to
the `claude.exe` that comes with the Claude desktop app. That is Claude Code
2.1.353, logged in through claude.ai, according to `claude auth status`.
`claude` is not on this machine's PATH, so JS5's README note "Set
`CLAUDE_BIN`" applies.

**Run:** 19:18:47–19:19:18 ET. 10 live calls, each `subtype: success`,
`is_error: false`, model `claude-sonnet-5-5`, 1.6–2.8 s each, each with its
own session. Saved unaltered as
`evidence/evalset/dev-development-20261220T001847Z/` (`results.json` and
`claude/judge-D01…D10.json`). Neither the path nor the account name appears
in them.

**Score:**
- 3 suitable and live postings: found 2 (D03, D06), incorrectly rejected 0,
  held for a person 1 (D07)
- recall 0.67, false-rejection rate 0.00, false keeps 0
- outcome matches the expected outcome on 9 of 10

**Not done:** no tuning change, and the held-out set wasn't loaded. Any change
is Siddi's decision.

## 10 · 21:07–21:14 ET · history cleanup (D12)

Siddi approved the proposal in D12. Claude made a private bundle backup
(verified), then rewrote the branch with `git filter-branch --index-filter`.
The 8 saved test-output files that contained this computer's account name
now read `<USER>` instead. 210 replacements.

**Checks:** 25 commits in the same order, with identical messages, authors,
committers and dates. Only those 8 files differ, each exactly the old
version with the name replaced. 0 occurrences left. `eval/FROZEN.json`
hashes all match. Full suite: 121 tests, OK
(`10-after-history-cleanup.txt`).

The record, with the old → new hash table, is `evidence/HISTORY-SANITIZED.md`.
Hashes quoted above this entry are old hashes. They are left as written;
the table translates them. From this entry on, hashes are new ones.

## 11 · 21:20–21:30 ET · D07: root cause of the location reject, and a failing regression test

Siddi asked in D12 why G4_location rejected D07 ("Boston, MA (hybrid, three
days a week in the office)") and whether the hybrid note affected it.

**Root cause:** yes, the note caused it. G4 (`js4/location.py`
`part_place`) recognises a place as US by:
- a US word
- a place name in `us_place_names`
- a two-letter state code that is the **last** thing in the location
  (`TRAILING_CODE_RE`, `,\s*([a-z]{2})\s*$`)
- a full state name

Boston is not in `us_place_names`, so "Boston, MA" passes only through the
state code. In D07 the code is followed by "(hybrid, ...)", so it isn't
last, and a place the gate does not recognise is `not_us`. Run directly:
`"Boston, MA"` → us; `"Boston, MA (hybrid)"`, `"Boston, MA - Hybrid"`,
`"Austin, TX (on-site)"` → not_us. `"Seattle, WA (hybrid)"` passes only
because Seattle is in the list.

G4 asks only whether a posting is in the US. Jordan's preferred cities are not
part of the rules filter. Claude's judgment uses them; its D07 justification
says "Boston is a preferred city".

**Regression test, before any fix:** `tests/test_location_gate.py`.
- Nine US locations whose state code is followed by a note or a ZIP code,
  D07's among them. None of their cities is in `us_place_names`.
- Guards: a note never makes a non-US place US (Toronto, ON; London with ", in
  office"); the old cases keep their result; the fix adds no place names.
- Run against the filter the agent runs (still v1.2): the 9 cases fail and
  every guard passes. Saved as `11-d07-regression-test-before-fix.txt`.

To make that possible, the filter version the agent runs is now named in one
place (`js4/filter.py` `CONFIG`; commit `7448c3d4`, no behaviour change,
121 tests pass).

## 12 · 21:20–21:25 ET · D07 fix: filter v1.3

**Correction to entry 11:** its heading time is wrong. The investigation ran
21:15–21:19 ET, and the test was committed at 21:19:29 ET (`4ed99010`).

**Change:** `config/filter.v1.3.json` is v1.2 plus one change, behind
`"location_code_before_note": true`:
- G4 also reads a state code that ends the place but is followed by a note:
  an opening bracket, a spaced dash or middle dot, or a ZIP code
  (`js4/location.py` `NOTE_RE`, `place_before_note`).
- No place names were added; a test checks that the rest of the config
  equals v1.2.
- v1.2 is unchanged and still rejects all 9 cases, so the evaluation run
  before the fix can be redone.
- `js4/filter.py` `CONFIG` now names v1.3, so the supervised run, the
  proposal and the evaluation all use it.

**Checks** (`12-d07-fix-filter-v1.3.txt`):
- Regression test: 5 of 5 pass, including all 9 cases.
- Full suite: 126 tests, OK (121 + 5).
- G4 under v1.2 and v1.3 on all 1,888 collected postings in
  `data/collections/`: no result changed. The real postings collected so
  far never write a note after the state code. The change matters for that
  format, which D07 (synthetic) uses, and leaves the collected data alone.

**Not looked at:** the held-out set. The fix was designed from D07's format
and the general "City, ST (note)" pattern.

**Known limitation, not changed:** a two-letter code that is a US state code
but is also used elsewhere still reads as US ("Munich, DE" is Delaware). v1.2
already did this when the code ends the location; v1.3 also does it when a
note follows.

## 13 · 21:22–21:23 ET · development set rerun after the fix: Claude's D07 verdict changed

**Correction to entry 12:** its heading time is wrong too. The fix was
written 21:19–21:21 ET and committed at 21:21:27 ET (`44212669`).

**Live rerun** (Siddi in D12: "After fixing the location issue, rerun the
development evaluation"), 21:22:21–21:22:52 ET, 10 live calls, each
`success`, model `claude-sonnet-5-5`. Saved as
`evidence/evalset/dev-development-20261220T022221Z/`.
- The rules filter now keeps D07, so the fix works in the run.
- **Unexpected:** Claude's judgment of D07 changed from `relevant` (19:18
  run) to `not_relevant`. Same model, judge prompt, persona and posting. Its
  new justification: "Title is Data Analyst, which matches none of the
  target_title_keywords (ML, data engineer, data scientist, AI) ... the role
  mismatch dominates." The persona's `target_title_keywords` do not contain
  "analyst"; Siddi labelled D07 keep.
- D07 is still deferred, now for the opposite disagreement (rules keep,
  Claude not relevant). The score is the same as before: found 2, held 1,
  recall 0.67.
- The other 9 Claude verdicts are the same as in the 19:18 run.

**Replay**, 21:23 ET: the same command with
`--replay evidence/evalset/dev-development-20261220T001847Z`, no live calls.
It reuses the 19:18 run's saved Claude answers, so only the rules filter
differs from that run. Saved as `dev-development-20261220T022315Z-replay/`,
labelled replay. D07 is proposed: found 3, held 0, recall 1.00, 10 of 10.

**What this shows:**
- The fix removes the rules filter's wrong reject.
- One Claude judgment per posting can change between runs on a borderline
  posting; D07 is one.
- No change was made because of it. Console output:
  `13-dev-rerun-after-fix-console.txt`. Held-out set not loaded.

## 14 · 21:40 ET · held-out evaluation, the single final run (D13)

Siddi approved it in D13: "Run the held-out evaluation once and preserve all
raw results, including failures and disagreements."

**Before the run:**
- `evidence/evalset/heldout-implementation-record-20261219T214004.json`,
  recorded at 21:40:04 ET at commit `2b41bfe1` with no uncommitted changes.
- It holds the git blob id and SHA-256 of 41 Python files, 12 configuration
  files and 8 evaluation-set files.
- It also holds the judge model (`claude-sonnet-5-5`), Claude Code 2.1.353,
  filter v1.3, and the frozen check (all 6 files match).
- It was committed alone as `e0ffdc8a`.
- `evidence/evalset/heldout-runs.jsonl` didn't exist: the held-out set had
  never been loaded.

**Run:**
- `python -m js5 evalset --set heldout --final`, 21:40:21–21:40:54 ET,
  exit 0.
- 10 live calls, each `success`, model `claude-sonnet-5-5`.
- Logged as final run #1 with `agent_changed_since_first_final_run: false`.
- Saved unaltered: `evidence/evalset/heldout-final-20261220T024022Z/`
  (`results.json`, `claude/judge-H01…H10.json`) and the log line.

**After the run:** every recorded file was re-hashed and is unchanged.
Console and check: `14-heldout-final-run-console.txt`.

**Score:**
- 2 suitable live postings: found 2 (H01, H03), incorrectly rejected 0, held
  for a person 0.
- Recall 1.00, false-rejection rate 0.00, false keeps 0.
- 10 of 10 outcomes as expected.
- Deferred: H06, because its liveness is unknown. Both judges said it fits.

**Disagreements:**
- The two judges agreed on all 10 postings.
- They disagreed with Siddi's label on H10 ("Junior Data Analyst", label
  keep):
  - The rules filter rejected it as `below_threshold`.
  - Claude said not relevant: "matches none of the target title keywords
    (ML, data engineer, data scientist, AI)".
  - This is unresolved limitation 1 in `eval/README.md` (no "analyst" for
    either judge).
  - The outcome, refuse, was right only because H10's liveness fixture is
    `gone`. Had it been live, both judges would have agreed on reject, the
    gate would have refused it, and it would have counted as an incorrect
    rejection.

**Not done:** no change of any kind based on these results.

## 15 · 21:52–21:54 ET · supervised run and its proposal (D14)

Siddi in D14: "Let's proceed with the supervised run. I want to review the
shortlisted, deferred, refused and reconsidered postings, along with the
evidence behind each decision, before signing anything."

**Run:** `python -m js4 run`, run `2026-12-20T02-52-00Z`,
21:51:59–21:53:39 ET, exit 0.
- Only the three approved boards were contacted, using 42 requests.
- 70 new postings; 2 kept by the rules filter (v1.3); 0 judged relevant by
  Claude; 72 Claude calls.
- Memory is now version 4.

**Before proposing:** JS5's supervised-run proposal was copied unaltered
(blob `c2583fd2`, from JS5 as pushed, `b227f46b`) into
`runs/2026-12-13T11-29-30Z/js5/proposal.json`, with `COPIED-FROM-JS5.txt`.
It is the agent's previous proposal, with 9 deferred postings.

**Proposal:** `python -m js5 propose 2026-12-20T02-52-00Z --reconsider
2026-12-13T11-29-30Z`, finished 21:54:34 ET.
- 11 fresh Claude calls for remembered postings.
- 15 evaluated: propose 1 (`stripe:8379544`), refuse 3 (all gone, HTTP 404),
  defer 11 (2 new and 9 reconsidered).
- Fingerprint `7174258a…`, expires 2026-12-21T02:54:34Z.
- `python -m js5 check` printed "NO VALID APPROVAL" and exited 1.
- Review sheet for Siddi: `evidence/supervised-run/2026-12-20T02-52-00Z-review.md`.
- Console: `15-supervised-run-console.txt`.

**Unexpected behaviour, recorded and not changed** (no decision was affected;
all 9 reconsidered postings stayed deferred for their real reasons):

1. **A false "change" in reconsideration.** For the 7 reconsidered postings
   with fresh evidence, the agent lists `content_sha256: None -> <hash>` as
   what changed.
   - JS5's proposal never recorded that hash, because it was added in the
     final project (reading 3).
   - The 12-13 texts, recomputed from `data/collections/2026-12-13T11-29-30Z`,
     are byte-identical to today's for all 7. Nothing in their text changed.
   - `reconsider.carry_forward` treats a field missing from the old record
     as a change. This would also make reading 6 ("no new evidence → stays
     deferred") fail for a JS5 posting the fresh judges both accepted.
2. **"Not found in the fresh run" is misleading.** The other 2 reconsidered
   postings (`stripe:8464634`, `notion:a44f0b68…`) are on today's list, with
   the same text as on 12-13.
   - The fresh run evaluates only new postings and day-1 postings, so it
     produced no evidence for them.
   - They stay deferred with their 12-13 evidence, which D3 allows ("If the
     uncertainty remains, keep them deferred"). The message wording is
     wrong, though.
3. **A dependency outside the project folder.** The day-1 collection the run
   reads is `fall-2026/siddi-k/js3-filter-tool-score/data/collections/2026-11-26T02-59-56Z`
   (`js4/memory.py` `DAY1_DIR`). A fresh clone of the repository has it; a
   copy of the final-project folder alone would not.

## 16 · 22:23–22:32 ET · usability: a placeholder run as written; review of the proposed posting (D15)

**Usability issue** (Siddi, D15: "The command I ran with the DECISION
placeholder should also be recorded as a usability issue. The refusal worked
correctly, but the instructions could be clearer for someone running the
project for the first time."):
- Claude gave the sign command with `DECISION` and `"YOUR REASON"` in a
  runnable code block.
- Siddi ran it as written (Terminal, about 22:2x ET). argparse refused it:
  exit 2, "argument decision: invalid choice: 'DECISION' (choose from
  approve, refuse, defer, escalate, revoke)".
- Checked at 22:23:42 ET: nothing was recorded (no `evidence/approvals/`;
  working tree clean).
- **To change in the docs, not the code:** the README and STRANGER-RUN must
  show the allowed values and mark what to replace. Siddi gets the exact
  filled-in command once they decide (D15).

**Review of `stripe:8379544`**, the one proposed posting, written up in
`evidence/supervised-run/stripe-8379544-detail.md`:
- Rules score 4, exactly the keep line, with 0 for the title.
- Of the 8 minimum requirements, the profile shows 1 fully (Scala/Python
  and SQL) and part of 1 (2 years with SQL, role type not stated). It doesn't
  state the other 6.
- None of the responsibilities involves ML or data science.
- **Claude's justification says "Remote-friendly"; the posting says neither
  remote nor hybrid.** Its location field is "US" with `remote` empty. The
  2026-12-13 answer said the same.
- JS5 proposed and released the same posting on 2026-12-13. Its text is
  unchanged since then.

**Recorded in `packet/audit-note.md`:** the three supervised-run findings
(entry 15), the remote claim and this usability issue.

**Not modified:** the proposal. `runs/2026-12-20T02-52-00Z/js5/proposal.json`
SHA-256 `fd8be6a0a9ce908fe586b64b6f10e4a8df9bf7cdf1dd70ff888457ea59f4ddb7`,
as at the start of this entry.

## 17 · 22:53–22:54 ET · first real signature refused: the approval key has no passphrase

**What happened:** Siddi ran the filled-in command
`python -m js5 sign 2026-12-20T02-52-00Z refuse --key "$HOME\.ssh\info7375_approval_key" --note "..."`
in PowerShell (screenshot, Terminal tab 7, exit 1). The agent answered:
"refused: C:\Users\<USER>\.ssh\info7375_approval_key has no passphrase;
approvals must be signed with a passphrase-protected key". Nothing was
recorded: there is still no `evidence/approvals/`.

**Is the check right?** Claude didn't open Siddi's private key. To test the
check itself, it made two throwaway keys in its scratchpad with Windows'
`C:\Windows\System32\OpenSSH\ssh-keygen.exe` (the one PowerShell uses),
one with a passphrase and one without. `signing.key_is_encrypted` returned
True and False, as it should. The keys were deleted. The D4 contract test
checks the same with both ssh-keygen versions on this machine.

**Most likely cause:** the key was saved with an empty passphrase at 18:51
(LOG 12). ssh-keygen asks twice whether or not anything is typed, so the
screenshot then couldn't show it. Claude's comment in
`config/allowed_signers` already avoided claiming a passphrase (LOG 12).

**Safeguard:** it worked as D4 requires ("a passphrase-protected private key
that only I control").

**Fix, on Siddi's side only:** add a passphrase to the same key with
`ssh-keygen -p`. The public key and its fingerprint don't change, so
`config/allowed_signers` stays right. The proposal is unchanged.

## 18 · 22:55–22:58 ET · still refused after `ssh-keygen -p`: an empty passphrase looks like success

From Siddi's screenshots of the app's Terminal panel (tab 7), in order:
1. The sign command, run twice before the passphrase step. Both refused:
   "has no passphrase".
2. `ssh-keygen -p -f "$HOME\.ssh\info7375_approval_key"` printed "Key has
   comment 'siddi-kommuri approvals'", then "Enter new passphrase (empty for
   no passphrase):" and "Enter same passphrase again:", then "Your
   identification has been saved with the new passphrase." It didn't ask for
   an old passphrase, which confirms the key had none.
3. The sign command again: refused, "has no passphrase".

**Checked (Claude, throwaway key, Windows ssh-keygen):** `ssh-keygen -p` with
an empty new passphrase prints the same "saved with the new passphrase", and
the key still has none (`key_is_encrypted` → False). The message doesn't
show whether a passphrase was set.

**So:** the key still has no passphrase. Either nothing was typed at the
hidden prompts, or the keystrokes didn't reach ssh-keygen in the app's
embedded terminal. Claude can't tell which: it doesn't read keystrokes or the
key. This is the second time the passphrase came out empty (creation at
18:51, `-p` at about 22:57).

**Next, on Siddi's side:** repeat both steps in a standalone Windows
PowerShell window, outside the app. That separates the terminal from the
typing.

Still nothing recorded (no `evidence/approvals/`), and the proposal is
unchanged.

## 19 · 22:59–23:01 ET · the first real signature: Siddi's signed refusal

**In a standalone Windows PowerShell window**, outside the app (Siddi's
screenshot):
- `ssh-keygen -p` again asked only for a *new* passphrase, so the key still
  had none, as ISSUES 18 concluded.
- Then `sign ... refuse` asked "Enter passphrase:" and printed "recorded:
  signed refuse by siddi-kommuri (good signature by siddi-kommuri)".
- In the app's embedded terminal, the same two steps had left the passphrase
  empty. In the standalone window they worked. Claude can't tell whether the
  embedded terminal or the typing was the difference: it never sees keystrokes.

**Record:** `evidence/approvals/approvals.jsonl`, one line.
- decision `refuse`, run `2026-12-20T02-52-00Z`, fingerprint `7174258a…`,
  `seeded: false`, signed 2026-12-20T03:59:31Z (22:59:31 ET), approver
  `siddi-kommuri`.
- The note is Siddi's D16 paragraphs 2–4, word for word.
- The decided evidence is saved beside it as
  `evidence/approvals/7174258a….json`, equal to the proposal.
- No path or account name is in either file.

**After it** (run by Claude, `16-signed-refusal.txt`, paths redacted):
- `python -m js5 check` → "NO VALID APPROVAL: no approve decision for this
  run", exit 1.
- `python -m js5 release` → "release refused: the shortlist is not released
  without a counting approval", exit 1. Nothing was written.
- `python check/fingerprint_check.py runs/2026-12-20T02-52-00Z/js5/proposal.json`
  → recomputed fingerprint equals the stored one; "NO APPROVAL names this
  proposal ... nothing authorizes it", exit 1.

**Observed, not changed:**
- The checker considers `approve` records only, by design: it answers what
  authorizes a proposal. Its output doesn't mention that a signed refusal
  names this proposal.
- Its console output prints absolute paths, which contain the account name.
  They are redacted in the saved copy.
- The terminal output printed by ssh-keygen shows the Windows short path. It
  appears only on Siddi's screen and is redacted in the transcription.

## 20 · 23:05–23:15 ET · seeded evidence kept separate (D17), test first

Siddi, D17: "Keep all seeded evidence separate from the real proposals and
approval records. ... No seeded approval should authorize a real release."

**The conflict:** the code didn't do that. `sign` and `hold` appended every
record, seeded or real, to `evidence/approvals/approvals.jsonl`, and
`release` wrote into `runs/<run>/js5/`. Seeded records were only *marked*
(`seeded: true`). The gate already refused to let a seeded approval
authorize a real proposal (D4 tests), but the records shared one log.

**Test first:** `tests/test_seeded_separation.py` (4 tests). On the code as it
was, 3 failed, including "a seeded record reached the real approval log", and
the real-register test passed. Saved as
`17-seeded-separation-test-before-change.txt`; commit `794c9764`.

**Change** (`js5/__main__.py`):
- A proposal with a `_seeded_change` label records into
  `evidence/controlled-failure/approvals/` (log and snapshots).
- Its release recheck and released files go to
  `evidence/controlled-failure/<run>/`.
- The gate reads only the register of the proposal's kind.
- The independent checker is unchanged; it is pointed at a register with
  `--approvals` and `--snapshots`.

**After** (`18-seeded-separation-after.txt`): 4 of 4 pass; full suite 130
tests OK (126 + 4). `python -m js5 check 2026-12-20T02-52-00Z` still reads the
real log: "no approve decision for this run", exit 1.

**Effect on the held-out record:** `js5/__main__.py` now differs from the hash
in `heldout-implementation-record-20261219T214004.json`. The held-out run
happened before this change and used `evalset.py`, not this file's gate
commands.

## 21 · 23:10 ET · controlled failure, R1 built (seeded)

**Correction to entry 20:** its heading time is wrong. The change was
committed at 23:10:02 ET (`5c39db8c`), so the heading should read
23:05–23:10.

**R1:** `evidence/controlled-failure/R1-proposal.json`, the gate's rebuild of
a labelled copy of the real proposal.
- Reduced to `stripe:8144196` (AI Engineer, Chicago), Siddi's choice in D17.
- Claude's verdict is seeded `relevant`; the real verdict was `not_relevant`.
  Every other field is the real run's evidence.
- The gate proposed the posting. Fingerprint `be2f44fe…`, created
  04:10:23Z, seeded (`_seeded_change` kept by rebuild).
- `check --proposal` on it: "NO VALID APPROVAL: no approval record names
  this run", exit 1. It read the empty seeded register, not Siddi's real
  refusal.
- The real approval log still has 1 line.

**Inherited display issue:** the item still carries its `reconsidered` record
from the real run, so the rebuild repeats the false `content_sha256: None ->`
change (entry 15, finding 1).

## 22 · 23:33–23:35 ET · controlled failure, R1 signed by Siddi and checked

**Signature:** Siddi signed `approve` for the seeded R1 in the app's Terminal
panel at 04:33:12Z (23:33:12 ET): "recorded: signed approve by siddi-kommuri
(good signature by siddi-kommuri)". The note is D18 paragraphs 1–3. This time
the passphrase prompt worked in the app's terminal, so ISSUES 18's
empty-passphrase result is not explained by the terminal alone.

**Where it went:** `evidence/controlled-failure/approvals/approvals.jsonl`
(approve, seeded true, fingerprint `be2f44fe…`, proposal created 04:10:23Z),
plus the snapshot `be2f44fe….json`. The real log still holds only Siddi's
signed refusal.

**Counts only for R1** (`evidence/controlled-failure/2-R1-signed-verification.txt`):

| Check | Result |
|---|---|
| `check --proposal R1-proposal.json` | APPROVAL COUNTS, exit 0 |
| `check` on the real proposal | NO VALID APPROVAL, exit 1 |
| checker on R1, seeded register | CHECK PASSED, seeded approval, good signature, exit 0 |
| checker on the real proposal, seeded register | NO APPROVAL names this proposal, exit 1 |
| checker on the real proposal, real register | NO APPROVAL names this proposal, exit 1 |

## 23 · 23:34–23:38 ET · controlled failure: run B, R3, the trigger

Details and the full table are in `CONTROLLED-FAILURE.md` §4. Summary:

**Run B** `2026-12-20T04-34-57Z` (real): 0 new postings. Its proposal (11
Claude calls) keeps the AI Engineer posting deferred.

**R3:** one line of the posting's text was seeded ("4+ years" → "2+ years").
- **Unexpected:** a live Claude judgment of the changed text still says
  not_relevant. It now cites Chicago and the role instead of the years.
- R3 was built as judged (R3a: deferred) and with the verdict seeded
  relevant as in R1 (R3b: proposed).

**Trigger:** R1's approval offered for R3a and R3b.
- The gate refused both (check and release, exit 1).
- The checker on R3b printed "CAUGHT: reuse risk", naming the posting, R1's
  approval and the changed `content_sha256` and `liveness_checked_at`.
- A relabelled copy of R1's approval failed signature verification in the
  checker.
- The real register and real proposals were not touched.

**Limits seen:** the checker names the changed field, not the changed words.
It also lists a new check time as a change.

## 24 · 23:44–23:46 ET · controlled failure, recovery: fresh approval of R3b

Siddi signed `approve` for the seeded R3b at 23:44:10 ET (D19) and reported
"It's recorded".
- **Counts only for R3b:** gate COUNTS for R3b; NO VALID for R3a, for run
  B's real proposal and for run A's real proposal.
- **Checker:** CHECK PASSED on R3b, good signature. It refuses run B's real
  proposal with either register.
- **Release:** the real liveness recheck found the posting live, and the
  release wrote 1 posting only into
  `evidence/controlled-failure/2026-12-20T04-34-57Z/`. Nothing new under
  `runs/`.
- **Siddi's real refusal:** identical to commit `ce47fdb4`; its signature
  still verifies.

**Observed, not changed:**
- The released file has no top-level seeded label; it is identifiable as
  seeded by its folder and the item's "SEEDED" `claude_source`.
- During the trigger, the gate's refusal didn't name the earlier approval;
  only the checker did.

Evidence: `evidence/controlled-failure/5-recovery-console.txt`,
`CONTROLLED-FAILURE.md` §4–5.

## 25 · 00:44–00:55 ET · independent review (D20)

Siddi saved the predictions first (D20, `00f9db1d`). The review then ran in a
separate Claude Code process (`claude-opus-5-5`; Glob, Grep and Read only; no
settings or MCP) on an export of `c62ff99a`, the commit before the
predictions, with `packet/audit-note.md` removed. It ran 00:44:45–00:51:44
ET: 72 tool calls, all inside the export.

**Result:** 14 findings, in `evidence/audit/reviewer-findings.md` (verbatim),
with the brief and the tool log beside it.

**Privacy, while saving:** the reviewer's own search patterns contained this
computer's account name (calls 34 and 40), most likely read from its
working-folder path. These are redacted to `<USER>` in the saved tool log. The
findings and the brief contain no occurrence.

**Not done:** no fixes. Siddi judges each finding as genuine or a false
positive first.

## 26 · 03:59 ET · Siddi's judgment of the 14 review findings (D21)

12 genuine, 1 partially genuine (10), 1 false positive (14: "regarding
personal data exposure"). Recorded verbatim in `DECISIONS.md` D21 and
`packet/audit-note.md` §3.

Finding 10 is split as Siddi asked:
- **10a, confirmed:** `key_is_encrypted` treats any ssh-keygen failure as
  "has a passphrase".
- **10b, unverified:** the ssh-agent route.

**Not done:** no fix yet. How each finding is addressed is Siddi's decision,
asked next.

## 27 · 04:09–04:12 ET · review finding 1 fixed: release compares the posting text

D22: "compare the current posting's text hash against the approved hash before
release. If they differ or the comparison cannot be completed, block the
release and require a fresh proposal and approval."

**Test first:** `tests/test_review_f1_release_text.py`. 4 of 5 failed before
the fix (`19-f1-release-text-test-before-fix.txt`, commit `63fa6d6e`),
including "a posting whose text changed since approval was released" (exit 0).

**Fix:**
- `js5/recheck.py` keeps the board list it already fetches (`list_postings`)
  and records each shortlisted posting's approved hash and the hash of its
  text on the board now (`text_sha256`, the same hash `proposal.py` uses).
- `gate.text_blockers` blocks when they differ, or when either is missing.
- `release` uses it next to the liveness blockers.

**After** (`20-f1-release-text-after-fix.txt`): 5 of 5; full suite 135 tests
OK.

**The controlled failure, before and after:**
- The original R3b release (23:45 ET, `5-recovery-console.txt`, unchanged)
  released the posting.
- Run again at 04:11 ET under the fix, with Siddi's approval still valid:
  "release refused: stripe:8144196: its text changed since approval (approved
  3ec2370e…, on the board now fe20e472…)", exit 1. `fe20e472…` is the hash of
  the real "4+ years" text.

**Limitation:** SmartRecruiters (Canva) board lists carry no text, so a
shortlisted Canva posting is always blocked at release ("could not be
compared"). That follows D22's rule; fetching its detail at release is not
built.

## 28 · 04:13–04:20 ET · review finding 2 fixed: URL and displayed decision fields are signed

D22: "Include the posting URL and other decision-relevant displayed fields in
the fingerprint. Update both the gate and independent checker. Preserve
historical approvals as evidence and document why their fingerprints differ
under the updated implementation."

**Test first:** `tests/test_review_f2_signed_fields.py`. 19 failures before
the fix (`21-f2-signed-fields-test-before-fix.txt`, `3b46da32`): 9 displayed
fields outside the fingerprint, in both the gate and the checker, and the
reviewer's scenario, where a changed URL kept the approval valid.

**Fix:**
- `gate.FINGERPRINT_FIELDS` and the checker's own `FIELDS` add `url`,
  `rules_score`, `claude_source`, `escalation_text`, `liveness_reason`,
  `role`, `gate_status`, `gate_reason` and `reconsidered`: 8 → 17 fields.
- `reconsider.EVIDENCE_FIELDS` is now named explicitly as the same six
  fields as before, so what counts as new evidence for a deferred posting is
  unchanged.

**After** (`22-f2-signed-fields-after-fix.txt`): 4 of 4; full suite 139
tests OK.

**History:**
- Every stored fingerprint still equals its computation with the old 8
  fields.
- Under 17 fields, every proposal with a shortlist recomputes differently,
  so the seeded R1 and R3b approvals no longer count. Siddi's real refusal
  names `7174258a…`, which the current code recomputes as `f8764b62…`.
- Nothing historical was edited. The table is in evidence 22.

**Observed, not changed:** the gate's message says the file's "evidence
changed after it was built". For these records only the field list changed.

## 29 · 04:21–04:28 ET · review finding 4 fixed: proposal expiry enforced

D22: "Enforce expiration during signing, gate verification and release. An
expired proposal should require a fresh review."

**Test first:** `tests/test_review_f4_expiry.py`.
- The first before-fix run (`23-f4-expiry-test-before-fix.txt`, `91680d6c`)
  had 3 failures and 1 error. **The error was my test's fault:** it captured
  stdout with `StringIO`, which lacks the `reconfigure()` that `main()`
  calls, so the sign test failed for the wrong reason.
- Corrected and re-run against the pre-fix code, with the fix stashed
  (`23b-…-corrected.txt`, `d0b62698`): 4 of 5 fail for the right reasons.
  Approvals of expired proposals count, an edited `expires_at` extends the
  window, and "sign() was called for an expired proposal".

**Fix:**
- `gate.proposal_expiry`: `created_at` (which the approval signs) plus 24
  hours; the stored `expires_at` can only shorten it. `gate.expired_reason`.
- `approval_counts` checks it first, which covers `check` and `release`.
- `sign` refuses an expired proposal before the key is touched: "refused:
  the proposal expired at … a fresh proposal and a fresh review are needed;
  nothing was signed".

**After** (`24-f4-expiry-after-fix.txt`): 5 of 5; full suite 144 tests OK.

## 30 · 04:29–04:34 ET · review finding 6 fixed: the checker enforces revokes and holds

D22: "The checker should independently enforce signed revocations and unsigned
holds while remaining separate from the agent's implementation."

**Test first:** `tests/test_review_f6_checker_revokes.py`. 3 of 5 failed
before the fix (`25-…-before-fix.txt`, `91b9408c`). After a signed revoke,
even with a newer approval, and under an unsigned hold, the gate refused but
the checker passed.

**Fix**, written in `check/fingerprint_check.py`'s own code with no import
from the agent:
- `revocations()`: a revoke names this proposal by the recomputed
  fingerprint or the proposal's creation time. That is slightly stricter
  than the gate, which uses the fingerprint only.
- A validly signed revoke means "CAUGHT: permanently revoked".
- An unsigned or invalid revoke is a hold: an approval counts only if it
  was validly signed after the latest hold. A hold whose time can't be read
  holds with no end.

**After** (`26-…-after-fix.txt`): 5 of 5; full suite 149 tests OK, including
the D5 tests that keep the checker separate (it imports nothing from
js4/js5 and starts only `ssh-keygen -Y verify`).

## 31 · 04:35–04:42 ET · review finding 10a fixed: an unknown key state refuses signing

D22: "If the agent cannot establish whether a key is passphrase-protected, I
want it to refuse signing with a clear explanation."

**Observed first**, with throwaway keys on both ssh-keygen builds:
- Only a protected key answers "incorrect passphrase supplied to decrypt
  private key".
- A missing file, a non-key file and a `.pub` file all fail with other
  messages, and the old code counted every failure as "protected".

**Test first:** `tests/test_review_f10a_key_check.py`. 3 of 5 failed before
the fix (`27-…-before-fix.txt`, `ab21f956`): a junk file and a `.pub` file
counted as protected, and "sign() was called with a key whose protection
could not be established".

**Fix** (`js5/signing.py` `key_is_encrypted`):
- Exit 0 means not protected.
- Only the "incorrect passphrase" answer means protected.
- Anything else raises SigningRefused: "cannot tell whether KEY is a
  passphrase-protected private key, so nothing is signed (ssh-keygen said:
  …)". The message gives only the file name, not the home-folder path.

**After** (`28-…-after-fix.txt`): 5 of 5 with Git's ssh-keygen and with
Windows' (the one PowerShell uses); D4 contract tests 24 of 24 with Windows'
ssh-keygen; full suite 154 tests OK.

**Effect on 10b, still unverified:** the reviewer's suspected route started
with passing a `.pub` path to `sign`. That path now fails the key check
before anything is signed. The ssh-agent behaviour itself was not
reproduced, so 10b stays recorded as unverified.

## 32 · 04:43–04:46 ET · regression after the Priority 1 fixes

Full suite at `678a8a2b`: 154 tests OK with Git's ssh-keygen, and 154 OK with
Windows' ssh-keygen first on PATH (130 before the review fixes).

Summary, separating what was evaluated before the fixes (evaluations,
supervised runs, controlled failure, review: unchanged) from what was verified
after: `29-regression-after-priority-1.txt`.

Status table in `packet/audit-note.md` §4.

## 33 · 04:27 ET · correction: the heading times of entries 28–32 are wrong

I wrote those headings from estimates instead of the clock. The actual commit
times, from `git log`:

| Entry | Heading says | Actual |
|---|---|---|
| 27 | 04:09–04:12 | test 04:10:00, fix 04:11:55 (heading close enough) |
| 28 | 04:13–04:20 | test 04:12:53, fix 04:14:38 |
| 29 | 04:21–04:28 | tests 04:15:42 and 04:16:56, fix 04:18:25 |
| 30 | 04:29–04:34 | test 04:19:27, fix 04:20:56 |
| 31 | 04:35–04:42 | test 04:21:48, fix 04:23:58 |
| 32 | 04:43–04:46 | regression commit 04:25:49 |

All the Priority 1 work ran 04:08–04:26 ET. The entries are left as written,
since the log is append-only. The audit note §4 heading was corrected to
04:26 ET.

## 34 · 06:26–06:34 ET (clock and git log) · review finding 5: the folder runs on its own (D22, Priority 2 #1)

Times: tests committed 06:26:46 (`92919772`); corrected test 06:28:51
(`b586e791`); fix 06:32:56 (`c52751e7`); fresh export run 06:33:13.

**Before:** 8 tests; 7 fail and 1 errors at `e9e8ecb8` (evidence 30).

**Mistake in my test, kept:** the copy check hashed the raw `.gz` bytes.
JS3 recorded each raw file's hash after decompressing it (`js3/collect.py`;
all 30 match that way, 0 the other way, in both JS3's folder and the copy).
So that test's first failure was for the wrong reason. I corrected the test and
re-ran it against the code before the fix, with the fix stashed: 6 fail,
1 errors, and the copy check passes on JS3's original (evidence 30b).

**Fix:**
- `data/js3-day1/2026-11-26T02-59-56Z/`: JS3's 33 committed files, written
  from their blobs. Their git blob ids are identical to JS3's (33 of 33).
  `PROVENANCE.md` records the source commit `40f9ea3e` and each file's SHA-256.
- Nothing outside the folder is read (`READ_ALSO` is empty).
- `js4 run` reads the day-1 collection before any board request.
- `links` scans the packet, README, STRANGER-RUN and the records. A link
  outside the folder fails, and finding no documents fails.
- `claims` says "not OK" with a reason when the file is missing or empty.
- README.md written.

**After:** 8 of 8; 162 tests OK (evidence 31).

**Fresh export** of `c52751e7` (the folder alone, outside the repository,
with no sibling JS3 folder; evidence 32):
- 162 tests OK.
- `show` and `check` work; `check` exits 1, since there is no approval.
- The independent check exits 1, "NO APPROVAL names this proposal".
- The dev replay reproduces 10/10, recall 1.00.
- `links` exits 1: 13 links in `packet/audit-note.md` give no "expects:"
  text, and one gives text its target doesn't contain ("the reviewer's final
  answer, verbatim, with 14 numbered findings"). These are fixed with the packet.
- `claims` exits 1: `evidence/claims.json` is not written yet.

Not run from the export: live `js4 run` and `propose` (network and Claude calls).

**Unexpected:**
- The independent check prints absolute paths, which include the account name.
  Redacted to `<USER>` in evidence 32.
- `show` still lists `content_sha256: None -> …` for carried-over postings
  (finding 8, next).

## 35 · 06:34–06:38 ET (git log) · D23 recorded; review finding 3: earlier decisions shown (D22, D23, Priority 2 #2)

Times: D23 committed 06:34:44 (`a55672ec`); tests 06:36:15 (`a22b8184`);
fix 06:38:01 (`14369280`).

**Correction, kept here:** the D23 commit message first said "recorded at
06:35 ET". That time was not read from the clock; the commit time was 06:34:34.
I amended that commit's message within seconds, before anything else was
committed (`b1062c08` → `a55672ec`). Its content didn't change. Commit messages
now state no times; the commit time is the record.

**Before:** 7 tests; 6 fail, because `show` and `sign` print nothing about an
earlier refusal. The "not a permanent rejection" guard passes (evidence 33).

**Fix:** `js5/history.py`. For each posting in a proposal it lists every
verified, signed decision on an earlier proposal that shortlisted it:
- the decision, signed time, approver, note and run;
- what changed since, compared with the decided snapshot over title, location,
  URL, both verdicts, liveness and the text hash. A field the snapshot lacks is
  "not recorded", not a change.
`show`, `propose` and `sign` print it before the statuses, or before signing.
It changes no status, and approvals count as before.

**After:** 7 of 7; 169 tests OK (evidence 34).

**On the real records:** run B's proposal (`2026-12-20T04-34-57Z`) now shows
Siddi's signed refusal of `stripe:8379544` (03:59:31Z, run A), the full note,
and "nothing changed since that decision". Run A's own refusal is not listed
as an earlier decision on run A.

## 36 · 06:38–06:41 ET (git log) · review finding 7: blocked actions are logged (D22, D23, Priority 2 #3)

Times: tests 06:38:52 (`adcab068`); fix 06:41:02 (`4923eb23`); demonstration
in an export 06:41:11.

**Before:** 6 tests; all 6 fail, since nothing reaches the refusal log
(evidence 35).

**Fix:** every refused `release` and every refused `sign` appends one line to
`evidence/refusals.jsonl`: UTC time, action, proposal file, reason.
- `release`: no counting approval, recheck blockers, or a release file that
  already exists.
- `sign`: expired proposal, no passphrase, an ssh-keygen refusal, or a
  signature that does not verify.
- A key is named by its file name only; the home folder becomes `~`.
- A seeded proposal logs to `evidence/controlled-failure/refusals.jsonl`
  (D17).

**After:** 6 of 6; 175 tests OK. The suite wrote nothing to the real log
(evidence 36).

**Demonstration (evidence 37):** in a scratch export of `4923eb23`, not in the
project, so the real `evidence/refusals.jsonl` has no line Claude made:
- run A's real proposal: `release` is refused and logged;
- a `sign` with a key file that doesn't exist: refused and logged.

## 37 · 06:43–06:46 ET (git log) · review finding 8: "not recorded" is not a change (D22, D23, Priority 2 #4)

Times: tests 06:43:29 (`eaf72e9b`); fix 06:46:26 (`1eb5b076`).

**Mistake in my test draft, kept:** the first draft gave `build_proposal` a
config without Siddi's `disagreement` rule, so 2 tests raised GateConfigError
(evidence 38a). With the test's own config corrected, all 7 fail against the
old code (evidence 38).

**What the false change did in run A:**
- 7 of its 9 reconsidered postings had only `content_sha256: None -> <hash>`
  as their "change". JS5's proposal of 2026-12-13 had no `content_sha256` key.
- All 7 stayed deferred, so no status was affected.
- Their stored reason says "the uncertainty remains" instead of "no new
  evidence since".

**Fix:**
- `reconsider.carry_forward`: a field the earlier proposal lacks goes to
  `not_recorded`, never to `changes`.
- `show` reads the earlier run's proposal, so a stored change from a field
  that run never recorded reads "not recorded … (not a change)". It adds a note
  that the stored reason counted it.
- Gate and checker, each with its own copy: an approval or stored fingerprint
  made with the 8 fields signed before 2026-12-20 is named as such, with "the
  evidence it covered is unchanged", instead of "evidence changed". A field an
  approved snapshot lacks is "not recorded".

**After:** 7 of 7; 182 tests OK (evidence 39). Run A's `show` output no longer
contains "None…".

## 38 · 06:46–06:48 ET (git log) · follow-up to finding 2: an 8-field revoke stays permanent

Found while fixing finding 8. The gate matched a revoke only by the current
(17-field) fingerprint. A signed revoke or an unsigned hold made under the
8-field fingerprint was therefore ignored after finding 2's fix, and a later
approval counted.
- **Before:** 2 of 4 fail; the checker already refused, since it also matches
  by creation time (evidence 40, test `3d8f2a7c` 06:47:06).
- **Fix:** the gate matches a revoke by the current or the 8-field fingerprint
  (`26ce3468`, 06:47:56).
- **After:** 4 of 4; 186 tests OK (evidence 41).

No revoke exists in either register, so no real or seeded decision was affected.

## 39 · 06:48–06:50 ET (git log) · review finding 11: times without a timezone (D22, D23, Priority 2 #5)

Times: tests 06:48:53 (`5988ddfc`); fix 06:49:54 (`e8eaf222`).

**Before:** 5 tests; 3 errors with the reviewer's `TypeError: can't compare
offset-naive and offset-aware datetimes`, 1 fail. The checker test passes
already (evidence 42).

**Fix:** `gate._when` returns None for a time with no timezone.
- An approval with one does not count: "its signing time … has no timezone,
  so it cannot be compared".
- An unsigned hold with one holds with no end, on the safe side, with that
  reason. A fresh proposal is needed.
- A proposal created without one gets the same kind of reason.

**After:** 5 of 5; 191 tests OK (evidence 43).

## 40 · 06:50–06:53 ET (clock) · regression after Priority 2; the historical records under the new code

- 191 tests OK with Git's ssh-keygen and 191 OK with Windows' (finished
  06:52:31). Summary with every before/after run: evidence 45.
- The three records signed under the 8-field fingerprint, under the code at
  `e8eaf222` (scratch export, 06:50:30; evidence 44):
  - Siddi's real refusal (run A, 03:59:31Z);
  - the seeded R1 approval (04:33:12Z);
  - the seeded R3b approval (04:44:10Z).
- For both seeded approvals, the gate and the checker each say "signed under
  the 8-field fingerprint … the evidence it covered is unchanged", and neither
  counts it.
- The real refusal still refuses: `check` reports no approval for run A.
- In every case the stored 8-field fingerprint equals the 8-field fingerprint
  of the snapshot kept beside the record.

## 41 · 06:54–06:59 ET (git log) · review finding 9: CONTRACT.md and SOURCES.md (D22, Priority 3)

- Every audit-note link now quotes text its target contains (`8a14ac39`,
  06:54:39). `python -m js5 links`: 42 links, 0 not OK.
- **Test first:** `a5e7fe1f` (06:56:31), 2 of 2 fail because there is no
  inventory (evidence 46). It adds `tests/contract_inventory.py`, which builds
  the inventory from the test files and git. It lives in `tests/`, since the
  D5 scan allows no code in `tools/` to start programs.
- **Done:** `c0b7422d` (06:59:49), evidence 47.
  - CONTRACT.md keeps its 2026-12-17/19 text under a dated update note.
  - The inventory: 37 JS5 baseline tests and the 83 contract tests from before
    implementation (`45f59457`), counted apart from the 73 added since. Each
    later test is listed with its first commit.
- **Correction of CONTRACT.md's own claim:** "a script … stops if any test is
  missing" was never committed, so it could not be checked. The new test makes
  that true from now on. It caught the missing finding-13 file the first time
  it ran.
- **SOURCES.md:** every data source, including the JS3 copy and the 2026-12-20
  collections; the review session; where the agent's Claude output is saved;
  outside documentation (none cited); licenses. One fact was written down
  rather than assumed: nothing records that the boards' terms of use were
  checked for keeping copies.

## 42 · 07:01–07:02 ET (git log) · review finding 13: code hashes in final held-out runs (D22, Priority 3)

Test `cafc85cf` (07:01:01): 3 of 5 fail (evidence 48). Fix `db6d1ffe`
(07:02:17): 5 of 5, 198 tests OK (evidence 49).
- Each final run records `agent_code_sha256` for `js4/`, `js5/` and `check/`
  and compares it with the first final run.
- A first run without code hashes, like the one real run, makes a later run
  "not clean".
- The held-out set was not loaded. `evidence/evalset/heldout-runs.jsonl` is
  byte-for-byte unchanged (sha256 `8fe8d50e…`, 1 line); a test checks this.

## 43 · 07:02–07:04 ET (clock, git log) · review finding 10b reproduced with a throwaway key

D22: "Leave this explicitly marked as unverified unless you can safely
reproduce it using a temporary key." Done in a scratch folder with a
throwaway key and a throwaway `ssh-agent` on its own socket. Siddi's key,
Siddi's agents and Windows' ssh-agent service were not used. Both agents were
stopped by pid, and the key was deleted afterwards (evidence 50, `6aa541bf`).

**Attempt 1 failed on my side:** the agent's settings were read with an
unquoted path containing a space, so it was never reached. Nothing was signed;
the log is kept.

**Attempt 2:**
- With no agent, signing fails without the passphrase.
- With the agent holding the key, `ssh-keygen -Y sign` signs with no
  passphrase typed, from `-f tmp_key` and from `-f tmp_key.pub`.
- `js5`'s key check refuses the `.pub` path (10a).
- `signing.sign` with the private-key path returned a signature with no
  passphrase typed.

So D4's "passphrase-protected" doesn't mean a passphrase is typed at signing
time when an agent holds the key. Not fixed; D22 decided "Document".

## 44 · 07:04–07:05 ET (git log) · follow-up to findings 7 and 10a: no folder path in refusals

Found in attempt 2's output. Git's ssh-keygen prints a key path with doubled
backslashes, which the clean-up did not match, so the folder path (with the
account name) reached the refusal message and would have reached
`evidence/refusals.jsonl`. That file does not exist in the project, so nothing
real was written.
- Test `7ed92024` (07:04:21): 3 of 3 fail (evidence 51).
- Fix `38e7d525` (07:05:46): `signing.scrub()` reduces any quoted path to its
  file name and the home folder to `~`. 3 of 3 pass with both ssh-keygen
  builds; 201 tests OK (evidence 52).

## 45 · 07:06–07:08 ET (git log) · review finding 12: interrupted store writes (D22, Priority 3)

Test `2111a556` (07:06:59): 3 errors. They show the reviewer's stuck store
(FileExistsError) and that no InterruptedWrite refusal exists yet (evidence
53). Fix `475eef89` (07:08:17): 5 of 5, 206 tests OK (evidence 54).
- A write with the same content as the uninstalled snapshot installs the
  existing snapshot's bytes and logs a recovery.
- Any other write raises InterruptedWrite, changes nothing and logs a
  rejection.
- The manual procedure is in `js4/store.py`.

**My reading, not confirmed by Siddi:** "identical" means the same content
apart from the writer's `written_at`/`written_by` stamp. Every write stamps its
own time, so byte-identical would never happen.

## 46 · 07:08–07:10 ET (git log) · the checker prints no home-folder path

Test `9c8164a9` (07:08:56): 1 of 1 fails (evidence 55). Fix `505ee22d`
(07:10:06): paths inside the project are printed relative to it, others by
file name. 207 tests OK (evidence 56). The checker's output is what the demo
would show.

## 47 · 07:12–07:20 ET (git log) · inherited records and the packet

- `0a587a3c` (07:14:50): the four records the code cites are copied into
  `inherited/`, unchanged, with provenance (JS5 APPROVAL.md and REGISTER.md,
  JS4 PLAN.md, JS3 FILTER.md). Their blob ids equal the originals'.
- `16620ba6` (07:20:05): the packet's ten documents, built as index pages over
  the records, and `evidence/claims.json`. 18 claims, all SUPPORTED;
  17 documents and 130 links, 0 not OK.
- `scripts/validate_course.py` is not in this sparse checkout, so it was not
  run.

## 48 · 07:24–07:28 ET (git log) · D24: finding 10b fixed; finding 12 corrected to Siddi's wording

- **D24 recorded** verbatim (`25a4c385`, 07:24:36).
- **10b, approach.** Probed first with a throwaway key and no agent (07:25).
  - Both ssh-keygen builds sign when `SSH_AUTH_SOCK` names a socket that
    doesn't exist; they ask for the passphrase.
  - Windows' ssh-agent service is stopped on this machine. Claude did not
    start it, since Siddi asked for the agent configuration to be left
    untouched.
- **10b, tests** (`7fe38f90`, 07:26:22): 2 of 3 fail before the fix
  (evidence 58). With a throwaway Git agent holding a throwaway key, a wrong
  passphrase still signed.
- **10b, fix** (`c1deab2f`, 07:27:34): `sign()` gives `ssh-keygen -Y sign` an
  `SSH_AUTH_SOCK` that doesn't exist.
  - 3 of 3 pass with Git's build; with Windows' build, 1 passes and the agent
    tests are skipped.
  - The D4 contract tests pass with both builds (evidence 59).
  - No ssh-agent was left running.
- **12, correction.** Siddi, D24: "apart from the timestamp generated by the
  write itself". My first version also ignored `written_by`.
  - Test `5e4f18a1` (07:27:35): 1 fails (evidence 60).
  - Change `4fd9d7af` (07:27:51): only `written_at` may differ; 6 of 6
    (evidence 61).
- **Siddi's D24 words placed verbatim:**
  - packet/brief.md: inappropriate use;
  - audit note: Gap Account;
  - packet/transfer-reflection.md: transfer reflection and NARROW, sign-off,
    driver's seat.
- **REGISTER §2–5:** not confirmed. Siddi asked to see them beside the current
  policies first.

## 49 · 08:52–08:56 ET (git log) · D26: missing fields deferred; the other three decisions kept

- D26 recorded verbatim, apart from D25 (`1c06048e`, 08:53:00).
- **Test** `test_d26_missing_fields_deferred.py` (`e26a1824`, 08:53:33),
  run before the change: 3 of 7 fail ("refuse" != "defer"). The gone guard
  and the three kept decisions pass (evidence 64).
- **Change** `61ee6870` (08:55:50): `classify` refuses a confirmed-gone
  posting first, then defers a missing title or location until it is
  available.
- **One JS5 baseline assertion changed** by Siddi's decision: in
  `test_gate.py` `Classify.test_refuse_defer_escalate_propose`, an empty
  location now expects "defer". JS5's expectation is kept in a comment and in
  CONTRACT.md's update note.
- 7 of 7; 218 tests OK (evidence 65).
- **Claude's choice, not confirmed by Siddi:** the missing-field check comes
  after "confirmed gone".
- **Docs:** `packet/gates.md` (the order, Siddi's four decisions verbatim)
  and `packet/brief.md`.
- **STRANGER-RUN.md created.** It keeps the stranger run, Siddi's own
  verification and Claude's pre-release check in separate sections. Siddi's
  two sections are marked "Not written yet".

## 50 · 11:21 ET (clock, prompt log) · Siddi's own clean-clone verification

- **What Siddi did** (Windows PowerShell): built a zip of HEAD `a6286ac0` with
  `git archive`, extracted it into a new Desktop folder at 11:18 ET, and ran
  README.md's "First run on a clean machine" steps.
- **Saved:** Siddi pasted the terminal output at 11:21:59 ET. It is saved
  unchanged, account name redacted, as evidence 67.
- **Steps 1, 3, 4 and 6–9:** each printed its expected line.
  - Tests: 218, OK (skipped=2).
  - Dev replay: 10/10.
  - Links: 0 not OK; claims: 18 SUPPORTED.
  - The release refusal was logged in the copy.
- **Step 5** (`check`) does not appear in the paste. Step 7 printed the same
  gate answer.
- **Siddi's own words** are in STRANGER-RUN.md §2. That section is apart from
  §1 (the stranger run, not yet written) and §3 (Claude's pre-release
  checks).

## 51 · 17:35 ET (clock, prompt log) · the stranger run

- **First attempt (macOS):** a friend of Siddi's started on a Mac. README step
  1's `ssh-keygen -?` printed "no matches found" (Siddi, 16:53 ET): zsh
  treats an unquoted `?` as a filename wildcard. Siddi reported at 17:26 ET
  that "his mac has an issue"; what it was is not recorded. That attempt
  stopped.
- **Second attempt (Windows):** another friend, on his own computer, with
  Python 3.12.10. He ran steps 1–9 from `final-project-stranger-2705ca3f.zip`
  (a `git archive` of `2705ca3f`). Every step printed its expected line.
  - Tests: 218, OK (skipped=2).
  - Dev replay: 10/10.
  - Links: 150, 0 not OK; claims: 18 SUPPORTED.
  - The release refusal was logged in his copy at 22:31:57Z.
- **Saved:** his output reached Siddi, who pasted it at 17:35:39 ET. It is saved
  as evidence 68, identical line for line apart from his redacted account
  name (checked by script).
- **Changed:** README step 1 now gives macOS users `ssh-keygen '-?'` (not
  tried on a Mac). It also says that 3.12.10 passed (`df79371a`).
- **Siddi's own account** of both attempts is still to come in STRANGER-RUN.md
  §1.

## 52 · 19:35–19:38 ET (clock) · final verification (D29)

- **What Siddi asked:** Siddi withheld the final sign-off and asked for one last check against every requirement
  (D29). The check covers exact test counts, the privacy boundaries, every evidence reference, and any remaining
  discrepancies.
- **Tests:**
  - Git's ssh-keygen: 218 run, 218 passed.
  - Windows' ssh-keygen: 218 run, 216 passed, 2 skipped (the two ssh-agent tests, which need Git for Windows).
- **Links:** 178, 0 not OK. **Claims:** 22 SUPPORTED.
- **References:** every hash, evidence number, ISSUES entry and decision number cited in the documents resolves.
- **Saved as** evidence 69. The clean-extraction check of the submission zip is reported to Siddi, not committed,
  because it tests the commit that contains this entry.
