# APPROVAL.md: what a "yes" means (written before the gate is built)
*Carried over unchanged from my JS5 (`../js5-gate-register-run/APPROVAL.md`, my words, committed before the gate code on 2026-12-14). The final-project gate still enforces it.*

**Anisha Gaikar · JS5.** Claude Code wrote the questions in *italics*. **Every answer after "My answer:" is typed by me.** This file is committed before any gate code exists.

**Background (facts, filled by Claude Code):**
- My agent watches 5 public job boards (Stripe, Datadog, Klaviyo, Lyft on Greenhouse; Palantir on Lever) for the fictional persona Nadia Okafor.
- Each run it makes a **shortlist**, the postings that pass filter v1.2. That shortlist is the **proposal** a person must approve before anyone acts on it.
- JS4 showed that 30 of about 1,750 remembered postings disappeared in 3 days, and that one "gone" posting came back.

## 1. The proposal
*What exactly is being approved? Which boards, which date's run, and how long should a yes stay valid before it expires? (Think: postings close within days.)*

**My answer:**
I am approving the shortlisted jobs from Stripe, Datadog, Klaviyo, Lyft and Palantir from the December 13, 2026 run. I think the approval should be valid for only 24 hours because jobs can close or change anytime.

## 2. The approval predicate
*a) Who is allowed to approve? b) What must be true at the moment of approval for the yes to count? (For example: every shortlisted posting re-checked as live within some number of hours, nothing on the shortlist from your "must skip" list, the fingerprint matching.) c) What makes a yes stop counting?*

**My answer:**
Only I should be allowed to approve the shortlist. Before approval, all jobs should be checked within the last 2 hours, none should be from my must-skip list, and the fingerprint should match. If a job closes, the shortlist changes or 24 hours pass, my approval should no longer count.

## 3. The fingerprint
*The gate binds the yes to a fingerprint (a hash) of the exact shortlist. Which parts of a posting should be inside the fingerprint, so that a change to them cancels the yes? (For example: the posting id, title, location, pay, full text, the run date, the scope.) Is there anything that should NOT cancel a yes?*

**My answer:**
I would include the job ID, title, location, salary, job description, requirements, run date and board scope in the fingerprint. Changes to these can affect my decision. Small formatting changes or extra spaces should not cancel my approval.

## 4. Refuse, defer, escalate
*When should the gate say:*
- *a) **NO** (refuse)?*
- *b) **NOT YET** (defer)?*
- *c) **THIS NEEDS SOMEONE ELSE** (escalate), and who is that someone?*

*Give at least one concrete situation for each.*

**My answer:**

- Refuse: If a job is already closed, the fingerprint does not match or the shortlist contains a must-skip job.
- Defer: If the agent cannot check whether a posting is still active because of a network error.
- Escalate: if work authorization is unclear, I would check with the university's international student office because they would know more about student work eligibility.

## 5. The evaluation set: postings the agent must skip
*Claude Code will show you a table of real postings from today's run (file `eval/candidates.md`). In that file, mark the ones the agent **must skip**, with a reason. Include at least: a dead posting, a location or work-authorization mismatch, and a posting that only matches on keywords. Here, say what kinds of postings you think will fool the agent, and what skip rate you expect (the brief says a healthy run skips at least half).*

**My answer:**
I would consider US-based jobs only, including other US cities. I would skip jobs requiring work authorization that Nadia does not have. If her authorization is unknown, the agent should ask me.

I think jobs containing words like "analyst" or "data" can fool the agent even when the actual role is different. Closed jobs and senior-level positions can also be a problem. I expect around 90% of these 20 postings to be skipped based on my initial labels.

## 6. Attention budget
*How many shortlisted postings can you honestly review in one sitting? What should the agent do when the queue is longer than that?*

**My answer:**
I think I can properly review 5 jobs in one sitting. If there are more than 5, the agent should show the most relevant ones first and keep the remaining jobs pending for the next review. It should not automatically approve them.
## 7. Addendum after the review (2026-12-14, written after the gate was built)
*Review finding #7 (judged genuine): the international student office cannot decide for a fictional person. In your own words: who now decides a work-authorization question, what changed in REGISTER §5/§6, and that the gate code still labels its escalation "the university's international student office" (its test is frozen, so the code was not changed).*

**My answer:**
I should decide work authorization questions based on Nadia's defined profile and leave the job pending if her eligibility is unclear. I changed my decision in REGISTER §5 and §6 after accepting review finding #7 because the student office cannot decide eligibility for a fictional person. The gate code still mentions the university's international student office because its test is frozen, so the code was not changed.
