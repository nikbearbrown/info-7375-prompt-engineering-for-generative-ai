# APPROVAL.md: what a "yes" means (written before the gate is built)
**Anisha Gaikar · JS5.** Claude Code wrote the questions in *italics*. **Every answer after "My answer:" is typed by me.** This file is committed before any gate code exists.

**Background (facts, filled by Claude Code):**
- My agent watches 5 public job boards (Stripe, Datadog, Klaviyo, Lyft on Greenhouse; Palantir on Lever) for the fictional persona Nadia Okafor.
- Each run it makes a **shortlist**, the postings that pass filter v1.2. That shortlist is the **proposal** a person must approve before anyone acts on it.
- JS4 showed that 30 of about 1,750 remembered postings disappeared in 3 days, and that one "gone" posting came back.

## 1. The proposal
*What exactly is being approved? Which boards, which date's run, and how long should a yes stay valid before it expires? (Think: postings close within days.)*

**My answer:**

## 2. The approval predicate
*a) Who is allowed to approve? b) What must be true at the moment of approval for the yes to count? (For example: every shortlisted posting re-checked as live within some number of hours, nothing on the shortlist from your "must skip" list, the fingerprint matching.) c) What makes a yes stop counting?*

**My answer:**

## 3. The fingerprint
*The gate binds the yes to a fingerprint (a hash) of the exact shortlist. Which parts of a posting should be inside the fingerprint, so that a change to them cancels the yes? (For example: the posting id, title, location, pay, full text, the run date, the scope.) Is there anything that should NOT cancel a yes?*

**My answer:**

## 4. Refuse, defer, escalate
*When should the gate say:*
- *a) **NO** (refuse)?*
- *b) **NOT YET** (defer)?*
- *c) **THIS NEEDS SOMEONE ELSE** (escalate), and who is that someone?*

*Give at least one concrete situation for each.*

**My answer:**

## 5. The evaluation set: postings the agent must skip
*Claude Code will show you a table of real postings from today's run (file `eval/candidates.md`). In that file, mark the ones the agent **must skip**, with a reason. Include at least: a dead posting, a location or work-authorization mismatch, and a posting that only matches on keywords. Here, say what kinds of postings you think will fool the agent, and what skip rate you expect (the brief says a healthy run skips at least half).*

**My answer:**

## 6. Attention budget
*How many shortlisted postings can you honestly review in one sitting? What should the agent do when the queue is longer than that?*

**My answer:**
