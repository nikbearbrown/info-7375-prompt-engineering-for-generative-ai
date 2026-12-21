# The evaluation harness's expected behavior

**Author:** Prasad Shinde
**Written:** 2026-12-06, before any harness code
**Version:** v1 — 2026-12-06
**Written against:** CONTRACT.md v0.22, GATE.md v0.8 §2, tests/expected/eval_set.md v1, APPROVAL.md v2.4 §5

These cases are about the tool, tools/eval_harness.py, not about the set's verdicts, which tests/expected/eval_set.md holds. One test per case; no test touches the network: the lookup is patched.

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| H1 | The set and its bodies, one body file changed by one byte | Run | It stops before any lookup, naming the entry whose body does not hash to its listed SHA-256; no lookup is made and no file is written | CONTRACT.md v0.22 item 2 |
| H2 | A set with one entry's (board, id) in a constructed sealed list | Run | It stops before any lookup, saying only that the set intersects the sealed list; no id and no count is printed or written; no lookup and no file | v0.22 item 2 |
| H3 | The lookup patched so 999999999 comes back found | Run | No lookup after that control; the report says the controls failed, gives the fake id's result and no skip rate | v0.22 item 4 |
| H4 | The lookup patched so 7737124 comes back not found | Run | As H3, naming the known-live control | v0.22 item 4 |
| H5 | The set v1, the lookup patched to answer every id | Run | Exactly nine lookups: 999999999 first, then 7737124, then E03, E06, E07, E08, E09, E10 and E11 in table order; E01, E04, E05, E12 and E13 are never looked up, and E04, E05, E12 and E13 carry "constructed, not looked up" | v0.22 items 4, 6 |
| H6 | E01 (ashby:notion), with state version 4 listing it live; then with a state file that does not | Run each | With it: E01's liveness is "live in state version 4 (Run 3's Notion list)", no lookup. Without it: E01 is unchecked, and its line says it is to be replaced (APPROVAL.md §5) | v0.22 items 2, 4 |
| H7 | The harness's lookup budget patched to 5 | Run | Five lookups, then none; every entry not yet looked up is "not looked up (lookup budget)", its verdict skip if FILTER v2 rejected it, otherwise unchecked; the skip rate excludes the unchecked entries and states how many | GATE.md v0.8 §2 |
| H8 | The clock patched so that fewer than 10 of the 60 seconds remain before a lookup | Run | That lookup does not start; the rest as H7, naming the seconds budget | GATE.md v0.8 §2 |
| H9 | The lookup patched to time out for one entry | Run | No retry; that entry is "lookup failed: unchecked", never dead or live | v0.22 item 4 |
| H10 | A set row with an Ashby board marked "yes" | Run | No request for it: "no single-posting lookup on Ashby", unchecked. Every lookup that is sent passes agent/policy.py's host check for boards-api.greenhouse.io over https | v0.22 item 4; GATE.md §5 |
| H11 | Three postings: one FILTER v2 rejects; one it keeps whose lookup comes back not found; one it keeps whose lookup comes back found | Run | skip, with the failing conditions named; skip (dead); keep | v0.22 item 6 |
| H12 | A four-entry set with known harness verdicts, hand verdicts and predicted verdicts | Compute the report | The skip rate, the rate per kind, right and wrong skips, kept ÷ must-keep and the predictions matched equal the values worked out by hand in the test | v0.22 item 7; APPROVAL.md §5 |
| H13 | E03's lookup patched to come back found | Run | E03's verdict is as measured, and its line says it came back the wrong way and is to be replaced (tests/expected/eval_set.md §3) | v0.22 item 6 |
| H14 | eval/results/ already holding a file with the run's name | Run | It stops before writing; the existing file is byte for byte unchanged | v0.22 item 7 |
| H15 | Any run | Run | The only files created are the two in eval/results/; state/, notes.md, proposals/, approvals.tsv and output/ are unchanged | v0.22 item 7 |
| H16 | A set row with a missing column | Run | It stops before any lookup, naming the row | v0.22 item 1 |
| H17 | The source tree | Inspect every import | The agent does not import tools/eval_harness.py; the harness imports none of agent/run.py, tools/approve.py and tools/propose.py | v0.22 item 1 |
| H18 | agent/limits.py and GATE.md | Read both | The harness's two budgets in agent/limits.py equal GATE.md v0.8 §2's 12 lookups and 60 seconds | v0.22 item 5 |

## Changelog
- **v1 — 2026-12-06.** Eighteen cases for the evaluation harness, written before its code. Drafted by Claude (Claude.ai) in the review chat at my request; I read each Expected cell before this commit; the decisions are mine.
