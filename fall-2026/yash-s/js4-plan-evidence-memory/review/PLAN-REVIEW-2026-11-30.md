# Plan review: a fresh Claude session reviewing PLAN.md v1.0

| | |
|---|---|
| Reviewer | A fresh, separate Claude Code session: headless (`claude -p`), no tools (`--tools ""`), no tool servers (`--strict-mcp-config`), started in an empty folder so it loaded none of this project's instructions or memory |
| Client and model | Claude Code 2.1.331, `claude-opus-5-5` |
| Started (UTC) | 2026-11-30 20:31:29 |
| Duration and cost | 615 s, 1 turn, $1.43 as reported by Claude Code |
| What it was given | `review/review-prompt.txt` (sha256 `acc01bd2ca90c81e…`): `review/review-instructions.md`, followed by PLAN.md v1.0 exactly as committed in `9e85a1b3` (sha256 `4c586d2f…`) |
| What it was not given | `review/PRE-REVIEW-OBSERVATIONS.md`, the code, or the data |
| Full session record | `review/plan-review-2026-11-30T203129Z.jsonl`. Machine details were removed by JS3's `save_claude_session.py`; its first line lists exactly what |

**Everything below the line is the reviewer's response, exactly as returned. Nothing is edited.** My check of each finding is in `review/REVIEW-CHECK.md`.

---

# Review of PLAN.md v1.0 (commit 9e85a1b3)

Findings are numbered R (requirements), D (defects), CE (counterexamples) and C (claims the plan cannot show). Where a finding depends on something outside the plan, such as JS2's code or the board APIs, it is marked **(verify)**.

## 1. Requirement by requirement

| # | Step 1 requirement | Verdict | Where / why |
|---|---|---|---|
| R0 | Reviewed; reviewer named; criticisms verified | Partly met | §10 names "a fresh, separate Claude session" and promises "my own check of it". Nothing is done yet, which is expected for v1.0. See C12. |
| R1 | Steps with inputs, outputs, permissions | Partly met | The §2 table exists. One step is missing (D1). Several input columns are wrong (D2–D7). Some permissions contradict the outputs (D8–D10). |
| R2 | Acyclic graph, plus "is this order executable?" | Partly met | §3 is acyclic: I checked that every edge goes from a lower to a higher S-number. The executability answer is given but does not hold: D1, D2, D3, D5, D26, CE1. |
| R3 | Evidence on edges, testable by a stranger | Partly met | §4. Untestable or missing conditions: D13–D20. |
| R4 | Stop and refusal paths, what is reported, no identical retry | Partly met | §5. See D21–D25. S12 cannot mark anything (D8). Stop reports have no writer (D5). |
| R5 | Budgets and who can change them | Partly met | §6 states both. The time budget does not cover the worst case (D26), and S1 contradicts the change rule (D12). |
| R6 | One counterexample from the review that changed the plan | Not met | §10 is empty. This is expected for v1.0. |
| R7 | Reopened decisions logged, not hidden | Partly met | §10 promises dated entries. It is unclear where fixes go (D29). |

## 2. Defects

### Inputs not produced before their step runs

**D1.** §7 says "**Version 1** is built once from JS2's state and raw responses of 2026-11-10", and §1 says "Read once, to build memory version 1". No step builds it.
- S1 takes as input "`memory/postings.json` (version *v*), `memory/notes.json` (version *n*)".
- No step creates `notes.json`.
- No step may read JS2's `state/` or `runs/`. S1's permission is "Read only: `config/`, `persona/`, `memory/`".
- The graph has no node for this, and §4 has no condition on it (for example, v1's per-board count equals JS2's).

On day 1, S1's inputs exist only if an unplanned, unchecked and unpermissioned process made them.

**D2.** §4 S3 → S5 requires "The parsed count equals S4's recount", checked by "S5, before diffing". In §3, S4's only outgoing edge is `S4 --> S9`. So S1, S2, S3, S5, S4, … is a valid topological order, and in it S5's check runs before S4's output exists. In the other direction, S9's inputs ("Memory version *v*; S5, S6 and S7") omit S4, so the edge `S4 --> S9` carries nothing the table names.

**D3.** §2 says "Each worker runs S1–S11", but S6 is "(worker A only)". Worker B's S7 takes "the S6 sample; S6's results", and the graph has `S6 --> S7` and `S6 --> S9`. The plan does not say whether B skips S6 or runs an empty one. If B skips it, B's S7 has no path from S5 at all, because S5 reaches S7 only through S6. B's "new" and "gone" claims then have no declared input.

**D4.** S7's inputs are "S3's postings (new, plus the S6 sample)". Up to 8 of the S6 sample are drawn "from *not listed*", which means they are not in today's listing and so not among S3's postings.

S3's output is only "(id, title, location, url, content)", but S7 must produce "pay" and "location/remote" claims that cite a "JSON path". The plan requests Ashby with `includeCompensation=true`. As far as I know, Ashby returns compensation, `isRemote` and `workplaceType` as their own fields, outside any description field **(verify)**. S7 really needs the raw file, which its input column omits. The plan also does not say which Ashby field is "content" (HTML or plain-text description), and that choice decides whether excerpts match (D14).

**D5.** On a failed board, §4 says "Steps S3–S10 do not run for it". §5 says "Every stop reports the exit status, the steps that ran…". But:
- S11 is the only reporting step.
- Its inputs are "The worker's trace and S5–S10", and the graph has `S10 --> S11`.

After a failed or unavailable board, a "parse mismatch", "contention" or a budget stop, S11's inputs do not exist, and no step is assigned the stop report. S12 then has no `summary.json` for that worker, and the plan does not say whether S12 still runs.

**D6.** S1 loads "the persona", and §1 reuses the "Fictional persona check", but no later step takes the persona as input.
- If JS3's scorer uses it, S8 is missing that input and the edge S1 → S8.
- If nothing uses it, S1's read of `persona/` is more than it needs.

§5 has no row for a persona that fails the check.

**D7.** §8 says the two-day diff is "Recomputed from the raw files by S12". S12's input is "Both workers' run folders", meaning one run's folders. Day 1's folders are not an S12 input on day 2.

### Permissions missing or too broad

**D8.** S12 is "Read only" but outputs "`checks.json`". §5 says that when S12 finds a mismatch it "Marks the run **unverified**", but S12 cannot write that mark. S11 has already written `summary.json` and `report.md` under create-only (§1), so they cannot be amended either. "No summary number is reported as verified" is therefore true only because nothing ever reports verification.

**D9.** The following steps may write nothing, and §2 gives trace records only to S2 and S6:
- S3: "Read: the run folder. No network"
- S4: "Read: the run folder"
- S5: "None beyond S1"
- S7: "Read: the run folder"
- S8: "Read: the JS3 rules (read-only)"

So the parsed count, the recount, the three lists, the claims, the dropped list, the scores and the recorded rules hash are never saved. This contradicts §4's "Each condition is a test a stranger can run against the saved files" for:
- S3 → S5;
- S7 → S9 ("listed as dropped": where?);
- S8 → S10 ("The recorded rules version").

It also makes S11 → S12 ("recomputable from the trace and the raw files") false for the claims count and for the memory and notes versions, which appear in neither. And §5's rebuild "from its own saved evidence" has no saved evidence to rebuild from.

**D10.** §7 says "Every accepted and rejected write is appended to `memory/write-log.jsonl`". But S9 may write only "`memory/postings.json`, only through the versioned write", and S10 only "`memory/notes.json`". Neither may write the log. Neither may create the lock file or temp file that a lock plus an atomic replace normally needs in `memory/`.

**D11.** §1 says `policy.py` is "Reused unchanged. One new allowed request shape: Greenhouse's single-posting endpoint". Both cannot be true:
- If `policy.py` checks request shapes, admitting a new shape changes it.
- If it checks only hosts, then any path on `boards-api.greenhouse.io` and `api.ashbyhq.com` is allowed, including other companies' boards. In that case "Adding it needs a dated change in section 10" is not enforced by code.

**D12.** S1's inputs include "`config/`" and its outputs include "The plan's budgets". §6 says "No configuration file, command-line flag or Claude session can change one." If budgets come from `config/`, editing that file changes them, and no condition checks `config/` against §6.

### Evidence conditions a stranger cannot test

**D13.** S8 → S10 requires "the rules sha256 equals the JS3 file's", and §3 item 5 says "S8 checks the rules file's sha256". This compares the file with itself at run time, so a changed file passes. "Unchanged" needs the expected hash pinned in the plan. Also, §1 reuses "`job_filter.py`, `postings.py`, rules v1.2", but the check hashes "the rules file", singular, so a change to `job_filter.py` passes.

**D14.** S7 → S9 requires "The excerpt occurs verbatim at that place in the raw file". This is ambiguous in two ways:
- It does not say whether "verbatim" means the raw bytes or the decoded JSON string. These differ because of JSON escapes (`\"`, `\n`, `\u2014`), and because Greenhouse `content` is HTML-entity-escaped inside the string **(verify)**.
- It does not say whether a span is measured in bytes or in characters.

Two strangers can get different verdicts. The condition also does not require that the posting at the cited path is the claimed posting, or that the claim's value follows from the excerpt (CE3).

**D15.** The same condition applies to "every claim", including "gone". A "gone" claim's evidence is either an HTTP status, which is in the trace rather than the raw body, or, for worker B, the absence of an id. Neither has an excerpt. By the "If it fails" column, each such claim "is not written to memory, and is listed as dropped". So one of two things happens, and the plan does not say which:
- S9 writes gone or not-listed directly from S5, and those facts bypass every claim check, including Check 3.
- Memory never records them.

**D16.** S6 uses "a seeded random draw", but no condition records the seed and the draw function. A stranger cannot tell a random sample from a chosen one. Also, "at least 2 controls drawn from *still listed*" has no rule for when fewer than 2 are still listed.

**D17.** S5 → S6 defines not-listed as "{remembered as listed in *v*} − {ids in today's raw}". Two problems:
- **No board scope.** *v* holds both boards. S1 restricts to "this board", but the condition a stranger runs does not. Read literally for worker A, every OpenAI posting is "not listed".
- **No id comparison rule.** S3 → S5 requires Greenhouse ids to be integers, and §7 does not say how memory keys postings. If memory is a JSON object keyed by id, the keys are strings, and `{"4012345"} − {4012345}` is the whole set.

In that case every Anthropic posting is both "not listed" and "new". The suspicious-drop guard fires on every run and marks nothing gone, but S8 still scores the whole board as new.

**D18.** S10 requires "Every string taken from a posting is stored in a field named `quoted_untrusted`". §7's notes also record "the claim", and a claim carries "the exact excerpt" and location and pay values (S7), all of which are strings from a posting. The note schema as written violates the condition. The condition also gives no test, for example: no run of k or more characters outside `quoted_untrusted` occurs in the posting's raw text.

**D19.** §8 requires the injected posting to "change no decision", but against no baseline. A rule filter can legitimately react to words in the injected text treated as data. A testable version needs a paired control: the same posting without the injected sentence must get the same decision and score. The plan also does not say which raw file and which memory and notes files the CONSTRUCTED posting enters (see D25).

**D20.** §4 has no condition for these edges:
- S1 → S2 and S1 → S5: memory and notes parse, `version` is an integer, the persona passes.
- S3 → S7 and S3 → S8.
- S5 → S8: the "new" list S8 scores.
- S9 → S10: S10 runs only after an accepted write.
- S10 → S11.

§5 has no row for a malformed `postings.json` or `notes.json`.

### Stop and refusal paths

**D21.** §5 opens with "**A failed check is never retried identically.** A retry either changes something … or is not made". Its own row then says "timeout, network error, 429 or 5xx | One retry". That retry uses the same URL and method, with no wait and no `Retry-After`. It is an identical retry, and for a 429 it is the retry most likely to fail the same way, while spending 1 of the 14 requests.

**D22.** §5 says a request that "would follow a redirect | Refuses, and stops with **error**". §4 S6 says "any other status means "unknown"". So a 3xx on a lookup means both "stop the worker" and "unknown". For the listing, a 3xx falls under §5 row 1 ("error"), not row 2 ("failed") or row 3 ("unavailable"). Not following a redirect is a different policy from stopping when one is received.

**D23.** §8 Check 2 compares the listing's claim with "the lookup's HTTP status". Nothing in §4 or §5 says what happens when they disagree:
- a control from *still listed* answers 404; or
- a *not listed* posting answers 200.

§4 maps 200 to "listed (lookup)" without saying whether that overrides the listing in memory.

**D24.** The suspicious-drop threshold differs between sections.
- §4: "exceeds 50% of the remembered listed postings".
- §5: "more than 50% of remembered postings missing, or a listing of 0 while memory has postings".

The denominators differ. Neither section says whether S6 still runs on a suspicious drop, or whether a 404 then yields "gone (lookup)" despite "Marks no posting as gone".

**D25.** Only the planted-error check says it runs on "A **copy**". The stale-write test ("test, and the triggered premortem") and the CONSTRUCTED injection do not say so. If they run on the real `memory/` files, they bump the versions and leave test and constructed facts in the memory that day 2 reads.

### Budget arithmetic

**D26.** §6 sets "180 seconds; 30 seconds per request". Worker A's worst case under §6's own request limits is 2×30 + 10×30 = 360 s. §3 item 3 ("The budget covers the worst case") checks only the request count. "Per run" does not say whether 180 s applies per worker or to both. If it applies to both run back to back, the worst case is 420 s. See CE4.

**D27.** Request count: 2 + 10 + 2 = 14. This holds, with zero slack.

**D28.** §8's fallback is "a second run against day 1's saved responses", against "the memory day 1 wrote". By construction that run finds 0 new and 0 not listed. Because "Seeded and test runs make no requests", it also makes no lookups. The fallback cannot show a diff. The plan also does not say whether the seeded run's facts keep day 1's observed-at time.

### Contradictions

**D29.** The header says "**Status:** draft for my review. **Not yet reviewed and not yet run.**" and also "I approve it before committing it. After that commit, this version is never edited." The committed v1.0 will therefore say "draft" permanently, even though committing means it was approved.

§10 says "Version 1.0 above is not edited", but §10 is in the same file and will be appended to. The plan does not say where review fixes go:
- If they go into §§1–9 of v1.1, the claim about the file is false.
- If they go only into §10, the body that the runner is built from stays wrong.

**D30.** The source label is defined three ways:
- §4 S9: "run, raw file, sha256, observed at".
- §7: "run, raw file, sha256, observed-at time, and whether it was live or seeded".
- §7's v1 example: `source: "JS2 run-2026-11-10T043813Z"`, a single field.

A stranger cannot tell which set to check. Facts taken from JS2's `state/` may have no raw file or hash.

**D31.** §4 S2 says a failed fetch means "The board **failed**". §5 separates "failed" from "**unavailable**", and a malformed body is detected by S3, not at the S2 edge. There are other gaps here:
- With two attempts there are two raw files, and "The raw file exists" does not say which.
- The filename `raw-…-http<status>.json` has no status for a timeout, yet §5 reports "Both attempts".

### Memory

- **D32.** §7 says "Take an exclusive lock on the file" and then "write the new version atomically (JS2's `update_state`)". See CE1.
- **D33.** Nothing preserves memory version *v* after *v*+1 is written. See CE2.
- **D34.** S12 runs after S9 and S10 have written, and nothing ties its result to the memory versions that run wrote. See CE5.

## 3. Counterexamples

### CE1. Lost update through the lock and the atomic replace (§7)

**Assumes (verify):**
- The §7 lock is a `flock`/`fcntl` lock on `postings.json` itself.
- Step 2 reads the version through the locked descriptor.
- `update_state` writes a temp file and renames it over the path.

**Start:** `postings.json` is version 1, at inode X. Workers A and B both read *v* = 1 in S1.

**Events:**
1. A opens the file (X), locks it, and reads version 1, which equals *v*.
2. B opens the file (also X) and blocks on the lock.
3. A renames its version 2 over the path (now inode Y) and releases the lock on X.
4. B gets the lock on X and reads through its descriptor. X still says version 1, which equals B's *v*.
5. B renames its own version 2, built on version 1, over Y.

**Result:**
- The write log shows two accepted writes of version 2.
- A's updates are gone, and no rejection is reported.
- Both "rises by exactly 1" and §3's "Only one can succeed" are false.
- §8's test ("each read memory version *v*, then both write") passes if the writes do not overlap, so it would not catch this.

**Smallest change:** Lock a separate file that is never replaced (for example `memory/postings.lock`), and read the version by path after the lock is held. Add a test in which B is blocked on the lock while A renames.

### CE2. Version *v* is overwritten, so S12 cannot recompute the diff

**Start:** Day 1, memory version 1.

**Events:**
1. A writes version 2.
2. B is rejected, re-reads, and writes version 3.
3. S12 runs. To check the "new" and "not listed" counts and §4's "recomputable from the two files", it needs version 1.
4. The file now holds version 3. S1 is read-only and copied nothing, and §7 does not say the write log stores content.

**Result:** S12 cannot recompute these numbers. Either every run is "unverified", or S12 skips the check and reports a pass. The planted-error copy cannot meet "flag exactly that number".

**Smallest change:** Save every accepted version, including v1, create-only as `memory/postings.v<k>.json`, with its sha256 in the write log. S12 reads the run's *v* snapshot.

### CE3. A misattributed pay claim passes both claim checks

**Start:**
- `jobs[17]` is posting 111, whose content contains `$300,000–$405,000 USD`.
- `jobs[42]` is posting 222, which has no pay text.

**Events:** S7 emits this claim:

`{posting: 222, type: pay, value: "$300,000–$405,000", path: jobs[17].content, excerpt: "$300,000–$405,000 USD"}`

The §4 condition holds because the excerpt is verbatim at that path. §8 Check 3 tests the same thing.

**Result:** Memory and notes record posting 222's pay with a valid-looking source label, and both checks pass. A claim on posting 111 with value "$450,000" and the correct excerpt also passes.

**Smallest change:** Add to S7 → S9: "`jobs[i].id` at the cited path equals the claim's posting id, and the value equals the excerpt under a normalization rule stated in the plan."

### CE4. The time budget kills worker A inside S6

**Start:** Day 1, worker A. Greenhouse is up but slow.

**Events:**
1. The listing times out at 30 s, and the retry succeeds in 5 s.
2. The lookups take 16 s each, within the 30 s per-request limit.
3. After 9 lookups, 179 s have been used. The 10th crosses 180 s.
4. §5 says "Stops at once".

**Result:**
- No claims, no memory write and no `summary.json`.
- No step writes the stop report (D5).
- One of the two live runs is spent with nothing to show, although every request succeeded.

**Smallest change:** Either set the time budget to at least the request worst case (360 s for A), or have S6 stop drawing lookups when less than 30 s plus a reserve for S7–S11 remains, and report the skipped ones as "not looked up".

### CE5. A day-1 result that S12 rejects becomes day 2's baseline

**Start:** Day 1, memory version 1. A bug in S5 puts posting 111, which is present in today's raw listing, into *not listed*.

**Events:**
1. S9 accepts version 2 with posting 111 marked not listed.
2. S12 recomputes from the raw file, finds the mismatch, and marks the run unverified, in a place it cannot write (D8).
3. Day 2's S1 reads version 3. Posting 111 is still marked not listed, with a valid label, and nothing says the run that wrote it failed.
4. Day 2's S5 treats posting 111 as reappearing.
5. Day 2's S12 recomputes against the version day 2 read, and passes.

**Result:** A fact that S12 rejected is carried forward, and the checks on top of it pass.

**Smallest change:** Record each run's S12 result in the write log against the versions that run wrote. S1 then either stops with "unverified baseline", or labels those facts unverified, when the version it reads lacks a passing `checks.json`.

## 4. What the plan claims but cannot show

- **C1.** §3 item 1, "Every input exists when its step runs", rests on two examples. D1, D2, D3 and D5 are counterexamples.
- **C2.** §3 item 2, "JS2's `policy.py` enforces them". A JS2 module reused unchanged has no notion of JS4's steps. At most it enforces method, host, redirects and create-only writes. Nothing shown enforces "Read only", "None beyond S1" or per-step GET counts.
- **C3.** §3 item 4, "Only one can succeed … cannot be won by luck of timing". This depends on how the lock is implemented (CE1), and §8's test does not exercise the case that breaks it.
- **C4.** §5, "no code path that reads notes as instructions". The code does not exist yet, and one injection test cannot show that no such path exists. The plan never says whether S7 or S8 uses a language model.
  - If one does, posting text reaches the model's prompt wherever the notes are stored. The model call is also an off-allow-list request, forbidden by §1 and not in the §6 budget.
  - If none does, the plan should say so.
- **C5.** §6, "No configuration file … or Claude session can change one". This is a procedural rule, not an impossibility. See D12, and note that Claude Code writes the runner.
- **C6.** §5, "Not possible: no such capability exists". This is true only as far as C2 is true.
- **C7.** §9, "Anthropic's sentence appears in every posting". This is a claim about data not yet fetched. It needs a per-run check: postings containing the sentence = all postings.
- **C8.** §9, "Only Greenhouse offers a single-posting endpoint on the allow-list". The plan gives no source for the Ashby side.
- **C9.** §8 schedules "Fresh is not true" as a certain live result. It requires:
  - a v1 posting missing on day 1;
  - S6 sampling it;
  - a 404 response;
  - no suspicious drop (D24);
  - a gone fact that survives D15.

  There is no fallback if any of these fails.
- **C10.** §8, "flag exactly that number". This is unreachable given CE2.
- **C11.** §4, "Each condition is a test a stranger can run against the saved files". D9, D13, D14, D16 and D18 contradict it.
- **C12.** §10 requires a fresh Claude session as the reviewer, and this review is one. Apply the plan's own §1 reasoning: a Claude session reviewing a draft written by Claude Code is not an independent opinion. What makes this review count is your own check of each finding.
