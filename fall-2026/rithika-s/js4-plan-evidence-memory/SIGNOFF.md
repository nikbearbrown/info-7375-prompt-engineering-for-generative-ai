# Sign-off: Job-Search Agent 4

**Checked: which properties, by which of my own tests**
- Versioned memory, stale-write rejection, corrupt-file stop, history archive: `tests/test_js4_store.py`
- Partition and chronology refusal: `tests/test_js4_compare.py`
- Notes interleaving (the premortem case) and re-apply without recompute: `tests/test_js4_notes.py`
- C1–C7, including the second-unescape note that still fails: `tests/test_js4_checks.py`
- Exact locked-down `claude -p` command, prompt only through stdin: `tests/test_js4_claude.py`
- Worker selection independent of A, overflow labels, partial runs: `tests/test_js4_workers.py`
- Run, diff and demo behavior: `tests/test_js4_run.py`, `tests/test_js4_diff.py`, `tests/test_js4_demo_premortem.py`
- Full suite: 393/393 on Python 3.14.10 (the 259 inherited JS3 tests unchanged)

**How**
- By hand: I read the `git diff` of the edit Claude Code made without my approval (`js4/checks.py`); pass/fail logic was unchanged, only failure details were added. I read the run reports, the diff file and the evidence JSON.
- By recomputation: jq recount of jobs, new and gone from the raw files; `curl` to Greenhouse's API for a gone posting (404); Claude Code's startup record for the subprocess (`tools: []`, `mcp_servers: []`).
- By tests: Claude Code wrote the JS4 tests. I read and ran them. None were written by me before reading Claude's code.
- With Claude's help: drafting the plan, the review (a separate Claude session), the commands, and these documents (see SOURCES.md).

**Not checked**
1. Content changes on the same posting id (location or pay edited without a new id) are not tracked (review point #12).
2. The Nov 10 snapshot's hash proves it is unchanged since it was committed on Nov 25, not what Greenhouse returned on Nov 10.
3. The stale check is not a lock between processes. Two separate runs writing at the same instant are not covered.
4. Only claims Claude chose to make were checked. Omissions are not checked, and C2 never ran on real data.
5. Worker B's fit / not-fit verdicts were not compared with my own labels.
6. Subprocess isolation was checked from the startup record once, on Claude Code 2.1.332. It is not re-checked on every run.
7. `js4/checks.py` reuses a private name from `agent/fetch.py` (`_AllowListRedirectHandler`); a change there could break C1 silently.
8. The injection tripwire is a substring list. A paraphrased instruction would not be flagged (the structural protection still applies).
9. Remote status is not checked on its own: C3 compares only the location field, not remote statements in the posting body.

**Not claiming**
- That any posting is a good fit for the persona, or that Worker B's judgments are accurate.
- That Workers A and B are independent opinions.
- That the agent works on boards other than Scale AI's Greenhouse board.
- That the agent ever applies, emails, messages or logs in. It doesn't.

**Signed or withheld:** Signed, Rithika Sankar Rajeswari, 2026-12-06

## Driver's seat

| Task | Claude should do | I should do | Why |
|---|---|---|---|
| Plan | Draft from my decisions; review it in a separate session | Make the decisions, judge each criticism, choose the counterexample | The plan sets what the agent is allowed to do; that authority is mine |
| Code and tests | Write modules and tests inside the plan and the path policy | Approve edits, read diffs, run the tests | I must be able to explain and defend what runs under my name |
| Claims about postings | Generate the summary and Worker B's judgments | Decide which checks I rely on before trusting a claim | A fluent claim is not evidence |
| Which check counts as independent | Propose checks and run them | Decide whether a check fails differently from the thing that produced the claim | Claude can't certify itself: a model re-reading its own output shares its blind spots. Choosing the independent check is a judgment about evidence, and that judgment is what I am accountable for |
| Memory and budgets | Read them and follow the rules | Change budgets and config only by commit | Step 0 refuses uncommitted config, so the agent can't widen its own limits |
| Sign-off | Draft the list from the evidence | Sign or withhold | Signing is a human decision |
