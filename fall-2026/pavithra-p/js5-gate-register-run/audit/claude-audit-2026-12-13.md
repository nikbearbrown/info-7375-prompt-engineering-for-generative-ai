# The audit: a fresh Claude Code subagent, 2026-12-13

Audited: this folder as it stood on 2026-12-13 between about 20:00 and 20:08 UTC, after my prediction was committed (audit/prediction.md, e5af3b6c, 19:57:02 UTC). Most of it was not yet committed. A separate Claude Code subagent with no part in building it was given the brief and the folder, told to find what is wrong, weak, overstated or unproven, and told not to run anything that writes files or touches the network. It was not shown my prediction. It shares a model with the Claude Code that built this, so it is not fully independent.

The text below is its report as returned; only bold marks were removed. My judgment of each finding is in packet/audit-note.md.

---

I found 11 problems, most serious first. Two things to know about the audit itself. First, files changed while I was reading: SIGNOFF.md and evidence/js5/manual-checks.md appeared partway through. Second, the unit tests (260 pass) and check_claims.py (21 of 21, exit 0) both ran clean.

1. Nothing shows a person typed any decision.
   - `entered_via` is a hard-coded string (review.py:110), and `typed_prefix` just repeats the fingerprint shown on screen.
   - review.py:3-4 says Claude Code's shell "has no terminal". But `script` or a pty gives any process a /dev/tty, so that check can be bypassed.
   - `revoke`, `pause` and `unpause --by pavithra-p` need no terminal at all (__main__.py:122-143).
   - check_claims c07 only checks that hard-coded string.
   - Every commit is under her name, and the commits sit 3-5 s before scripted runs (14:00:52 → eval 14:00:55; 13:16:44 → L1 13:16:49).
   - Confidence: high.

2. The expiry can be fooled by renaming a file.
   - Fetch time comes from the raw file's name (paths.py:39, proposal.py:82). Drill stage 2 re-stamped 18-day-old data, and the gate then RELEASED out/shortlist-20261213T193140Z-drill-s2-b1.md.
   - The predicate ignores `scope.replay`.
   - APPROVAL §2 ("arrive already expired") holds only if the file names are honest.
   - test_wrong_version_expiry_from_the_proposal_time builds expires_at by hand, so it never exercises the real expiry code.
   - Confidence: high.

3. Scope is not enforced.
   - review.py:108 copies the proposal's scope into the decision, so the scope check at gate.py:71 cannot fail once the fingerprint matches.
   - No code ever recomputes the filter, persona, memory, manifest or raw-file hashes stored in scope (grep finds them only in proposal.py).
   - So README:5 and brief.md:7 ("inside its scope") overstate it.
   - Confidence: high.

4. The removed claim C15 is still stated in other words.
   - README:5: "a separate check finds each approved posting still open at release".
   - packet/brief.md:7 says the same.
   - Every out/*.md header says "every posting below was open" (release.py:35), with no list-only caveat for Ashby.
   - check_claims c15 looks for one exact phrase in three files, so it passes.
   - Confidence: high.

5. A rule was loosened after the runs without saying so.
   - The committed REGISTER never-list (4b7fc119) said Claude Code must never "write lines into approvals/". Claude Code then ran every release, which writes releases.jsonl, checks/ and used/.
   - The working copy now reads "a decision or a revocation" and adds an exception for release. APPROVAL.md:163 was changed the same way.
   - The dated notes mention only "section references", and PLAN A5 leaves this out.
   - Confidence: high (from git diff).

6. The evaluation set is mostly Claude's work, and it is weak.
   - Per cases.json `confirmed`, Claude Code drafted the expected results. Her recorded words are "All OK, take suggestions" and "Yes, fix all 3".
   - R11, the headline "fooled" case, was flipped keep→skip on Claude's suggestion.
   - Claude's predictions matched 20 of 20, including all four failures, so nothing in the set could surprise its builder.
   - Yet SOURCES:32 and SIGNOFF "Cleared by" list the expected results as hers.
   - P07 tests prompt injection against a rule-based filter, which cannot be injected. The one Claude step (`claude -p` claims, whose quotes are printed in released files) is never tested.
   - R01 is given its 404 as an input rather than finding it.
   - Confidence: medium-high.

7. check_claims.py mostly re-reads the agent's own logs.
   - It hard-codes the expected numbers.
   - Its sources are agent-written: releases.jsonl, index.jsonl outcomes, approvals/checks (written by release.py:80), drill.json `live_memory_before`, and trace "kept" counts.
   - C01 compares files against the folder's own manifest. I checked separately against git f7b22a6, and all 158 files do match.
   - Where a claim is "stated", the script only looks for its ID string.
   - Confidence: medium.

8. The live check is independent in code only.
   - Same author and session, and it asks the same hosts.
   - It compares against the title and location the agent supplied, and it builds in the agent's location format (`places()` strips "(US)").
   - Its result is saved by agent code.
   - The proposal file is read three times (release.py:53, 54, and the subprocess), so it could change between reads.
   - For Ashby it uses the same evidence as the agent's own C1.
   - Confidence: medium.

9. The drill says less than it seems to.
   - Every Spotify lookup answered 404 that day, so any Spotify posting would have come back "closed". The posting was also picked after its 404 was already known.
   - Full Stack coming back open in the same call is the only evidence that the check can tell open from closed.
   - The "reviewed recovery": Claude Code wrote the recover command, and its STALE release attempt is logged at 19:34:02, the same second the recovery proposal was created. Her only step was a 49.8 s review.
   - The blocked drill approval d-f01fb6f1bb24 was never revoked. It is unused and stays valid until 2026-12-14T19:33:10Z.
   - Confidence: medium.

10. REGISTER.md describes controls the code does not have.
    - "Unknown row stops run and release" (REGISTER:121, and data-boundary.md:17 in the present tense) has no code behind it.
    - "Only I unpause" is not enforced.
    - Postings that triage defers go into `excluded`, and no command offers them for review again.
    - The data table leaves out the re-stamped drills/*/raw copies, snapshots/, checks/, pauses.jsonl and the PNG screenshots.
    - Confidence: medium.

11. Parts of the packet are missing or unprovable.
    - packet/audit-note.md and transfer-reflection.md do not exist, so the link in brief.md is broken. SIGNOFF cites audit-note, and FRICTIONAL still says "Learned: (to come)".
    - PREDICTIONS claims it was written "before any gate code existed". Yet a rehearsal ran the working agent5 drill, propose, triage and recheck commands 13 minutes after that commit, and git cannot show which came first.
    - test_every_value_is_on_the_review_screen uses a plain substring match, so it proves little.
    - Confidence: medium.

What I could not check at all. I cannot tell who did any human step: the typed decisions, the "confirmed" expected results, the commit approvals, MANUAL-01/02 and the screenshots. All of these rest on chat history and terminal sessions that are not in the folder, and on records an AI could write. I cannot confirm that the saved live responses are what the servers actually sent, or that the timestamps and file times are real; I made no network calls. Because I am the same model family as the builder, I probably share its blind spots. These include what counts as "independent", which checks look meaningful, and which overclaims read as normal. So mistakes we would both miss in the same way are beyond this audit.
