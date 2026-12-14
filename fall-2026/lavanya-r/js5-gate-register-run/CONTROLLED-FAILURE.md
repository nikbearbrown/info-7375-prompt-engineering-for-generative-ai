# CONTROLLED FAILURE — Job-Search Agent 5

**Author:** Lavanya R.

## 1. Prediction (written before the failure is triggered)

**Expected failure:** The liveness check may say a posting is still live just because its page still loads, even if the company has changed an important requirement, such as sponsorship or experience level. The filter and Claude could both miss that change if they judge the same saved version.

**Independent check:** Before acting on a shortlist, I will open the employer’s current posting myself and compare its full text with the saved copy, paying special attention to location, experience, and sponsorship requirements. This check uses the current employer page, not the agent’s filter, Claude’s judgment, or the liveness result. If the posting differs, I will stop and mark the proposal “not yet” until it is reviewed again.

## 2. Triggered

SEEDED, 2026-12-13T20:57:38Z (commit e878f95): `python3 -B demos/controlled_failure.py trigger` made a stale saved copy of today's shortlisted posting (`ashby/openai/5b9d3824-12a3-4574-9d85-932b690ad43f`, "Software Engineer, Workplace Systems") with the line "We will sponsor." appended. The agent's view of that copy ([out/controlled-failure/trigger.json](out/controlled-failure/trigger.json)): liveness **live** (the id is in today's listing; Ashby postings get no direct GET), gate sponsorship rules **pass** (read as a clear yes). The failure in section 1 happened: the agent would have recommended the posting on the stale copy.

## 3. Caught

Checked the live posting on December 13, 2026, at 4:01 PM ET. The location matches San Francisco or Mountain View, and the experience requirements match the saved copy but read like a founding role for an experienced engineer, not a new-grad role; the live page also identifies it as hybrid and full-time. The saved copy adds “We will sponsor,” which I couldn’t verify on the live page, so my decision is not yet until Priya confirms sponsorship with the recruiter.

## 4. Recovery and review

Recovery record: [out/controlled-failure/recover.json](out/controlled-failure/recover.json) and [diff.txt](out/controlled-failure/diff.txt) (re-fetched 2026-12-13T21:12:51Z, commit dc0197d).

Yes, the recovery was right: the fresh copy showed that the saved “We will sponsor” line wasn’t present on the live posting, so the gate correctly asked for clarification instead of trusting the old approval. I decide no for this shortlist because the role is hybrid in San Francisco or Mountain View and describes an experienced founding engineer role, so it misses the location and new-grad criteria regardless of sponsorship.

**Correction after review finding 6** (2026-12-13, written by Claude at my request): no approval existed when the recovery ran, so the gate did not reject an old approval. On the refreshed posting it said “ask someone else” (no approval on record; the posting does not mention sponsorship), shown in [out/controlled-failure/recover.json](out/controlled-failure/recover.json). The demo never called the decision function with an approval. After the review fixes (commit `adf49d9`) the gate refuses this posting on location, matching my decision above.
