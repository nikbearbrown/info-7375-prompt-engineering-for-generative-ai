# Read-only Claude review (claude-opus-5-5, tools Read/Glob/Grep only, started 2026-12-21T01:39:13Z, 43 turns)

Verbatim result from audit/review-raw.json.

I found 8 problems, most serious first. The one with the most weight: 20/20 on held-out says little, because none of the held-out questions can trigger the failure the project is built around.

I didn't read `audit/predictions.md` or `audit/review-raw.json`, so your predictions didn't shape this review. I had no shell, so I didn't check commit hashes or rerun any commands. Everything below comes from reading the files.

---

**1. The held-out set has no question that can fan out, and most questions spell out how to compute the answer**
- **Where:** `eval/heldout.json` (all 20 questions); `CONTRACT.md:74`; `README.md:28`; `FINDINGS.md` F9
- **What's wrong:** `CONTRACT.md:74` promises held-out questions with "fan-out risk". None of the 20 needs `Invoice.Total` combined with a join to `InvoiceLine`.
  - H01 and H20 say "sum of invoice totals" and only need `Invoice`.
  - H02 dictates "sum of unit price times quantity over invoice lines".
  - Others give the exact output shape: "one 'First Last' column", "two-digit number ('01' to '12')", "Include ties".
  - Every question has `"ambiguous": null`.
  - The grader also accepts a lot (`gtsql/compare.py:55-59`). It tries every ordering of up to 8 answer columns, ignores extra columns, and allows ±0.011. So for a one-number question, the right number appearing in any column passes.
- **Why it matters:** F9 says the questions were "too easy". The real problem is narrower. The held-out set can't exercise the failure, the v1.1 fix, or the retry loop. So "20/20" (shown in bold) and "the retry loop made no measurable difference" are both untested, not just weak results.

**2. The v1.1 fan-out check only catches one way of writing the query, and the tests use exactly that way**
- **Where:** `gtsql/agent.py:42-49`; `tools/stage_failure.py:15-18`; `tests/test_contract.py:165`; `README.md:29`; `controlled-failure/README.md:58-60`
- **What's wrong:** The check only fires when the text contains `JOIN InvoiceLine` and `SUM(...Total)`. It misses:
  - `FROM InvoiceLine il JOIN Invoice i … SUM(i.Total)`
  - comma joins
  - `JOIN "InvoiceLine"`
  - SQLite's `TOTAL(i.Total)`
  - `SUM(i.Total*1)`

  The seeded query and the T12 test both use the one form the check matches. The "0 of 33 / 0 of 30" figure only measures false alarms; nobody measured missed cases.
- **Why it matters:** "Recovered (v1.1)" really means the check catches the exact string it was written for. The same mistake written another way would still pass the agent's own check.

**3. The human gate checks a name string, not a person**
- **Where:** `gtsql/review.py:70,77,79`; `gtsql/gate.py:51`; `packet/05-gates.md:17`; `SIGNOFF.md:15`
- **What's wrong:**
  - `approver` is whatever gets typed into a text box.
  - The fingerprint is printed in `review.html` and anyone can recompute it with `gate.fingerprint()`.
  - So anyone (or any process) can write a valid approval file.
  - The `seen: "every field on review.html…"` value is hard-coded in the page script, so it proves nothing about what was read.
  - `SIGNOFF.md:15` says Claude "ran every run", and nothing records who ran `publish`.
  - `gate.py:34` admits "Content identity, not a signature", but `05-gates.md` ("Who: exactly Riya Kapadnis") doesn't carry that caveat.
- **Why it matters:** The gate proves the content didn't change after approval. It doesn't prove that you were the one who approved.

**4. The review page doesn't show everything the fingerprint covers, and the approval note claims more than the page allowed**
- **Where:** `CONTRACT.md:124`; `packet/05-gates.md:16`; `gtsql/review.py:40`; `gtsql/harness.py:73,76`; H17 in `runs/20261220-heldout-live-3attempts/card.json:863`; `published/decisions/…json:8`
- **What's wrong:**
  - The fingerprint covers the whole of `log.jsonl`, but the page shows only its sha256, not the prompts, replies or metadata.
  - The card keeps only the first 10 rows. H17 has 26, so you saw 10.
  - Your note says "I checked whether all the agents results matched with the gold result". For H17 that wasn't possible, and the comparison repeats what the grader already did rather than adding an independent check.
  - `CONTRACT.md:96` says the report card shows both the 1-attempt and 3-attempt scores. The 1-attempt card was never put through the gate, and `REPORT.md` doesn't show it.
- **Why it matters:** "Approve only what this page shows" is weaker than "bound to everything the fingerprint covers".

**5. Revocation is claimed but can't happen, and single use is only per run**
- **Where:** `gtsql/cli.py:112-113`; `gtsql/gate.py:92-97`; `packet/03-action-surface-map.md:13`; `packet/05-gates.md:18`; `CONTRACT.md:127`
- **What's wrong:**
  - `cli publish` never passes a `revoked` list to `gate.publish`.
  - There's no revocation file or command, and none of the 7 T9 tests covers revocation.
  - The "used" marker lives in `published/<run>/used/`, so single use applies within one run's folder, not across all runs.
- **Why it matters:** "Stops counting when … it is revoked" describes code that doesn't exist.

**6. The "same yes on the 1-attempt card refused" test didn't use the same yes**
- **Where:** `published/gate-log.jsonl:3`; `packet/07-evidence.md:46`; `packet/05-gates.md:21`
- **What's wrong:** The logged `decision_id` is `…-1dli7rgk-x`, an edited record, not your approval. That edited file isn't saved in `published/decisions/`. All three gate-log entries share the timestamp 22:05:57Z, which suggests a script.
- **Why it matters:** The record shows that a changed fingerprint gets refused. It doesn't show what the docs say: that your actual approval was replayed against another card. And the input to that test can't be inspected.

**7. The hand check is less independent than "a third method, independent" suggests**
- **Where:** `tools/make_spot_check.py:13,17,38,62`; `eval/spot-check.json`; `README.md:26`; `eval/FROZEN.md:10`
- **What's wrong:**
  - Each card shows "Answer key says: …" before you count, so the check isn't blind.
  - Which rows appear is decided by SQL Claude wrote. For D10, the hard part (which invoices contain Rock) is the sheet's `ROCK` subquery, so your sum only checks the addition.
  - Q01's rows are pre-numbered by `ROW_NUMBER()`, so "59" was read off, not counted.
  - Your Q02 note says "i saw that the numbers match", so no count is recorded there.
  - D10, H13 and H04 each cover one slice. `README.md:26` reports "8/8 against raw rows" without that caveat.
  - `FROZEN.md:10` implies the hand check happened at the 2026-12-16 freeze; `spot-check.json:4` shows 2026-12-20T20:25Z.
- **Why it matters:** The gold SQL, the recompute and the spot-check sheet were all drafted with Claude. The human check is the only real defense against them sharing a mistake, and it's partly anchored to the answer key and partly done by Claude's SQL.

**8. The sign-off and claims graph say things are done that aren't**
- **Where:** `CLAIMS.md:4,8-20,22`; `SIGNOFF.md:21,36`; `packet/09-audit-note.md:3`; `README.md:80`
- **What's wrong:**
  - `CLAIMS.md:4` says "Riya judged each edge", but the judgment column is empty in all 13 rows. Line 22 still says "Unsupported claims: none left".
  - `SIGNOFF.md:21` lists "Audit findings: judged by Riya in packet/09-audit-note.md", but that file only says `AUDIT_PENDING`.
  - The signature is still `RIYA_SIGNATURE`, and the README demo is still `DEMO_PLACEHOLDER`.
- **Why it matters:** As submitted, the claims graph and sign-off say a human checked things that the records show no one has checked yet.
