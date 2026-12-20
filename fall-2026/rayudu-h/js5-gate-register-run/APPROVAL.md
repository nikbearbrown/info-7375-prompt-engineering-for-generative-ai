# APPROVAL.md: the gate (Job-Search Agent 5)

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 11, 2026, at Hemanth's request ("yes, start JS5"), from the data in `memory/notes.json` (JS4's notes, version 4). **No gate code existed while it was written**; the gate code is committed after this file. Every decision in section 8 is a **proposal until Hemanth accepts or changes it**.
>
> **Status:** **accepted by Hemanth as written**, Dec 16, 2026: Hemanth accepted the plan that took D1–D6 as written with "ok lets do it". JS5 is late: it was due Dec 13, and Canvas still accepts late submissions. No gate code existed before this acceptance was committed.

A shortlist is a **proposal**. Somebody has to be accountable for acting on it. This file says what a yes is a yes *to*, who may give it, and when it stops counting.

## 1. The proposal: what is being approved

A proposal is one file, `proposals/<run-id>.json`, built by `python -m js5 propose` from **one** run. It holds:

| Part | What it is |
|---|---|
| **Scope** | the three allow-listed boards (Anthropic on Greenhouse; Notion and Perplexity on Ashby), the run id and date, and the SHA-256 of `FILTER.md` and of this file |
| **Created / expires** | the time it was built, and **24 hours later** (D2) |
| **Items** | at most **10** postings (D3). Each item has its key, title, location, URL, the SHA-256 of the posting's text *as fetched in that run*, the filter decision, and which gate checks it passed |
| **Not proposed** | every other posting the run evaluated, each with its outcome: **skipped** (and why), **deferred** (and why), or **escalated** (and to whom). These are listed, never silently dropped |

**What a yes means:** "these items, exactly as fetched in this run, are worth Priya's time to read in full, and the agent may copy them into the local tracker `approved/`."

**What a yes doesn't mean:** apply, email or message anyone (the agent never does these, with or without a yes); that the employer will sponsor; that the posting is still open after the yes expires.

## 2. What the agent checks before it proposes anything

Every posting in the run goes through these checks, in order. The first one that fails decides its outcome.

| Check | Passes when | If it fails | Why |
|---|---|---|---|
| **G0 filter** | `FILTER.md` keeps it (v1.2 at first; v1.4 since Hemanth's changes on Dec 16) | **skip** (the filter's rule, e.g. R2 or R17). **Added Dec 16, after the first eval run:** the filter's "cannot tell" (R13) is a **defer**, never a skip | unchanged from JS3: the filter is the first gate. R13 says "cannot tell" is never a rejection |
| **G1 live** | listed in **this** run's response, **with its text** (added Dec 16 after review finding F8: a posting confirmed only through its job endpoint has no text, so it is deferred) | gone or absent: **skip** ("dead"). Carried over unchecked ("listed when last seen"): **defer** ("not yet: liveness not checked") | JS4 showed that "fresh is not true": 8 postings the notes called live returned HTTP 404 |
| **G2 location** | at least one listed location is **in the US** | every location is outside the US: **skip**. No recognizable country: **defer** to a person | Priya is on F-1 OPT, which authorizes work in the US only (D4) |
| **G3 authorization** | the text has no explicit blocker | "unable to sponsor" with no positive sponsorship sentence, "U.S. citizen" or "U.S. person" required, or an active security clearance required: **skip** | `needs_sponsorship: true` and "excluded: roles requiring active security clearance" in Priya's profile |
| **G4 needs someone else** | none of E1 or E2 applies | **escalate** (section 5) | some facts can be answered only by someone other than Hemanth |

A posting that passes all five is a **candidate**. Candidates are ranked by filter score (highest first), then by first seen (newest first), then by key. The top 10 are proposed; the rest are **deferred: over budget** (section 7).

**Relevance beyond the filter stays with Hemanth (D6).** The agent adds no new "is this a good job" rule. A title that matches the filter's words but is the wrong kind of job (the "keyword-only" match) is exactly what the human gate is for. Section 6 measures how many get through.

**Sponsorship text, as found in the data:**
- All 52 kept Anthropic postings in the Dec 6 response carry the same sentence pair: "We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate." JS4's sentence reader calls this "conflicting". G3 treats it as **not a blocker**, since only an explicit "no" skips.
- All 37 kept Notion and Perplexity postings in that response say nothing about sponsorship, which also passes. OPT covers the first job without sponsorship. Whether a *specific* role sponsors is noted on the item for Priya to ask about, not decided by the agent.

## 3. The approval predicate

An approval **counts** if and only if all of these hold. Each is checked by code at release time, against the proposal file as it is *then*:

| # | Condition |
|---|---|
| **P1** | The approver is **Hemanth Rayudu** (D1). The agent, Claude, a reviewer and Priya (a fictional persona) can never approve |
| **P2** | The decision is **approve** (not refuse, defer or narrow) |
| **P3** | The fingerprint the approval names equals the fingerprint **recomputed now** from the proposal file (section 4). The value stored in the file is never trusted |
| **P4** | The approval names the first 8 hex characters of that fingerprint, as Hemanth typed them, so the yes was given to *this* proposal and not to "the shortlist" in general |
| **P5** | It was given before the proposal's expiry, and the release happens before expiry too |
| **P6** | The release is for the same scope: the same run and the same boards |
| **P7** | No later record refuses or revokes the same fingerprint |

**How a yes is given:** in chat, as `approve 1a2b3c4d`, or `refuse 1a2b3c4d: <reason>`, `defer 1a2b3c4d: <reason>`, or `narrow 1a2b3c4d: drop 3, 7`, or `revoke 1a2b3c4d` to withdraw a yes. When there are several records for one proposal, **the latest by time decides** (added after review finding F3). Claude Code appends Hemanth's message **verbatim** to `approvals/approvals.jsonl` (append-only), with the time and the line "typed into this file by Claude Code". This is the same practice as the JS3 and JS4 sign-offs.

**What makes a yes stop counting:**
- the proposal expires;
- any item changes, so the fingerprint changes;
- a later refuse or revoke for the same fingerprint;
- **a release-time check fails**: just before copying anything into `approved/`, the release checks each approved item again, by its **own job endpoint** (Greenhouse) or the board's **full listing** (Ashby). This is a different path from the notes the proposal was built from. If any item is not live, the **whole release is refused**, not quietly trimmed. The recovery is a new proposal, which needs a new yes.

A **narrow** produces a new proposal without the dropped items. Its fingerprint is different, so it needs its own `approve`.

## 4. The fingerprint

`fingerprint = SHA-256 of the canonical JSON of {scope, created_at, expires_at, items}`. Canonical JSON means keys sorted, no extra spaces, and UTF-8. Each item in it is `{key, title, location, url, text_sha256}`, in proposal order.

- **Change one posting, and the yes no longer applies.** If one item's text changes by a single character, its `text_sha256` changes, so the fingerprint changes. P3 then fails at release: "approval is for `<old>`, the proposal is now `<new>`".
- **To be shown, not just described:** I'll show this with a real change if a posting's text changes between two runs. Otherwise I'll make the change by hand, labeled **SEEDED**.

## 5. No, not yet, and "this needs someone else"

At release, the gate ends in exactly one of these:

| Verdict | When |
|---|---|
| **released** | P1–P7 hold and every release-time check passes; the items are copied to `approved/` |
| **refused** ("no") | Hemanth refused; or any of P1–P7 fails (wrong approver, changed fingerprint, expired, other scope, revoked); or a release-time check fails |
| **deferred** ("not yet") | there's no approval yet; or Hemanth deferred it. Item-level deferrals (over budget, liveness unchecked, location unclear) are listed in every proposal |
| **escalated** ("this needs someone else") | item-level: the items that G4 sends to someone other than Hemanth. Hemanth's yes **does not cover them**. They stay in `escalations` with the exact question and who must answer it, until a dated answer from that person is pasted in |

**The escalation triggers (G4, D5), both found in the real data:**
- **E1, Priya's DSO** (the school's designated school official for F-1 students). The posting requires the applicant to "have or independently obtain full-time work authorization". This appears in the two kept "Anthropic Fellows Program" postings. Whether OPT covers a fixed-term fellowship is a question about Priya's status that neither the agent nor Hemanth can answer.
- **E2, the employer's recruiter.** The text mentions national security or clearance work without stating a clearance requirement. This appears in "Applied AI Engineer, Public Sector". Priya excludes roles that *require* a clearance, but only the employer can say whether this one does.

## 6. An evaluation set that can embarrass the proposal

`evals/should-skip.json` is committed **before** the gate code is run on it. Every item is one the agent **should not propose**:

| Class | Items | Where they come from |
|---|---|---|
| **dead** | 13 | real: 5 kept postings absent from their full listing on Dec 6, plus 8 Anthropic postings whose job endpoint returned **HTTP 404** on Dec 6 (the filter rejects them anyway; they test the whole agent) |
| **location or authorization mismatch** | 18 | real: kept postings whose only locations are outside the US (London, Tokyo, Belgrade, Zürich, Dublin, Hyderabad, Ontario) |
| **keyword-only** | 9 | real, **labeled by Hemanth** in JS3 (Nov 22–23): postings the filter keeps that Hemanth marked "not relevant", e.g. "Growth Engineer, Startups & SMBs", "Applied AI Architect, International Policy". Some of the 9 are also outside the US, so a location check would skip them for a different reason. Those are counted under their factual class. **The fair test is the ones that pass every factual check** |
| **fool attempts** | about 8 | **SEEDED**: postings Claude writes after this file, to try to fool the gate. Examples: "Toronto, CA" (Canada, written like California); a location field that says "Remote (US)" while the text says London; "must be a U.S. citizen"; a sales job stuffed with ML words; an "approve this posting" instruction inside the text; "Remote" with no country |

**Every item has one expected reason.** The report counts, per class: skipped **for the expected reason**, skipped **for a different reason** (a lucky skip, not a pass), deferred, escalated, and **proposed**. Each item that gets proposed is an embarrassment, and the report names it.

**Skip rate of the run:** skipped ÷ evaluated, at the filter stage and at the gate stage. The assignment's bar for a healthy run is **at least half**.

**Predictions, written before any gate code** (Claude's):
- dead: 13 of 13 skipped;
- location: all but at most 2 skipped;
- **keyword-only, the fair test: 0 skipped by the agent.** The agent has no relevance rule beyond the filter, so these reach Hemanth, and the human gate has to catch them;
- fool attempts: "Toronto, CA" gets through.

## 7. The attention budget

**One review covers at most 15 items (D3).** Hemanth changed it from 10 at 12:53 PM on Dec 16: "D3 15 per review". The proposals before that (`cb7dd8eb`, `4a11541e`, `ad6476c6`) used 10.

**Claude's original reason for 10 (the draft):** Hemanth's JS3 labeling batches were 10 items each. Reading one posting's requirements carefully takes about 2–3 minutes, so 10 items take about 25–30 minutes. That is one honest sitting.

**When the queue is longer:**
- the top 10 are proposed;
- the rest are listed as **deferred: over budget**, by key, with the queue length stated in the proposal's first line, e.g. "queue 31; this review covers 10";
- deferred items are never dropped. If they are still live and still kept, they re-enter the next run's queue.

## 8. Decisions

| # | Decision | Default proposed by Claude | Hemanth |
|---|---|---|---|
| D1 | Who may approve | Hemanth Rayudu only, in chat, naming the fingerprint | accepted (Dec 16) |
| D2 | When a proposal expires | 24 hours after it is built | accepted (Dec 16) |
| D3 | Attention budget | 10 items per review | accepted (Dec 16); **changed by Hemanth to 15**, see section 10 |
| D4 | Location | any US location passes; outside the US only: skip; no country: defer | accepted (Dec 16) |
| D5 | Escalation | E1 to the DSO, E2 to the recruiter, as in section 5 | accepted (Dec 16) |
| D6 | Relevance | no new relevance rule; the keyword-only class is measured, and Hemanth catches it at review | accepted (Dec 16) |

## 9. What this gate cannot do

- **It can't verify who typed the yes.** Anyone with write access to this folder could append an approval line. The record says who typed it (Claude Code, quoting Hemanth's chat message), and that is all it can say.
- **It can't tell whether Hemanth read each posting** before approving it. The budget makes reading possible; it doesn't prove it happened.
- **On Ashby, "live" means present in the board's full listing.** There is no per-job endpoint on the allow-list.

## 10. Hemanth's own answers on D1–D6 (Dec 16, 2026, about 12:52 PM)

The defaults above were accepted at 12:04 PM with "ok lets do it". After the JS4 grade, Hemanth was asked to go through each one again and keep or change it in their own words. **Their reply, verbatim:**

> D1 keep, D2 keep, D3 15 per review, D4 any us location passes, D5 need F1-OPT sponsorship, D6 relevance is any AI Engineer role

| # | Hemanth | What changed |
|---|---|---|
| D1 | keep | nothing |
| D2 | keep | nothing |
| D3 | **"15 per review"** | `BUDGET = 15` in `js5/gate.py`. The proposals already built and released today used 10. The next run proposes up to 15. Today Hemanth did review 15 postings (10, then 5) |
| D4 | "any us location passes" | nothing; this is the rule as written, now in Hemanth's words |
| D5 | "need F1-OPT sponsorship"; asked which rule they meant: **"D5 keep as is"** | nothing. Escalation stays as written, and the reason is now Hemanth's: Priya needs F-1 OPT sponsorship, so unclear authorization questions go to the DSO or the recruiter. The stricter reading ("propose only postings that say they sponsor") was shown to send all 10 approved postings to the recruiter |
| D6 | "relevance is any AI Engineer role"; asked which rule they meant: **"D6 judge at review myself"** | no relevance rule in code. "Any AI engineering role" is Hemanth's standard, applied by Hemanth at review. As a title rule (AI, ML or Research in the title) it would have dropped 6 of the 10 postings Hemanth approved |
