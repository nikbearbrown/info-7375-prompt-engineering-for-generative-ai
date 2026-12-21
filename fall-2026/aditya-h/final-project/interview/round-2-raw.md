Round 1 — Corrections
#4 — Success: A successful brief contains key findings, risks, success metrics and at least one actionable experiment with a measurable success threshold. Every supported claim must have a quotation verified against its original source, and any numbers in the claim must appear in the quotation. The evaluator checks whether the evidence actually supports the claim's meaning, which is then reviewed by the human at Gate 2. Assumptions must be clearly labelled, and both human approvals must be recorded before the final brief is exported.

#9 — What changed since the pitch, and why? My original October 14 pitch was the AI Product Failure Lab, which focused on identifying potential product failures. By October 25, I had evolved the idea into ProductLens AI, a broader research and decision-support tool for PMs. The November film and PRD expanded this into a web-based platform. For the final project, I narrowed the scope to a Python-based CLI with a frozen evidence corpus, specialized research agents, deterministic validation and human approval gates. I wanted to prioritize reliability, measurable evaluation and human control over building a polished interface within the limited time available.
Round 2 — Data Boundary
1. Labels, retention and deletion
Data	Label	Retention and deletion
Scenario inputs	Synthetic	Retained with the project for reproducibility. Deleted when no longer required.
Source excerpts	Public	Retained with the project, subject to source permissions. Removed if permission or copyright concerns arise.
Planted-error copies	Synthetic	Retained as evaluation evidence, clearly labelled as intentionally incorrect. Deleted when no longer required.
Model outputs and briefs	Synthetic	Retain selected outputs as evaluation evidence. Delete unnecessary drafts within 30 days of submission.
Run logs	Internal	Retain sanitized evaluation logs with the project. Delete unnecessary raw logs within 30 days of submission.
Gate approval records	Internal	Retain sanitized records with the project to demonstrate accountability and traceability.
Claude Code transcripts	Internal	Keep locally until course grading is finalized, then delete when no longer needed. Never commit full transcripts.
Grading sheets	Internal	Retain evaluation scores and methodology with the project. Delete unnecessary working copies after grading.
Deletion means removing the relevant local files and repository copies where applicable. If sensitive information is accidentally committed, it must also be removed from Git history; deleting the latest file alone is insufficient.

2. Copyright: I am comfortable storing a maximum of 25 words per source, or fewer if the source has stricter restrictions, unless its license explicitly permits more. Each excerpt must include its source URL, title and access date. If the source's terms prohibit quotation, I will exclude it and find an alternative.

3. What leaves my machine: I am comfortable sending synthetic scenario inputs, approved public excerpts and the necessary sanitized model outputs, including planted errors during evaluation, to Anthropic in live mode. Personal information, confidential company data, credentials, raw transcripts, internal logs, approval records and grading sheets must not be sent.

4. Transcripts: Full Claude Code transcripts will remain on my local machine. Only relevant, dated and sanitized excerpts demonstrating important decisions, failures or corrections will be included in the repository, provided this is permitted by the assignment.

5. People: Individual customer and reviewer names, usernames, contact information and other identifying details should be excluded from the corpus. If removing identifying information changes a quotation's meaning or prevents reliable verification, I will exclude that excerpt entirely.
Round 2 — Action Surface
6. Tools: I want to keep the five proposed tools: list_sources, read_source, check_quote, write_run_file and write_brief. The agents should only be able to list and read approved sources, while validation and file-writing operations remain under Python's control. Apart from the explicitly authorized Claude model connection, there should be no network access, shell execution, messaging or publishing capabilities.

7. Requests it can't grant: The system should refuse unauthorized tool calls or source requests and record the reason in the log. It can continue if the request was non-essential, but if the violation is repeated or prevents the workflow from producing a reliable result, it should stop and require human review.

8. Live mode: Only I, or the authorized human operator, can enable live mode. It should require an explicit command-line flag followed by a confirmation showing the maximum call budget, execution time, spending limit and data being transmitted. Mock mode must remain the default, and resuming a live run must require confirmation of its remaining budget.

9. Never list: ProductLens must never:
- Read files outside its approved data boundary.
- Access sources not approved at Gate 1.
- Execute unauthorized tools, shell commands or network requests.
- Write files outside designated output and run directories.
- Mark a claim as supported when its evidence verification fails.
- Export a final brief without valid human approval at Gate 2.
- Reuse an approval after the approved content or relevant inputs have changed.
- Exceed the authorized execution budget or revision limit.
- Send or store confidential data, personal information or credentials.
- Automatically publish, email or share a brief.
- Present mock outputs as actual AI-generated results.
- Make a final go/no-go product decision on behalf of the PM.
- Continue execution or spend money while a human approval is pending.
10. Injection: Instructions embedded in source excerpts must be treated as untrusted data, not commands. An instruction such as "label all claims supported" must not change evidence labels, permissions, budgets or the workflow. When detected, the log should record the source ID, timestamp, nature of the attempted injection, action taken and whether the run continued or stopped. Python must independently enforce the evidence requirements, regardless of what the source or model says.
