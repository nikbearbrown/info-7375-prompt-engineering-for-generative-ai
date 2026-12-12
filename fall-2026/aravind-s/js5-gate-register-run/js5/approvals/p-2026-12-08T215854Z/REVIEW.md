# Review: proposal p-2026-12-08T215854Z

- **Action:** `write-apply-queue`: write one new version of Jane's apply queue holding the postings you approve. Nothing else happens.
- **Target:** `js5/queue/` and the 5 postings below.
- **Effects:** one new local file. Nothing is sent, no account is touched, no posting link is opened.
- **Rollback limit:** partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the laptop changes, so nothing outside needs undoing. If a person has already applied by hand from the queue, the agent cannot undo that.
- **Confirmation code:** `769922e0` (the first 8 characters of the fingerprint `769922e04531371821a837abc9027b30bd85646c34c455fbe7eac38b722bc3ba`).
- **Decide each posting:** approve, refuse, defer or escalate. Nothing is selected for you, and a posting you do not decide is not approved.
- **Board text below is shown literally:** line breaks are kept, hidden characters show as �, and nothing in it can add a heading or a list to this page.
- **Evidence:** [FILTER.md](../../../FILTER.md) version 1.1; [persona/jane-doe.json](../../../persona/jane-doe.json) (Jane Doe, fictional), SHA-256 `ac8cdf3276f82523c8834a060eb0e534bbf77bdf3485424a561ce8b15318e2a5`; the saved answers the postings come from:
  - `ashby:openai`, run `2026-12-08T215833.719420Z-W1`: [runs/2026-12-08T215833.719420Z-W1/boards/ashby-openai/attempt-1.json.gz](../../../runs/2026-12-08T215833.719420Z-W1/boards/ashby-openai/attempt-1.json.gz), SHA-256 `35f4db4d7fccef8db865d7e1c9124e3f4f08aa1a7bb5831b8c5225977531723f`
  - `greenhouse:verkada`, run `2026-12-08T215843.221260Z-W2`: [runs/2026-12-08T215843.221260Z-W2/boards/greenhouse-verkada/attempt-1.json.gz](../../../runs/2026-12-08T215843.221260Z-W2/boards/greenhouse-verkada/attempt-1.json.gz), SHA-256 `3f7085dcd71e7a2b01b6c2c8d0b9fc49d89e17dbcfa23e544f349efda2ae52ec`
  - `lever:palantir`, run `2026-12-08T215843.221260Z-W2`: [runs/2026-12-08T215843.221260Z-W2/boards/lever-palantir/attempt-1.json.gz](../../../runs/2026-12-08T215843.221260Z-W2/boards/lever-palantir/attempt-1.json.gz), SHA-256 `f5adc97a5dd13c30c9eebaf5b07bdfce932cabd188f15edb56d205540cd7468d`
- **Waiting after this review:** 5 postings (listed at the end). Intake is open.


---

## 1. Software Engineer, Agent Platform

- **Posting:** `ashby:openai:783704d7-5afa-45aa-899b-1d6799f73004`
- **Since your last review:** new
- **Rank and score:** rank 1; score 70
- **Cautions:** none
- **Flags:** none
- **Locations:** San Francisco
- **Location facts:** San Francisco, California, United States; workplace type Hybrid
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.ashbyhq.com/openai/783704d7-5afa-45aa-899b-1d6799f73004`

Full posting text, exactly as bound:

> About the Team
>
> The Agent Platform team at OpenAI builds the production systems that bring useful AI agents to users around the world. We provide the platform that enables agents to execute code, use tools, and interact with software reliably and securely at scale.
>
> We work closely with product, research, and infrastructure teams to turn new agent capabilities into dependable product experiences. Our work spans the execution environments, APIs, and integrations that support agentic products such as Codex and tool use in ChatGPT.
>
> We focus on how agents run in production: making it easy to launch new capabilities, supporting growing demand, and improving the performance and reliability of the systems behind user experiences.
>
> Some of the hardest problems in making agents useful emerge when they meet real-world workloads. We build the platform that helps agents handle those workloads safely, recover when things go wrong, and deliver consistent results.
>
>
>
> About the Role
>
> As a Software Engineer on the Agent Platform team, you will build and scale the services that power agentic products at OpenAI. You’ll work closely with product engineers, researchers, and infrastructure engineers to bring new capabilities from early prototypes to production.
>
> Your work will include designing APIs and services, improving agent execution and orchestration, and building the integrations needed to support increasingly capable agents. You’ll help launch new experiences while strengthening the reliability, observability, and efficiency of the platform underneath them.
>
> We’re looking for engineers with experience building large-scale backend systems or infrastructure who enjoy working close to products and users. You should be comfortable moving quickly through ambiguous problems while making thoughtful decisions about security, performance, and long-term maintainability.
>
> This role is based in San Francisco, CA. We use a hybrid work model of 3 days in the office per week and offer relocation assistance to new employees.
>
>
>
> In this role, you will:
>
>  \- Build and operate production services that enable agents to execute code, use tools, and interact with external systems.
>
>  \- Design APIs and platform abstractions that make it easier for product teams to build and launch agentic experiences.
>
>  \- Develop orchestration systems that manage agent execution, state, resource allocation, retries, and recovery.
>
>  \- Improve platform reliability, latency, and efficiency through performance optimization, observability, and capacity planning.
>
>  \- Partner with product, research, security, and infrastructure teams to bring new agent capabilities into production.
>
>  \- Own systems through their full lifecycle, from design and implementation to rollout, monitoring, and ongoing operation.
>
> You might thrive in this role if you:
>
>  \- Have experience building and operating large-scale backend services, distributed systems, or cloud infrastructure.
>
>  \- Enjoy building shared platforms and APIs that help other engineers move faster.
>
>  \- Can take an early prototype, turn it into a reliable service, and evolve it as usage grows.
>
>  \- Have a strong understanding of system performance, concurrency, failure modes, and resource management.
>
>  \- Care about how infrastructure decisions affect the user experience, including responsiveness, reliability, and predictable behavior.
>
>  \- Are comfortable working across service boundaries and collaborating with teams to solve problems from end to end.
>
>  \- Have experience with cloud platforms, containers, orchestration systems, or infrastructure-as-code tools such as Terraform.
>
>  \- Are interested in secure execution environments, sandboxing, and the challenges of running agent workloads in production.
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

## 2. Software Engineer, Compute Infrastructure

- **Posting:** `ashby:openai:ca300a6d-a2a7-4580-aad7-323fbdfee7b1`
- **Since your last review:** new
- **Rank and score:** rank 2; score 70
- **Cautions:** none
- **Flags:** none
- **Locations:** San Francisco; New York City; Seattle; London, UK
- **Location facts:** San Francisco, California, United States; New York, New York, United States; Seattle, Washington, United States; London, Greater London, United Kingdom; workplace type Hybrid
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.ashbyhq.com/openai/ca300a6d-a2a7-4580-aad7-323fbdfee7b1`

Full posting text, exactly as bound:

> About the Team:
>
>
>
> Compute Infrastructure builds the platform that turns enormous amounts of compute into a reliable engine for frontier AI. We design, provision, schedule, operate, and optimize the systems that connect accelerators, CPUs, networks, storage, data centers, orchestration software, agent infrastructure, developer tools, and observability into one coherent experience for researchers and product teams.
>
>
>
> Our work spans the entire stack: capacity planning and cluster lifecycle, bare-metal automation, distributed systems, Kubernetes and scheduling, deep system optimization, high-performance networking, storage, fleet health, reliability, workload profiling, benchmarking, and the developer experience that lets teams use enormous compute systems with confidence. At this scale, small improvements to communication, scheduling, hardware efficiency, or debugging workflows can compound into meaningful research velocity. We are hiring across Compute Infrastructure rather than for a single narrow team, and we use this opening to match strong engineers to the problems where they can have the most leverage.
>
>
>
> About the Role
>
>
>
> We are looking for engineers who want to build the compute platform behind OpenAI's research and products. You may not be the strongest in low-level systems, high-performance computing, distributed infrastructure, reliability, CaaS, agent infrastructure, developer platforms, tooling, or the user experience around infrastructure. What matters is that you can reason carefully about complex systems, write durable software, and raise the quality and velocity of the people around you.
>
>
>
> Depending on your background and interests, you might work close to hardware, close to users, on CaaS and agent infrastructure, or on the control planes and data planes in between. You could help bring new supercomputing capacity online, optimize training workloads from profiler traces and benchmarks, improve NCCL and collective communication behavior, reason about GPUs, NICs, topology, firmware, thermals, and failure modes, or design abstractions that make heterogeneous clusters feel like one coherent platform.
>
>
>
> We do not expect every candidate to have worked at every layer. Some engineers will go deep on systems performance, kernel or runtime behavior, large-scale networking protocols, RDMA, NCCL, GPU hardware behavior, benchmarking, scheduling, or hardware reliability; others will make the platform more usable through APIs, tools, workflows, and developer experience. The common thread is strong engineering judgment and excitement about making enormous compute systems faster, more reliable, and easier to use.
>
>
>
> This is a general opening for Compute Infrastructure. We will consider candidates for teams across Compute Infrastructure and match you based on your strengths, the problems that motivate you, and where the infrastructure needs are highest.
>
>
>
> Where you might work
>
>
>
>  \- Compute Foundations: Build the low-level platform primitives that make heterogeneous hardware, providers, and data centers repeatable, automatable, and operable at scale.
>
>  \- Fleet / Orchestration: Turn raw capacity into reliable, efficient clusters and scheduling systems that researchers and product teams can use with minimal friction and great experience.
>
>  \- Core Network Engineering: Build and operate the high-performance networking fabrics, protocols, and observability needed for the largest training and serving workloads.
>
>  \- Hardware Health and Observability: Detect, diagnose, remediate, and prevent hardware and fleet-health issues so usable compute stays high across providers and accelerator generations.
>
>  \- Storage: Build scalable, performant, durable storage abstractions that keep data movement and storage access from becoming a bottleneck to research or products.
>
>  \- Agent Infrastructure: Build sandboxed execution infrastructure for agentic workloads across research and production, with strong isolation, reliability, and scale.
>
>
>
> In this role, you will:
>
>
>
>  \- Build and deeply optimize reliable system software for large-scale compute systems that run some of the world's most demanding AI workloads
>
>  \- Design and operate infrastructure across accelerators, CPUs, NICs, switches, networking protocols, storage, data centers, cluster orchestration, scheduling, and fleet health
>
>  \- Profile, benchmark, and optimize training workloads across compute, memory, storage, networking, NCCL and collective communication, and cluster scheduling bottlenecks
>
>  \- Create hardware-aware automation that makes provisioning, firmware and driver upgrades, incident response, and day-to-day operations faster and less error-prone
>
>  \- Build CaaS, agent infrastructure, profiling, observability, benchmarking, and platform tools that help researchers, product engineers, and operators launch, debug, and optimize workloads with less friction
>
>  \- Turn operational lessons into better systems, stronger abstractions, and clearer ownership boundaries across teams
>
>  \- Collaborate across research, engineering, security, networking, hardware, and data center teams to make compute capacity more capable and easier to use
>
>
>
> You might thrive in this role if you:
>
>
>
>  \- Have built or operated distributed systems, infrastructure platforms, high-performance computing environments, large-scale networking systems, Kubernetes clusters, developer tools, or production systems with demanding reliability requirements
>
>  \- Enjoy working across layers of the stack and are comfortable moving between software, hardware, networking, systems performance, reliability, and user needs
>
>  \- Care about making complex infrastructure understandable, observable, and usable for the people depending on it
>
>  \- Can diagnose hard problems under real operational pressure while still investing in long-term engineering quality
>
>  \- Like building leverage for others, whether through APIs, automation, debugging tools, CaaS and agent infrastructure primitives, workflow improvements, or better platform abstractions
>
>  \- Are motivated by scale, efficiency, reliability, and disciplined measurement through benchmarks, profiles, and production evidence
>
>  \- Communicate clearly, take ownership, and work well with teams whose constraints and goals differ from your own
>
>
>
> Qualifications
>
>
>
>  \- Strong software engineering skills and experience building, operating, or improving production infrastructure systems
>
>  \- Experience in one or more relevant areas such as distributed systems, operating systems, networking protocols, RDMA, NCCL or collective communication, storage, Kubernetes, scheduling, observability, reliability engineering, high-performance computing, GPU infrastructure, CaaS, agent infrastructure, hardware-aware performance optimization, benchmarking, developer experience, or infrastructure tooling
>
>  \- Ability to debug complex system behavior across software, hardware, networking, and workload layers, then turn findings into robust improvements
>
>  \- Comfort with ambiguity, strong ownership, and a bias toward practical, durable solutions
>
>  \- Interest in working on infrastructure that directly enables frontier AI research and product impact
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

## 3. Software Engineer, Core Services

- **Posting:** `ashby:openai:21bfde35-ffec-42d2-a2c6-8a03dad789d5`
- **Since your last review:** new
- **Rank and score:** rank 3; score 70
- **Cautions:** none
- **Flags:** none
- **Locations:** San Francisco
- **Location facts:** San Francisco, California, United States
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.ashbyhq.com/openai/21bfde35-ffec-42d2-a2c6-8a03dad789d5`

Full posting text, exactly as bound:

> About the Team
>
> The Core Services team is responsible for building and managing foundational services. It acts as the bridge between core infrastructure (e.g. compute, storage, networking) and product engineering teams, and enables product teams to move fast, build reliably, and scale efficiently.
>
> About the Role
>
> As a software engineer in the core services team, you will design and operate critical backend platforms such as caching systems, workflow orchestration, metadata stores, and file services. You’ll focus on building highly reliable, scalable, and performant systems that serve as the backbone of our products.
>
> We’re looking for people who are passionate about building infrastructure that empowers product teams, love working on distributed systems challenges, and enjoy creating well-designed APIs and abstractions that accelerate development.
>
> This role is based in San Francisco, CA. We use a hybrid work model of 3 days in the office per week and offer relocation assistance to new employees.
>
> In this role, you will:
>
>  \- Design, build, and maintain shared infrastructure services such as caching layers, workflow orchestration (Temporal), metadata stores, and file storage services.
>
>  \- Collaborate with product teams to provide scalable, reliable primitives that abstract the complexities of distributed systems.
>
>  \- Improve performance, resilience, and scalability of core services that power customer-facing applications.
>
> You might thrive in this role if you:
>
>  \- Have experience with distributed systems, caching infrastructure (e.g., Redis, Memcached), metadata storage (e.g., FoundationDB), or workflow orchestration (e.g., Temporal, Cadence).
>
>  \- Have experience running containerized services in cloud environments and integrating them into automated build/test/release (CI/CD) workflows.
>
>  \- Understand trade-offs in consistency models, replication strategies, and performance optimization in multi-region systems.
>
>  \- Excel at communication and collaboration with cross-functional teams, and are obsessed with delivering customer success.
>
>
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

## 4. Software Engineer - Environment Platform

- **Posting:** `lever:palantir:cd2423c6-da68-430c-8be5-0ae7eea36497`
- **Since your last review:** new
- **Rank and score:** rank 4; score 70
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

## 5. Full Stack Software Engineer, ChatGPT Finances

- **Posting:** `ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9`
- **Since your last review:** new
- **Rank and score:** rank 5; score 65
- **Cautions:** none
- **Flags:** none
- **Locations:** San Francisco
- **Location facts:** San Francisco, California, United States; workplace type Hybrid
- **Employment type:** FullTime
- **Link (the agent never opens it):** `https://jobs.ashbyhq.com/openai/26cfb873-f30a-4a13-b7b6-52833ea48ec9`

Full posting text, exactly as bound:

> ABOUT THE TEAM
>
> The ChatGPT Finances team builds experiences that help people connect their financial accounts, understand their financial picture, and ask useful questions about their finances through ChatGPT.
>
> Our work spans account connectivity, data ingestion, dashboards, personalized insights, and conversational experiences. We collaborate across product, design, research, infrastructure, security, and data integrations to make complex financial information understandable and actionable.
>
> This is an early and ambitious product area with a substantial roadmap. We are looking for engineers who want to shape both the first user experiences and the durable systems required to earn and keep users’ trust.
>
>
>
>
> ABOUT THE ROLE
>
> We’re looking for full-stack product engineers to build and scale ChatGPT Finances. You will own features across the stack—from polished frontend experiences to the APIs, services, and data models that power them.
>
> This role is well suited to engineers who combine strong product judgment with broad technical depth. You should care about how quickly users can understand their financial lives, how reliably data moves through the system, and how AI can answer financial questions in a grounded, transparent, and useful way.
>
> You will work closely with product, design, research, infrastructure, security, and data integration teams to take ideas from early prototypes to reliable production experiences.
>
>
>
>
> IN THIS ROLE, YOU WILL
>
>  \- Own full-stack product features from user experience and frontend implementation through backend services, data models, deployment, and observability.
>
>  \- Build polished, accessible, and performant interfaces for account connection, dashboards, insights, and conversational workflows.
>
>  \- Design APIs and backend systems that safely ingest, normalize, and serve financial data.
>
>  \- Build resilient integrations that handle synchronization, data freshness, partial failures, permissions, and user consent.
>
>  \- Bring new AI capabilities into production while prioritizing grounding, accuracy, transparency, and user control.
>
>  \- Establish architecture, performance standards, testing practices, and operational safeguards for a fast-growing product area.
>
>  \- Debug and improve complex behavior across client, server, infrastructure, and external integrations.
>
>  \- Use qualitative feedback, product metrics, and experiments to improve user outcomes without compromising clarity or trust.
>
>  \- Collaborate across disciplines to turn ambiguous product opportunities into simple, reliable experiences.
>
>
>
>
> YOU MIGHT THRIVE IN THIS ROLE IF YOU
>
>  \- Have experience building and shipping full-stack consumer products in production.
>
>  \- Are comfortable working in a modern frontend stack and building the APIs and services behind it.
>
>  \- Care deeply about product craftsmanship, performance, accessibility, and details that affect the user experience.
>
>  \- Understand API design, data modeling, system reliability, and the tradeoffs involved in evolving production systems.
>
>  \- Can move effectively between frontend, backend, and product decisions rather than remaining in a narrow implementation area.
>
>  \- Have strong product judgment and can take a feature from a rough idea to a shipped, measurable outcome.
>
>  \- Work well in ambiguous, high-impact areas where the product and technical architecture are still taking shape.
>
>  \- Think carefully about privacy, security, reliability, and user trust when working with sensitive data.
>
>  \- Enjoy diagnosing problems across system boundaries and improving the underlying engineering foundations.
>
>  \- Are interested in AI-native interfaces and new ways to make complex personal information easier to understand.
>
>
>
>
> PREFERRED QUALIFICATIONS
>
>  \- Experience building backend services using languages and frameworks such as Python, Go, Node.js, or comparable technologies.
>
>  \- Experience with frontend development using React / Typescript, or Swift or Kotlin.
>
>  \- Experience operating consumer products or distributed systems at scale.
>
>  \- Experience with fintech, personal finance, banking, payments, investing, or sensitive-data domain.
>
>  \- Familiarity with authentication, identity, permissions, privacy, and secure data flows.
>
>  \- Experience building dashboards, data visualizations, or insight-oriented products.
>
>  \- Familiarity with observability, experimentation, product metrics, and iterative development.
>
>  \- Experience with applied AI, conversational interfaces, or systems that incorporate model-generated output.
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
| 6 | Software Engineer, Compute Foundations (`ashby:openai:40f2f959-20f8-40ca-8b8c-154b6774193a`) | 65 |
| 7 | Software Engineer, Host Assurance (`ashby:openai:0b9e565a-ae5f-40fc-8350-b59f71f76df1`) | 65 |
| 8 | Full Stack Software Engineer, Codex (`ashby:openai:5ebd5f66-75db-4a96-8d39-babc14f1c582`) | 65 |
| 9 | Full Stack Software Engineer, ChatGPT ImageGen (`ashby:openai:6b47238e-025a-4350-b270-2f3564002fcc`) | 65 |
| 10 | Software Engineer, Infrastructure Security (`ashby:openai:98ad9beb-4f91-496c-bd16-ac0b2a8d5bb2`) | 65 |
