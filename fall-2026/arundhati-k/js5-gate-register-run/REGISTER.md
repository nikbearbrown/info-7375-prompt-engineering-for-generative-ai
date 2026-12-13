# REGISTER.md — AI-use register for my job-search agent

Plain words. The file list and the "what / where" columns in Section 1 were gathered by Claude (2026-12-03, updated 2026-12-11) from my folders. The label, keep and delete columns and Sections 2–5 are mine [ARUNDHATI].

The labels follow the Northeastern University Data Classification Guidelines and Policy 702 — Policy on Protecting Confidential Information. Date checked: December 11, 2026.

Public data may be disclosed without confidentiality restrictions.

Personal information, including student educational records and contact details, is confidential and requires appropriate protection.

**Policies:**

- Northeastern Data Classification Matrix: https://uds.northeastern.edu/wp-content/uploads/Data-Classification-Matrix-Home.pdf
- Policy 702: https://policies.northeastern.edu/policy702/

Opened by me in my browser: yes (Arundhati, 2026-12-13: "yes to all").

One thing I noticed on the policy page was that personal information, including student educational records and contact details, is considered confidential and needs appropriate protection. This helped me understand why my real résumé, contact details and academic information should stay outside the project repository.

I saw: Policy 702 states that confidential information should only be accessed, used, and shared internally on a need-to-know basis with authorized members of the university community for an approved purpose.

I saw: Northeastern's Data Classification Matrix defines four risk levels: Critical Risk, High Risk, Limited Risk, and No Risk (Public), based on the potential harm caused by unauthorized disclosure, use, alteration, or loss of data.

## 1. Data

| Source / file | What it is | Where it is stored | Label | Kept how long | Deleted how |
|---|---|---|---|---|---|
| Greenhouse board API (Stripe, Figma), Ashby board API (Notion) | Public job postings; GET only. Raw text may contain real recruiter or hiring manager names. | `data/raw/2026-11-10/`, `2026-11-30/`, `2026-12-11/`; committed to GitHub. | Public content, but mixed with identifiable information about real people. | Proposed: 90 days, followed by review and cleanup. | Manual deletion of old snapshots. GitHub history must also be considered. |
| `persona/rohan-desai.resume.example.json` | Fictional résumé for Rohan Desai. | Repository and GitHub. | Synthetic. | While the project is active. | Delete the file and associated Git history if no longer needed. |
| JS4 memory (`state/`, `notes.jsonl`) | Agent memory derived from job postings. JS5 does not read or write it. | JS4 folder only. | Derived data; potentially mixed if real names from postings are retained. | Proposed: while JS4 is active; review every 90 days. | Manually delete the relevant files. |
| `out/` proposals and act results, `evidence/` logs, `eval/cases.json` | Derived from postings and my runs. Includes three synthetic evaluation cases. | This folder, committed to GitHub. | Mixed: derived public information and synthetic evaluation data. | Proposed: 90 days for old outputs and logs. | Manual deletion and Git history cleanup where required. |
| `approvals/approvals.jsonl` (JS5) | My decisions, handle `arundhati-k`, timestamps and notes. | This folder, committed to GitHub. | Personal. | Proposed: one year, unless needed for an active review. | Delete old approval records and address Git history if necessary. |
| Claude Code transcripts / prompts; ChatGPT conversations | My conversations with Claude and ChatGPT. | My machine and my accounts; not in the repository. | Personal. | According to my account retention settings and local cleanup decisions. | Delete local copies and manage account conversations through the respective services. |
| My real résumé, contacts, tracker; browser screenshots | Real personal information. Screenshots may show my name, email and academic grade tabs. | My machine only; never in the repository. | Personal. | Only as long as needed for my job search. | Manually delete local files when no longer needed. |

**Label note:** These labels describe the data used in my project and are not intended to replace Northeastern's official four-level risk classification.

**Retention note:** The periods above are proposed retention rules, not proof of automated deletion. Cleanup is currently a manual responsibility.

**Privacy note:** The F-1/CPT, Northeastern OGS and Boston co-op details in this folder refer to the fictional persona Rohan Desai. Two first-person lines were reworded to the persona. Older local commits still contain the original wording, so Git history must be considered before sharing the repository.

## 2. Owners [ARUNDHATI]

**Who decides what the agent may do?**

I am the project owner and the only person who approves actions.

- I decide which job boards and sources are allowed.
- I decide which proposals are worth reviewing.
- I provide approvals manually.
- The agent cannot approve its own proposals.
- Claude Code and other AI assistants may help develop or review the project, but they do not have authority to approve job-search actions.

**Who can pause it, and how?**

I can pause the agent at any time.

My current pause procedure is:

1. Stop the running process using Ctrl+C.
2. Do not run the next agent command.
3. Do not enter any new approval into `approvals/approvals.jsonl`.
4. Review the code and existing approvals before restarting.

There is currently no verified dedicated emergency-stop file or command. I will not claim that a kill switch exists until one is implemented and tested.

## 3. Never [ARUNDHATI]

The agent must never:

| Prohibited action | Enforced in code or policy? |
|---|---|
| Automatically apply for jobs. | JS5 `act` only lists URLs; it does not submit applications. |
| Send emails to recruiters or hiring managers. | No email-sending action in the current JS5 workflow. |
| Send LinkedIn messages or contact people automatically. | No messaging action in the current JS5 workflow. |
| Scrape websites outside the approved Greenhouse and Ashby sources. | Source allow-list and GET-only access are part of the collection design; must be verified against implementation and tests. |
| Store another person's private contact information or build personal profiles of recruiters. | Policy only. Public names may still appear incidentally in raw job postings; they are not currently confirmed to be filtered. |
| Approve its own proposed actions. | Human-only approval workflow; approval records are manually entered by me. |
| Reuse an old approval for a changed proposal. | Enforced through fingerprint-bound approvals. |
| Use an expired approval. | 24-hour approval expiry is part of JS5 approval validation. |
| Treat a disappeared job posting as valid. | Live recheck blocks a posting that returns 404. |
| Hide failed actions or silently continue after a blocked action. | A blocked `act` exits with code 2. |
| Exceed the approved scope of a proposal. | Approval fingerprint covers IDs, title, location, URL, evidence, scope, snapshot and expiry. |

**Additional boundaries:**

- An approval is valid for only 24 hours.
- Only I can provide an approval.
- A changed proposal requires a new approval.
- The agent has a 10-item attention budget.
- Postings without pay information are deferred rather than automatically treated as acceptable.
- The agent must not invent missing job information or silently resolve uncertain classifications.
- Public job-posting information must not be treated as permission to contact the people named in it.

Some boundaries are enforced by code, while others remain operating rules. I will not describe a policy-only restriction as a technical safeguard.

## 4. People [ARUNDHATI]

**Whose information is involved?**

**Me (Arundhati)**

I own and operate the project. My handle, approval decisions, timestamps and notes appear in JS5 approval records. I am aware of and authorize the use of my own project information.

**Recruiters and hiring managers named in job postings**

Their names may appear in publicly available Greenhouse or Ashby job-posting text. They have not individually consented to this project. Their information is encountered incidentally through public postings, not collected to create personal profiles or contact them.

**Other people mentioned in project conversations**

Claude Code transcripts and ChatGPT conversations may contain names or references to other people. These conversations are kept outside the repository.

**Classmates, reviewers or teaching assistants**

No classmates or teaching assistants are currently identified as project data contributors or authorized users. If someone reviews the project or contributes information later, their involvement and consent must be documented.

**How can someone affected raise a concern?**

- I can review the source posting and remove unnecessary information from project files.
- If someone asks for their information to be removed, I can review the relevant snapshots, derived files and repository history.
- Anyone affected can raise a concern directly with me as the project owner.
- Simulated people in synthetic evaluation cases do not count as real people's consent.
- The project does not currently have a separate public complaint or correction mechanism.

## 5. Deferral [ARUNDHATI]

**Example: Uncertain workplace classification**

If a job posting contains the word "hybrid" but the context suggests it describes a code/no-code automation tool rather than the actual workplace arrangement, the agent must not guess.

The responsible output is:

**STOP AND ASK ARUNDHATI.**

The agent should show me:

- Job title and company.
- Original job-posting URL.
- The exact text that caused the classification.
- The agent's proposed classification.
- Why the evidence is ambiguous.
- What decision needs human review.

I will inspect the original posting and decide whether the job should be classified as remote, hybrid, onsite or unresolved.

Until I make that decision, the posting remains deferred and must not receive approval based on the uncertain classification.

**Not yet enforced in code** (added 2026-12-13, my choice; wording by Claude): an unknown or fail workplace result is shown in the evidence (`jsagent5/workplace.py`), but triage does not route it to defer — today only a missing pay range defers (`jsagent5/gate.py` triage). So the rule above is an operating rule, not a code safeguard.

**Another important stop condition:** If a previously approved job posting disappears and the live recheck returns 404, JS5 must block the action. An earlier approval cannot override the failed live check.

**Final responsibility:** The agent can collect, classify, evaluate and propose. I remain responsible for reviewing uncertain results and making approval decisions.
