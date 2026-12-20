# Review by a separate Claude session (claude -p, no tools), received 2026-12-20T01:32:53Z (start time)

Session e16f9fae-e6ba-49fc-961b-622ee0a99d29, cost USD 0.7582258000000001. Prompt: review/final-review-prompt.txt. Unedited answer below.

# Review of the final-project submission

All quotes come from the files provided. I had no repo access.

## Findings

### 1. HIGH: An approval can be forged without the passphrase, and `check` would accept it

**Quote** (`agent/final.py`, `check()`):
```python
if os.path.exists(secret_path()) and rjson(secret_path())["hash"][:12] != rec.get("passphrase_id"):
    reasons.append("P2: the decision was not made with the passphrase now set on this machine")
```

**Problem:**
- `check` never verifies that a passphrase was typed. It only compares a 12-hex string in the record with the stored hash prefix.
- That string is published in the committed record: `"passphrase_id": "8f501e7e1de9"`.
- A decision record is plain unsigned JSON in `runs/approvals/`.
- `Policy.check_write` allows any write under `runs/` ("only inside `runs/`"). So the agent's own permission policy lets it write decision records and `runs/final-state/memory.json`.
- If the secret file is absent, P2's passphrase test is skipped entirely.

Anyone with write access to `runs/`, including Claude's shell, could write `{"decision":"approve","by":"yudan","passphrase_id":"8f501e7e1de9","fingerprint":<fp>,...}` and get APPROVED.

This contradicts:
- 01-brief: "Nothing is approved unless I typed the approval with my passphrase"
- 05-gates P2: "the decision was made with the passphrase now set"

README "Not checked (6)" admits file-editing in general. It does not admit that the published ID is itself the whole credential check.

**What would show it:** Hand-write that record for a fresh live proposal and run `check`. Also add a unit test: a forged record with a correct `passphrase_id` must be REFUSED. It will currently fail.

### 2. HIGH: `set-passphrase` replaces the passphrase without asking for the old one

**Quote:** `wjson(secret_path(), doc)`. There is no check that a secret already exists, and `--as` defaults to `"yudan"`.

**Problem:**
- Whoever reaches an interactive terminal can reset the passphrase, then `decide` with the new one.
- P2 then passes, because the new decision matches "the passphrase now set".
- The step needs no file editing, only the sanctioned command.
- The README's "To try the gate on your machine" instructs a stranger to do exactly this. On a shared checkout it would silently replace the approver's secret.

**What would show it:** Run `set-passphrase` twice. Confirm the second run succeeds without the first passphrase, and that old approvals now fail P2 while new ones pass.

### 3. HIGH: README claims the approve → APPROVED path is unit-tested; no test reaches it

**Quote:** README: "The approve → APPROVED path on a live proposal was not run … It is covered by unit tests on fixtures only."

**Problem:**
- Fixture proposals can never be approved (P4). `test_fixture_run_can_never_be_approved` asserts exactly that.
- Every `check` test in `tests/test_final.py` asserts REFUSED.
- So nothing exercises the APPROVED branch: P2/P3/P5 on an approve record, or writing `approved-shortlist.md`.
- The system's only positive outcome has never executed, either live or in the tests shown.

**What would show it:** Run the suite with coverage and look at the `verdict = "REFUSED" if reasons else "APPROVED"` branch and the `approved-shortlist.md` write. Or grep the 155 older tests for a call that yields `"APPROVED"`.

### 4. HIGH: The commit order does not prove the order of work

**Quotes:**
- FINAL-PLAN: "the commit order proves the order of work"
- README: "`60ca89e` at 19:33; code `03e0d98` at 19:36"

**Problem:**
- Three minutes separate a "tests fail (no code)" commit from ~400 lines of `final.py` and `rules5.py` with 184 passing tests. That is consistent with code already existing in the working tree when the plan was committed.
- Commit timestamps are also author-settable.
- The tests encode internal details that are odd to know before the code exists: `write=False`, `limits=`, `p["scope"]["partial"]`, `"lookups_used"`, `failing_items`, and the `"P7"` reason string. (`run()` taking both `limits_override` and `limits`, and needing `globals()["limits"]`, does fit code bent to match a prewritten test.)
- The evidence is ambiguous. "Proves" is too strong.

**What would show it:**
- `git show --stat 60ca89e` and `git cat-file -p 60ca89e` (author vs committer dates).
- Any saved output of the failing test run at 00:33. None is listed in the evidence table.
- Claude session logs showing when `final.py` was first written.

### 5. HIGH: Memory already held 3 rejections before the first final live run, with no gate behind them

**Quote** (`runs/final-live-20261219/loop.jsonl`, first line): `"memory_version": 1, "remembered_rejections": 3`

**Problem:**
- The live memory `runs/final-state/` is new in the final project. By FINAL-PLAN §1-D, JS5's gate "only recorded 'refuse' for the whole proposal".
- So these three entries were not written by `decide()` with a passphrase. Each needs `by`, `at`, `fingerprint` and `n` to render a skip reason, and someone or something wrote them directly.
- No document mentions this seeding. It shows R-MEMORY's contents do not come only from the gate. It also changes the live run's skip counts (presumably JS5 #1, #4, #9).

**What would show it:** `git log -p runs/final-state/memory.json` and the content of version 1.

### 6. HIGH: The headline "No rule caught that; I did" overstates the human review

**Quotes:**
- README: "**No rule caught that; I did.**"
- Sign-off: "Item 9's 'U.S. Person Required' I found myself, after Claude pointed out that the sentence I had in mind was in item 9, not item 10."
- Decision note: "1-6 judged as in JS5"

**Problem:**
- The human gate nearly attached the disqualifier to the wrong item. The correction came from the same assistant that built the system.
- Six of ten items were not read against the fingerprinted text.
- This contradicts the brief's criterion "after seeing exactly what is fingerprinted". The code cannot enforce that criterion: `--confirm` needs only the 12-character prefix printed on the sheet, and the sheet shows keyword sentences, not full text.

**What would show it:**
- Diff today's stored text of items 1–6 (`proposal.json`) against the JS5 texts that were judged.
- Check whether items 1–6 are even the same postings as JS5's accepted #2, #3, #5, #6. The keys need comparing.

### 7. MEDIUM: The "independent check" is the v5 rule run again on the same stored text

**Quotes:**
- 06-premortem: "Caught by an independent check … a different step, run at a different time"
- FINAL-PLAN §4: "**Independent check.**"

**Problem:**
- `check` calls `R.deadline`, the same function R-DEADLINE uses, on the text the run stored. It does not re-fetch the text; the liveness re-check returns status only.
- In the controlled failure, the trigger is `--rules v4`, which simply lacks the deadline rule, seeded with the exact text the rule was written from.
- Catching it is guaranteed by construction. The only independence is the date.
- The limit is acknowledged ("shares the date-reading code"), but the word "independent" is still used as the headline.

**What would show it:** Seed the controlled failure with a closed deadline in a format absent from `rules5.DATE`, such as "Dec. 11", "11 December 2026" or a date without a year. The check will pass it.

### 8. MEDIUM: The controlled-failure unit test cannot fail if the predicted failure does not happen

**Quote** (`tests/test_final.py`):
```python
if key in [it["key"] for it in p["items"]]:          # the failure happened as predicted
    r = FN.check(bad, ...)
```

**Problem:** If v4 stops proposing the closed posting, the `check` assertions are silently skipped and the test still passes. 06-premortem cites this test as "the same failure as a unit test".

**What would show it:** Change the fixture so v4 skips it, for example by giving it a non-US location. The test stays green.

### 9. MEDIUM: A live run with `--rules v4` is approvable and drops R-MEMORY, R-DEADLINE and R-DEGREE

**Quotes:**
- `a.add_argument("--rules", default="v5", choices=["v5", "v4"])`
- In `outcome()`, memory is applied only `if rules == "v5"`
- P4 checks mode, boards and partial, never `scope.rules`

**Problem:**
- An item the approver rejected comes back under v4 on a live run, and that proposal can be APPROVED.
- `check` re-applies only deadline and location. It does not re-apply degree, citizenship or memory, so P6 cannot catch it.
- This undercuts 01-brief: "No posting I would reject reaches me twice."

**What would show it:** Run `run --run x --rules v4` live, confirm the rejected Palantir key returns, then `check` after an approve.

### 10. MEDIUM: A run that misses a board is not marked partial and can be approved

**Quotes:**
- `"partial": exit_reason == "budget-exhausted"`
- Non-200 and parse-failed boards just `continue`

**Problem:**
- If Palantir returns 500, or a board is refused, the proposal lists 3 boards, `partial=false`, and P4 passes, since it only checks that the listed boards are a subset of the allowed ones.
- This conflicts with P4's stated intent: "not every board was read".

**What would show it:** Run a fixture with one `lookups`/board file missing or returning 500. Inspect `scope.partial` and the P4 reasons.

### 11. MEDIUM: The 180-second limit does not bound the run

**Quotes:**
- 03-action-surface: "at most 12 requests and 180 s per run"
- The time check sits only before each board fetch.

**Problem:**
- Each fetch has a 30 s timeout. DECIDE took 13.7 s live (2.8 → 16.5). ACT lookups and `check --recheck` lookups never check time.
- The worst case is far above 180 s. It is never tested, and the README admits it was never hit.

**What would show it:** Use a fake fetcher that sleeps 25 s per call, with 4 boards and 10 lookups, and measure wall time.

### 12. MEDIUM: Running out of lookups turns candidates into "skipped" and misreports the exit

**Quotes:**
- `ok = liv["status"] == 200 or (liv["kind"] == "listing-only")`
- In fixture mode, an exhausted budget gives `"status": None` and the candidate is skipped with `"liveness: not-checked …"`

**Problem:**
- Unchecked candidates are recorded in `skipped` rather than `queue`, which inflates the skip count.
- The exit becomes `finished` rather than a budget exit, though the attention budget was not filled.
- `listing-only` items, Ramp items 2 and 10, are treated as live with no lookup at all.
- On approval, the re-check only fails `kind == "lookup"` with a non-200 status, so listing-only items are never liveness-checked.
- 04-plan's "live lookup of each posting's own URL" is not true for Ashby.

**What would show it:** `test_lookup_budget` with `max_lookups=4`: inspect `p["skipped"]` and `out["exit"]`.

### 13. MEDIUM: A transcript shows an exit code the code cannot produce

**Quotes:**
- `return 0 if r["verdict"] == "APPROVED" else 1`
- `runs/terminal/gate-checks-after-decisions.txt` shows `"verdict": "REFUSED"` followed by `exit=0`, twice
- The controlled-failure transcript shows `exit=1` for the same kind of verdict

**Problem:** Either the transcript was edited or assembled, or the exit status was captured from another command. Either way, the claim "Every result below came from a command I can rerun" is weakened for this file.

**What would show it:** Rerun `check --run final-live-20261219` and print `$LASTEXITCODE`. Then look at the script that produced the transcript.

### 14. MEDIUM: Evaluation protocol changed after it was fixed in advance

**Quotes:**
- FINAL-PLAN §3: "Deadlines in them are judged against the run date of the eval, which is stated in the output."
- EVAL-FINAL and `evalfinal.py`: "Each row is judged on the date I labelled it (as_of)"
- RESULT.md does not state per-row dates.

**Problem:**
- The change is not disclosed as a deviation from the pre-committed plan.
- It matters: judged at the eval date, other JS3 rows with past deadlines could flip.
- It also makes JS5 #9 flip "correctly" at `as_of` 2026-12-13.

**What would show it:** Rerun `evalfinal` with `as_of = 2026-12-20` for every row and compare the changed-row counts.

### 15. MEDIUM: The brief says postings are removed when the system can *prove* them wrong; its own numbers contradict that

**Quotes:**
- 01-brief: "removes what it can prove is wrong"
- README: "removes postings it can show are wrong"

**Problem:**
- Dev: JS3 rows 2 and 30 (Y) are not proposed.
- JS3 row 52 is skipped by R-DEGREE "for the wrong reason". So is one of the 10 live R-DEGREE firings (E4).
- Only 30 of ~1,250 skips per run were ever labelled.

**What would show it:** Label a random sample of 50–100 skips from `proposal.json → skipped` and count wrong skips.

### 16. MEDIUM: R-DEGREE and R-DEADLINE regexes are broader than the plan says

**Quotes:**
- `GRAD = re.compile(r"\b(master|M\.S\.|MBA|graduate\s+(degree|student|program)|Ph\.?D)", re.I)` has no trailing `\b`.
- `END` includes the bare word `by`.

**Problem:**
- Any "mastery", "Mastercard", "master data" or "Scrum Master" anywhere in a posting disables R-DEGREE.
- "Applications received by December 1, 2026 get priority review" is read as closed, though it is a priority date.
- `12/11/2026` is assumed to be month/day.
- None of these cases is in F-1 to F-11.

**What would show it:** Count live postings containing `master` without a degree meaning. Grep live texts for `by <date>` in apply sentences.

### 17. LOW–MEDIUM: Not every write goes through the policy, despite the docstring

**Quote:** `final.py` docstring: "Every fetch and write goes through agent.policy.Policy."

**Problem:** These writes have no policy check:
- `set_passphrase` writes `config/`, outside `runs/`.
- `approved-shortlist.md` is written by `wtext`.
- `decide` and the run write memory through `VersionedStore`.
- `evalfinal` writes `runs/eval-final/`.
- Fixture paths `os.path.join(fx, b[2])` are read unchecked.

**What would show it:** Grep for `wjson(`, `wtext(` and `.write(` without a preceding `check_write`.

### 18. LOW–MEDIUM: A decision is written before memory, and the two are not atomic

**Problem:**
- `decide` writes the approvals file, then `mem.write(change(data), v, ...)`.
- If the memory write fails (stale version, for example a concurrent run), the refusal record exists but the rejection is not remembered. The user is not told unless the exception surfaces.
- `--reject-items` is also accepted with `defer` and `escalate`, not only "refuse or defer" as the code's own message says. A *defer* is remembered as a permanent rejection.

**What would show it:** A test that bumps the memory version between `read` and `write` inside `decide`.

### 19. LOW: Escalation has no owner and no step

**Quote:** 01-brief: "authorisation wording is escalated, never decided"

**Problem:**
- Escalated postings get one line on the sheet and a key list in `check` output.
- No command resolves them and no verdict depends on them.
- Since one live escalation was mislabelled, "no sponsorship" phrasing is the dangerous direction for an F-1 seeker. Item 9 shows it can be missed entirely.

**What would show it:** Trace where `escalated` is consumed after `run()`.

### 20. LOW: The data boundary understates the personal data kept

**Quote:** 02-data-boundary: "The agent does not extract, store separately or act on those names."

**Problem:**
- The full posting text, including recruiter and hiring-manager names, is stored in `proposal.json`, `FULL-TEXT.md` and `eval/labelled.jsonl`, all of which are submitted.
- Republishing board content is also a terms-of-use question the brief raises ("boards whose terms forbid automated reading") but never answers for these four boards.

**What would show it:** Grep submitted files for recruiter names or emails.

### 21. LOW: Exit code 2 means two different things

**Problem:** 04-plan says "2 no board refreshed". `main()` also returns 2 on any `Refused`, so a script cannot tell a gate refusal from an empty run.

## What I could not check from the documents alone

- Whether the git history (dates, authorship, the content of `60ca89e`) matches the README timeline, and whether tests actually failed at 00:33.
- Whether the held-out rows were really unopened while v5 was written. `labelled.jsonl` holds both sets in one file.
- The 155 older tests, and whether any of them reach APPROVED.
- `agent/policy.py`, `gate.py` (`lookup`, `fingerprint`, `offline_rules`), `store.py`, `checks.py`, `ats.py`, `filter.py`: whether the fingerprint really covers what 05-gates lists, and how `VersionedStore` detects stale writes.
- Contents of `runs/final-state/memory.json` (versions 1–4), `config/*.json`, `.gitignore`, `fixtures/`, `eval/*.jsonl`, `REVIEW-SHEET.md` and `FULL-TEXT.md`.
- Whether items 1–6 are the same postings, with the same text, that were judged in JS5.
- Whether the four boards' terms permit automated reading and republishing their text.
- Whether `approver-secret.json` was really left out of the zip, and whether `review/` (currently untracked) is in the submission.
- Whether `agent.linkcheck` checks what it claims, and the `DEMO.md` / `STRANGER-RUN.md` evidence.
- Whether the live outputs were produced by the code as committed (item 13 suggests at least one transcript was not raw).
- Who actually typed the passphrase. By the README's own admission, the system cannot show this either.