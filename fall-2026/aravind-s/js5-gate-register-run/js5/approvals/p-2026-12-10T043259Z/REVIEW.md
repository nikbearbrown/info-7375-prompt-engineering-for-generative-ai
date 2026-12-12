# Review: proposal p-2026-12-10T043259Z

- **Action:** `write-apply-queue`: write one new version of Jane's apply queue holding the postings you approve. Nothing else happens.
- **Target:** `js5/queue/` and the 3 postings below.
- **Effects:** one new local file. Nothing is sent, no account is touched, no posting link is opened.
- **Rollback limit:** partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the laptop changes, so nothing outside needs undoing. If a person has already applied by hand from the queue, the agent cannot undo that.
- **Confirmation code:** `d40294f1` (the first 8 characters of the fingerprint `d40294f1b6a5201a0f26ea26400a318a47b9c5f29d4b2a91da45e9a92a491838`).
- **Decide each posting:** approve, refuse, defer or escalate. Nothing is selected for you, and a posting you do not decide is not approved.
- **Board text below is shown literally:** line breaks are kept, hidden characters show as �, and nothing in it can add a heading or a list to this page.
- **Evidence:** [FILTER.md](../../../FILTER.md) version 1.1; [persona/jane-doe.json](../../../persona/jane-doe.json) (Jane Doe, fictional), SHA-256 `ac8cdf3276f82523c8834a060eb0e534bbf77bdf3485424a561ce8b15318e2a5`; the saved answers the postings come from:
  - `ashby:openai`, run `2026-12-10T043252.263740Z-W1`: [runs/2026-12-10T043252.263740Z-W1/boards/ashby-openai/attempt-1.json.gz](../../../runs/2026-12-10T043252.263740Z-W1/boards/ashby-openai/attempt-1.json.gz), SHA-256 `1a2a471225241526c41ae9e1ea772505a58a22f2fee22c52ae2ee329b82839c8`
  - `greenhouse:verkada`, run `2026-12-10T043252.263798Z-W2`: [runs/2026-12-10T043252.263798Z-W2/boards/greenhouse-verkada/attempt-1.json.gz](../../../runs/2026-12-10T043252.263798Z-W2/boards/greenhouse-verkada/attempt-1.json.gz), SHA-256 `beede07e368300c24aa9583bb689f4810cce3d8e3de064d6f0f57c7434031f38`
  - `lever:palantir`, run `2026-12-10T043252.263798Z-W2`: [runs/2026-12-10T043252.263798Z-W2/boards/lever-palantir/attempt-1.json.gz](../../../runs/2026-12-10T043252.263798Z-W2/boards/lever-palantir/attempt-1.json.gz), SHA-256 `80e80894f4d843d2a31dacbfc8df2dea91fe3dc736b219af8cf7fc724fda9b7b`
- **Waiting after this review:** 3 postings (listed at the end). Intake is open.


---

## 1. Software Engineer - Environment Platform

- **Posting:** `lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497`
- **Since your last review:** unchanged
- **Rank and score:** rank 1; score 70
- **Cautions:** none
- **Flags:** none
- **Locations:** Seattle, WA
- **Location facts:** country US; workplace type hybrid
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.lever.co/palantir/cd2423c6-da68-430c-8be5-0ae7eea36497`

Full posting text, exactly as bound:

> A World-Changing Company
>
> Palantir builds the world’s leading software for data-driven decisions and operations. By bringing the right data to the people who need it, our platforms empower our partners to develop lifesaving drugs, forecast supply chain disruptions, locate missing children, and more.
>
>
> The Role
>
> If you joined us today, you get to author the strategy by which each of Palantir’s software platforms - Foundry, Gotham, Apollo - achieves full containerization across an intimidating diversity of infrastructure types. Tomorrow, you get to do the same for Palantir’s ever expanding customer community. You will drive those goals by building elegant, robust APIs powered by K8s controllers which bridge the gap between a raw Kubernetes cluster and a fully-featured, infrastructure agnostic runtime that can scale to the operational needs of 100s of specialized microservices. Joining you on that journey is a highly motivated team with a diverse group of backgrounds and skillsets, brimming with ambition.
> Core Responsibilities
> Engage with and internalize Palantir’s infrastructure strategy and the needs of your team’s customer base.
> Deeply understand and leverage K8s primitives, the broader OSS ecosystem around K8s, and highly technical service lifecycle semantics to solve business critical problems at scale.
> Build and evolve the APIs through which in-house as well as third-party software developers interact with K8s to satisfy their runtime needs, cleanly abstracting away the complex distributed systems powering them.
> Work closely with your team and stakeholders to enable sustainable and timely delivery of technical solutions to address business needs.
> Champion a long-term tech roadmap to reduce operational burden, ensure scalability, reduce risk, and strive for step-changes whenever possible.
> What We Value
> Clear and concise verbal and written communications.
> A focus on impact and an ability to articulate the value your work provides.
> Experience developing and managing highly-available distributed systems.
> Passion for designing thoughtful and robust APIs.
> Deep familiarity with K8s, and the broader ecosystem of software around K8s.
> What We Require
> 3+ years of professional software development experience.
> 1+ years of experience contributing to the system design or architecture (architecture, design patterns, reliability and scaling) of new and existing systems.
> 1+years of experience as a mentor, tech lead or leading an engineering team.
> Strong coding skills in Go, Java, or equivalent.
> Experience designing, building, and operating high-scale observability or infrastructure systems.
> Bachelor's degree in Computer Science or equivalent.
> Salary
>
> The estimated salary range for this position is estimated to be $135,000 - $200,000/year. Total compensation for this position may also include Restricted Stock units, sign-on bonus and other potential future incentives. Further note that total compensation for this position will be determined by candidate’s relevant qualifications, work experience, skills, and other factors. This estimate excludes the value of any potential sign-on bonus; the value of any benefits offered; and the potential future value of any long-term incentives.
>
>
> Our benefits aim to promote health and wellbeing across all areas of Palantirians’ lives. We work to continuously improve our offerings and listen to our community as we design and update them. The list below details our available benefits and some of the perks that can be enjoyed as an employee of Palantir Technologies.
>
> Benefits
>
> •  Employees (and their eligible dependents) can enroll in medical, dental, and vision insurance as well as voluntary life insurance
> •  Employees are automatically covered by Palantir’s basic life, AD&amp;D and disability insurance
> •  Commuter benefits
> •  Relocation assistance
> •  Take what you need paid time off, not accrual based
> •  2 weeks paid time off built into the end of each year (subject to team and business needs)
> •  10 paid holidays throughout the calendar year
> •  Supportive leave of absence program including time off for military service and medical events
> •  Paid leave for new parents and subsidized back-up care for all parents
> •  Fertility and family building benefits including but not limited to adoption, surrogacy, and preservation
> •  Stipend to help with expenses that come with a new child
> •  Employees can enroll in Palantir’s 401k plan
>
> Life at Palantir
>
> We want every Palantirian to achieve their best outcomes, that’s why we celebrate individuals’ strengths, skills, and interests, from your first interview to your longterm growth, rather than rely on traditional career ladders. Paying attention to the needs of our community enables us to optimize our opportunities to grow and helps ensure many pathways to success at Palantir. Promoting health and well-being across all areas of Palantirians’ lives is just one of the ways we’re investing in our community. Learn more at Life at Palantir and note that our offerings may vary by region.
>
> In keeping consistent with Palantir’s values and culture, we believe employees are “better together” and in-person work affords the opportunity for more creative outcomes. Therefore, we encourage employees to work from our offices to foster connectivity and innovation. Many teams do offer hybrid options (WFH a day or two a week), allowing our employees to strike the right trade-off for their personal productivity. Based on business need, there are a few roles that allow for “Remote” work on an exceptional basis. If you are applying for one of these roles, you must work from the state in which you are employed. If the posting is specified as Onsite, you are required to work from an office.
>
> If you want to empower the world's most important institutions, you belong here. Palantir values excellence regardless of background. We are proud to be an Equal Opportunity Employer for all, including but not limited to Veterans and those with disabilities. Palantir is committed to making the application and hiring process accessible to everyone and will provide a reasonable accommodation for those living with a disability. If you need an accommodation for the application or hiring process, please reach out and let us know how we can help.
>
> Please note that you will never be asked to submit a payment or share financial information to participate in our interview process. If you suspect that you've been contacted by a scammer, we recommend you cease all communication with the individual and consider reporting them to the relevant authorities, such as the US FBI Internet Crime Complaint Center (IC3).
>
> If you would like to understand more about how your personal data will be processed by Palantir, please see our Privacy Policy.

---

## 2. Software Engineer, Compute Foundations

- **Posting:** `ashby:openai:40f2f959-20f8-40ca-8b8c-154b6774193a`
- **Since your last review:** new
- **Rank and score:** rank 2; score 65
- **Cautions:** none
- **Flags:** none
- **Locations:** San Francisco
- **Location facts:** San Francisco, California, United States
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.ashbyhq.com/openai/40f2f959-20f8-40ca-8b8c-154b6774193a`

Full posting text, exactly as bound:

> ABOUT THE TEAM
>
> Compute Foundations builds the software that manages OpenAI’s GPU compute infrastructure across sites, data centers, and infrastructure providers, supporting model training and inference. Our systems turn large, heterogeneous fleets of machines into dependable compute for research and products.
>
> We build Kubernetes-based control planes, controllers, services, and APIs that coordinate the lifecycle of machines and clusters. We connect global infrastructure management with the realities of bare-metal systems, giving clients consistent interfaces across differences in hardware, topology, and provider behavior.
>
>
>
>
> ABOUT THE ROLE
>
> You will build distributed systems that provision, configure, and manage compute throughout its lifecycle. Your work will connect global services and Kubernetes controllers with the systems that bring machines online, update them safely, and recover them when something goes wrong.
>
> This role combines software architecture with an understanding of how machines and data centers work. You might design a lifecycle API, improve controller performance under high concurrency and provider rate limits, or trace a provisioning failure from an API through reconciliation to network boot or host configuration. You will help these systems remain reliable as the fleet expands across sites and generations of GPU hardware.
>
> We value depth in relevant systems and the ability to connect layers. You do not need to arrive as an expert in every component of the stack.
>
>
>
>
> IN THIS ROLE, YOU WILL:
>
>  \- Design, build, and operate Kubernetes-based controllers and distributed services that coordinate infrastructure across sites, isolate failures, and scale as GPU capacity grows.
>
>  \- Define APIs and resource models that let clients request and track lifecycle operations through consistent interfaces across hardware platforms and providers.
>
>  \- Build provisioning and configuration services that coordinate network boot, hardware management interfaces, and the deployment of firmware, operating-system images, drivers, and host configuration.
>
>  \- Develop lifecycle management for discovery, allocation, provisioning, upgrades, maintenance, recovery, and decommissioning, integrating with health and validation systems.
>
>  \- Design reliable reconciliation and recovery through concurrent changes, interrupted operations, and partial failures, with staged rollouts that limit disruption across nodes, racks, and clusters.
>
>  \- Improve control-plane throughput, API latency, and the time infrastructure takes to reach its desired state, while respecting the limits of site systems and provider APIs.
>
>  \- Build the software integrations that bring new sites and GPU hardware generations into the platform, partnering with hardware, networking, data-center, and other infrastructure teams.
>
>
> YOU MIGHT THRIVE IN THIS ROLE IF YOU:
>
>  \- Have strong software engineering fundamentals and experience designing, implementing, and owning production distributed systems or infrastructure services.
>
>  \- Have experience developing infrastructure systems that use Kubernetes APIs and reconciliation to manage resources.
>
>  \- Understand how a bare-metal node moves from power-on to a configured, workload-ready system, with depth in one or more areas such as PXE, DHCP/DNS, baseboard management controllers (BMCs), firmware, Linux, drivers, images, or configuration management.
>
>  \- Can design reliable APIs and asynchronous workflows, reasoning about concurrency, consistency, idempotency, and failures across service and provider boundaries.
>
>  \- Can diagnose reliability and performance problems across service, operating-system, and machine boundaries, turning production evidence into lasting software improvements.
>
>  \- Work effectively across engineering specialties and communicate system behavior and technical tradeoffs clearly.
>
>
> BONUS POINTS IF YOU:
>
>  \- Have built infrastructure control planes that coordinate operations across multiple sites or regions.
>
>  \- Have worked with GPU or HPC infrastructure, including topology and shared dependencies across machines, racks, or clusters.
>
>  \- Have integrated multiple hardware platforms or infrastructure providers into a common service or resource model.
>
>
> ABOUT OPENAI
>
> OpenAI is an AI research and deployment company dedicated to ensuring that general-purpose artificial intelligence benefits all of humanity. We push the boundaries of the capabilities of AI systems and seek to safely deploy them to the world through our products.
>
>
>
> About OpenAI
>
> OpenAI is an AI research and deployment company dedicated to ensuring that general-purpose artificial intelligence benefits all of humanity. We push the boundaries of the capabilities of AI systems and seek to safely deploy them to the world through our products. AI is an extremely powerful tool that must be created with safety and human needs at its core, and to achieve our mission, we must encompass and value the many different perspectives, voices, and experiences that form the full spectrum of humanity.
>
> We are an equal opportunity employer, and we do not discriminate on the basis of race, religion, color, national origin, sex, sexual orientation, age, veteran status, disability, genetic information, or other applicable legally protected characteristic.
>
> For additional information, please see OpenAI’s Affirmative Action and Equal Employment Opportunity Policy Statement https://cdn.openai.com/policies/eeo-policy-statement.pdf.
>
> Background checks for applicants will be administered in accordance with applicable law, and qualified applicants with arrest or conviction records will be considered for employment consistent with those laws, including the San Francisco Fair Chance Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act, for US-based candidates. For unincorporated Los Angeles County workers: we reasonably believe that criminal history may have a direct, adverse and negative relationship with the following job duties, potentially resulting in the withdrawal of a conditional offer of employment: protect computer hardware entrusted to you from theft, loss or damage; return all computer hardware in your possession (including the data contained therein) upon termination of employment or end of assignment; and maintain the confidentiality of proprietary, confidential, and non-public information. In addition, job duties require access to secure and protected information technology systems and related data security obligations.
>
> To notify OpenAI that you believe this job posting is non-compliant, please submit a report through this form https://form.asana.com/?d=57018692298241&amp;k=5MqR40fZd7jlxVUh5J-UeA. No response will be provided to inquiries unrelated to job posting compliance.
>
> We are committed to providing reasonable accommodations to applicants with disabilities, and requests can be made via this link https://form.asana.com/?k=bQ7w9h3iexRlicUdWRiwvg&amp;d=57018692298241.
>
> OpenAI Global Applicant Privacy Policy https://cdn.openai.com/policies/global-employee-and-contractor-privacy-policy.pdf
>
> At OpenAI, we believe artificial intelligence has the potential to help people solve immense global challenges, and we want the upside of AI to be widely shared. Join us in shaping the future of technology.

---

## 3. Software Engineer, Host Assurance

- **Posting:** `ashby:openai:0b9e565a-ae5f-40fc-8350-b59f71f76df1`
- **Since your last review:** new
- **Rank and score:** rank 3; score 65
- **Cautions:** none
- **Flags:** none
- **Locations:** San Francisco
- **Location facts:** San Francisco, California, United States; workplace type Hybrid
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.ashbyhq.com/openai/0b9e565a-ae5f-40fc-8350-b59f71f76df1`

Full posting text, exactly as bound:

> About the Team
>
> Security is foundational to OpenAI’s mission to ensure that artificial general intelligence benefits all of humanity.
>
> The Security organization protects OpenAI’s technology, people, and products by building and operating deeply technical systems that must work reliably at massive scale. Our work underpins OpenAI’s commitments around safety, privacy, and security across research, products, and emerging platforms.
>
> The Host Assurance team exists to make bare metal and VMs dependable &amp; scalable foundations for OpenAI: secure by default, verifiable in practice, and resilient across providers and operating models. We operate at the trust boundary between hardware and cloud-scale orchestration, ensuring that hosts are eligible to safely run workloads with predictable security properties and auditability.
>
>
>
> About the Role
>
> OpenAI is seeking a Software Engineer, Host Assurance to build and operate the services, APIs, and host software that establish and maintain trust in our compute infrastructure. You will own production software from design and implementation through testing, rollout, observability, and operation. Your work will support capabilities such as machine identity, certificate issuance and enrollment, secure bootstrap, and host attestation across bare-metal and VM environments.
>
> Success in this role requires strong technical judgment, the ability to reason across software and host-system boundaries and learn unfamiliar parts of the stack, and a practical mindset for building systems that are secure, reliable, and usable in fast-moving production environments. The systems you build will sit on the critical path of OpenAI’s frontier infrastructure investments and will directly shape how large amounts of compute are brought online - securely, responsibly, and at global scale - underpinning long-lived commitments around privacy, security, and reliability.
>
> You will partner closely with infrastructure, research, and confidential computing initiatives—including novel hardware platforms and emerging deployment models– to make the secure path the easiest path. This role is well suited for engineers who enjoy working across trust services, operating systems, hardware and firmware validation, and infrastructure security, and who are excited by ambiguous, high-impact problems at the boundary of hardware and large-scale systems.
>
>
>
> In this role, you will:
>
>  \- Design, build, and operate components of the Host Assurance platform that establish trust in both bare-metal &amp; VM hosts before they are eligible for production use.
>
>  \- Help ensure hosts are verifiably trustworthy from delivery and installation through secure bootstrap and readiness to join orchestration systems.
>
>  \- Build and improve systems such as machine identity, certificate issuance and enrollment, HSM-backed or key-management-backed trust services, host attestation, measurement, and baseline verification tooling.
>
>  \- Validate delivered hardware and firmware against vendor claims and continuously detect and manage drift over time.
>
>  \- Eliminate insecure bootstrap patterns while preserving deployment throughput and operational reliability. Partner with provisioning, fleet, and orchestration teams to deliver paved paths where the secure approach is the easiest approach.
>
>  \- Own software components through implementation, operational readiness, launch, and ongoing operation. Define readiness criteria, validate behavior under load and failure, establish monitoring and actionable alerts, plan staged rollouts and tested recovery procedures, and maintain runbooks. Use production experience to improve reliability and reduce operational burden.
>
>  \- Participate in production support via oncall rotation.
>
>  \- Help define observable, testable security properties for host platforms and improve the telemetry and validation needed to enforce them in practice.
>
>  \- Work across different deployment models and provider boundaries while maintaining a consistent bar for host trust outcomes.
>
>
>
> You might thrive in this role if you:
>
>  \- Have strong software engineering experience building and operating reliable production systems at scale.
>
>  \- Bring depth in distributed systems, backend or platform engineering, operating systems, or infrastructure security. Experience with PKI, HSMs, machine identity, attestation, secure boot, or hardware security is valuable but not required.
>
>  \- Can reason across services, APIs, and host software, and learn the boot, firmware, and hardware trust mechanisms relevant to your work. Apply sound judgment to trust boundaries, correctness, and safe failure behavior.
>
>  \- Have experience writing production quality code and ability to reason clearly about failure modes, operational safety, and long-term maintainability.
>
>  \- Have experience supporting critical production systems at scale, such as being on-call.
>
>  \- Balance rigor with pragmatism, and care about making strong security controls deployable in real-world environments.
>
>  \- Are self-directed, low ego, and willing to work across disciplines to solve the most important problems.
>
>  \- Enjoy building in ambiguous spaces where the architecture is still emerging, stakes are at all time high, and the future is being built.
>
>
>
> About OpenAI
>
> OpenAI is an AI research and deployment company dedicated to ensuring that general-purpose artificial intelligence benefits all of humanity. We push the boundaries of the capabilities of AI systems and seek to safely deploy them to the world through our products. AI is an extremely powerful tool that must be created with safety and human needs at its core, and to achieve our mission, we must encompass and value the many different perspectives, voices, and experiences that form the full spectrum of humanity.
>
> We are an equal opportunity employer, and we do not discriminate on the basis of race, religion, color, national origin, sex, sexual orientation, age, veteran status, disability, genetic information, or other applicable legally protected characteristic.
>
> For additional information, please see OpenAI’s Affirmative Action and Equal Employment Opportunity Policy Statement https://cdn.openai.com/policies/eeo-policy-statement.pdf.
>
> Background checks for applicants will be administered in accordance with applicable law, and qualified applicants with arrest or conviction records will be considered for employment consistent with those laws, including the San Francisco Fair Chance Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act, for US-based candidates. For unincorporated Los Angeles County workers: we reasonably believe that criminal history may have a direct, adverse and negative relationship with the following job duties, potentially resulting in the withdrawal of a conditional offer of employment: protect computer hardware entrusted to you from theft, loss or damage; return all computer hardware in your possession (including the data contained therein) upon termination of employment or end of assignment; and maintain the confidentiality of proprietary, confidential, and non-public information. In addition, job duties require access to secure and protected information technology systems and related data security obligations.
>
> To notify OpenAI that you believe this job posting is non-compliant, please submit a report through this form https://form.asana.com/?d=57018692298241&amp;k=5MqR40fZd7jlxVUh5J-UeA. No response will be provided to inquiries unrelated to job posting compliance.
>
> We are committed to providing reasonable accommodations to applicants with disabilities, and requests can be made via this link https://form.asana.com/?k=bQ7w9h3iexRlicUdWRiwvg&amp;d=57018692298241.
>
> OpenAI Global Applicant Privacy Policy https://cdn.openai.com/policies/global-employee-and-contractor-privacy-policy.pdf
>
> At OpenAI, we believe artificial intelligence has the potential to help people solve immense global challenges, and we want the upside of AI to be widely shared. Join us in shaping the future of technology.

---

## Waiting (not in this review), in rank order

| Rank | Posting | Score |
|---|---|---|
| 4 | Full Stack Software Engineer, ChatGPT ImageGen (`ashby:openai:6b47238e-025a-4350-b270-2f3564002fcc`) | 65 |
| 5 | Software Engineer, Infrastructure Security (`ashby:openai:98ad9beb-4f91-496c-bd16-ac0b2a8d5bb2`) | 65 |
| 6 | Software Engineer, Integrity Foundations (`ashby:openai:991948b7-0305-4125-bb9a-625f5bc24189`) | 65 |
