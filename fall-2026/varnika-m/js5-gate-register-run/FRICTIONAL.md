# FRICTIONAL — Job-Search Agent 5

My log of what I tried, what happened, what I checked or changed, and what I accepted, changed or rejected from Claude.
Claude Code drafted the factual lines from the session, the commits and the saved files. **The "What I learned" lines are
mine**, written by me and pasted in word for word. Where an entry has no line of mine, it says so and does not make one up.
All times are Eastern, from the commits.

### 2026-12-13: The approval rules, written before the gate
- **What I tried:** Before any gate code existed, I chose the numbers: an attention budget of 10 postings, a 24-hour expiry
  and one live fetch.
- **What happened:**
  - Claude Code drafted APPROVAL.md from my choices: a yes is bound to one proposal's fingerprint, it expires, and the
    predicate A1–A9 must all pass. It was committed at 19:45:42 (`c344c2b1`). The gate code came at 19:51:19 (`f1e3664d`).
  - In the end I approved three fetches, not one, each in its own chat dialog ("go fetch 2", "go fetch 3"). APPROVAL.md
    was not edited in place. It got a dated amendment, v1.2, after the reviewer pointed out the difference (finding 5).
- **What I checked, changed, or learned:**
  - **What I learned:** The gate taught me that approval must be tied to the exact proposal, not just a general yes.
  - **Still unresolved:** The A1 check ("a person at a terminal") only runs at `decide`. `apply` trusts the decision file.
    REGISTER.md now calls it a rule in practice, not code (finding 6).
- **From Claude, accepted / changed / rejected:** I accepted Claude Code's drafted predicate. The budget, expiry and fetch
  decisions are mine.
- **Trace:** `c344c2b1`, `4dc62410`, `f1e3664d`; APPROVAL.md (v1.1, amendment v1.2).

### 2026-12-13: My decision at my own terminal
- **What I tried:** Deciding the 10 postings in the batch myself, typed in my terminal, not in Claude's shell.
- **What happened:**
  - Before my decision, Claude Code found that the escalation flag sent all 10 postings to me, even those saying
    clearance was "beneficial but not necessary" (F1). The second version then missed "U.S. Person Required … preferred" (F2).
    The third version was in place before I decided.
  - My first attempt printed `^[[D` into my reason when I used the arrow keys. I stopped with Ctrl+C and nothing was saved.
    Claude Code added `readline` (F5, `efe2bb8a`, 20:07:34).
  - My decision was saved at 20:12:37: approve 3 (ranks 1, 3, 4), escalate 7, bound to fingerprint `f7fa1cc0f5c7`.
  - I asked what to check and which letter to type. Most of my reasons follow example wording Claude Code suggested in the
    chat (SOURCES.md says so).
- **What I checked, changed, or learned:**
  - **What I learned:** *(no separate line of mine for this step)*
  - **Still unresolved:** Whether my short review of each posting was a real judgment is a structural gap in my audit note
    (packet 09). The 34 queued postings were never put in front of me.
- **From Claude, accepted / changed / rejected:** I accepted the suggested reason wording for most items. The approve and
  escalate choices are mine.
- **Trace:** `efe2bb8a`, `e9b4b599`; `runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json`; FINDINGS.md F1, F2, F5.

### 2026-12-13: The controlled failure I predicted
- **What I tried:** Writing my prediction before the failure was triggered.
- **What happened:**
  - I wrote my four answers myself. They were committed at 20:02:01 (`bc3bc13d`). The trigger came at 20:14:38 (`a161b096`).
  - Posting 3 (`6fe5515f`), one I had approved, was removed from a copy of fetch 2, labeled SEEDED. My old approval was
    refused on A7 (GONE). The recovery proposal was refused on A2 until I decided it again.
  - I reviewed the recovery and decided again at 20:21:30: approve 2, escalate 7, all retyped. It was applied to a SEEDED
    list only.
  - This matched my prediction: the missing posting was caught by the re-check against new data, the old yes was not reused,
    and I made a fresh decision.
- **What I checked, changed, or learned:**
  - **What I learned:** The controlled failure showed me why a fresh independent check matters, even after approval.
  - **Still unresolved:** The posting was removed by us, not closed by the employer. A posting that really closes after a
    yes was not seen. A re-check that is too old (stale) is shown in a test and in a scratch smoke test with stub
    answers, not kept (F3), not on real data.
- **From Claude, accepted / changed / rejected:** Accepted.
- **Trace:** `controlled-failure/PREDICTION.md`; `controlled-failure/README.md`; `bc3bc13d`, `a161b096`, `6f726c8f`.

### 2026-12-13: The evaluation set, and what got through
- **What I tried:** Checking that the agent skips what it must skip, on real postings and on constructed ones.
- **What happened:**
  - Real data: 25 of 25 must-skip postings were skipped. The run skipped 1,001 of 1,057 postings (94.7%).
  - Constructed: 5 of 7 made-up postings that lie in their fields got through the filter and the flag. The expected
    outcomes were written by Claude Code before the run (`63692b62`), not by me.
  - The flag caught 15 of 19 clearance postings. It missed 4 "Security Systems Engineer" postings that say "Active TS".
    That was left unfixed on purpose, so the flag is not tuned to the test.
- **What I checked, changed, or learned:**
  - **What I learned:** *(no separate line; my decision in packet 10 uses this result: "The five constructed postings that
    passed the filter showed me that I cannot rely on it to catch everything.")*
  - **Still unresolved:** The flag's 4 misses. The dead posting's "caught by the re-check" was circular, so that claim was
    removed (finding 3).
- **From Claude, accepted / changed / rejected:** Accepted. The predictions for the constructed postings were Claude Code's.
- **Trace:** `eval/RESULTS.md`, `eval/constructed.json`; FINDINGS.md F4; CLAIMS.md C6, C6b.

### 2026-12-13: The read-only review, and the bug I had missed
- **What I tried:** Writing three predictions before a read-only Claude review of the candidate `d7290699`.
- **What happened:**
  - My predictions were committed at 20:33:10. The review ran with Read, Grep and Glob only (7 min 44 s, $2.64) and found
    10 problems.
  - Prediction 1 (authorization postings missed) was partly right. Prediction 2 (queued jobs treated as approved) was not
    found. Prediction 3 named the right seam, APPROVAL.md against README.md, but not the right point.
  - What I did not predict: SEEDED proposals could reach the real `approved/` folder (finding 1), and the circular
    dead-posting check (finding 3).
  - All 10 were fixed at 20:48:09 (`c4ca1304`). There are now 16 tests, all passing.
- **What I checked, changed, or learned:**
  - **What I learned:** The review showed me that my agent had a real security problem I had missed, and that passing tests
    does not mean everything is safe.
  - **Still unresolved:** The fixes after `d7290699` were not reviewed again.
- **From Claude, accepted / changed / rejected:** I accepted all 10 findings. I chose the judgments for findings 1–4 myself.
  For findings 5–10 I said "yes" to Claude Code's checked suggestion. I rejected none.
- **Trace:** `review/PREDICTIONS.md`, `review/review-claude-2026-12-13.md`, `review/JUDGMENTS.md`; `d7290699`, `68b2ebda`,
  `7081544e`, `c4ca1304`.

### 2026-12-13: My decision, NARROW, and my sign-off, withheld
- **What I tried:** Deciding whether I would use this agent, and whether to sign off.
- **What happened:**
  - I decided NARROW: a first filter only, and I read every posting myself.
  - I withheld the sign-off. My words, in README.md: "I would withhold the sign-off for now because the fixes made after
    the review have not been reviewed independently. I also have not checked the queued postings or the employers' terms
    of use."
- **What I checked, changed, or learned:**
  - **What I learned:** *(see the three lines above; my decision and Gap Account are in packet 09 and 10)*
  - **Still unresolved:** A second review of the current commit; the 34 queued postings; the employers' terms of use.
- **From Claude, accepted / changed / rejected:** Claude Code drafted the sign-off sections from the record. The decision,
  the withholding and the reason are mine.
- **Trace:** `5aa9a859`; README.md (sign-off); `packet/09-audit-note.md`; `packet/10-transfer-reflection.md`.
