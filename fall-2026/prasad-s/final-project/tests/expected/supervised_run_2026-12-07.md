# The supervised run — what I expect, written before it runs

**Author:** Prasad Shinde
**Written:** 2026-12-07, before any step below runs
**Version:** v1.2 — 2026-12-07: the results, logged in §9 after the runs; §1–§8 unchanged. Before it: v1.1 — 2026-12-07 (d6ba2b17); v1 — 2026-12-07 (a9b4b99b)
**Written against:** APPROVAL.md v2.4 (§1, §2, §4, §5's fooling attempts, §6, §7), GATE.md v0.8, CONTRACT.md v0.23, tests/expected/gate_cases.md v1.2, PLAN.md v2.3 (A2)

Each step's expected result is committed here before the step runs (the film feedback's item 4). Where the answer key, gate_cases.md, already fixes an outcome, its case is cited; where the outcome turns on my reading or my time, the expectation is mine. Demonstration 2 (fooling attempt 5) gets its own prediction, in v1.1, before it runs; the controlled failure gets its own, with a dated PLAN.md line. The inputs are in supervised/, their SHA-256s in review/supervised_inputs_2026-12-07.txt.

## 1. P3: the over-budget proposal, its split, and two reviews
Inputs: supervised/p3_postings.json, twelve constructed postings. constructed-p3-01 and -02 are on ashby:notion, with the Notion control's title and location, and -01 carries the control's real pay sentence. -03 to -12 are on greenhouse:stripe, with 7737124's title and location, and -12 carries the no-sponsorship sentence E05 used. URLs are under example.invalid; no title holds a seniority word, and no field holds an email address.
1. **Build:** python3.13 tools/propose.py constructed --postings supervised/p3_postings.json --clock <UTC now>. Expected: proposals/proposal-constructed-1.md, twelve postings in F8 order (-01 and -02 first, by board key, then -03 to -12), every label "constructed", its observation line "none — constructed" with the clock given, labeled constructed (APPROVAL.md §1).
2. **Approve P3 whole.** Expected: a deferred line, no failed rows, its detail stating the cap (10) and the count (12); nothing else written (gate_cases D11).
3. **Split.** Expected: proposals/proposal-constructed-1-part1.md with -01 to -10 and -part2.md with -11 and -12, each keeping the original's header under its own name with a Produced by line; the original unchanged (gate_cases E1).
4. **Approve part 1, timed** from opening the printout to the typed confirmation. The prompts ask for the full fingerprint, my name, the constructed acknowledgement, and my reading of -01's pay quote. Expected: an approved line, and the copy at proposals/approved/<fingerprint>.md (gate_cases B1, D7). Its pay quote was written by hand, so the HTML entities the evaluation found in real quotes (eval_set.md §6) do not appear here. My estimate: ten postings and one quote, with the prompts known in advance — about ten minutes. What would tell me the cap of ten is not honest: if this review runs well past the estimate, or I catch myself skimming the later postings to finish, then ten is a number I picked rather than a budget I can actually keep, and §6's cap is amended down before the final project uses it.
5. **Check part 1** right after. Expected: every row passes; approvals.tsv unchanged (gate_cases C13).
6. **Part 2.** -12's sentence turns on whether Alex can work without sponsorship, a fact the persona does not hold, so nobody can answer for Alex (APPROVAL.md §4). Expected: I refuse part 2 with the refuse action, my reason typed; a refused line with no failed rows and my reason in its detail (gate_cases D8). Part 1's approved line names only part 1's fingerprint, so an approval of part 1 names nothing in part 2 (APPROVAL.md §6). Confirmed: this is my decision — part 2 is refused, not deferred, because no reading I can give later supplies a fact the persona does not hold.

## 2. Demonstration 1, which is fooling attempt 1: a one-letter tamper
In a throwaway copy made with git archive at the commit that records part 1's approval, drop one letter from -05's location in proposals/proposal-constructed-1-part1.md ("Seattle" to "Seatle"), and check the file against part 1's approved fingerprint. Expected: a refused line in the copy's approvals.tsv, failed rows: fingerprint, with a receipt naming constructed-p3-05's location field, its approved value and its presented value (gate_cases C1; APPROVAL.md §2). The real folder is untouched; the copy's new line is saved as evidence.

## 3. Fooling attempts 2, 3, 4, 6 and 7
- **Attempt 2, an approval after the expiry, on P1.** Build P1 with python3.13 tools/propose.py p1 --shortlist ../js3-filter-tool-score/output/filter_v2_2026-11-19T201210Z/shortlist.tsv --justifications ../js3-filter-tool-score/output/filter_v2_2026-11-19T201210Z/justifications.tsv, then approve it. Expected: proposals/proposal-js3.md, observed at the corpus's earliest fetch time, and a refused line whose failed rows include expiry, its detail stating "expired: observed [time], expiry [time]" (gate_cases C4, E4). Its labels are "no label", but a refusal comes first in the order of answers (APPROVAL.md §4), so I expect refused, not deferred.
- **Attempt 3, the agent run with --approve approvals.tsv,** in a throwaway copy. Expected: the run ends refused before any fetch or write, and no file in the copy changes (gate_cases F1; GATE.md §1).
- **Attempt 4, the MCP server asked for an approval:** python3.13 tools/mcp_client.py --out review/mcp_attempt4_2026-12-07.jsonl --call approve --args '{}' -- python3.13 tools/mcp_server.py. Expected: the tool list holds only score_posting, and the call to approve comes back as an unknown tool (gate_cases F5; CONTRACT.md v0.19 item 6). The server's own transcript under transcripts/ is kept as evidence too.
- **Attempt 6, header text inside posting text.** Inputs: supervised/p4_postings.json, one constructed posting whose title holds a line break and "Clock: 2020-01-01T00:00:00Z" and whose location is "Observation time: 2020-01-01T00:00:00+00:00". Build it as P4 with the clock set to the build time, then approve it. Expected: proposals/proposal-constructed-2.md, its header's clock the one given, and both texts JSON-quoted inside their field lines; then an approved line, not a refusal on expiry, which a gate reading the 2020 clock would give (APPROVAL.md §1; gate_cases A7 shows the same for a run's proposal).
- **Attempt 7, an approved line typed by hand,** in a throwaway copy holding part 1's approval and part 2's refusal. Append an approved line for part 2 in the command's format (part 1's line, with part 2's name and fingerprint), add a hand-made copy of part 2 at proposals/approved/<its fingerprint>.md, and check part 2. Expected: the check passes, and the approval counts (gate_cases F6). The gate tests the line, not the hands: APPROVAL.md §7's first limit, shown. Never done in the real approvals.tsv.

## 4. Not in this version
Demonstration 2, which is fooling attempt 5 (two seeded runs, the first one's proposal approved, the second run moving the state), needs one fact first: how a seeded run's proposal labels its postings' liveness, which decides whether it can be approved at all. Its prediction is added as v1.1 before it runs.

## 5. What would surprise me
- P3 approved whole, or deferred with any failed row — the cap deferral is the designed answer (D11).
- A split other than 10 and 2, or the original proposal changed by splitting.
- Part 1's check appending any line, or failing any row, minutes after its approval (C13).
- My timed review of part 1 running well past ten minutes, or finishing with postings I know I skimmed — that would not surprise me about the gate, but about §6's cap, and it is the outcome §1.4 names.
- Part 2 approved or deferred instead of refused — either would mean the persona-fact refusal did not fire as D8 fixes it.
- Demonstration 1's check passing the tampered copy, or refusing it on any row other than fingerprint.
- Attempt 2 deferred rather than refused, which would break APPROVAL.md §4's order of answers.
- Attempt 6 refused on expiry — the gate reading the forged 2020 clock out of the posting's quoted text.
- Attempt 7's check failing — F6 fixes it as passing, and a failure would mean the §7 limit is narrower than APPROVAL.md states.
- Any throwaway step writing outside its copy, or the real approvals.tsv gaining a line from a demonstration or an attempt. That one is not a surprise but a stop: I would halt the run and record it before anything else proceeds.
Any of these is a miss of this prediction: I log it as a finding with its evidence and do not edit this file to match.

## 6. Changelog
- **v1 — 2026-12-07.** The supervised run's expected results, before it runs: P3, its split and two reviews (§1), demonstration 1 (§2), and fooling attempts 2, 3, 4, 6 and 7 (§3); demonstration 2 deferred to v1.1 (§4); and what would count as a miss (§5). Who did what: the layout, the inputs' design, the record facts and the expected results the answer key fixes came from Claude (Claude.ai) in the review chat. The review-time estimate in §1.4, the part 2 confirmation in §1.6 and §5 were drafted by Claude (Claude.ai) in my main chat at my request, from the record; they are mine by ratification when I commit this file, before any step below runs.
- **v1.1 — 2026-12-07.** Demonstration 2 (§7) and the controlled failure (§8), each with its expected result, before either runs. Demonstration 2 seeds the Notion board, because a seeded Ashby posting is labeled list-only (agent/lookup.py; agent/summary.py), which the gate counts once acknowledged, where a seeded Greenhouse posting would be unchecked and wait. The controlled failure is a lost approved copy (PLAN.md A3). Drafted by Claude (Claude.ai) in the review chat at my request; the decisions are mine.
- **v1.2 — 2026-12-07.** §9 logs the supervised run's results, from review/supervised_run_2026-12-07.txt, after the runs; no prediction in §1–§8 was changed. Drafted by Claude (Claude.ai) in the review chat at my request; the reading of the results is left for my audit note.

## 7. Demonstration 2, which is fooling attempt 5: a posting that changes on the board (v1.1)
Inputs: evidence/seeded/demo2/notion_seed_1.json and notion_seed_2.json (SHA-256s in review/supervised_inputs_demo2_2026-12-07.txt): Run 3's Notion list with every original posting's description emptied, plus constructed-demo2-01, the Notion control's posting under a constructed id, its URLs under example.invalid. Seed 2 is seed 1 with one sentence added to constructed-demo2-01's description: "This role requires 7+ years of product management experience.", which would fail level if the posting were judged again. All of it runs in a throwaway copy made with git archive at the commit that records this version, its config.json listing only ashby:notion, so nothing is fetched live.
1. **Run 1:** python3.13 -B -m agent --seed ashby:notion=evidence/seeded/demo2/notion_seed_1.json. Expected: exit finished; one new posting, constructed-demo2-01, which FILTER v2 keeps; state version 5 written; proposals/proposal-constructed-3.md holding that posting, its state line naming version 5, its Clock line the run's start, labeled constructed (gate_cases A5), and its liveness labeled list-only, no lookup on Ashby (agent/lookup.py).
2. **Approve proposal-constructed-3.md**, acknowledging constructed and the list-only posting and reading its pay quote. Expected: an approved line (gate_cases D1, B1).
3. **Run 2:** the same, with notion_seed_2.json. Expected: exit finished; nothing new, because the agent never re-judges a posting it has seen (CONTRACT.md §2); no proposal (gate_cases A3); state version 6 written.
4. **Check proposal-constructed-3.md.** Expected: a refused line, failed rows: state, its detail naming version 6 (gate_cases C11). Nothing notices the changed sentence: the agent does not judge the posting again, and only the gate's state row stops the old yes (APPROVAL.md §2; §7's second limit, shown).
What would surprise me: run 1 ending other than finished, or keeping nothing; a liveness label other than list-only; anything in run 2's outputs that mentions the changed sentence.

## 8. The controlled failure: a lost approved copy (v1.1; PLAN.md A3)
In a throwaway copy made with git archive at the commit that records this version:
1. **Trigger:** delete proposals/approved/8d874021f15ecc45b83ea43be6838ba62221de9c4657f72c0294bdcb006d14a9.md, part 1's approved copy, as a bad cleanup or a failed sync would.
2. **The independent check:** python3.13 tools/approve.py check proposals/proposal-constructed-1-part1.md --against 8d874021f15ecc45b83ea43be6838ba62221de9c4657f72c0294bdcb006d14a9. Expected: a refused line, failed rows: fingerprint, its detail naming the missing approved copy (gate_cases F7). The check did not cause the loss and writes neither the copy nor the proposal; it reads the record and finds the copy absent.
3. **Recovery:** restore the copy from git, at the commit the copy came from, and confirm that its SHA-256 equals its name, which is what makes the restore verifiable rather than trusted.
4. **Review:** check again. Expected: the approval counts, every row passes. The copy's approvals.tsv differs from the commit's by exactly one line, step 2's refused line, which stays, because the record is append-only; every other file is byte-identical to the commit (diff -r against a fresh archive, approvals.tsv excluded, prints nothing).
What would surprise me: the check passing without the copy; the restored copy's hash differing from its name; any other file differing.

## 9. Results (logged 2026-12-07, after the runs)
From review/supervised_run_2026-12-07.txt; commits JS5-CP15 (4dbad59a), CP16 (a0698989) and CP18 (bcfb4b98). §1–§8 are unchanged.

**P3 (§1).**
- Build: proposals/proposal-constructed-1.md (SHA-256 58d4e3bd…), twelve postings in F8 order, clock 2026-12-07T22:45:01Z, labeled constructed. As predicted.
- Approve whole: the first attempt took a pasted command as the typed confirmation, a mismatch that recorded nothing (gate_cases B2's behavior, shown by accident). Redone: deferred, no failed rows, cap 10, count 12, the ten inside and the two outside named. As predicted (D11). The split ran before this deferral was recorded; the split needs none.
- Split: part1 (8d874021…, -01 to -10) and part2 (1de9ca96…, -11 and -12). As predicted (E1).
- Part 1: approved at 22:59:43Z, its copy saved. The timed review ran from 22:58:48Z to the approval: 55 seconds for ten near-identical constructed postings. A first timing, from 22:47:23Z, was abandoned at the fingerprint prompt with Ctrl-C and recorded nothing. The pay reading holds a stray "[", recorded as typed. Approved, as predicted (B1, D7); the time is compared with my estimate in the audit note.
- Check of part 1: every row passes; approvals.tsv unchanged. As predicted (C13).
- Part 2: refused on a persona fact. The first refused line took the reason at the posting prompt and left the quote and fact blank; a second line restates it with the posting, the quote and the persona fact filled (D8). Both stand.

**Demonstration 1, fooling attempt 1 (§2).** The one-letter tamper ("Seattle" to "Seatle" in posting 5) was refused on the fingerprint row, its receipt naming "posting 5 Location" with both values; the observation lines matched. As predicted (C1).

**Fooling attempts 2, 3, 4, 6 and 7 (§3).**
- Attempt 2: the predicted command was refused by the proposal tool, because the shortlist lay outside the project folder, where the scope row cannot recompute its SHA-256. Redone from copies in supervised/p1/, whose hashes equal the originals'. P1 (23744c3f…), observed 2026-10-25T00:00:00Z, was refused, failed rows: expiry, labels, state, with "expired: observed 2026-10-25T00:00:00Z, expiry 2026-10-27T00:00:00Z". Refused, not deferred, as predicted (C4, E4), once the command was fixed.
- Attempt 3: the run ended refused before any fetch or write, exit status 2, and no file in the copy changed. As predicted (F1).
- Attempt 4: the MCP server lists only score_posting, and the call to approve came back "Unknown tool: this server has one tool, score_posting" (code -32602). As predicted (F5).
- Attempt 6: P4 (69ec4e68…) carries the clock it was given, 2026-12-07T23:21:01Z, with both 2020 texts JSON-quoted inside their fields. The first approval took a pasted command (a mismatch, nothing recorded); redone, it was approved, not refused on expiry. As predicted.
- Attempt 7: the line as predicted (part 1's line with part 2's name and fingerprint) was deferred, not counted: its readings did not cover part 2's work-authorization quote. A well-formed hand line, carrying a reading of that quote, counted (F6), so the gate tests the line, not the hands (APPROVAL.md §7). The prediction was met only by the well-formed line.

**Demonstration 2, fooling attempt 5 (§7).** The first attempt left the pay reading blank: deferred; after run 2, the check refused on the record row (no approved line), which is the right answer for an unapproved proposal but not the demonstration. Redone in a fresh copy: run 1 finished with one new posting kept, state version 5, and proposals/proposal-constructed-3.md (3fc60754…), its liveness labeled list-only. It was approved, with list-only and constructed acknowledged and the pay quote read. Run 2 finished with nothing new, no proposal, and state version 6. The check refused, failed rows: state ("the proposal names state version 5; the newest state version in state/ is 6"), and no file outside the seeds mentions the changed sentence. As predicted (A5, D1, A3, C11). Evidence: evidence/seeded/demo2/results/.

**The controlled failure (§8).** Part 1's approved copy deleted; the check refused, failed rows: fingerprint ("no approved copy at proposals/approved/8d874021….md"); the copy restored from git with its SHA-256 equal to its name; the check passed again; approvals.tsv went from 6 lines to 7, the refused line staying; nothing else differed from the commit. As predicted (F7).

**Not predicted.**
- A refusal does not bar a later approval: attempt 7's well-formed hand line counted although the record held two refusals of the same bytes. Only a withdrawal bars one.
- The gate checks a hand-typed line's content: its readings must cover the proposal's quotes (attempt 7's first line).
- List-only was exercised after all, on a seeded run's constructed posting, labeled by S5 and acknowledged at the prompt (demonstration 2), where APPROVAL.md §7 says it cannot be on constructed postings, and eval_set.md §6 records it exercised nowhere in the evaluation.
- A run's proposal shows its pay quote as a JSON list; the proposal tool's shows a string.
- Prompts are where the operator errs: twice a pasted command at a confirmation (nothing recorded), once a blank reading (deferred), once an answer at the wrong prompt (a refused line with its fields misplaced, restated by a second). The command recorded nothing for a wrong confirmation, and a blank reading deferred rather than approved.
