# JS4 LIVE

Run exit `finished`

"all 2 boards ok"

## Supported

- "stripe" fetched: 750
- "stripe" new: 198
- "stripe" missing: 214
- "stripe" kept: 1
- "greenhouse:stripe:8421452" still_live: listed at "2026-12-06T183700Z"
- "greenhouse:stripe:8421452" new: true
- "greenhouse:stripe:8421452" location: "South San Francisco, CA; US-PERM"
- "greenhouse:stripe:5416444" still_live: listed at "2026-12-06T183700Z"
- "greenhouse:stripe:5601881" still_live: listed at "2026-12-06T183700Z"
- "openai" fetched: 884
- "openai" new: 266
- "openai" missing: 198
- "openai" kept: 2
- "ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9" still_live: listed at "2026-12-06T183701Z"
- "ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9" new: true
- "ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9" location: "San Francisco; United States"
- "ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b" still_live: listed at "2026-12-06T183701Z"
- "ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b" new: true
- "ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b" location: "San Francisco; United States"

## Withheld

- "greenhouse:stripe:8421452/remote": withheld false (insufficient, "location and offices have no explicit remote wording")
- "greenhouse:stripe:8421452/sponsorship": withheld "no 'no sponsorship' phrase found in the posting text" (insufficient, "silence does not establish sponsorship")
- "greenhouse:stripe:8421452/pay": withheld [193149, 285600] (insufficient, "no dollar range in raw posting text")
- "greenhouse:stripe:5601879/still_live": withheld true (contradicted, "absent from list and detail returned HTTP 404")
- "greenhouse:stripe:6606581/still_live": withheld true (contradicted, "absent from list and detail returned HTTP 404")
- "greenhouse:stripe:6717520/still_live": withheld true (contradicted, "absent from list and detail returned HTTP 404")
- "ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9/remote": withheld false (insufficient, "workplaceType and isRemote disagree")
- "ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9/sponsorship": withheld "no 'no sponsorship' phrase found in the posting text" (insufficient, "silence does not establish sponsorship")
- "ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9/pay": withheld null (insufficient, "no dollar range in raw posting text")
- "ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b/remote": withheld false (insufficient, "workplaceType has no recognized value")
- "ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b/sponsorship": withheld "no 'no sponsorship' phrase found in the posting text" (insufficient, "silence does not establish sponsorship")
- "ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b/pay": withheld null (insufficient, "no dollar range in raw posting text")

## Memory writes

```
{
  "openai": {
    "status": "committed",
    "files": {
      "seen": "committed",
      "notes": "committed"
    }
  },
  "stripe": {
    "status": "committed",
    "files": {
      "seen": "committed",
      "notes": "committed"
    }
  }
}
```

See `trace.jsonl` for write attempts and unconfirmed snapshots.

## Posting text

"greenhouse:stripe:8421452"

```
&lt;h2&gt;&lt;strong&gt;Who we are&lt;/strong&gt;&lt;/h2&gt;
&lt;h3&gt;&lt;strong&gt;About Stripe&lt;/strong&gt;&lt;/h3&gt;
&lt;p&gt;Stripe, LLC. is a financial infrastructure platform for businesses. Millions of companies - from the world’s largest enterprises to the most ambitious startups - use Stripe to accept payments, grow their revenue, and accelerate new business opportunities. Our mission is to increase the GDP of the internet, and we have a staggering amount of work ahead. That means you have an unprecedented opportunity to put the global economy within everyone&#39;s reach while doing the most important work of your career.&lt;/p&gt;
&lt;h2&gt;&lt;strong&gt;What you’ll do&lt;/strong&gt;&lt;/h2&gt;
&lt;h3&gt;&lt;strong&gt;Responsibilities&lt;/strong&gt;&lt;/h3&gt;
&lt;ul&gt;
&lt;li&gt;Build the core infrastructure used by the product teams to build and operate their services.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Manage the core cloud infrastructure that powers Stripe’s host lifecycle management and health monitoring.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Play a key leadership role to build resilient infrastructure that scales our business and achieves a best-in-class price/performance ratio.&lt;/li&gt;
&lt;li&gt;Build great customer experience for internal Stripe teams and play a key role in enabling Stripe’s infrastructure to power all of our products, globally and on a scale.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Contribute to team strategy, roadmap, tooling, process, and culture.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Scope, design, implement, and deploy robust solutions, making appropriate tradeoffs between reliability, throughput, latency, resiliency, engineering velocity and cost.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Innovate, design and implement software solutions that contribute towards improvement in infrastructure resiliency, reliability, efficiency and management at scale.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Uphold our high engineering standards and improve our codebase and processes.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Perform regular on call duties to maintain system uptime and help mitigate incidents.&amp;nbsp;&lt;/li&gt;
&lt;li&gt;Conduct technical interviews for the role of Software Engineer and assess candidate qualifications.&lt;/li&gt;
&lt;/ul&gt;
&lt;h2&gt;&lt;strong&gt;Who you are&lt;/strong&gt;&lt;/h2&gt;
&lt;h3&gt;&lt;strong&gt;Minimum requirements&lt;/strong&gt;&lt;/h3&gt;
&lt;p&gt;Must have a Bachelor&#39;s degree or foreign equivalent in Computer Science, Software Engineering, Computer Engineering, Data Science, or a related field, plus 4 years of experience in Software Development.&lt;/p&gt;
&lt;p&gt;Must also have 3 years of experience in each of the following:&lt;/p&gt;
&lt;ul&gt;
&lt;li&gt;Writing code in programming languages including GO, Java and C/C++;&lt;/li&gt;
&lt;li&gt;Writing well factored algorithm and using data structure and algorithm;&lt;/li&gt;
&lt;li&gt;Contributing or building large scale distributed systems;&lt;/li&gt;
&lt;li&gt;Experience in infrastructure on one or more of AWS, Azure, or GCP;&lt;/li&gt;
&lt;li&gt;Working with AWS, Kubernetes, and infrastructure-as-code (Terraform);&lt;/li&gt;
&lt;li&gt;Python; and&lt;/li&gt;
&lt;li&gt;Databases including Postgres and AWS Aurora.&lt;/li&gt;
&lt;/ul&gt;
&lt;p&gt;&amp;nbsp;&lt;/p&gt;
&lt;p&gt;Salary: $193,149.00 - $285,600.00/yr.&lt;/p&gt;
&lt;p&gt;This salary range represents the base salary range for the role and any sales commissions/sales bonuses targets, if applicable, would be in addition to the base salary.&lt;/p&gt;
&lt;p&gt;40 hrs/week&lt;/p&gt;
&lt;p&gt;50% Telecommuting Permitted.&lt;/p&gt;
&lt;p&gt;Multiple Positions Available.&amp;nbsp;&lt;/p&gt;
&lt;p&gt;Additional benefits for this role may include: equity, company bonus or sales commissions/bonuses; 401(k) plan; medical, dental, and vision benefits; and wellness stipends. &lt;strong&gt;CA94&lt;/strong&gt;&lt;/p&gt;
&lt;h3&gt;&lt;strong&gt;#LI-DNI&lt;/strong&gt;&lt;/h3&gt;
```

"ashby:openai:26cfb873-f30a-4a13-b7b6-52833ea48ec9"

```
<h2><strong>About the Team</strong></h2><p style="min-height:1.5em">The ChatGPT Finances team builds experiences that help people connect their financial accounts, understand their financial picture, and ask useful questions about their finances through ChatGPT.</p><p style="min-height:1.5em">Our work spans account connectivity, data ingestion, dashboards, personalized insights, and conversational experiences. We collaborate across product, design, research, infrastructure, security, and data integrations to make complex financial information understandable and actionable.</p><p style="min-height:1.5em">This is an early and ambitious product area with a substantial roadmap. We are looking for engineers who want to shape both the first user experiences and the durable systems required to earn and keep users’ trust.</p><p style="min-height:1.5em"></p><h2><strong>About the Role</strong></h2><p style="min-height:1.5em">We’re looking for full-stack product engineers to build and scale ChatGPT Finances. You will own features across the stack—from polished frontend experiences to the APIs, services, and data models that power them.</p><p style="min-height:1.5em">This role is well suited to engineers who combine strong product judgment with broad technical depth. You should care about how quickly users can understand their financial lives, how reliably data moves through the system, and how AI can answer financial questions in a grounded, transparent, and useful way.</p><p style="min-height:1.5em">You will work closely with product, design, research, infrastructure, security, and data integration teams to take ideas from early prototypes to reliable production experiences.</p><p style="min-height:1.5em"></p><h2><strong>In This Role, You Will</strong></h2><ul style="min-height:1.5em"><li><p style="min-height:1.5em">Own full-stack product features from user experience and frontend implementation through backend services, data models, deployment, and observability.</p></li><li><p style="min-height:1.5em">Build polished, accessible, and performant interfaces for account connection, dashboards, insights, and conversational workflows.</p></li><li><p style="min-height:1.5em">Design APIs and backend systems that safely ingest, normalize, and serve financial data.</p></li><li><p style="min-height:1.5em">Build resilient integrations that handle synchronization, data freshness, partial failures, permissions, and user consent.</p></li><li><p style="min-height:1.5em">Bring new AI capabilities into production while prioritizing grounding, accuracy, transparency, and user control.</p></li><li><p style="min-height:1.5em">Establish architecture, performance standards, testing practices, and operational safeguards for a fast-growing product area.</p></li><li><p style="min-height:1.5em">Debug and improve complex behavior across client, server, infrastructure, and external integrations.</p></li><li><p style="min-height:1.5em">Use qualitative feedback, product metrics, and experiments to improve user outcomes without compromising clarity or trust.</p></li><li><p style="min-height:1.5em">Collaborate across disciplines to turn ambiguous product opportunities into simple, reliable experiences.</p></li></ul><p style="min-height:1.5em"></p><h2><strong>You Might Thrive in This Role If You</strong></h2><ul style="min-height:1.5em"><li><p style="min-height:1.5em">Have experience building and shipping full-stack consumer products in production.</p></li><li><p style="min-height:1.5em">Are comfortable working in a modern frontend stack and building the APIs and services behind it.</p></li><li><p style="min-height:1.5em">Care deeply about product craftsmanship, performance, accessibility, and details that affect the user experience.</p></li><li><p style="min-height:1.5em">Understand API design, data modeling, system reliability, and the tradeoffs involved in evolving production systems.</p></li><li><p style="min-height:1.5em">Can move effectively between frontend, backend, and product decisions rather than remaining in a narrow implementation area.</p></li><li><p style="min-height:1.5em">Have strong product judgment and can take a feature from a rough idea to a shipped, measurable outcome.</p></li><li><p style="min-height:1.5em">Work well in ambiguous, high-impact areas where the product and technical architecture are still taking shape.</p></li><li><p style="min-height:1.5em">Think carefully about privacy, security, reliability, and user trust when working with sensitive data.</p></li><li><p style="min-height:1.5em">Enjoy diagnosing problems across system boundaries and improving the underlying engineering foundations.</p></li><li><p style="min-height:1.5em">Are interested in AI-native interfaces and new ways to make complex personal information easier to understand.</p></li></ul><p style="min-height:1.5em"></p><h2><strong>Preferred Qualifications</strong></h2><ul style="min-height:1.5em"><li><p style="min-height:1.5em">Experience building backend services using languages and frameworks such as Python, Go, Node.js, or comparable technologies.</p></li><li><p style="min-height:1.5em">Experience with frontend development using React / Typescript, or Swift or Kotlin.</p></li><li><p style="min-height:1.5em">Experience operating consumer products or distributed systems at scale.</p></li><li><p style="min-height:1.5em">Experience with fintech, personal finance, banking, payments, investing, or sensitive-data domain.</p></li><li><p style="min-height:1.5em">Familiarity with authentication, identity, permissions, privacy, and secure data flows.</p></li><li><p style="min-height:1.5em">Experience building dashboards, data visualizations, or insight-oriented products.</p></li><li><p style="min-height:1.5em">Familiarity with observability, experimentation, product metrics, and iterative development.</p></li><li><p style="min-height:1.5em">Experience with applied AI, conversational interfaces, or systems that incorporate model-generated output.</p></li></ul><p style="min-height:1.5em"></p><p style="min-height:1.5em"><strong>About OpenAI</strong></p><p style="min-height:1.5em">OpenAI is an AI research and deployment company dedicated to ensuring that general-purpose artificial intelligence benefits all of humanity. We push the boundaries of the capabilities of AI systems and seek to safely deploy them to the world through our products. AI is an extremely powerful tool that must be created with safety and human needs at its core, and to achieve our mission, we must encompass and value the many different perspectives, voices, and experiences that form the full spectrum of humanity. </p><p style="min-height:1.5em">We are an equal opportunity employer, and we do not discriminate on the basis of race, religion, color, national origin, sex, sexual orientation, age, veteran status, disability, genetic information, or other applicable legally protected characteristic. </p><p style="min-height:1.5em">For additional information, please see <a target="_blank" rel="noopener noreferrer" class="c-link c-link--underline" href="https://cdn.openai.com/policies/eeo-policy-statement.pdf"><u>OpenAI’s Affirmative Action and Equal Employment Opportunity Policy Statement</u></a>.</p><p style="min-height:1.5em">Background checks for applicants will be administered in accordance with applicable law, and qualified applicants with arrest or conviction records will be considered for employment consistent with those laws, including the San Francisco Fair Chance Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act, for US-based candidates. For unincorporated Los Angeles County workers: we reasonably believe that criminal history may have a direct, adverse and negative relationship with the following job duties, potentially resulting in the withdrawal of a conditional offer of employment: protect computer hardware entrusted to you from theft, loss or damage; return all computer hardware in your possession (including the data contained therein) upon termination of employment or end of assignment; and maintain the confidentiality of proprietary, confidential, and non-public information. In addition, job duties require access to secure and protected information technology systems and related data security obligations.</p><p style="min-height:1.5em">To notify OpenAI that you believe this job posting is non-compliant, please submit a report through <a target="_blank" rel="noopener noreferrer nofollow" href="https://form.asana.com/?d=57018692298241&amp;k=5MqR40fZd7jlxVUh5J-UeA">this form</a>. No response will be provided to inquiries unrelated to job posting compliance.</p><p style="min-height:1.5em">We are committed to providing reasonable accommodations to applicants with disabilities, and requests can be made via this <a target="_blank" rel="noopener noreferrer" class="c-link c-link--underline" href="https://form.asana.com/?k=bQ7w9h3iexRlicUdWRiwvg&amp;d=57018692298241"><u>link</u></a>.</p><p style="min-height:1.5em"><a target="_blank" rel="noopener noreferrer nofollow" class="c-link" href="https://cdn.openai.com/policies/global-employee-and-contractor-privacy-policy.pdf">OpenAI Global Applicant Privacy Policy</a></p><p style="min-height:1.5em">At OpenAI, we believe artificial intelligence has the potential to help people solve immense global challenges, and we want the upside of AI to be widely shared. Join us in shaping the future of technology.</p>
```

"ashby:openai:1fcff8ac-eb85-47f9-9206-62937dcb1f3b"

```
<h2><strong>About the Team</strong></h2><p style="min-height:1.5em">Our Inference team brings OpenAI’s most capable research and technology to the world through our products. We empower consumers, enterprise and developers alike to use and access our state-of-the-art AI models, allowing them to do things that they’ve never been able to before.</p><p style="min-height:1.5em">Within Inference Services, our team brings OpenAI models to customers on third-party clouds, including AWS and Google Cloud. We focus on making inference fast, efficient, and reliable as we scale across cloud environments.<br /></p><h2><strong>About the Role</strong></h2><p style="min-height:1.5em">We are looking for an infrastructure engineer with deep expertise in both distributed systems and performance engineering who enjoys solving problems across complex production environments. You’ll work across the inference stack and partner closely with internal teams and cloud providers to deliver high-performance, highly available model serving.</p><p style="min-height:1.5em">Large-scale infrastructure experience is essential. Direct experience with LLM inference, AWS, or Google Cloud is valuable, but not required. Direct experience with Trainiums and TPUs is also valuable, but not required.<br /></p><h2><strong>In this role, you will:</strong></h2><ul style="min-height:1.5em"><li><p style="min-height:1.5em">Build and improve the infrastructure that serves OpenAI models across multiple cloud environments.</p></li><li><p style="min-height:1.5em">Investigate performance and reliability issues across cluster networking, GPU capacity, load balancing, and inference engines.</p></li><li><p style="min-height:1.5em">Work directly with cloud partners and internal stakeholders to define problems, make technical decisions, and drive solutions to production.</p></li><li><p style="min-height:1.5em">Develop new systems that improve latency, throughput, efficiency, and availability.</p></li><li><p style="min-height:1.5em">Build observability and debugging tools to identify bottlenecks, understand system behavior, and address sources of instability.</p></li><li><p style="min-height:1.5em">Help systems scale reliably as demand grows, balancing immediate operational needs with longer-term engineering improvements.</p></li></ul><h2><strong>You might thrive in this role if you:</strong></h2><ul style="min-height:1.5em"><li><p style="min-height:1.5em">Have deep experience designing, building, and debugging distributed systems, including reasoning about correctness, failure modes, and scaling under load.</p></li><li><p style="min-height:1.5em">Can coordinate technical work across teams, vendors, and stakeholders, communicating clearly and keeping complex efforts moving.</p></li><li><p style="min-height:1.5em">Have strong performance engineering skills, including isolating bottlenecks, measuring latency and throughput, and evaluating the tradeoffs of optimizations.</p></li><li><p style="min-height:1.5em">Own problems end-to-end and are willing to learn unfamiliar parts of the stack to get the job done.</p></li><li><p style="min-height:1.5em">Thrive in ambiguity, independently identifying important problems and developing solutions from first principles.</p></li><li><p style="min-height:1.5em">Have experience evolving production systems through significant growth in scale and complexity.</p></li><li><p style="min-height:1.5em">Are comfortable investigating issues that cross software, networking, and hardware boundaries.</p></li><li><p style="min-height:1.5em">Have experience with model inference, GPU infrastructure, AWS, or Google Cloud—or are excited to develop that expertise.</p></li><li><p style="min-height:1.5em">Experience developing, optimizing, or operating workloads on AWS Trainium or Google TPUs is a plus, but not required.</p></li><li><p style="min-height:1.5em">Have a humble attitude, an eagerness to help your colleagues, and a desire to make the team succeed.</p></li></ul><p style="min-height:1.5em"></p><p style="min-height:1.5em"><strong>About OpenAI</strong></p><p style="min-height:1.5em">OpenAI is an AI research and deployment company dedicated to ensuring that general-purpose artificial intelligence benefits all of humanity. We push the boundaries of the capabilities of AI systems and seek to safely deploy them to the world through our products. AI is an extremely powerful tool that must be created with safety and human needs at its core, and to achieve our mission, we must encompass and value the many different perspectives, voices, and experiences that form the full spectrum of humanity. </p><p style="min-height:1.5em">We are an equal opportunity employer, and we do not discriminate on the basis of race, religion, color, national origin, sex, sexual orientation, age, veteran status, disability, genetic information, or other applicable legally protected characteristic. </p><p style="min-height:1.5em">For additional information, please see <a target="_blank" rel="noopener noreferrer" class="c-link c-link--underline" href="https://cdn.openai.com/policies/eeo-policy-statement.pdf"><u>OpenAI’s Affirmative Action and Equal Employment Opportunity Policy Statement</u></a>.</p><p style="min-height:1.5em">Background checks for applicants will be administered in accordance with applicable law, and qualified applicants with arrest or conviction records will be considered for employment consistent with those laws, including the San Francisco Fair Chance Ordinance, the Los Angeles County Fair Chance Ordinance for Employers, and the California Fair Chance Act, for US-based candidates. For unincorporated Los Angeles County workers: we reasonably believe that criminal history may have a direct, adverse and negative relationship with the following job duties, potentially resulting in the withdrawal of a conditional offer of employment: protect computer hardware entrusted to you from theft, loss or damage; return all computer hardware in your possession (including the data contained therein) upon termination of employment or end of assignment; and maintain the confidentiality of proprietary, confidential, and non-public information. In addition, job duties require access to secure and protected information technology systems and related data security obligations.</p><p style="min-height:1.5em">To notify OpenAI that you believe this job posting is non-compliant, please submit a report through <a target="_blank" rel="noopener noreferrer nofollow" href="https://form.asana.com/?d=57018692298241&amp;k=5MqR40fZd7jlxVUh5J-UeA">this form</a>. No response will be provided to inquiries unrelated to job posting compliance.</p><p style="min-height:1.5em">We are committed to providing reasonable accommodations to applicants with disabilities, and requests can be made via this <a target="_blank" rel="noopener noreferrer" class="c-link c-link--underline" href="https://form.asana.com/?k=bQ7w9h3iexRlicUdWRiwvg&amp;d=57018692298241"><u>link</u></a>.</p><p style="min-height:1.5em"><a target="_blank" rel="noopener noreferrer nofollow" class="c-link" href="https://cdn.openai.com/policies/global-employee-and-contractor-privacy-policy.pdf">OpenAI Global Applicant Privacy Policy</a></p><p style="min-height:1.5em">At OpenAI, we believe artificial intelligence has the potential to help people solve immense global challenges, and we want the upside of AI to be widely shared. Join us in shaping the future of technology.</p>
```

