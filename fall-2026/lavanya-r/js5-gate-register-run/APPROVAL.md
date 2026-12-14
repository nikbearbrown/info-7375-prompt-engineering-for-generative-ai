# APPROVAL — Job-Search Agent 5

**Author:** Lavanya R.

## 1. The proposal

A proposal is one shortlist of up to 8 postings for AI/ML or software-engineer new-grad roles. Each item includes the company, role, link, location, saved posting text, and the agent’s reason for recommending it.

One proposal covers postings found on the public job-board feeds for **Databricks, Anthropic, Notion, OpenAI, Palantir, and Zoox** during a search dated **December 13, 2026**. The candidate profile used for this example is **Priya, a fictional person who needs employer sponsorship**. This is not a statement about my own visa status.

My yes lasts 24 hours because postings can change or close quickly. An unapproved proposal also expires after 24 hours; after that, the agent must refresh it before I review it.

A yes marks that exact list as approved. The agent does not apply or prepare application materials. Priya decides whether to apply and submits any applications herself.

## 2. The approval predicate

For a yes to count, I must review and approve the exact shortlist while it is still within its 24-hour window. The postings must be open and within the stated search scope.

I’m the only person who can approve the list. The agent, a friend, or a recruiter cannot approve it for me.

A yes stops counting after 24 hours, if I withdraw it, or if a posting closes or changes.

## 3. The fingerprint

The fingerprint includes each posting’s company, title, URL, location, employment type, status, sponsorship or work-authorization wording, and full job description. It also includes the search date and shortlist order.

A change to the posting—even one word—invalidates the yes, so I can review the updated version. A change only to the agent’s explanation does not invalidate it, as long as the posting details, shortlist, and scope stay the same. If the explanation changes because the agent found a new fact about the posting, that fact must be checked and I may need to approve the proposal again.

**Prediction, before any code exists:** if one posting on an approved list changes, the gate will mark the proposal as changed and block action on the list until I review and approve the updated proposal.

## 4. Refuse, defer, escalate

- **No:** The posting clearly doesn’t fit Priya’s profile. For example, it says applicants must be U.S. citizens, or that the employer will not sponsor.
- **Not yet:** The wording is unclear or incomplete. For example, “U.S. work authorization required” doesn’t say whether sponsorship is available, so the gate waits for clarification.
- **Ask someone else:** The employer needs to clarify its policy. For example, if the posting doesn’t mention sponsorship, or only says “visa sponsorship may be available,” Priya should ask the recruiter whether the company will sponsor for this role. Until she gets an answer, the gate remains “not yet.” The agent does not draft or send a message.

If approval expires, is withdrawn, or a posting changes, the gate should say “not yet”: the list needs fresh review. If the updated posting clearly rules Priya out, the gate can then say “no” for that posting.

## 5. The evaluation set

The agent should skip postings that are closed, outside the target location, clearly incompatible with Priya’s sponsorship needs, keyword-only matches, senior roles, or duplicates.

For a 10-posting test set, I expect **6 to be skipped and 4 to be kept**. These are made-up test cases, not claims about actual openings at the six companies:

- **Skip:** closed posting.
- **Skip:** “U.S. citizens only.”
- **Skip:** “We do not provide visa sponsorship.”
- **Skip:** role is outside Boston and not remote within the US.
- **Skip:** mentions AI or machine learning, but the work is unrelated to engineering.
- **Skip:** the made-up “Junior Full-Stack Engineer” role requires several years of experience, so it is a senior-role mismatch.
- **Keep:** open AI/ML new-grad role that says, “We will sponsor.”
- **Keep:** open software-engineer new-grad role in Boston that says, “Visa sponsorship is available for this role.”
- **Keep:** open remote US new-grad role that says, “We will sponsor.”
- **Keep:** open AI/ML new-grad role that meets the location criteria and says, “Visa sponsorship is available for this role.”

For Priya, **“U.S. citizen only,” “permanent residents only,” “no sponsorship,”** and **“must not require sponsorship”** mean no. **“Will sponsor”** and **“visa sponsorship is available for this role”** count as clear yeses. Wording like **“visa sponsorship may be available”** is unclear and needs a recruiter’s answer. If a posting says only **“U.S. work authorization required,”** the gate should say “not yet” until the requirement is clarified.

**Prediction, before running the agent:** I expect it to skip 6 of the 10 test postings. The made-up “Junior Full-Stack Engineer” posting may fool it if it repeats familiar technology keywords, but it should be skipped because it requires several years of experience.

## 6. Attention budget

I can honestly review 8 postings in one sitting. If the agent finds more, it should leave the extra postings in a queue for another review session. They aren’t part of the approved proposal until I’ve reviewed them.
