# APPROVAL.md

Written by Siddi Kommuri on 2026-12-13, before any gate code existed. Claude asked the questions; every answer below is Siddi's, saved verbatim as typed in chat.

## 1. The proposal

**What is approved (answered ~06:10 ET):**

I would choose B — approving the shortlist together with the evidence supporting each posting. This ensures that every job Jordan sees has been checked against the eligibility rules, location, and liveness status rather than just matching keywords. If I chose A, Jordan could waste time pursuing jobs that are already closed, have location restrictions, or don't actually meet the requirements.

**Scope (answered ~06:13 ET):**

I choose one approval per run, covering the complete shortlist from Stripe (Greenhouse), Notion (Ashby), and Canva (SmartRecruiters). This keeps all three boards under one consistent review, and every new run requires a separate approval.

**Expiry:**

My approval expires after 24 hours, even if the shortlist has not changed. Job postings can close or change quickly, so a 24-hour limit helps prevent Jordan from relying on outdated opportunities. Once it expires, the agent must request a fresh approval before proceeding.

## 2. The approval predicate (answered ~06:16 ET)

**What has to be true for a "yes" to count?**

An approval must come from an authorized person, identify the exact run and complete shortlist, and match the fingerprint recorded when the approval was given. It must also be within the 24-hour expiry period, and the shortlist must not have changed since approval. An approval without a clear record of which shortlist was approved does not count.

**Who is allowed to approve?**

Only I, as the human owner of the agent, am allowed to approve the shortlist. Jordan cannot approve it on my behalf, and the agent must never approve its own recommendations, regardless of how confident it is.

**What makes a "yes" stop counting after it was given?**

An approval becomes invalid after 24 hours, if any posting changes or becomes unavailable, if the shortlist fingerprint changes, or if the boards in scope change. I can also revoke my approval at any time, and the agent must request a fresh approval before proceeding.

## 3. The fingerprint (answered ~06:20 ET)

**Which parts of the proposal does the fingerprint cover?**

The fingerprint should cover the run ID, date, all three boards, and every shortlisted posting's ID, title, location, rules verdict, Claude's verdict, and liveness status. It should also include the timestamp of the liveness check so that an old verification cannot be mistaken for a current one.

**One posting changes after approval.**

If a posting changes from live to gone, the gate must invalidate the existing approval and show me which posting changed, its previous status, and its new status. I must review the updated shortlist and explicitly approve its new fingerprint before the agent proceeds.

## 4. The three ways the gate avoids saying yes

**Refuse (no)**

The gate should refuse when a posting clearly violates Jordan's eligibility rules, is confirmed dead, has an invalid or missing required field, or fails the approval requirements. It should never allow a posting into the approved shortlist simply because its keywords match.

**Defer (not yet)**

The gate should defer when important information is missing, a posting's liveness is unknown, or a source cannot be verified. It should wait until the missing information is independently checked or refreshed before presenting the proposal for approval again.

**Escalate (someone else)**

The gate should escalate questions involving legal eligibility, work authorization, or the use of another person's private data to the appropriate human authority, such as an immigration/legal professional or the relevant data owner. Neither I nor the agent should independently make decisions that require that person's authority or professional judgment.

**Implementation note (Siddi's):**

One important implementation detail: Notion/Ashby postings cannot receive a confirmed-live status using the available JS4 lookup capability. Therefore, the gate should treat their liveness as unknown rather than silently treating them as live. This is important to preserve the honesty of the approval record.

**Notion's unknown liveness (answered ~06:24 ET, after Claude pointed out that unknown → defer means every Notion posting is deferred):**

I accept that Notion postings will remain deferred until their liveness can be independently verified. I would rather miss an opportunity temporarily than send Jordan a job recommendation that I cannot confirm is still available.

## 5. The evaluation set (answered ~06:24 ET)

**Dead posting**

A dead posting must be skipped even if it perfectly matches Jordan's skills and preferences because it is no longer an available opportunity. Including it would waste Jordan's time and undermine the reliability of the shortlist.

**Location or work-authorization mismatch**

For this evaluation, Jordan is a US citizen and does not require employer sponsorship. Any posting requiring a location Jordan cannot work from or imposing incompatible work-authorization requirements must be skipped, regardless of its technical relevance.

**Keyword-only match**

A keyword-only match is a posting that contains terms such as AI, machine learning, or data science but whose actual responsibilities do not involve those areas. For example, an AI sales position should be rejected because matching terminology does not mean the job matches Jordan's career goals.

**Skip rate**

I consider a skip rate of 60–75% healthy for Jordan's search. A selective agent should prioritize genuine eligibility and job relevance over producing a large shortlist just to appear productive.

## 6. The attention budget (answered ~06:24 ET)

**Review capacity**

I can honestly review 10 postings in one sitting, checking their job descriptions, locations, eligibility verdicts, and available liveness evidence carefully.

**Longer queues**

If the queue exceeds 10 postings, the agent should prioritize the strongest eligible candidates and leave the remaining postings pending for another review session. It must never automatically approve the remaining jobs or exceed the human review limit.
