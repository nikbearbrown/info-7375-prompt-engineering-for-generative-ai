# APPROVAL.md — the gate (written before any gate code)

Arundhati K · INFO 7375 · JS5 · persona: Rohan Desai (fictional)

> Status: DRAFT, nothing built or run in this folder. Sections marked **[ARUNDHATI]** are mine, in my own words,
> committed before the gate code. Section 0 is a Claude-proposed starting structure (2026-12-03); I accept, change or
> reject it in section 1. Later changes go under **Revisions** with a date; nothing above it is edited after the gate commit.

> How these were collected (2026-12-11): Claude offered options in chat; the choice and the words after it are mine, pasted unchanged.

## 0. Starting structure (Claude-proposed, 2026-12-03 — I edit this)

What the agent would propose, built only from my earlier work:

| piece | from | what it does here |
|---|---|---|
| snapshot | JS4 collector (`../js4-plan-evidence-memory/jsagent4/collect.py`) | today's raw postings from Stripe, Figma (Greenhouse) and Notion (Ashby), allow-listed GET |
| filter | JS3 filter v1.1 (`../js3-filter-tool-score/jsagent3/filter.py`, my FILTER.md rules) | keeps a short list for the persona, says why each one was skipped |
| checks | JS4 checks (C-LIVE, C-QUOTE, C-PAY, C-SILENT/C-MENTIONS) | evidence attached to each kept posting |
| proposal | new | `proposal.json`: the exact shortlist + scope + snapshot date + expiry |
| gate | new | `approve` / `refuse` / `defer` / `escalate`, bound to a fingerprint of `proposal.json` |

The gate never applies, emails, messages or logs in. "Approved" only means: *I may open these postings myself and decide.*

## 1. The proposal [ARUNDHATI]

**[ARUNDHATI]** What exactly is being approved? (Accept/change the structure above.) Which boards, which snapshot date,
and how long until the proposal expires? Why that expiry (think: how fast did postings disappear in my JS4 run 07,
`live-check-2026-11-30`)?

**Answer:** Expiry: 24 hours.
Why: Job postings can disappear quickly, so I don't want an old approval to remain valid when availability may have changed.

## 2. The approval predicate [ARUNDHATI]

**[ARUNDHATI]** What must ALL be true for a "yes" to count? Who is allowed to give it (only me? could a classmate or
TA?). What makes a past yes stop counting? List each condition so the code can test it one by one.

**Answer:** Who may approve: only me.
Why: It's my job search and my responsibility to make the final decision. Nobody else should approve on my behalf.

## 3. The fingerprint [ARUNDHATI]

**[ARUNDHATI]** What goes into the fingerprint (posting IDs only? title, location, full text? scope? snapshot date?
expiry?), and what is deliberately left out, and why? Predict: if ONE posting's text changes after I approve, what
should the gate say?

**Answer:** Everything shown.
If one posting's text changes: The gate should reject the old approval and ask for fresh approval because even one change means I'm no longer approving the exact same posting.

## 4. Refuse / defer / escalate [ARUNDHATI]

**[ARUNDHATI]** One concrete example each, in my words:
- **No** (refuse): A posting that explicitly requires an active US security clearance or eligibility I cannot meet.
- **Not yet** (defer) — and what happens to the proposal while it waits: A posting with no salary or compensation information; hold it until I review whether the opportunity is worth pursuing.
- **This needs someone else** (escalate) — who, and why it is not my call alone: A posting with unclear F-1/CPT eligibility or visa sponsorship requirements should go to the Northeastern OGS office for clarification.

## 5. Evaluation set that can embarrass the proposal [ARUNDHATI]

**[ARUNDHATI]** Which kinds of postings should my agent SKIP? At least: a dead posting, a location or work-authorization
mismatch, a posting that only matches keywords. How will I try to fool my own agent (what will I plant or pick)?
Where do the real examples come from (JS3 audit? JS4 C-LIVE 404s? JS4 C-MENTIONS "executive sponsor" cases?)

**Answer:** Test the November 30 dead postings, Dublin/London postings, and keyword-only matches such as postings mentioning Visa or payments without actually matching the target role. Also test changed URLs and expired application links.

## 6. Attention budget [ARUNDHATI]

**[ARUNDHATI]** How many postings can I honestly review in one sitting (JS3: I hand-checked how many, in how long?).
What should the agent do when the queue is longer: cut, rank, split into batches, refuse?

**Answer:** A — 10 per sitting. Keeps the shortlist manageable and prioritizes the top-ranked opportunities.

## 7. Predictions (before building) [ARUNDHATI]

**[ARUNDHATI]**
1. Skip rate I expect on the evaluation set: about 75% — why: I expect a high skip rate because the filter should be strict about relevance, location, availability, eligibility, and verified evidence rather than accepting weak matches.
2. The one case I think the gate or filter will get wrong: Dead posting kept. Why: The agent may trust an old saved snapshot without checking whether the application link is still active.
3. Anything else I expect to break: (none given)

## Revisions

### 2026-12-11 — the structure in my words (replaces my reliance on §0) [ARUNDHATI]

I structured the pipeline so that job collection, classification, independent validation, proposal generation, approval, and action are separate steps. Today, I improved workplace classification by introducing remote, hybrid, onsite, and unknown categories instead of relying on a simple remote/non-remote decision. I also tested the changes across 1,050 postings and retained the remaining disagreement as an evaluation case. The live-page versus API discrepancy also showed that independent checks have limitations when the source itself provides incomplete information.

> Where each step lives (pointer added by Claude): collection `jsagent4/collect.py` · classification `jsagent3/filter.py` +
> `jsagent5/workplace.py` · independent validation `jsagent4/checks.py` + C-WORKPLACE · proposal `jsagent5/proposal.py` +
> `gate.make_proposal` · approval `run.py decide` → `approvals/approvals.jsonl` · action `run.py act` (G1–G5, URLs only).
> Commits: workplace `36397b55`, kept negative case `8fa8ba98`, API finding `f9c0b339`.

### 2026-12-13 — status note (Claude, at Arundhati's request to re-check the assignment)
The "Status: DRAFT, nothing built or run" line at the top describes this file when it was committed before the gate code
(`3f6c3e4e`); per the rule above it is not edited. Since then the gate was built and run — see README "What ran".
