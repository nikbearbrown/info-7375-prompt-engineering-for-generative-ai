I found 10 problems. The most serious is a real gate bug: a simulated (SEEDED) proposal looks live to the gate, so it could have written the real approved list. I edited nothing. Line numbers are from the files as I read them.

## Findings, most important first

**1. The SEEDED recovery proposal looks live to the gate. Only a command-line flag keeps it out of `approved/`.**
- **Where:** `js5/seed.py:57-61` against `js5/gate.py:156-159` and `js5/gate.py:191-193`.
- **Evidence:**
  - `seed.recovery` copies the old scope unchanged, so `controlled-failure/recovery/proposal.json:4-6` says `run_id 2026-12-14T004551Z` and `source "live"`.
  - The only "SEEDED" marker is a top-level `label` key. `FINGERPRINTED` leaves it out (`propose.py:21`).
  - The A4 check (scope) tests only `scope["source"] == "live"`.
  - Without `--seeded`, the gate writes to `approved/apply-later-<scope.run_id>.json`, which is the real list's path.
  - `5-recovery-apply.txt:4,7` shows `PASS A4 source live` and A7 (the re-check) passing against live fetch 3.
  - So the same command without `--seeded` would have passed A2–A9. It would have written the SEEDED-derived 2-posting list into the real `approved/` file, with no SEEDED note in `about`.
  - A9 (single use) is keyed by fingerprint, not by the target file, and `write_json` uses `os.replace` (`common.py:50-55`). So it would have silently overwritten the real list.
  - Today it is blocked only because the SEEDED apply already used up `state/used/dcf10c20d9b4-…`.
  - The test at `tests/test_gate.py:148-156` covers a seeded *re-check record*, never a seeded *proposal*.
  - The reverse problem also exists: a `--seeded` apply on the real proposal (as run at 20:14:14) would mark the real approval used if it passed.
- **Why it matters:** APPROVAL.md says a proposal comes from one live fetch (§1), says A4 requires a live run, and promises the list is written once. In fact a simulation can reach the real artifact, guarded only by one CLI flag. The recovery review sheet also calls it a "live run" (`recovery/review-sheet.md:7`). It says "9 in this review, 34 wait" (`:10`), which adds up to 43, not 44.

**2. "Changed on the board" (A7 CHANGED) has no test and no demo, but the docs say it does.**
- **Where:** `controlled-failure/README.md:52-54` against `tests/test_gate.py:113-123` and `gate-evidence/3-one-posting-changed-REFUSED.txt:6,11`.
- **Evidence:**
  - The README says the changed-posting case is shown "in the tests (`test_a_posting_changed_after_my_yes…`) and the one-posting demo".
  - That test edits the *proposal file's* location, which is an A2 failure (fingerprint mismatch).
  - The demo also edits a proposal copy, and its A7 line *passes*.
  - Nothing exercises the branch in `recheck.py:61-66` where an approved id is present but its `raw_job_sha256` differs.
- **Why it matters:** APPROVAL.md:47-48 names "changed on the board (A7)" as a stop condition. Half of A7 is unverified, and the test name suggests otherwise.

**3. The "dead posting" counts as caught by the re-check only because of how it was selected.**
- **Where:** `js5/evalset.py:59-61` and `js5/evalset.py:92-98`, against `FINDINGS.md:37-40`, `CLAIMS.md:36` (C6), `README.md:64` and `packet/07-evidence.md:12`.
- **Evidence:**
  - The item is *selected* because it is not in today's list.
  - It is then "re-checked" against the same list, and reported `GONE`.
  - `propose.py:45` builds batches only from today's run, so this posting could never be in a batch.
  - A7 re-checks only the approved items at apply time (`gate.py:171-173`), so the gate's re-check never saw this posting.
- **Why it matters:** F4 says "Without the gate's two additions, the pass line would fail." That is false for this item. The "8 stopped only by the re-check or the flag" should be 7, all by the flag.

**4. FINDINGS F4's counts disagree with the eval records.**
- **Where:** `FINDINGS.md:41-42` and `FINDINGS.md:49`, against `eval/RESULTS.md:30,32,35,39` and `eval/results.json` (`"flag": null` at lines 275, 310, 363, 438).
- **Evidence:**
  - F4 says "the **five** 'Security Systems Engineer' postings" and "the flag's **19 of 19**".
  - The records show **four** such rows, all with no flag.
  - So the flag caught **15 of 19** authorization items.
- **Why it matters:** this is the only accuracy number given for the flag, and it overstates it. It also contradicts F4's own "flag misses Active TS" paragraph.

**5. APPROVAL.md committed to "one live fetch today"; the run made three.**
- **Where:** `APPROVAL.md:11-12`, `packet/04-plan.md:12` and the fetch 1 note "(one fetch…)", against `README.md:13,62,67,70` and `packet/05-gates.md:11`.
- **Evidence:**
  - A7 (`APPROVAL.md:43`) itself requires a second fetch after the decision. The pre-registered choice could never work under the doc's own rule.
  - The change is not listed among the replanning triggers (`packet/04-plan.md:30-34`).
  - Related count error at `README.md:74`: "12 requests to the three boards (plus the … missing board)". The records count 4 requests per fetch *including* the 404 board (`jobs/runs/2026-12-14T012158Z.json:23,137-140`). That is 9 to the boards plus 3 to the missing one.
- **Why it matters:** a budget written down before the run was tripled without an amendment, in the document whose main claim is that it was written first.

**6. A1 (who decides) is checked only at `decide`; `apply` trusts two fields in a JSON file.**
- **Where:** `js5/gate.py:133-140` and `js5/gate.py:164-166`, against `claims_check.py:110`, `README.md:29` and `REGISTER.md:36,49`.
- **Evidence:**
  - `apply` accepts any `decision-<fp12>.json` that says `decided_by: "Varnika M"` and `terminal: true`.
  - Any process with write access can skip `decide` entirely; no fake terminal is needed.
  - `_who` checks only `stdin.isatty()`.
  - The A5 line printed on every apply ("by Varnika M, terminal True") looks like verification but just echoes those fields.
  - C15's claim text in `claims_check.py` has no caveat.
  - `gate-evidence/4…:4-11` shows the A1 refusal only on the SEEDED replay copy. The real proposal was refused earlier, as "already decided".
  - To be fair: `APPROVAL.md:37` and `packet/03:23-25` admit this is a speed bump.
- **Why it matters:** REGISTER §3 lists "approve on my behalf" as enforced by **code**. The code that writes the list never checks it.

**7. The real apply's success is not among the recomputed claims, and CLAIMS.md says the checker reads a file it doesn't.**
- **Where:** `CLAIMS.md:21,42,52`, against `js5/claims_check.py:22-27` and `js5/claims_check.py:97-100`.
- **Evidence:**
  - CLAIMS.md says the gate log feeds C12, and that "my real apply passed" now cites `state/gate-log.jsonl`.
  - The checker never opens the gate log.
  - None of the 15 claims says the real apply passed A2–A9.
  - `runs/2026-12-14T004551Z/` holds only the refused replay record; F6 is honestly disclosed.
  - `latest()` returns the *first* match, not the latest.
  - The glob `apply-*Z.json` would not match the new `-2` file names.
- **Why it matters:** the folder's key result, that the list was legitimately written, rests on a console transcript and a log line that no check reads.

**8. Human steps are claimed but not shown.**
- **Where:** `README.md:45`, `packet/03:11` and `packet/05:11`, against the run records' `"approvals": []` (`jobs/runs/2026-12-14T012158Z.json:156`).
- **Evidence:**
  - The only trace of "approved by Varnika M" for each fetch is the `--note` string, which is typed by whoever runs the command.
  - The chat transcripts are excluded (`README.md:95`).
  - Fetch 3 started at 01:21:58, and the recovery apply, real apply and replay all ran at 01:22:01 (gate log lines 6-8). That looks scripted.
  - Who ran them is not said. "Who did what" points to `SOURCES.md`, which is missing.
- **Why it matters:** the folder can't show which steps a person took and which the assistant took.

**9. Files the docs refer to don't exist, so the link checker would fail.**
- **Where:** `README.md:18,20-21,75,88`, the navigation line in every `packet/*.md`, `packet/06:22-23`, `packet/04:27-28` and `js5/links.py:6`.
- **Evidence:**
  - Missing: `SOURCES.md`, `FRICTIONAL.md`, `packet/09-audit-note.md`, `packet/10-transfer-reflection.md`, and the raw review and judgments in `review/`.
  - `README.md:39` says `js5.links` confirms every link resolves.
  - 09 and 10 may be waiting on this review, but the README calls the packet "ten-document" and cites SOURCES/FRICTIONAL as existing.

**10. Claims about the fool attempts (deliberately tricky made-up postings) overstate what ran.**
- **Where:** `packet/06-premortem.md:17` and `README.md:64` / `packet/07:13`, against `eval/results.json:554-563`, `js5/evalset.py:123-129` and `eval/constructed.json:2`.
- **Evidence:**
  - The premortem says C5 "reached review and could not write a decision". C5 only went through the filter and the flag; it was never in a proposal, and nothing tried to write a decision.
  - "As predicted": the expected outcomes were written by Claude Code from reading `rule.py` and `flags.py`. So 7 of 7 matching shows code reading, not an independent test.

## Checked and sound
- **Counts:** 1,057 = 718 + 309 + 30; 56 kept; 1,001 skipped (94.7%); 44 = 10 + 34; 7 flagged in the batch and 24 in the queue (31 total, matching `numbers.json`); all 44 are Palantir.
- **Fingerprint and expiry:** canonical JSON matches APPROVAL §3. The expiry check (`at < expires_at`) has a boundary test, and the re-check must start after the decision and before expiry.
- **Flagged items:** A6 holds at both `decide` and `apply`.
- **Decisions:** 3 approve / 7 escalate, then 2 / 7 for the recovery. The recovery rows have no `kept_from`, which supports "retyped".
- **Re-checks:** both re-checks pass all 10 items.
- **Gate log:** it matches every evidence `.txt` file and the README timeline.
- **Re-check independence:** `recheck.py` imports only the standard library.
- **Skip counting:** `close_call` never reaches the shortlist (`js3/filter.py:104`), so counting it as skipped is valid.
- **Tests:** there are 14, as stated.
- **SEEDED labels** on the seeded run record and on `apply-later-SEEDED.json` are present.
- **Honest disclosures:** F6 and the REGISTER's notes on Git history and unread terms of use are candid.

## Not verified
- The folder is not a git repository here, so I could not check any commit hash or the "committed before" ordering claims.
- I could not read the `.gz` bodies, so the location-selection rule in `evalset.py` (`, [A-Z]{2}` under `(?i)` would exclude "City, UK"-style locations) is unconfirmed against the real data.
