You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is Build 2 of my final project: the approval gate inside the MCP server. My contract (FINAL_CONTRACT.md section 2, with its 2026-12-14 amendments) and my expected outcomes (tests/expected/mcp_gate_cases.md, cases M1 to M10) were written and committed before this build. Implement what they say. Where they are silent, ask me before choosing.

THE SEAL. Read this first. It overrides everything below.
- vault/final_heldout_ids.tsv and the two JS3 set files hold sealed ids. You may compute hashes. You must never open, print, cat, head, grep, sort or count their contents yourself, and never print an id, title or text of a sealed posting. Running a program that reads them internally and prints only a status word, a count of tests or a file name is allowed.
- Tests use constructed fixtures in temporary directories, built by the tests themselves. Never the real vault, corpus, state or proposals.
- Your report must contain no posting ids, titles or text.
If any step would need you to read the sealed set, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP8.
b. git status --short . prints nothing, or only this prompt, review/build2_mcp_gate_prompt_2026-12-14.md, as untracked.
c. tests/expected/mcp_gate_cases.md exists. List its case IDs.
d. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
e. python3.13 -B -m unittest discover -s tests: record the count and result (expect 701, OK).

STEP 1. Read, then tell me your plan. Do not edit yet.
Read tools/mcp_server.py, tools/mcp_client.py, tools/gate.py, tools/approve.py, tests/test_mcp.py, the F4 and F5 tests in tests/test_gate_cases.py, FINAL_CONTRACT.md sections 2 and 6, and APPROVAL.md sections 3 and 4. Then tell me in plain language:
- how tools/approve.py check decides each answer today, and exactly what it writes;
- how check_approval and list_proposals will reach the same answers without writing anything, using the five status words exactly: approved, refused, deferred, pending, not_found;
- what request_shortlist writes: the folder (requests/), the file-name pattern, the format, the four fields (the proposal's name, its fingerprint when Claude asked, Claude's stated reason, the time), and how create-only is enforced;
- how the 100-call session limit is counted and what the refusal says;
- how the server's writes are confined to transcripts/ (existing, M8) and requests/ (new), and how imports stay within tools.gate's read-only functions, never tools.approve or tools.propose, not even indirectly;
- which existing tests you must change, and exactly how. Only these may change: F4 (its import rule and its pinned hash), F5 (the tool list), and assertions in tests/test_mcp.py about the server name or the tool list;
- whether tools/gate.py needs any change. If yes, it must stay free of file writes, and you ask me first;
- which expected case maps to which new test.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. tools/mcp_server.py:
   - Server name "worthloop".
   - Exactly four tools: score_posting (behavior unchanged, including its refusal of sealed postings), check_approval, list_proposals, request_shortlist. No approve, refuse, defer or withdraw tool.
   - A 100-call limit per session; call 101 gets a fixed refusal naming the limit.
   - It writes only its session transcript (create-only, as today) and request files under requests/ (create-only, refusing rather than overwriting).
   - A proposal that carries a sealed id is withheld from list_proposals and check_approval, and refused by request_shortlist, without printing the id.
   - A request naming a proposal that does not exist is refused and writes no file.
2. Tests: a new file, tests/test_mcp_gate.py, with one test per case M1 to M10, named after the case ID, on constructed fixtures. Update F4's pinned hash to the new server's hash, with a comment giving the reason and this build's date. Change only the existing assertions listed in Step 1, and list each one, before and after, in your report.
3. Update docstrings for the changed files. Do not edit any .md file.

STEP 3. Verify and report. No staging, no commit.
- Run python3.13 -B -m unittest discover -s tests and give me the last 3 lines.
- On the real repo, using tools/mcp_client.py or a short script you show me: start the server, call tools/list, call check_approval on the name proposal-does-not-exist.md, and call request_shortlist on the same name. Give me the exact responses. Then show that no file was created under requests/.
- Run git status --short . and give me its output.
- Write your report to review/build2_mcp_gate_report_2026-12-14.md: what you changed and why, file by file; a table mapping each case ID to its test name; every existing assertion you changed, before and after; the test count before and after; anything my contract or expected cases did not cover; and what you did not check. No ids, titles or posting text anywhere.
Do not stage or commit. I run the tests myself and commit.