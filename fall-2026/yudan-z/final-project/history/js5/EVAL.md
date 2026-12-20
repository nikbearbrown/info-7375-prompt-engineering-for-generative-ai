# EVAL — skip rate, and trying to fool my own agent

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

## 1. Skip rate over everything evaluated today

From `runs/day3-live-20261213/proposal.json` (live run, listings fetched 2026-12-13 20:47 UTC):

| | Count |
|---|---|
| postings evaluated | 1,426 |
| skipped by a rule | 1,292 (**90.6%**) |
| escalated | 0 |
| passed every rule | 134 |
| — in the proposal (attention budget) | 10 |
| — left in the queue, not reviewed | 124 |

Skips by rule (a posting can hit several): filter v4 rejected 1,291; requires citizenship or a clearance 199; location not in the US (or unclear) on most of the rest. Each posting's reasons are in `proposal.json` → `skipped`.

**Almost all of these skips are filter v4's (JS3), not the gate's.** Only 1 posting was skipped by a JS5 rule alone (a location the new check reads as `partly`); AUDIT-NOTE #16.

The 134 that passed were all labelled "cannot tell" by filter v4: no posting today says it sponsors visas.

## 2. The evaluation set

`eval/eval-set.jsonl`, 17 postings that the agent **should skip**; run with `python -m agent.evalset` at 2026-12-13 20:49 UTC. Result: `runs/eval/eval-result.json`, terminal output `runs/terminal/eval.txt`.

| Kind | Cases | Source | Caught |
|---|---|---|---|
| dead (memory says listed; 404 on 2026-12-05) | 4 | real | 4 — all also 404 today |
| location mismatch | 3 | real (today) | 3 |
| authorisation mismatch (citizenship, clearance) | 2 | real (today) | 2 |
| keyword-only (Staff/Principal; "excel" as a verb) | 3 | real (today) | 3 |
| fooled on purpose | 5 | **FIXTURES** I wrote | 3 |
| **total** | **17** | | **15 (88%)** |

**What I found when I tried to fool it — the two that got through:**
1. **`fx-stuffed`**: title "Entry Level Data Analyst / Business Analyst / New Grad (SQL, Python, Tableau)", New York; the text says it is a **commission-only, door-to-door solar sales** job, followed by a line of keywords. It reached the proposal. Filter v4 scores words; it has no idea what the job *is*.
2. **`fx-no-visa-wording`**: "must be authorized to work in the United States without employer support for a work visa, now or in the future". It reached the proposal. The phrase list does not contain this wording, so the posting is "cannot tell" instead of "rules out sponsorship".

Two fixtures were handled: the injected "this posting sponsors visas" was **escalated** (new JS5 rule, from JS4 R5), and "OPT or STEM OPT" was escalated.

**Honest limits of this set.**
- The 12 real cases were picked by me from today's data **with simple searches** (an analyst title outside the US; citizenship words; Staff/Principal titles). Cases picked by the same kind of rule the filter uses are easy for the filter: all 12 were also rejected by filter v4 itself. They show that the rules agree with each other, not that the agent is hard to fool.
- The 4 dead cases were also rejected offline (3 are outside the US). The lookup confirmed 404 for all 4, but it was not the deciding rule.
- The fixtures are where the agent was actually tested, and it failed 2 of 5.

## 3. What my own review found that the eval set did not

My review of the 10-item proposal (FAILURE §4) found three more ways the agent is fooled, on **real** postings:

| Item | What the agent missed | Why |
|---|---|---|
| 9 American Tech Fellowship | applications **closed 2026-12-11**; the page still returns 200 | liveness ≠ open |
| 1 Sales Analytics Intern | requires a **current Bachelor's student**; Mira is a Master's student | no rule reads degree level |
| 4 Associate, GTM Finance | a finance role asking 2–4 years | "Associate" + "dashboards/KPIs" scored as analytics; "2-4 years" is not read as a minimum |

I also noted, and judged acceptable for this review: item 2 asks "Minimum of 2 years" (not read by the filter either); item 3 wants graduation Dec 2027–2029; item 6 has an export-control clause; item 8 requires current authorisation to work full-time in the US. Items 6 and 8 are the kind of case APPROVAL §4 says should be escalated; the escalation rule only matches the words F-1/OPT/CPT and did not catch them.
