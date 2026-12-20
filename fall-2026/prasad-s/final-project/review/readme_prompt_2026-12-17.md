You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is a documentation step for my final project, not a code build: draft README.md, and add a short summary at the top of each long inherited document. You write drafts; I check every line before I commit. Change no code and no test.

THE SEAL AND THE RECORDS.
- Never open, print, cat, head, grep, sort or count the contents of vault/*.tsv, eval/judge_replies/* or the corpus files in the sibling folders.
- Never write to approvals.tsv, outbox/, packets/, proposals/ or eval/.
- The README contains no sealed ids, titles, posting text or reply text.

RULES FOR THE DRAFT.
- Every number, hash, count and result comes from a file or a commit in this folder; name the source for each in your report. Never state a result you have not found on record.
- Every relative link must resolve. Do not link to files that do not exist yet; list them in your report instead.
- Three places are mine. Leave each as a clearly marked section for me to fill, with no text of yours inside it: (1) why the project changed from my October pitch (GistGap); (2) the demo recording's link, file name and SHA-256; (3) any sentence that states a judgment or a decision, such as ship, narrow, defer or stop.
- Plain section headings, including Purpose, Install, Usage, Example, Test, License and AI use.
- Commands that work on macOS and Linux. Say which Python versions were tested, and what verify prints on an older one.

STEP 0. Checks. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP65.
b. git status --short . prints nothing, or only this prompt, review/readme_prompt_2026-12-17.md, as untracked.
c. python3.13 -B tools/verify.py ends with "12 passed, 0 failed, 0 skipped".

STEP 1. Read, then give me an outline. Do not write yet.
Read the final's own documents (FINAL_CONTRACT.md, DECISIONS.md, PREDICTIONS.md, FRICTIONAL.md, SEAL.md's dated sections, packet/premortem.md, tests/expected/*.md), the review/ build prompts and reports, eval/final/report.md, eval/pair/report.md, the tools' docstrings, the brief's requirements as my contract restates them, and git log for this folder. Then give me:
- The README's outline, section by section, in order. It opens with a one-screen summary: what WorthLoop is, what it is not, the language and toolchain, and one plain line saying where Claude is involved (the judge step, saved from fresh chats, and the MCP server; the agent's loop itself calls no model).
- A quickstart with its expected output: the verify command, both on a full checkout (12 checks) and from a zip without the sibling folders (10 passed, 2 skipped, "Partial verification").
- "What ran": each real run and scene, with its date, its commit and where its record lives.
- A table mapping each rubric row of the brief to the file, the evidence and the command that rechecks it.
- Where each agentic part lives: the loop with its exits and budget, the tools and the permission policy enforced in code, memory and state, the stop condition, and the human gate, each with file and line.
- Where planted and constructed test data lives, labelled as test data aimed at WorthLoop, never at a reader.
- A short "Who did what" that matches the commit record.
- The list of long inherited documents that get a summary, with the 3 to 5 lines you propose for each: what still applies in the final, and a pointer to FINAL_CONTRACT.md. Each summary is labelled "Summary drafted by Claude Code on 2026-12-17; checked by Prasad".
- Every file the README should link to that does not exist yet.
Wait for my reply before writing.

STEP 2. Write, after my go-ahead.
README.md, and the summaries inserted at the top of each agreed document, changing nothing else in those documents.

STEP 3. Check and report. No staging, no commit.
- Check that every relative link in README.md resolves, and give me the count.
- Run python3.13 -B tools/verify.py, and give me its summary line.
- Run git status --short . and give me its output.
- Write your report to review/readme_report_2026-12-17.md: the source of every number and claim in the README; the links checked; the files not yet written; the three sections left for me; and what you did not check.
Do not stage or commit.