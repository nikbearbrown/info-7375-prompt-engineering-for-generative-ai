# Sign-off — Job-Search Agent 4

**Checked: which properties, by which of my own tests (name them)**

| Property | Test / check | How |
|---|---|---|
| The plan came before the run | commit order: PLAN v1.0 `74fa275` → review + v1.1 + EVIDENCE + PREMORTEM `5627809` → code `7556b71` → Day 0 `90ed79c` → Day 1 `127d77b` → v1.2 amendment `d259ab8` → tests-first v1.2 code `ed6a870` → Day 2 `219ebc0` | by `git log` |
| The review's facts (#11, #12, #14, #15) | `review/fact-checks.txt` (JS2's saved files) | by recomputation, with Claude's help |
| A stale write is rejected, never overwrites, and the loser merges | `test_commit_and_stale_write_rejected`, `test_two_threads_same_parent_one_wins`; real traces of Day 0 and Day 1 (`MEMORY.md` §2) | by tests + the real runs |
| HEAD crash / tampered version | `test_head_repaired_after_crash`, `test_tampered_version_not_used` | by tests |
| Lost update predicted, then triggered | `PREMORTEM.md` §1 (before code) → `tools/premortem.py` (`demo/premortem/result.json`) | by a deliberate trigger |
| A summary number that disagrees with the files withholds the report | `test_planted_summary_number_withholds_report`; `tools/plant.py` P1 (411 vs 99) | by a planted error |
| A changed quote fails C-QUOTE; a wrong "new" fails C-NEW | `test_quote_pass_and_planted_fail`; P2; P3 (411/411) | by planted errors |
| Gone means a 404 from the source, not a missing list entry or a timeout | `test_two_days_stale_path_gone_and_ctrace`, `test_transient_lookup_is_not_gone`; Day 1: 10 confirmed (`MEMORY.md` §4) | by tests + the live run |
| A failed board never changes memory; 4xx not retried | `test_4xx_not_retried_and_memory_unchanged`; planted `notarealco-js4` on both days | by tests + runs |
| Posting text in notes is data | `test_injection_flagged_not_obeyed`; `tools/injection.py` (0 claims changed) | by a planted posting |
| Only allow-listed hosts, GET, https | `test_allow_list` | by a test |
| The v1.2 sponsorship and sample rules | `tests/test_v12.py`, **written before the code**, logged failing (`tests/logs/03-*`) then passing (`04-*`) | test-first |
| One "gone" claim is really gone: Databricks 6865698002 "Software Engineer - New Grad (2027 Start)" | I opened `https://boards-api.greenhouse.io/v1/boards/databricks/jobs/6865698002` in my own browser on 2026-11-30 at 3:38 PM ET. It showed `{"status":404,"error":"Job not found"}`, the same as the agent's C-LIVE at 20:09 UTC. One posting only. It's the same endpoint the agent used, so it confirms the agent read it right, not that the endpoint is right. I kept no screenshot (my browser tabs are private) | **by hand**: me |

**How:** by tests (Claude wrote the code and the tests; only `tests/test_v12.py` was written before the code it
tests); by recomputation (C-TRACE, the planted errors, the fact checks); by planted errors and a deliberate
premortem trigger; with Claude's help (Claude wrote all code and drafted every document from my choices; a separate
headless Claude session reviewed the plan).

**Not checked:**
1. **Whether a sponsorship label is right.** C-QUOTE only shows the quote is in the posting. F2 showed real quotes
   with wrong labels. v1.2 fixed two phrasings, but nobody has read the other 718 `work_auth` claims.
2. **Whether pay is pay.** C-PAY caught "$250 - $1B revenue" only because min > max (F3). It doesn't check
   currency, hourly vs annual, or a revenue range written small-to-large.
3. **Ashby liveness.** No per-posting endpoint is on my allow-list, so every OpenAI/Notion "live" and "gone" is
   `unverified` (155 OpenAI + Notion postings missing on Day 1 stay unverified, and 177 on Day 2).
4. **Most Greenhouse liveness.** 10 lookups per run against ~1,500 Greenhouse postings. On Day 1 none went to a
   listed posting (F1). On Day 2 (v1.2) 4 did, all live, which is 4 of ~1,520.
5. **Location rules.** C-LOC shares `location_state` with the generator, so a rule blind spot (e.g. "SF / London",
   "San Francisco" with no state = `unknown`) passes both.
6. **What a model would do with the notes.** No model reads them in this agent; if one did, `quoted_text` would need
   fencing in that prompt too.
7. **Each site's terms of use.** I used only the public read-only APIs, but I did not re-read Greenhouse's or Ashby's
   terms for this assignment.

**Not claiming:**
- That the two workers are two opinions. They are two looks at different data with the same judgment (`WORKERS.md`).
- That "new" means new on the board. 31 of Day 1's 411 have older employer dates (F4).
- That Day 0 is a live day. It is a SEEDED replay of JS2's 2026-11-10 bodies.
- That memory is correct about postings it did not recheck. It says `unverified`, and that is all it says.

**Signed or withheld:** Signed: Riya Kapadnis, 2026-12-06 *(Riya: name, date)*

---

## Driver's seat

| Claude should | I should | Why |
|---|---|---|
| draft the plan from my choices, and write the code and tests | make the choices: boards, days, workers, the failure to predict, the budgets | the plan is a promise about what the agent may do; I'm the one held to it |
| review the plan hard, as a separate session that hasn't seen my reasoning | check each criticism against the files before accepting it (#12's premise was false) | a reviewer handed my plan can still be wrong; I accepted 18 of the 21 findings and took 3 in part |
| run every check, every time, and refuse to show a summary that disagrees with the files | **decide which check counts as independent** | Claude can tell me two checks use different code. Whether they fail *differently* (different source, different time, different reader) is a judgment about where errors come from. C-QUOTE "passed" F2's wrong labels; only knowing that a quote isn't a meaning tells you that pass is worth little. If Claude grades its own checks' independence, a model is checking itself |
| keep memory versioned, label every fact's source, and say "unverified" instead of "live" | decide when a remembered fact is good enough to act on | an application rests on "it's still open"; only a fresh source lookup, or my own look, supports that |
| read postings and quote them | apply, email, message, or log in, myself | the agent never does these; an application goes out under my name |
