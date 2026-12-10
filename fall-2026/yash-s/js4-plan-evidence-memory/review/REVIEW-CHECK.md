# Checking the plan review of PLAN.md v1.0

**Drafted by Claude Code on 2026-12-05, at my request. The "My verdict" column records my decisions of 2026-12-05, written in by Claude from my instructions.**

## My decisions (2026-12-05)

1. **CE1 is the counterexample that changes the plan.** Accept the stable lock file: lock `memory/postings.lock`, re-read the current memory version **by path** while holding the lock, reject stale writes, and test the race.
2. **The 41 proposed fixes are accepted provisionally**, provided each is technically justified. The four findings resolved by other fixes, the five documented limitations and the one no-change finding are kept separate. **No unverified claim is to be marked verified.**
3. **Suspicious drop: FLAG, not BLOCK.** If more than 50% of a board's previously listed postings disappear, mark the board suspicious and require additional verification. Keep the missing-posting evidence, but never claim the postings are permanently closed. A confirmed individual 404 stays distinguishable from a missing listing entry.
4. **Time budget: Option B.** Keep the 180-second limit. Stop starting lookups when there is not enough time left, and label the checks not performed as "not looked up", never as failed or successful.
5. **CE2: keep memory versions as create-only files**, so earlier states and two-run differences can be reproduced independently.
6. **Keep O1–O3 separate** from the review's findings, and record the actual review cost of $1.43.

**Provisional acceptance is not verification.** "Provisionally accepted" means I accept the change for PLAN.md v1.1. It does not mean the finding's premise has been checked. The Status column says what has actually been checked, and "Needs verification" stays as it is until a check is done and recorded.

- The review: `review/PLAN-REVIEW-2026-11-30.md` (commit `568a798c`). Its finding IDs (D1–D34, CE1–CE5, C1–C12) are used unchanged.
- The plan reviewed: PLAN.md v1.0 (commit `9e85a1b3`, sha256 `4c586d2f…`). It is not changed by this document.

**Status of each finding:**

| Status | Meaning |
|---|---|
| **Verified: code/data** | Claude checked the finding's factual premise against JS2/JS3 code or the saved 2026-11-10 data. Each row says what was checked |
| **Verified: plan text** | The finding is about PLAN.md's wording. The quotes it relies on were checked (below). Whether the inference holds is my judgment |
| **Needs verification** | The premise depends on something not yet checked, or not yet built |
| **Arithmetic** | Recomputed |

**Claude's proposal** is one of: *Fix before build*, *Document as limitation*, *No change*. It is a proposal only; my verdict decides.

## 1. Are the reviewer's quotations accurate?

Checked mechanically on 2026-12-05. Every phrase in double quotes, within a single line of the review, was compared with PLAN.md v1.0 as committed.

| Result | Count |
|---|---:|
| Found word for word in PLAN.md v1.0 | 122 of 129 |
| Near-match: "the S6 sample; S6's results" (the plan has "the S6 sample); S6's results") | 1 |
| Quoted from the assignment brief, not the plan: "is this order executable?" | 1 |
| The reviewer's own example values or proposed wording, not claimed to be plan text ("$300,000–$405,000", "$450,000", the CE3 fix, "not looked up", "unverified baseline") | 5 |

**No misquotation of the plan was found.**

## 2. Found before the review (not the reviewer's findings)

These were recorded in `review/PRE-REVIEW-OBSERVATIONS.md` and committed in `9e85a1b3`, before the review ran. The reviewer did not see that file. It raised the same issues independently, under its own IDs.

| Ours | Issue | The reviewer's matching finding |
|---|---|---|
| O1 | No S4 → S5 edge, although S5's check uses S4's recount | D2 |
| O2 | S8 has no access to the persona: no permission, no S1 → S8 edge | D6 |
| O3 | The 50% suspicious-drop rule may block the "fresh is not true" case | D24 (the threshold is defined differently in §4 and §5), C9 |

## 3. Review cost

| | |
|---|---|
| PLAN.md v1.0 §6 estimate | "about $0.10 each" |
| **Actual cost of this review** | **$1.43** (as reported by Claude Code, `total_cost_usd: 1.4269237`), 615 s, model `claude-opus-5-5` |
| Effect | The estimate was wrong by about 14 times. The limit of at most 2 reviews is unchanged. A second review would bring the total to about $2.86. This must be logged in PLAN.md v1.1 §10 |

## 4. CE1, step by step: the counterexample that changes the plan

**What v1.0 says** (§7): "Take an exclusive lock on the file. Read its version. If the version differs from the one this worker read, release the lock and reject the write as stale. Otherwise, write the new version atomically (JS2's `update_state`), then release the lock."

**What `update_state` does.** Verified in JS2 `policy.py`: it writes a temporary file with `tempfile.mkstemp` in the same folder, then calls `os.replace(tmp, target)`. A rename does not change the old file. It makes the **path** point to a **new file** (a new inode). A lock taken on the old file stays on the old file.

**The race with v1.0's design.** `postings.json` starts at version 1, in file X.

| Time | Worker A (Anthropic) | Worker B (OpenAI) | What is at the path `postings.json` |
|---|---|---|---|
| 1 | S1: reads version 1 (*v*=1) | S1: reads version 1 (*v*=1) | file X, version 1 |
| 2 | Opens `postings.json` and gets file X. Locks X | | X |
| 3 | | Opens `postings.json` and gets **file X**. Asks for the lock and waits | X |
| 4 | Reads the version through its handle: 1, which equals *v*. OK | (waiting) | X |
| 5 | Writes temp file Y with version 2, then `os.replace(Y, postings.json)` | (waiting) | **file Y, version 2** |
| 6 | Releases the lock on X | Gets the lock on **X** | Y |
| 7 | | Reads the version **through its old handle, file X**: still 1, which equals *v*. **Wrongly accepted** | Y |
| 8 | | Writes temp file Z with *its* version 2, built on version 1, then `os.replace(Z, postings.json)` | **file Z, version 2: A's changes are gone** |

**Result:** two "accepted" writes, both of version 2. A's update is lost and nothing is rejected. This breaks v1.0's own §3 promise that "Only one can succeed", and its §7 promise that the version "rises by exactly 1". v1.0's planned test in §8 would not catch it, because two writes that do not overlap never reach time 3.

**The fix: a stable lock file, and a version recheck by path.**

1. Lock a **separate file that is never replaced**: `memory/postings.lock`. Open it, then take an exclusive `fcntl.flock`.
2. **While holding that lock**, open `memory/postings.json` **again by path**. Never use a handle opened earlier. Read its version.
3. If the version is not *v*, the write is **rejected as stale**. Log it, then release the lock.
4. If it is *v*, write version *v*+1 to a temp file, flush and `fsync` it, `os.replace` it onto the path, and also save a create-only copy (`postings.v<k>.json`, the CE2 fix). Log the accepted write, then release the lock.

**The same timeline with the fix:**

| Time | Worker A | Worker B | Path |
|---|---|---|---|
| 2 | Locks `postings.lock` | | X (v1) |
| 3 | | Asks for the lock on `postings.lock` and waits | X |
| 4 | Opens `postings.json` by path (X): version 1 equals *v*. OK | (waiting) | X |
| 5 | Writes Y (v2) and renames it onto the path | (waiting) | Y (v2) |
| 6 | Releases `postings.lock` | Gets the lock on `postings.lock` | Y |
| 7 | | Opens `postings.json` **by path**, which is now **Y**: version 2 ≠ *v*=1. **Rejected as stale**, and logged | Y |
| 8 | | §5: re-reads version 2, rebuilds its change on version 2 from its own saved evidence, and tries once more | Y, then version 3 |

The lock file is never renamed, so both workers always lock the same file. The version is always read through a fresh open of the path, so B sees A's file. This fixes CE1 under one assumption: both workers are on the same machine, using POSIX `flock`. That is true for this assignment, and it will be stated as a limitation.

**The test that must catch the v1.0 design** (to be written before the fix is trusted):
1. Give worker B a hook that pauses it while it waits for the lock.
2. Run worker A's whole write, including the rename, while B is paused.
3. Release B.
4. With the v1.0 design, the test must fail: two writes are accepted. With the fix, it must pass: B's first write is rejected, and its rebuild produces version 3 containing both workers' changes.
5. Run the test against the old design as a planted wrong version, in the style of JS3's `wrong_versions.py`.

## 5. Every finding

### Inputs, edges and steps

| ID | Finding, in short | Evidence to verify or reject | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| D1 | No step builds memory version 1 or `notes.json`. S1 may not read JS2's files | v1.0 §2 (S1 permissions), §7 ("built once…") | Verified: plan text | Fix before build: add a step S0, "build v1 from JS2", with read permission on JS2's `state/` and `runs/`, and a condition that v1's per-board count equals JS2's | Provisionally accepted (if technically justified) |
| D2 | No S4 → S5 edge (= our O1) | §3 graph, §4 S3 → S5 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
| D3 | Worker B's S6 is undefined (skipped or empty?), so B's S7 has no path from S5 | §2 S6 "(worker A only)", §3 edges | Verified: plan text | Fix before build: S6 is an explicit no-op for B, and add an S5 → S7 edge | Provisionally accepted (if technically justified) |
| D4 | S7 needs the raw file: the "not listed" sample is not in S3's output, and pay, remote and JSON paths need raw fields | §2 S3/S7. **Data:** in the saved OpenAI response, `compensation` is in 825 of 825 postings, and `isRemote` and `workplaceType` are separate fields. JS2's `providers.parse` sets content to `descriptionHtml` or `descriptionPlain` | Verified: code/data | Fix before build: S7's input is the raw file, and the content field is named | Provisionally accepted (if technically justified) |
| D5 | No step writes the stop report when S3–S10 do not run | §4 S2 row, §5 last line, §2 S11 inputs | Verified: plan text | Fix before build: S11 always runs, from the trace, and writes a partial summary | Provisionally accepted (if technically justified) |
| D6 | The persona is loaded but never passed (= our O2) | §2 S1, S8 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
| D7 | The two-day diff needs day 1's run folders, which are not an S12 input | §8, §2 S12 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
### Permissions

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| D8 | S12 is read-only, so it cannot mark a run "unverified". S11's files are create-only | §2 S12, §5. **Code:** JS2 `write_evidence` opens files with `"xb"` (create-only) | Verified: code/data | Fix before build: S12 writes its own `checks.json`, and reports read it. Nothing is ever called "verified" without a passing `checks.json` | Provisionally accepted (if technically justified) |
| D9 | S3, S4, S5, S7 and S8 save nothing, so their evidence cannot be tested | §2 permissions, §4 header | Verified: plan text | Fix before build: each writes a create-only file to the run folder | Provisionally accepted (if technically justified) |
| D10 | S9 and S10 may not write the write log, the lock file or temp files | §2 S9/S10, §7 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
| D11 | "`policy.py` reused unchanged" plus "one new request shape". JS2's policy checks the host only, so any path on either host is allowed | **Code:** JS2 `check_request` checks method, scheme, host, user and port, and never the path | Verified: code/data | Fix before build: JS4 adds its own exact path allow-list (the two listings, plus Anthropic single postings) in front of JS2's policy | Provisionally accepted (if technically justified) |
| D12 | S1 "outputs the plan's budgets" from `config/`, which contradicts §6 | §2 S1, §6. **Code:** JS2 hard-codes `BUDGETS` and refuses unknown config keys, so in JS2 config cannot set budgets | Verified: code/data (partly rebutted for JS2's code; v1.0's wording is still ambiguous) | Fix before build: wording. Budgets are constants in code, and config keys are allow-listed | Provisionally accepted (if technically justified) |
### Evidence conditions

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| D13 | The rules hash is compared with itself, and `job_filter.py` and `postings.py` are not hashed | §4 S8 → S10, §3 item 5 | Verified: plan text | Fix before build: pin the expected sha256 of each JS3 file in the plan | Provisionally accepted (if technically justified) |
| D14 | "Verbatim" is ambiguous: raw bytes or decoded string? Bytes or characters? | §4 S7 → S9. **Code:** Greenhouse `content` is HTML-escaped inside JSON (JS3 `postings.py` unescapes it once) | Verified: code/data | Fix before build: define it as the decoded JSON string value, measured in characters, with an exact substring match | Provisionally accepted (if technically justified) |
| D15 | "Gone" claims have no excerpt, so they are dropped, or bypass the claim checks | §4 S7 → S9 | Verified: plan text | Fix before build: give gone and not-listed claims their own evidence condition (absence from a hashed raw listing; a lookup status with its raw file) | Provisionally accepted (if technically justified) |
| D16 | The seed and draw function are not recorded, and there is no rule for fewer than 2 controls | §2 S6 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
| D17 | Not-listed has no board scope and no id-comparison rule. Text keys against integer ids would make every posting both new and not listed | §4 S5 → S6. **Data:** JS2's state keeps Greenhouse ids as integers and Ashby ids as strings | Verified: code/data (the consequence depends on JS4's memory format, which is not built yet) | Fix before build: per-board sets, keyed by `"<board>:<id as text>"` on both sides | Provisionally accepted (if technically justified) |
| D18 | Notes store excerpts and values outside `quoted_untrusted` | §4 S10, §7 | Verified: plan text | Fix before build: every posting-derived string goes under `quoted_untrusted`, tested by "no run of 20 or more characters from the raw posting appears outside it" | Provisionally accepted (if technically justified) |
| D19 | The injection test needs a paired control, and must not touch real files | §8 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
| D20 | Edges with no condition (S1 → S2, S1 → S5, S3 → S7, S3 → S8, S5 → S8, S9 → S10, S10 → S11), and no row for malformed memory | §4, §5 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
### Stop and refusal paths

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| D21 | The listing retry is an identical retry, contradicting §5's own rule | §5. **Code:** JS2 retries the same URL once, immediately, after a timeout, 429 or 5xx | Verified: code/data | Fix before build. Narrow the rule: **checks are never retried**. A network fetch may be retried once, only after a stated wait, and never after a 429 | Provisionally accepted (if technically justified) |
| D22 | A 3xx means "stop with error" in one place and "unknown" in another | §4 S6, §5 row 1. **Code:** JS2's `RefuseRedirects` raises `PolicyViolation`, which JS2 treats as fatal | Verified: code/data | Fix before build: a 3xx on the listing stops the run; a 3xx on a lookup means "unknown", and nothing is followed | Provisionally accepted (if technically justified) |
| D23 | No rule for when a listing and a lookup disagree | §8 Check 2, §4 S6 | Verified: plan text | Fix before build: record a "conflict" fact, and let neither overwrite the other | Provisionally accepted (if technically justified) |
| D24 | The suspicious-drop threshold is defined differently in §4 and §5 (= our O3) | §4, §5 | Verified: plan text | Fix before build: one definition. Decide whether it blocks or only flags | Provisionally accepted. **FLAG, not BLOCK** (decision 3) |
| D25 | The stale-write and injection tests are not said to run on copies | §8 | Verified: plan text | Fix before build: every test and demonstration uses a copy; real `memory/` changes only in live runs | Provisionally accepted (if technically justified) |
### Budgets

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| D26 | The 180 s budget is less than worker A's worst case of 360 s | §6 | Arithmetic: 2×30 + 10×30 = 360 s | Fix before build | Provisionally accepted. **Option B** (decision 4) |
| D27 | 14 requests holds, with zero slack | §6 | Arithmetic: 2 + 10 + 2 = 14 | No change (an observation) | No change |
| D28 | The seeded day 2 fallback cannot show a diff | §8 | Verified: plan text | Fix before build: define a fallback that compares two different dates | Provisionally accepted (if technically justified) |
### Contradictions and memory

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| D29 | The status line says "draft" permanently, and it is unclear where fixes go | header, §10 | Verified: plan text | Fix before build: v1.1's body carries the fixes, §10 logs each one, and v1.0 stays in git | Provisionally accepted (if technically justified) |
| D30 | The source label is defined three ways | §4 S9, §7 | Verified: plan text | Fix before build: one schema | Provisionally accepted (if technically justified) |
| D31 | "Failed" and "unavailable" are mixed. Which raw file? There is no file for a timeout | §4 S2, §5. **Code:** JS2 writes no raw file on a timeout, only a trace record | Verified: code/data | Fix before build | Provisionally accepted (if technically justified) |
| D32 | The lock plus atomic replace (see CE1) | §7. **Code:** JS2 `update_state` uses `mkstemp` and `os.replace` | Verified: code/data | Fix before build (CE1) | **Accepted**, as CE1 (decision 1) |
| D33 | Nothing keeps version *v* after *v*+1 (see CE2) | §7 | Verified: plan text | Fix before build (CE2) | **Accepted**, as CE2 (decision 5) |
| D34 | S12 is not tied to the memory versions written (see CE5) | §2 S12, §7 | Verified: plan text | Fix before build (CE5) | Provisionally accepted (if technically justified) |
### Counterexamples

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| **CE1** | Lost update through the lock and the atomic replace | Section 4 above. **Code:** `update_state` = `mkstemp` + `os.replace` | **Verified: code/data** | **Fix before build. The counterexample that changes the plan** | **Accepted**: the main counterexample. Stable `memory/postings.lock`, re-read by path, stale writes rejected, race tested (decision 1) |
| CE2 | Version *v* is overwritten, so S12 cannot recompute the diff | §7 | Verified: plan text | Fix before build: save every version create-only | **Accepted**: memory versions kept create-only (decision 5) |
| CE3 | A pay claim citing another posting's excerpt passes both checks | §4 S7 → S9, §8 Check 3 | Verified: plan text | Fix before build: the cited path's id must equal the claim's posting id | Provisionally accepted (if technically justified) |
| CE4 | The time budget stops worker A inside S6, leaving nothing written | §6, §5 | Arithmetic holds. **Needs verification** for how likely it is: JS2's listing requests took about 0.8 s, so 16 s lookups are unlikely, but possible | Fix before build (same fix as D26) | Provisionally accepted. **Option B** (decision 4) |
| CE5 | A day 1 result that S12 rejected becomes day 2's baseline | §2, §7 | Verified: plan text | Fix before build | Provisionally accepted (if technically justified) |
### Claims the plan cannot show

| ID | Finding | Evidence | Status | Claude's proposal | My verdict |
|---|---|---|---|---|---|
| C1 | "Every input exists when its step runs" | D1, D2, D3, D5 | Verified: plan text | Fixed by those changes | Kept separate: resolved by other fixes |
| C2 | JS2's policy cannot enforce per-step permissions | **Code:** JS2 policy covers method, host, redirects, and folders for reads and writes only | Verified: code/data | Document as limitation; narrow the claim. Per-step limits come from the JS4 runner and its tests, not from JS2's policy | Kept as a documented limitation |
| C3 | "Only one can succeed" depends on the lock design | CE1 | Verified: code/data | Fixed by CE1, plus the race test | Kept separate: resolved by other fixes |
| C4 | The plan never says whether any step calls a language model | §1, §2 | Verified: plan text | Fix before build: state that **no step calls a model**; Claude is used only for the plan review | Provisionally accepted (if technically justified) |
| C5 | "No configuration file … can change a budget" is procedural, not enforced | D12 | Verified: plan text | Document as limitation: config is enforced by code; the other routes are procedural | Kept as a documented limitation |
| C6 | "No such capability exists" holds only as far as C2 | C2 | Verified: plan text | Document as limitation | Kept as a documented limitation |
| C7 | "Anthropic's sentence appears in every posting" is about data not fetched yet | **Data:** on 2026-11-10, all 677 Anthropic postings mention "sponsor" (the exact sentence was checked in one example only) | Partly verified (saved data only) | Fix before build: make it a per-run count | Provisionally accepted (if technically justified) |
| C8 | No source for "only Greenhouse offers a single-posting endpoint" | — | **Needs verification**: Claude has not found or cited an Ashby single-posting endpoint either way | Document as limitation: OpenAI's "gone" rests on the listing alone | Kept as a documented limitation |
| C9 | "Fresh is not true" is scheduled as a certain live result, with no fallback | §8; D24 | Verified: plan text | Fix before build: define the fallback, and report honestly if it is not shown | Provisionally accepted. FLAG keeps the evidence (decision 3) |
| C10 | "Flag exactly that number" is unreachable as v1.0 stands | CE2 | Verified: plan text | Fixed by CE2 | Kept separate: resolved by other fixes |
| C11 | "Each condition is a test a stranger can run" is contradicted | D9, D13, D14, D16, D18 | Verified: plan text | Fixed by those changes | Kept separate: resolved by other fixes |
| C12 | A Claude session reviewing a Claude draft is not an independent opinion | §1's own reasoning | Verified: plan text | Document as limitation. My own check of each finding is what makes the review count | Kept as a documented limitation |
**Totals (Claude's proposal), 51 findings:**

| Proposal | Count | Findings |
|---|---:|---|
| Fix before build | 41 | D1–D26, D28–D34, CE1–CE5, C4, C7, C9 |
| Resolved by other fixes | 4 | C1, C3, C10, C11 |
| Document as limitation | 5 | C2, C5, C6, C8, C12 |
| No change | 1 | D27 |

The counts were taken from the table rows on 2026-12-05.

## 6. Proposed changes for PLAN.md v1.1

**Proposed by Claude, not applied.** I decide which to accept. Each accepted change goes into v1.1's body and is logged in v1.1 §10 against its finding ID. v1.0 stays unchanged in commit `9e85a1b3`.

1. **Shared memory: CE1, the main counterexample** (D32, D10, C3). Use the stable lock file `memory/postings.lock` (and `notes.lock`), re-read the version by path while holding the lock, `fsync`, then replace. Grant S9 and S10 permission to write the lock, the temp files and the write log. Add the paused-worker race test, and the old design as a planted wrong version.
2. **Keep every version** (CE2, D33). Each accepted write also saves `memory/postings.v<k>.json`, create-only, with its sha256 in the write log. S12 reads the snapshot of the version the run started from.
3. **Build memory version 1** (D1). Add step S0: build v1 from JS2's state and raw responses of 2026-11-10, which needs read permission on JS2's folders. Condition: v1's per-board count equals JS2's. Create `notes.json` version 1 with no notes in it.
4. **Graph edges** (D2, D3, D6, D7, D20). Add S4 → S5, S5 → S7, and S1 → S8 for the persona. S6 is an explicit no-op for worker B. S12's inputs include the earlier day's run folders and the memory snapshots. Add conditions for every remaining edge.
5. **Save every step's output** (D9, C11). S3 writes `parsed.json`, S4 `recount.json`, S5 `diff.json`, S7 `claims.json`, S8 `scores.json`. All create-only.
6. **Verification is recorded, not claimed** (D8, CE5, D34). S12 writes `checks.json` and logs its result against the memory versions the run wrote. Day 2's S1 refuses a baseline without a passing check, or labels its facts unverified.
7. **Claims** (D4, D14, D15, CE3, D18). S7 reads the raw file, and the content field is named. "Verbatim" means an exact match in the decoded JSON string value, measured in characters. The cited path's id must equal the claim's posting id. Gone and not-listed claims get their own evidence condition. Every posting-derived string goes under `quoted_untrusted`, with the 20-character test.
8. **Ids and scope** (D17). Use per-board sets, keyed by `"<board>:<id as text>"` on both sides.
9. **Network** (D11, D21, D22, D31). Add a JS4 path allow-list in front of JS2's policy. Checks are never retried. A listing fetch may be retried once, after a stated wait, and never after a 429. A 3xx on the listing stops the run; a 3xx on a lookup means "unknown". "Failed" and "unavailable" are defined once each.
10. **Listing against lookup** (D23). A disagreement is recorded as a "conflict" fact; neither overwrites the other.
11. **Suspicious drop** (D24, O3, C9). Use one definition. **My decision needed:** should it *block* marking postings gone, or only *flag* them? Define the "fresh is not true" fallback, and report honestly if it is not shown.
12. **Budgets** (D26, CE4, D12; cost). Choose one:
    - Option A: raise the per-worker time budget to 400 s.
    - Option B: stop drawing lookups when less than 30 s plus a reserve for S7–S11 remains, and report the rest as "not looked up".

    State that budgets are constants in code. Record the review's real cost ($1.43) beside the wrong estimate.
13. **Pinned hashes** (D13). Add the expected sha256 of JS3's `job_filter.py`, `postings.py` and rules v1.2.
14. **Seeded fallback** (D28). If day 2 cannot run live, compare JS2's 2026-11-10 saved responses with day 1's live responses, labeled **SEEDED**.
15. **Tests on copies** (D19, D25). Every test and demonstration uses a copy. The injection test has a paired control: the same posting without the injected sentence must get the same decision and score.
16. **Wording** (D29, D30, C4, C7). Fix the status line. Use one source-label schema. State that "no step calls a language model". Make the Anthropic sponsorship sentence a per-run count.
17. **Limitations, documented in v1.1 §9** (C2, C5, C6, C8, C12). Per-step permissions come from the JS4 runner and its tests, not from JS2's policy. Only config is enforced by code. OpenAI's "gone" rests on the listing alone. The review is not independent; my own check is what counts. The lock assumes one machine with POSIX `flock`.
