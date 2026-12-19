# D5 evidence: JS5's keyword-only cases H16–H18

*Prepared by Claude Code on 2026-12-19 for my D5 judgment ([EVALUATION-DESIGN.md §4](EVALUATION-DESIGN.md)). HISTORICAL public postings, read from the pinned JS4 raw files with their SHA-256 checked. The outcomes are what the agent computes now (`proposal.py` `b41d755e27d9`, commit `2ca10c63`), the same function `failure_cases.py` uses. The text is the review cards' conversion and is untrusted: shown as text only. **The judgment is mine,** recorded in [FRICTIONAL.md](../FRICTIONAL.md).*

## What D5 asks

> The agent skips a posting that mentions matching technologies but has primary responsibilities outside the target AI/ML/data-engineering role. The decision records why keyword overlap is insufficient.

`failure_cases.py` checks the first two parts: each posting is skipped, and its outcome records a reason with evidence. Both hold for all three ([failure-cases report](results/failure-cases-20261218T070659Z.json)). Whether the reason **explains why keyword overlap is insufficient** is my judgment.

## The three cases

| Case | Title | Keyword overlap the rules found | The agent's outcome and recorded reason | My JS5 label and reason |
|---|---|---|---|---|
| H16 | Docs Lead, Platform | topics: Language models (matched "LLM"); AI applications (matched "AI agents"); skills: none; role match: none | **skip**: JS3 v1.2 rejected: seniority word 'Lead' in title; no matching role | skip: Documentation leadership; mention of prompts alone is not an AI engineering match. |
| H17 | Growth Client Partner, Scaled Ads (MM - UKI) | topics: AI applications (matched "AI agents"); skills: none; role match: none | **skip**: JS3 v1.2 rejected: no matching role; every location part is outside the US | skip: Client-partner sales role and UKI focus; keyword matches are incidental. |
| H18 | Engineering Manager, Integrity and Attestation | topics: none; skills: none; role match: none | **skip**: JS3 v1.2 rejected: seniority word 'Manager' in title; no matching role; mandatory requirement of 8+ years is above the 2-year cutoff | skip: Engineering manager role with unrelated attestation terminology. |

## Questions for my judgment, for each case

1. Does the posting mention technologies that match Priya's targets? (The overlap column.)
2. Are its primary responsibilities outside the target AI/ML/data-engineering role? (The text below.)
3. Does the recorded reason say **why** the overlap is not enough, for example by naming the role mismatch, or does it only name a rule that fired?

## H16: Docs Lead, Platform

- **Key:** `anthropic:5482310008`. **Locations:** San Francisco, CA | New York City, NY.
- **Source:** `js4-plan-evidence-memory/runs/day2-2026-12-06/anthropic/raw-greenhouse-anthropic-attempt1-http200.json` `jobs[166]`, SHA-256 `22a8c1a7401b…` (checked).
- **The JS3 v1.2 rules:** rejected, score 35 (role 0, topics 20, skills 0, location 15, experience 0). Hard exclusions: seniority word 'Lead' in title; no matching role.
- **Keyword overlap the rules found:** topics: Language models (matched "LLM"); AI applications (matched "AI agents"); skills: none.
- **The agent's outcome and recorded reason:** **skip**: "JS3 v1.2 rejected: seniority word 'Lead' in title; no matching role".
- **My JS5 label (2026-12-12):** skip: "Documentation leadership; mention of prompts alone is not an AI engineering match.".

Full text (8408 characters, the review cards' conversion; untrusted, shown as text):

```text
About Anthropic
Anthropic’s mission is to create reliable, interpretable, and steerable AI systems. We want AI to be safe and beneficial for our users and for society as a whole. Our team is a quickly growing group of committed researchers, engineers, policy experts, and business leaders working together to build beneficial AI systems.
About the role
As Platform Docs Lead at Anthropic, you will be the single-threaded owner of developer documentation for the Claude Platform. You'll own the information architecture, the content, and the overall experience of platform.claude.com/docs — from a developer's first quickstart to the reference page they keep open in a pinned tab.
This role sits on the DevX team and is closer to DevRel than to traditional technical writing. The job is taste, judgment, and end-to-end developer empathy in addition to strong writing skills: you'll be expected to build with the Claude API yourself, understand the product firsthand, and turn that understanding into documentation developers genuinely love.
You'll also own documentation written for AI agents and contribute to the skill that teaches Claude how to help developers use the Claude API. Writing for an LLM reader is a new craft, and you'll be one of the people defining what good looks like.
Key responsibilities
Set and hold the quality bar for every page on platform.claude.com/docs — clarity, correctness, completeness, voice
Own the information architecture: structure the docs so developers and agents find what they need on the first try, and restructure when the product evolves underneath it
Write and rewrite the highest-leverage pages yourself; review and edit contributions from product, engineering, and DevRel partners
Own docs for new launches end-to-end, from early PRD through GA
Write docs for agents as well as humans
Ship code on the Claude API regularly so your understanding of the developer experience is firsthand, not secondhand
Contribute to the claude-api skill, and author and maintain related docs-for-agents artifacts, defining how documentation should be written for LLM consumers
Act as the primary customer of our internal docs-automation tooling, with a calibrated point of view on where Claude accelerates docs work and where human judgment is the bottleneck
Build feedback loops from support tickets, community channels, and product analytics into docs improvements, and measure whether those improvements actually reduce confusion
Partner closely with the DevX engineers who own the docs platform to shape the reading experience, navigation, search, and in-product docs surfaces
Translate recurring developer friction into concrete product and API feedback when documentation alone can't fix it
Minimum qualifications
You've been the end-to-end owner (not just a contributor) of a developer-facing surface like docs, SDKs, quickstarts, or a content program: setting a quality bar, holding it without being chased, and saying no to things that don't meet it
You're an excellent technical writer. You can take a confusing page and make it clear, take a correct page and make it useful, and explain why each change made it better
You have strong information architecture skills and can articulate why a docs site is structured well or badly within minutes of landing on it
You're hands-on technical. You write and read code in at least one programming language, you've shipped working software on top of APIs, and you can hold your own in a design discussion with engineers
Preferred qualifications
Background in developer relations, developer experience, developer education, or API product teams
Experience owning docs or developer content at an API-first or developer-tools company
Genuine curiosity about building with LLMs and a calibrated, non-hype view of what they're good at today
Experience writing content intended for LLM consumption (skills, system prompts, retrieval corpora)
Background in information architecture, UX writing, or content design
Experience working with docs-as-code toolchains and contributing to docs infrastructure
Public writing that demonstrates your voice (blog, newsletter, talks, open-source docs)
The annual compensation range for this role is listed below.
For sales roles, the range provided is the role’s On Target Earnings ("OTE") range, meaning that the range includes both the sales commissions/sales bonuses target and annual base salary for the role.
Annual Salary:
$365,000—$435,000 USD
Logistics
Minimum education: Bachelor’s degree or an equivalent combination of education, training, and/or experience
Required field of study: A field relevant to the role as demonstrated through coursework, training, or professional experience
Minimum years of experience: Years of experience required will correlate with the internal job level requirements for the position
Location-based hybrid policy: Currently, we expect all staff to be in one of our offices at least 25% of the time. However, some roles may require more time in our offices.
Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate. But if we make you an offer, we will make every reasonable effort to get you a visa, and we retain an immigration lawyer to help with this.
For roles performing work in California: We will consider for employment all qualified applicants, including those with arrest or conviction records or criminal histories, in a manner consistent with the requirements of applicable state and local laws, including the San Francisco Fair Chance Ordinance, the City of Los Angeles’ Fair Chance Initiative for Hiring Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act.
We encourage you to apply even if you do not believe you meet every single qualification. Not all strong candidates will meet every single qualification as listed. Research shows that people who identify as being from underrepresented groups are more prone to experiencing imposter syndrome and doubting the strength of their candidacy, so we urge you not to exclude yourself prematurely and to submit an application if you're interested in this work. We think AI systems like the ones we're building have enormous social and ethical implications. We think this makes representation even more important, and we strive to include a range of diverse perspectives on our team.
Your safety matters to us. To protect yourself from potential scams, remember that Anthropic recruiters only contact you from @anthropic.com email addresses. In some cases, we may partner with vetted recruiting agencies who will identify themselves as working on behalf of Anthropic. Be cautious of emails from other domains. Legitimate Anthropic recruiters will never ask for money, fees, or banking information before your first day. If you're ever unsure about a communication, don't click any links—visit anthropic.com/careers directly for confirmed position openings.
How we're different
We believe that the highest-impact AI research will be big science. At Anthropic we work as a single cohesive team on just a few large-scale research efforts. And we value impact — advancing our long-term goals of steerable, trustworthy AI — rather than work on smaller and more specific puzzles. We view AI research as an empirical science, which has as much in common with physics and biology as with traditional efforts in computer science. We're an extremely collaborative group, and we host frequent research discussions to ensure that we are pursuing the highest-impact work at any given time. As such, we greatly value communication skills.
The easiest way to understand our research directions is to read our recent research. This research continues many of the directions our team worked on prior to Anthropic, including: GPT-3, Circuit-Based Interpretability, Multimodal Neurons, Scaling Laws, AI & Compute, Concrete Problems in AI Safety, and Learning from Human Preferences.
Come work with us!
Anthropic is a public benefit corporation headquartered in San Francisco. We offer competitive compensation and benefits, optional equity donation matching, generous vacation and parental leave, flexible working hours, and a lovely office space in which to collaborate with colleagues. Guidance on Candidates' AI Usage: Learn about our policy for using AI in our application process.
```

## H17: Growth Client Partner, Scaled Ads (MM - UKI)

- **Key:** `openai:0ec48064-8816-4df1-af2e-30fdc01ca4af`. **Locations:** Dublin, Ireland.
- **Source:** `js4-plan-evidence-memory/runs/day2-2026-12-06/openai/raw-ashby-openai-attempt1-http200.json` `jobs[763]`, SHA-256 `9ddbc7aeccbb…` (checked).
- **The JS3 v1.2 rules:** rejected, score 10 (role 0, topics 10, skills 0, location 0, experience 0). Hard exclusions: no matching role; every location part is outside the US.
- **Keyword overlap the rules found:** topics: AI applications (matched "AI agents"); skills: none.
- **The agent's outcome and recorded reason:** **skip**: "JS3 v1.2 rejected: no matching role; every location part is outside the US".
- **My JS5 label (2026-12-12):** skip: "Client-partner sales role and UKI focus; keyword matches are incidental.".

Full text (4099 characters, the review cards' conversion; untrusted, shown as text):

```text
About the Team
OpenAI’s Scaled Ads team helps mid-market advertisers grow on the platform while protecting user trust. Client Partners own commercial relationships, vendor teams optimise delivery and AI agents take on repeatable work.
About the Role
You’ll own a portfolio of mid-size advertisers from their first campaign through renewal and expansion. Your job is to earn the budget owner’s trust and spend your time where a commercial conversation can change the outcome.
In this role, you will:
Qualify new advertisers against their goals, budget and ability to measure results. Agree what a successful first campaign would demonstrate.
Build relationships with marketing leads and executive sponsors. Use campaign results to make a case for the advertiser’s next investment.
Review your book with vendor CSMs. They optimise committed spend while you address renewal risks, negotiate budgets and forecast revenue.
Use agent-prepared account briefs and flag recommendations that miss important customer context.
You might thrive in this role if:
You’ve owned a revenue target across a portfolio of digital advertisers and can describe a renewal or expansion you earned.
You can explain campaign economics to a budget owner and prioritise accounts when several need attention at once.
You work well with account managers and know when an advertiser can act independently.
You have min. 2-4 years experience selling Ads solutions
What success looks like:
A portfolio with repeat advertisers, credible expansion plans and a forecast grounded in customer commitments.
About OpenAI
OpenAI is an AI research and deployment company dedicated to ensuring that general-purpose artificial intelligence benefits all of humanity. We push the boundaries of the capabilities of AI systems and seek to safely deploy them to the world through our products. AI is an extremely powerful tool that must be created with safety and human needs at its core, and to achieve our mission, we must encompass and value the many different perspectives, voices, and experiences that form the full spectrum of humanity.
We are an equal opportunity employer, and we do not discriminate on the basis of race, religion, color, national origin, sex, sexual orientation, age, veteran status, disability, genetic information, or other applicable legally protected characteristic.
For additional information, please see OpenAI’s Affirmative Action and Equal Employment Opportunity Policy Statement.
Background checks for applicants will be administered in accordance with applicable law, and qualified applicants with arrest or conviction records will be considered for employment consistent with those laws, including the San Francisco Fair Chance Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act, for US-based candidates. For unincorporated Los Angeles County workers: we reasonably believe that criminal history may have a direct, adverse and negative relationship with the following job duties, potentially resulting in the withdrawal of a conditional offer of employment: protect computer hardware entrusted to you from theft, loss or damage; return all computer hardware in your possession (including the data contained therein) upon termination of employment or end of assignment; and maintain the confidentiality of proprietary, confidential, and non-public information. In addition, job duties require access to secure and protected information technology systems and related data security obligations.
To notify OpenAI that you believe this job posting is non-compliant, please submit a report through this form. No response will be provided to inquiries unrelated to job posting compliance.
We are committed to providing reasonable accommodations to applicants with disabilities, and requests can be made via this link.
OpenAI Global Applicant Privacy Policy
At OpenAI, we believe artificial intelligence has the potential to help people solve immense global challenges, and we want the upside of AI to be widely shared. Join us in shaping the future of technology.
```

## H18: Engineering Manager, Integrity and Attestation

- **Key:** `anthropic:5394403008`. **Locations:** San Francisco, CA | Seattle, WA.
- **Source:** `js4-plan-evidence-memory/runs/day2-2026-12-06/anthropic/raw-greenhouse-anthropic-attempt1-http200.json` `jobs[180]`, SHA-256 `22a8c1a7401b…` (checked).
- **The JS3 v1.2 rules:** rejected, score 15 (role 0, topics 0, skills 0, location 15, experience 0). Hard exclusions: seniority word 'Manager' in title; no matching role; mandatory requirement of 8+ years is above the 2-year cutoff.
- **Keyword overlap the rules found:** topics: none; skills: none.
- **The agent's outcome and recorded reason:** **skip**: "JS3 v1.2 rejected: seniority word 'Manager' in title; no matching role; mandatory requirement of 8+ years is above the 2-year cutoff".
- **My JS5 label (2026-12-12):** skip: "Engineering manager role with unrelated attestation terminology.".

Full text (10288 characters, the review cards' conversion; untrusted, shown as text):

```text
About Anthropic
Anthropic’s mission is to create reliable, interpretable, and steerable AI systems. We want AI to be safe and beneficial for our users and for society as a whole. Our team is a quickly growing group of committed researchers, engineers, policy experts, and business leaders working together to build beneficial AI systems.
About Anthropic
Anthropic's mission is to create reliable, interpretable, and steerable AI systems. We want AI to be safe and beneficial for our users and for society as a whole. Our team is a growing group of committed researchers, engineers, policy experts, and business leaders working together to build beneficial AI systems.
About the team
The Integrity and Attestation team's remit is to prove what is running at Anthropic: what code it is, where it came from, and whether the machine underneath it is in a known-good state. We build the systems that cryptographically verify build artifacts, model weights, and machines, from hardware roots of trust through firmware and boot to the credentials a workload receives. We also secure the management plane of our servers. These controls protect our model weights and customer data across cloud providers and bare-metal AI data centers, including sites operated by partners.
We are hiring an Engineering Manager to lead this team. Anthropic is bringing up new compute quickly, across new hardware platforms and new partners, and each one has to meet the same bar. In this role you will set the team's charter, practices, and priorities. You will partner with our infrastructure, data center, and hardware teams, as well as outside vendors, so that integrity is designed in rather than added later. The goal is simple to state: a machine gets secrets and workloads only after it proves it should, and a new site reaches that bar without slowing down compute.
About the role
Own the integrity roadmap: threat model from silicon and firmware up through the operating system and workloads, decide what to build, and deliver it
Be able to reason about the design and implementation of remote attestation, measured and verified boot, hardware roots of trust (TPM, SPDM), machine identity, and the reference values that define known-good
Make attestation the default path, so machines receive credentials and join clusters only after proving their firmware, system software, and security configuration, with no human in the loop
Build provenance for what we deploy: signed build artifacts and model weights, independent verification, and tamper-evident transparency logs
Lead the protection of sensitive data in use and at rest, including encryption and the chokepoints that control access to it
Secure the server management plane across every site: scoped and audited access to baseboard management controllers and management of per-device credentials
Make security repeatable as compute grows, so a new site or hardware platform inherits these controls in hours, not weeks
Join compute bring-up, data center, and hardware teams at design time
Define clear ownership with partner teams: when operations move to another team, your team keeps the security properties and can prove they still hold
Own the integrity evidence for our security goals and compliance: the invariants hold, and you can prove it
Hire, grow, and retain senior security software engineers; own their career development, and set the practices the team runs on as it scales
Who you are
Low ego, high empathy; has built diverse teams and has former reports who would vouch for them.
Experience managing infrastructure or security engineering teams, including hiring, developing, and managing senior and staff engineers
Has grown engineers into staff or lead roles, and experience with performance management
Created and maintained a high performing in hypergrowth environments. Kept a team intact and delivering through reorgs, charter changes, or leadership turnover
Experience owning a security or infrastructure domain end to end: setting multi-year strategy, delivering year-long cross-organizational work with little direction, and answering to executives for its risk and tradeoffs
An appreciation for distributed systems and properties beyond security, including reliability, efficiency, and maintainability
Scaled a team and its systems together through hypergrowth, where last quarter's architecture was already too small
Hands-on engineering in at least one of: platform security, secure boot and firmware, hardware roots of trust, confidential computing, or software supply chain integrity
Threat modeling and risk assessment for systems that span hardware and software, with strong security judgment and pragmatism
Comfortable leading through ambiguity with multiple partner teams and outside vendors, where you don't control the hardware or the schedule
You may be a good fit if you have:
At least 5+ years managing engineering teams and 8+ years hands-on in platform, infrastructure, or security engineering
Built or operated remote attestation, device identity, or fleet-wide boot integrity at production scale
Worked with BMCs, Redfish, GPU or accelerator attestation, or large-scale bare-metal provisioning
Experience with Nitro, SEV-SNP, TDX, or similar confidential computing platforms
Built signing, provenance, or transparency systems such as Sigstore, SLSA, or binary transparency
Designed key management or offline ceremonies for high-value secrets
Worked in high-assurance environments where controls had to be evidenced, not just deployed
Taken infrastructure from zero to one and then to maturity: built the first version where nothing existed, then run and hardened it into a system other teams depend on
Built or rebuilt a hiring loop and held the bar while adding headcount quickly
Pragmatic and steady: cares about unblocking research, product and compute as much as a clean architecture, and brings patience and judgment to opinionated senior engineers
Clear and persuasive communicator in writing and in person
Familiarity with AI security and safety concepts
The annual compensation range for this role is listed below.
For sales roles, the range provided is the role’s On Target Earnings ("OTE") range, meaning that the range includes both the sales commissions/sales bonuses target and annual base salary for the role.
Annual Salary:
$405,000—$485,000 USD
Logistics
Minimum education: Bachelor’s degree or an equivalent combination of education, training, and/or experience
Required field of study: A field relevant to the role as demonstrated through coursework, training, or professional experience
Minimum years of experience: Years of experience required will correlate with the internal job level requirements for the position
Location-based hybrid policy: Currently, we expect all staff to be in one of our offices at least 25% of the time. However, some roles may require more time in our offices.
Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate. But if we make you an offer, we will make every reasonable effort to get you a visa, and we retain an immigration lawyer to help with this.
For roles performing work in California: We will consider for employment all qualified applicants, including those with arrest or conviction records or criminal histories, in a manner consistent with the requirements of applicable state and local laws, including the San Francisco Fair Chance Ordinance, the City of Los Angeles’ Fair Chance Initiative for Hiring Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act.
We encourage you to apply even if you do not believe you meet every single qualification. Not all strong candidates will meet every single qualification as listed. Research shows that people who identify as being from underrepresented groups are more prone to experiencing imposter syndrome and doubting the strength of their candidacy, so we urge you not to exclude yourself prematurely and to submit an application if you're interested in this work. We think AI systems like the ones we're building have enormous social and ethical implications. We think this makes representation even more important, and we strive to include a range of diverse perspectives on our team.
Your safety matters to us. To protect yourself from potential scams, remember that Anthropic recruiters only contact you from @anthropic.com email addresses. In some cases, we may partner with vetted recruiting agencies who will identify themselves as working on behalf of Anthropic. Be cautious of emails from other domains. Legitimate Anthropic recruiters will never ask for money, fees, or banking information before your first day. If you're ever unsure about a communication, don't click any links—visit anthropic.com/careers directly for confirmed position openings.
How we're different
We believe that the highest-impact AI research will be big science. At Anthropic we work as a single cohesive team on just a few large-scale research efforts. And we value impact — advancing our long-term goals of steerable, trustworthy AI — rather than work on smaller and more specific puzzles. We view AI research as an empirical science, which has as much in common with physics and biology as with traditional efforts in computer science. We're an extremely collaborative group, and we host frequent research discussions to ensure that we are pursuing the highest-impact work at any given time. As such, we greatly value communication skills.
The easiest way to understand our research directions is to read our recent research. This research continues many of the directions our team worked on prior to Anthropic, including: GPT-3, Circuit-Based Interpretability, Multimodal Neurons, Scaling Laws, AI & Compute, Concrete Problems in AI Safety, and Learning from Human Preferences.
Come work with us!
Anthropic is a public benefit corporation headquartered in San Francisco. We offer competitive compensation and benefits, optional equity donation matching, generous vacation and parental leave, flexible working hours, and a lovely office space in which to collaborate with colleagues. Guidance on Candidates' AI Usage: Learn about our policy for using AI in our application process.
```
