# Hand-check sheet: who is right, Claude or the checker?

For each row, read **the posting's own words** and answer one letter:
- **C**: Claude is right
- **K**: the checker is right
- **B**: both are right (they agree, and the posting says so)
- **N**: neither is right
- **?**: I can't tell

Claude Code chose these ten before you answered: the six kinds of disagreement seen on days 1–2, plus four agreements. Your answers are copied verbatim into the last column.

| # | Run | Posting | Field | Claude said | Checker said | My answer |
|---|---|---|---|---|---|---|
| H1 | day 1 | Anthropic Fellows Program, ML Systems & Reinforcement Learning (anthropic) | sponsorship | does-not-sponsor | **contradicted** (rules read: case-by-case) | C |
| H2 | day 1 | Anthropic Fellows Program, ML Systems & Reinforcement Learning (anthropic) | pay | 4615–4615 USD/not stated | **contradicted** (amounts it found: [4.6, 15000]) | N |
| H3 | day 1 | Account Executive - Mid Market, DACH (hubspotjobs) | pay | 110896–129724 EUR/year | **contradicted** (amounts it found: [110.896, 129.724]) | B |
| H4 | day 1 | Controls Specialist, Security GRC  (anthropic) | remote | hybrid | **contradicted** (structured fields: {'metadata.Location Type': 'On-Site'}) | K |
| H5 | day 1 | Global Security Program Manager (notion) | remote | remote | **conflicting-source** (structured fields: {'workplaceType': 'Hybrid', 'isRemote': True}) | C |
| H6 | day 2 | Sales Manager, Small Business - DACH (hubspotjobs) | pay | None–None EUR/year | **contradicted** (amounts it found: [132, 172]) | K |
| H7 | day 1 | Controls Specialist, Security GRC  (anthropic) | sponsorship | case-by-case | **supported** (rules read: case-by-case) | B |
| H8 | day 1 | Enterprise Solutions Consultant (New York, NY) (notion) | sponsorship | does-not-sponsor | **supported** (rules read: does-not-sponsor) | B |
| H9 | day 1 | Account Executive - Mid Market, DACH (hubspotjobs) | sponsorship | not stated | **supported** (rules read: none) | B |
| H10 | day 2 | ML/Research Engineer, Safeguards (anthropic) | pay | 350000–500000 USD/year | **supported** (amounts it found: [350000, 500000]) | B |

## The posting's own words

**H1.** `greenhouse/anthropic/5183051008`, sponsorship.
- Claude's quote: "Visa Sponsorship: We are not currently able to sponsor visas for fellows. To participate in the Fellows program, you need to have or independently obtain full-time work authorization in the UK, the US, or Canada."
- In context: …ated shared workspaces in SF. We are also open to remote fellows in the UK, US, or Canada . Visa Sponsorship: We are not currently able to sponsor visas for fellows. To participate in the Fellows program, you need to have or independently obtain full-time work authorization in the UK, the US, or Canada. Program Duration: The program runs for 4 months, full-time. If you can't commit to the full duration, please still …

**H2.** `greenhouse/anthropic/5183051008`, pay.
- Claude's quote: "The expected base stipend for this role is 4,615 USD / 3,440 GBP / 6,470 CAD / 4,110 EUR per week, with an expectation of 40 hours per week for 4 months (with possible extension)."
- In context: …resentation even more important, and we strive to include a range of diverse perspectives on our team. Compensation The expected base stipend for this role is 4,615 USD / 3,440 GBP / 6,470 CAD / 4,110 EUR per week, with an expectation of 40 hours per week for 4 months (with possible extension). ML Systems & Performance Fellows Mentors, research areas, & past projects Fellows will undergo a project selection & mentor …

**H3.** `greenhouse/hubspotjobs/5986425`, pay.
- Claude's quote: "Annual Cash Compensation Range: €110.896 — €129.724 EUR"
- In context: …ance. It’s about living out our value of transparency with our employees, candidates, and community. Annual Cash Compensation Range: €110.896 — €129.724 EUR At HubSpot, we value both flexibility and connection. Whether you’re a Remote employee or work from the Office, we want you to start your journey here by building strong connections with your team and peers. If you are joining our Engineering team, you will be re…

**H4.** `greenhouse/anthropic/5436826008`, remote.
- Claude's quote: "Location-based hybrid policy: Currently, we expect all staff to be in one of our offices at least 25% of the time. However, some roles may require more time in our offices."
- In context: …on requirements: We require at least a Bachelor's degree in a related field or equivalent experience. Location-based hybrid policy: Currently, we expect all staff to be in one of our offices at least 25% of the time. However, some roles may require more time in our offices. Visa sponsorship: We do sponsor visas. However, we aren't able to successfully sponsor visas for every role and every candidate. But if we make y…

**H5.** `ashby/notion/e7c18c11-c8ab-47cf-afb6-6bfc61b5e74f`, remote.
- Claude's quote: "This is a remote role based in the United States, with travel to Notion offices, events, and other locations expected—up to 50% based on operational needs."
- In context: …al, business leaders, vendors, and building partners, balancing hands-on operations with repeatable program design. This is a remote role based in the United States, with travel to Notion offices, events, and other locations expected—up to 50% based on operational needs. A GREAT TUESDAY: - Review regional differences in access control or visitor management and turn them into clear priorities for the global parity pro…

**H6.** `greenhouse/hubspotjobs/7774493`, pay.
- Claude's quote: "Annual Cash Compensation Range: €132,82 — €172,67 EUR"
- In context: …egal compliance. It’s about living out our value of transparency with our employees, candidates, and community. Annual Cash Compensation Range: €132,82 — €172,67 EUR At HubSpot, we value both flexibility and connection. Whether you’re a Remote employee or work from the Office, we want you to start your journey here by building strong connections with your team and peers. If you are joining our Engineering team, you w…

**H7.** `greenhouse/anthropic/5436826008`, sponsorship.
- Claude's quote: "Visa sponsorship: We do sponsor visas. However, we aren't able to successfully sponsor visas for every role and every candidate."
- In context: … of our offices at least 25% of the time. However, some roles may require more time in our offices. Visa sponsorship: We do sponsor visas. However, we aren't able to successfully sponsor visas for every role and every candidate. But if we make you an offer, we will make every reasonable effort to get you a visa, and we retain an immigration lawyer to help with this. We encourage you to apply even if you do not believ…

**H8.** `ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342`, sponsorship.
- Claude's quote: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- In context: …rget incentive pay) for this role is $360,000 - $400,000 per year. This position requires authorization to work in the United States without employer sponsorship now or in the future. By clicking “Submit Application”, I understand and agree that Notion and its affiliates and subsidiaries will collect and process my information in accordance with Notion’s Global Recruiting Privacy Policy https://notion.notion.site/Not…

**H9.** `greenhouse/hubspotjobs/5986425`, sponsorship.
- Claude's quote: ""
- In context: (quote not found in the normalized text)

**H10.** `greenhouse/anthropic/4949336008`, pay.
- Claude's quote: "Annual Salary: $350,000 — $500,000 USD"
- In context: …range includes both the sales commissions/sales bonuses target and annual base salary for the role. Annual Salary: $350,000 — $500,000 USD Logistics Minimum education: Bachelor’s degree or an equivalent combination of education, training, and/or experience Required field of study: A field relevant to the role as demonstrated through coursework, training, or professional experience Minimum years of experience: Years o…


## Results (computed by Claude Code from my answers, 2026-12-06)

| # | Field | My answer | Checker as it ran (v0.2) | Checker on the recheck (v0.3) |
|---|---|---|---|---|
| H1 | sponsorship | **C** | contradicted | unverifiable |
| H2 | pay | **N** | contradicted | supported |
| H3 | pay | **B** | contradicted | supported |
| H4 | remote | **K** | contradicted | contradicted |
| H5 | remote | **C** | conflicting-source | conflicting-source |
| H6 | pay | **K** | contradicted | contradicted |
| H7 | sponsorship | **B** | supported | supported |
| H8 | sponsorship | **B** | supported | supported |
| H9 | sponsorship | **B** | supported | supported |
| H10 | pay | **B** | supported | supported |
**What the counts say (by my labels):**
- **Claude was right on 7 of 10** (C or B: H1, H3, H5, H7–H10) and **wrong on 3** (H2, H4, H6).
- **Where Claude was wrong:**
  - The checker as it ran said "contradicted" on all three.
  - On H2 it was right for the wrong reason. It misread the amounts, while Claude's real error was the period: "not stated" against the posting's "per week".
  - **The v0.3 fix turns H2 into "supported".** Removing the false alarm also hid Claude's real error, because v0.3 doesn't check the period (SIGNOFF, "Not checked").
- **Where Claude was right but the checker as it ran said "contradicted"** (H1, H3), the checker was wrong (decision E1). v0.3 marks H3 supported and sends H1 to me as unverifiable, and I said C.
- **H3:** I answered B. At run time the checker said contradicted, so "both agree" holds only for the v0.3 recheck.
- **H4:** I sided with the structured field (On-Site) over the text's "hybrid policy". **H5:** I sided with the text ("a remote role") over the structured fields.
- **Not a miss rate.** Ten cases chosen by Claude Code, mostly disagreements.
