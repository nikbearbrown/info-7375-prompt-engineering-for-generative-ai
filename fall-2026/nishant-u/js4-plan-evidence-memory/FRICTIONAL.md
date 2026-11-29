# FRICTIONAL — Job-Search Agent 4 (nishant-u)

**Draft for Nishant to edit.** Claude Code drafted these entries in my voice from the commits and run files; I still have to read, correct and own them.

An honest log of what went wrong, what I checked, and what I accepted, changed or rejected. JS3's log is `fall-2026/nishant-u/js3-filter-tool-score/FRICTIONAL.md` at `9174c11`; JS2's and JS1's are linked from there.

## 2026-11-29 — The first review found 23 problems; I rejected one

A fresh Claude session (no tools, no repo, session `1b08dea5…`) reviewed PLAN.md v1 against Chapter 10's checklist and listed 23 problems, each with a counterexample (`review/REVIEW.md`).
- **What I did:** I checked each one against v1. I accepted 20, partly accepted 1 (#10: there's no slug-typo risk because P4 only runs for boards that parsed this run, but 3xx/403/429 needed defined outcomes), partly rejected 1 (#8: budgets in a config file, yes; a token cap, no, because P5/P6 are rule code) and rejected 1.
- **The one I rejected (#9):** the reviewer said a 200 with an empty list counts as "parsed" and could make every remembered posting a gone candidate. v1's P2→P3 edge already says a failed or empty board contributes no IDs. Completion in v2 now also requires every board to parse with at least one posting, which makes that reading explicit.
- **What changed the plan:** counterexample #1. P7 could take the live memory version, so the stale-write check would pass on old data.

## 2026-11-29 — My own wording for #21 would have brought counterexample #1 back

My verdict on #21 said each worker should "read the version right before proposing". While drafting v2, Claude Code pointed out that reading the version late lets a worker propose against a newer version than the one its diff was computed from, which is exactly #1. v2 says instead: each worker reads its own snapshot before its own P3 diff and proposes with that snapshot's version. The same-day revision line in PLAN.md records it.
- **What I learned:** a fix written in a hurry can re-create the bug it was meant to fix.

## 2026-11-29 — The check for "new" wasn't independent

Writing the evidence matrix showed that PLAN v2's rule for "new" compared against `diff.json`, P3's own output, so it was checking the producer against itself. Amendment 1 (`9fb70b3`) has P6 recount "new" with its own JSON parse of the saved raw bodies against `snapshot.json`, and a test fails if `agent4/verify.py` imports the diff code. In R1 the recount agreed: 45/45 and 6/6.
- **Unresolved:** both still read the same saved bytes, so a wrong board response fools both (a shared assumption, listed in the matrix).

## 2026-11-29 — Five choices the tests made for me

Before implementing, the tests fixed five things my documents hadn't spelled out. I accepted all five:
1. every memory fact carries source, run_id, observed_at and kind (verbatim or derived);
2. P8 returns committed / stale / rejected rather than raising;
3. each notes line carries a version, and an append must name the current one;
4. the policy refuses `pay_transparency=true` and `includeCompensation=true`;
5. never-checked postings come first, ties broken by key.

Choice 5 caused the next problem.

## 2026-11-29 — All 6 checks went to faire

In R1 all 37 Greenhouse candidates had never been checked, so the key tie-break sent all six per-job checks to faire (all 404). Instacart got none, and 31 postings were left unconfirmed. R1 still exited `complete`, because I had counted the 6-check cap as "within budget".

## 2026-11-29 — Gaps the runs found (amendment 2)

After R0–R4:
1. unconfirmed postings were never checked again (gone_from_list only looked at `live`);
2. R1 exited complete with 31 candidates unchecked;
3. the tie-break starved instacart;
4. the constructed posting in R3 was marked only in notes, not in memory or report.json.

Amendment 2 (`f98a28b`) changes all four. The tests came first (`83b0e48`: 8 of 10 failed), then the code (`d353702`). R5 replayed R1's bodies under the new rules: 3 faire + 3 instacart picked, exit incomplete, "deferred checks: 34 unchecked". R0–R4 are kept as they ran under v2.

## 2026-11-29 — The R5 commit went in without one file

My derived check for R5 ran with `python -I`, which blocks importing `agent4` from the current folder, so it crashed. The shell line that ran it went on to make the commit anyway. `e6c92ee` has R5's run but not `checks/unconfirmed-stay-candidates.json`; I reran the check and committed the file separately (`2ac4a4f`).
- **What I learned:** a chained command that commits after a script needs to stop when the script fails.

## 2026-11-29 — The sponsorship false friend was caught, as designed

The P5 producer is a bare phrase match on "sponsor". On every accepted Faire posting it found "Employer-sponsored retirement plan" and claimed visa sponsorship was "offered". The checker contradicted every one (`SP-benefit-sense`): 16 claims in R0, 1 in R1. None entered memory as a verified fact.
- **The limit:** I had told the checker about this false friend in advance. Both lists are word-based, so this shows the known case is handled, not that the two fail independently. No saved posting states a visa-sponsorship policy at all.

## 2026-11-29 — R6: the backlog is real, and "incomplete" is now the normal exit

R6 (live, under amendment 2) checked six of the 31 unconfirmed postings, round-robin (three faire, three instacart). All six returned 404, and 25 stay unconfirmed. At six checks per run, clearing that backlog takes at least five more runs, so until then every run will exit `incomplete`, "deferred checks: N unchecked". That is honest, but it means "incomplete" alone no longer tells me something went wrong. I'd have to read the reason.
- **Also:** 12 of 12 per-job checks so far returned 404. I treat 404 as closed, and I haven't checked whether a 404 ever means something else.

## 2026-11-29 — The fresh-clone check found a replay bug

In a fresh clone in a folder with a longer name, the offline replay of R0's manifest exited `incomplete` instead of `complete`. The manifest points at the saved bodies through `../../../out/...`. Left unresolved, that path came to about 261 characters, past Windows' 260-character limit, so reading the body raised `FileNotFoundError`. That is an `OSError`, and the run's network error handling treated it as a transient failure: the boards failed and the run went on.
- **The fix:** tests first (`f300a85`), then the fix. The replay client resolves the body path before reading it, and an unreadable saved body is "not in replay", never a network error. The same replay in a long-path clone now exits `complete`.
- **Not fixed, noticed:** in that failed replay, both workers still committed a proposal with no changes, which bumps the version for nothing. PLAN doesn't forbid it; I haven't decided whether it should.
- **Why the committed runs weren't affected:** R0–R6 ran from the repo's own, shorter path.
