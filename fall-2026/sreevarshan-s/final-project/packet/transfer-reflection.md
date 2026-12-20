# Transfer reflection

### 1. Would I rely on this agent for my own job search tomorrow?

Yes, but only as a tool to help me find and evaluate opportunities, not to make final decisions for me. I would trust it to collect postings, filter irrelevant roles, and check whether jobs are still available. However, I wouldn't blindly trust its conclusions about sponsorship, eligibility, or job suitability. I still want to review the shortlisted positions myself before taking any action.

### 2. What would I hand to an agent more readily after this work?

I would delegate repetitive tasks like collecting job postings, checking links, identifying duplicates, and organizing opportunities based on my preferences. These tasks take considerable time when done manually. An agent can handle much of this work efficiently, provided it records its actions and explains why each job was selected or rejected.

### 3. What would I keep practicing myself?

I would continue practicing how to evaluate job descriptions, decide whether a role fits my experience, tailor my resume, and communicate with recruiters. I also want to improve my ability to evaluate AI-generated decisions instead of assuming that passing tests means the system is reliable. The technical implementation matters, but understanding when the agent is wrong matters just as much.

### 4. What is my ship/narrow/defer/stop decision and why?

**My decision is NARROW.**

I would allow the agent to assist with job discovery, filtering, and preparing a shortlist, but I would not allow it to submit applications or make irreversible decisions automatically.

During development, the production approval gate initially rejected every approval because Rule 16 lacked a verified signing path. I later tested a real SSH-signed approval, and the independent checker confirmed that its signature passed. However, the live run initially encountered SSL certificate failures, and even after that issue was corrected, the live results produced no proposals.

These findings show that the system has useful capabilities but still needs additional end-to-end testing before I would rely on it without close supervision.

### 5. What changed in my understanding of agentic systems?

Before this project, I thought building a reliable agent mainly meant connecting tools, writing good prompts, and making sure the code worked.

Now I understand that reliability also depends on what an agent is allowed to do, when it must stop, and how a human can independently verify its decisions.

The most important lesson for me was the difference between a passing automated test and a genuinely verified workflow. My project had tests for the approval process, but the real signing path had not been exercised. Running the signing process myself helped me understand why human approval, independent verification, and honest documentation of limitations are essential parts of an agentic system.