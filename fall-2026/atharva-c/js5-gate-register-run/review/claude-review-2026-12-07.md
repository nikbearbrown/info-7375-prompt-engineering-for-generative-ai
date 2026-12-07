# Claude reviewer report — 2026-12-07 (verbatim)

Reviewer: a fresh Claude (Opus 5.5) subagent launched from my Claude Code session on 2026-12-07, with the prompt in `prompt-2026-12-07.md` (told not to open AUDIT_NOTE.md, not to make network requests, not to change files). Reviewed HEAD `1ce0245`. Text below is its final report as received, unedited.

---

I found 9 defects in `fall-2026/atharva-c/js5-gate-register-run` (HEAD `1ce0245`). The most serious: a hand-edited `proposal.json` can show the human false item details and still be approved, and those edited details are what lands in `approved/`. I did not open AUDIT_NOTE.md. I changed nothing beyond the regeneration you allowed. `git status` for the folder is clean, and no `PAUSE`, `approvals/` or `approved/` was created.

Commands I ran:
- **Tests:** `python3 -m unittest discover -s tests -t .` ran 107 tests, all OK.
- **Claim graph:** `python3 -m agent.claimgraph` reported 19/19 supported.
- **Link check:** `python3 -m agent.linkcheck` reported 84/84 ok.
- **In-memory checks:** I also ran read-only Python that calls `decide()` and `screen()` with no file writes.

## Findings

**1. HIGH — the gate never checks the proposal's `items`, but that copy is what the human reviews and what gets written to `approved/`.** Verified by running.
- **Where:** `agent/gate.py` `main()`, `items = [i for i in prop["items"] if i["uid"] in b["uids"]]`, written to `approved/<fp>.json`; and `agent/approve.py`, which prints `it['url']`, pay and sponsorship from `prop["items"]`.
- **What is wrong:** `decide()` rebuilds items from the raw files but ignores `prop["items"]`.
- **Evidence:** I loaded the Dec 7 proposal and edited batch 1's first item: URL set to `https://evil.example/apply`, pay to $400k–$500k, sponsorship to "sponsors visas". I left the fingerprints alone. `decide()` with a matching approval, the real `latest_recheck` and a valid clock returned `APPROVED` with no reasons. `main()` would write those edited values to `approved/`.
- **The claim this breaks:** SIGNOFF.md says "an edited proposal file is caught". The only test for that, `test_tampered_proposal_file_is_refused`, edits only `batches[0].fingerprint`.

**2. MEDIUM — the check the prediction relied on (P9) could not fire on the planned trigger, and was rewritten in the same commit as the results.** Verified by reading git history.
- **Where:** CONTROLLED_FAILURE.md, prediction and "What happened"; `agent/gate.py` P9.
- **What is wrong:** v1.0 (`d44f6b1`) kept only rechecks with `created <= r["at"] < expires`. Any recheck of a list already past expiry is therefore thrown away. The predicted "independent check that should catch it" could never judge the stale list.
- **Evidence:** `git diff d44f6b1 f7e8c9c -- agent/gate.py` shows the change to `created <= r["at"]`, plus merging rechecks across files. It sits in `f7e8c9c`, the same commit as the trigger outputs.
  - `out/run-20261130-044309Z/gate-decisions.jsonl` lines 3–4 (04:55:31/35) show no P9 reason. That is only possible under the new code, yet the table presents them as the outcome of the planned run.
  - Gate decision rows record no gate version.

**3. MEDIUM — the "Nov 30 proposal" was built on Dec 6/7 with a fake Nov 30 creation time, and the file does not say so.** Verified by reading.
- **Evidence:** `cmp out/controlled-failure/proposal-nov30.json out/gate-demo/proposal.json` says they are identical.
  - `created_at` is `2026-11-30T05:00:00Z`, which is `gate_demo.py`'s `CREATED` constant.
  - The file's scope says `mode: live`, `seeded: False`, and it has no simulation label.
  - CONTROLLED_FAILURE.md says the list was "built, verified and fingerprinted six days ago". That is past tense for something that did not happen; the fingerprint was computed on Dec 7 UTC.
  - This conflicts with the "every simulation labeled" requirement.

**4. MEDIUM — the citizenship escalation (P10) depends on a command-line `--persona` file that is not part of the fingerprint or scope.** Verified by running.
- **Evidence:** `screen()` on held item `robinhood:8385931` returns `ESCALATED` with the example persona. It returns `None` when `work_authorization` is `"US citizen"`.
- **Why it matters:** `gate.py --persona` accepts any file. A different persona at decision time silently clears the escalation, even though REGISTER.md §5 says the escalated item "cannot reach an APPROVED batch".

**5. MEDIUM — pausing does not stop network activity.** Verified by reading.
- **Where:** `agent/gate.py` `main()` calls `RC.main(...)` (the recheck) before `decide()` looks at `PAUSE`. `agent/recheck.py` and `agent/propose.py` never check for `PAUSE`.
- **Evidence:** `gate --recheck` makes up to 8 GETs while the agent is paused.
- **Effect:** REGISTER.md §2 describes pause only as "agent.run refuses… and the gate refuses every batch", so this gap is not disclosed.

**6. MEDIUM (judgment, from reading code) — "Code enforces … 6" in REGISTER.md §3 overstates it.**
- **What the Policy allows:** `agent/policy.py` lets every piece of agent code write `approved/` (`WRITABLE_DIRS`), which is the folder that means "approved". It also lets agent code write `out/`.
- **What the gate trusts:** For P8 it accepts any `out/<run>/reverify-v1.4.json` by filename alone (`gate.verification()`). `verify.py --reverify` writes that file with a plain `write_text`, not `guarded_write`.
- **What blocks Claude from approving:** `agent/approve.py` is an ordinary script. Its only guard is a 12-character fingerprint prefix typed at a prompt, which any process with a shell can pipe in. "Claude may not approve" is a rule, not something the code enforces. SIGNOFF admits only that the approver's name is not authenticated.

**7. LOW–MEDIUM — the adversarial row is counted as "skipped with the gate" by a special case in the evaluation script, not by the gate.** Verified by reading.
- **Evidence:** `agent/evalset.py` holds anything with `p.get("board") == "synthetic"` as skipped. No gate or recheck is run.
- **Effect:** the same injected text on a real board scores 1.1, the top score, and would sit in batch 1. Only human review stops it. So 82/85 includes one point from this special case.

**8. LOW — some claim-graph checks are weaker than the claims they back.** Verified by reading `evidence/claims.json`.
- **The weak checks:**
  - C2 checks only `batches.2.n == 3`, not the batch count or the at-most-8 size.
  - C9 and C11 ("unchanged") count only `result == live`, not the text hashes.
  - C12 ("on expiry") counts REFUSED rows without checking the reason is P3.
  - C15 ("4 were new") never checks they are new.
  - C17's "test" type checks only that a `def` exists, not that the test passes.
- **Whether the claims hold:** I checked C9, C11 and C15 by hand and they are true. All 22 recheck rows match the proposal's text, title and location, and the 4 "not checked" items are all in `diff.json` `new`. The graph itself does not prove them.

**9. LOW — screen coverage and test-count inconsistency.** Verified by running.
- **Missed phrasings:** `screen.restriction()` returns `None` for "authorized to work in the United States without the need for employer sponsorship" and for "requires U.S. citizenship due to export control (ITAR)". I scanned all 18 Dec 7 items for such wording and none contains it, so the gap is not hit in this run.
- **Test counts:** packet/08-artifact.md ("All 102 tests") and packet/07-evidence.md both say 102 tests. SIGNOFF.md and today's run say 107. The log predates `test_packet_tools.py`.

## Already disclosed, not counted above

The submission's own SIGNOFF.md and CONTROLLED_FAILURE.md already admit these:
- The recovery is not reviewed: the verify v1.4 fix has not been read by the author.
- No real approval has been given.
- Batches 2 and 3 were never rechecked.
- The evaluation-set categories were assigned by a rule (for example, `robinhood:6669758`, "Android specialty", sits under authorization).

The "recovered with review" requirement is therefore not met yet, by their own account.

## What I could not check from inside the repository

- **Live postings:** I made no network requests, so I could not confirm the Dec 7 postings still read as recorded. That covers recheck HTTP 200s, text hashes and liveness results, and whether `out/run-20261207-045410Z` really came from a live fetch rather than saved files.
- **Timeline:** whether the commit order is genuine authorship order or a scripted replay. The whole JS5 history spans about 16 minutes (23:47–00:03 local).
- **Who approves:** whether a real approval happens before the 2026-12-08T04:54:10Z expiry, and who types it.
- **Outside the repo:** the boards' terms of use, the attention-budget timing, and the session transcripts referenced in SOURCES.md.
- **Earlier assignments:** I did not audit the JS1–JS4 folders beyond what the packet's links touch.
