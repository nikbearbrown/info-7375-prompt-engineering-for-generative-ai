You are working in my course repo, in this folder only:
/Users/prasadshinde/Documents/Code/info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
Run every command from that folder. Use python3.13 -B. Standard library only.

This is Build 4 of my final project: packets, the handoff to outbox/, a changed field blocking handoff, packets/ and outbox/ on the agent's never-write list, and the Python 3.11 fix. My contract (FINAL_CONTRACT.md section 3), my decisions (DECISIONS.md D7 and D8), my GATE.md amendment (v0.9, section 5) and my expected outcomes (tests/expected/packet_cases.md, cases K1 to K10) were written and committed before this build. Implement what they say. Where they are silent, ask me before choosing.

You build and test on constructed fixtures. You do NOT run propose.py, the packet command, approve.py or the handoff on real data. I run every real step myself after this build. You do NOT write my real claims file: D8 says I write packet claims by hand.

THE SEAL AND THE EVALUATION. Read this first.
- vault/final_heldout_ids.tsv, the two JS3 set files and the corpus postings they name are sealed. Never open, print, cat, head, grep, sort or count their contents, and never print an id, title or text of a sealed posting. You may compute hashes.
- Never open eval/judge_replies/, vault/final_labels.tsv or eval/final/. This build does not need them.
- Tests build their own fixtures in temporary directories. Never the real vault, corpus, state, proposals or approvals.tsv.
- Your report contains no sealed ids, titles or posting text.
If any step would need you to read sealed content, stop and tell me.

STEP 0. Checks before any edit. Read-only. Stop and report if any fails.
a. git log -1 --format='%h %s' -- . shows a commit whose subject starts with FINAL-CP25.
b. git status --short . prints nothing, or only this prompt, review/build4_packets_prompt_2026-12-16.md, as untracked.
c. tests/expected/packet_cases.md exists. List its case IDs, and quote in full the K1, K2 and K10 sections.
d. shasum -a 256 -c vault/final_heldout_ids.sha256 prints OK.
e. python3.13 -B -m unittest discover -s tests: record the count and result (expect 729, OK).
f. Report which of python3.11, python3.12 and python3.13 exist on this Mac, with their exact versions.

STEP 1. Read, then tell me your plan. Do not edit yet.
Read FINAL_CONTRACT.md section 3, DECISIONS.md D7 and D8, tests/expected/packet_cases.md, GATE.md section 5 (v0.9), APPROVAL.md sections 1 to 4 (the proposal format, the predicate's rows including the note on the final's packets, and the receipt), tools/gate.py, tools/approve.py, tools/propose.py, agent/policy.py, tools/mcp_server.py (read only; it does not change), tests/test_gate_cases.py, tests/gate_support.py, tools/measure.py, tests/test_measure.py and resume_persona.json. Then tell me in plain language:
- The packet file: its exact format (header lines, the posting block copied unchanged from the proposal, the claims section), how posting text stays JSON-quoted on one line as APPROVAL.md section 1 requires, the file-name pattern, and how create-only is enforced.
- The packet command: its name, its arguments, every refusal in order, what it reads and what it writes.
- The claims file and K2's checks: the format, the bounds on the number of claims, how a value is matched (exactly one entry, or the number for max_years_required, no joined lists), and what happens to an unknown field, an empty value, an empty sentence, a stray tab, or a line with the wrong number of columns. What a refusal prints.
- approve.py with a packet: how it tells a packet from a proposal; the six rows for any approved file, unchanged; the two packet rows (source, claims) in place of labels and state; the constructed acknowledgement; and how, before asking for the typed fingerprint, it shows each claim next to the full value of the field it cites (K3). Confirm approve.py's behavior for proposals is unchanged.
- The handoff command: its name; how it judges the packet's approval read-only, the way the MCP server's check_approval does, never writing approvals.tsv; what it writes in outbox/ (a create-only copy named by fingerprint; append-only receipt lines for a handoff and for a hold); the receipt's columns (the field, its approved and presented values, both fingerprints, the time); the refusal of a second handoff of the same bytes.
- K8: how propose.py p1 rebuilds JS3's proposal in this folder, what it reads (supervised/p1/, the corpus), which observation time it records, and why its packet's approval is refused on expiry.
- The constructed posting, as K1 decides: the file, its format (what propose.py constructed expects), what it contains, how it is labeled constructed, and whether propose.py constructed applies FILTER v2. Show me the posting's fields in the plan; I check it before you write it.
- agent/policy.py: how packets/ and outbox/ join the never-write rule, with no --approve override, and the tests for it.
- The MCP server: unchanged, and F4's pinned hash still valid.
- K10: the cause of test_hand_and_heldout_cannot_be_combined failing on Python 3.11, your fix, and how it will be checked, given step 0f.
- Which existing tests, if any, would need changing. None should; if one does, ask me.
- Which case maps to which new test. Every test checks one example that works and one that must refuse or be caught.
Wait for my reply before editing.

STEP 2. Build, after my go-ahead.
1. The changes as agreed in Step 1. Every new write is create-only, except receipt lines, which are append-only.
2. The constructed posting file as agreed, labeled constructed in its file name and its content.
3. Tests: a new file, tests/test_packets.py, with one test per case K1 to K10, named after the case ID, on constructed fixtures. Every existing test passes unchanged.
4. Update docstrings for changed files. Do not edit any .md file except your report.

STEP 3. Verify and report. No staging, no commit.
- Run python3.13 -B -m unittest discover -s tests and give me the last 3 lines. Run it on every other interpreter step 0f found, and give me the same.
- On the real repo, only commands that must refuse before writing anything: the packet command on a proposal that does not exist, and the handoff on a packet that does not exist. Give me the exact output of each, and show that packets/ and outbox/ were not created.
- Run git status --short . and give me its output.
- Write your report to review/build4_packets_report_2026-12-16.md: what you changed and why, file by file; a table mapping each case to its test; the test count before and after, per interpreter; the exact commands I will run next, in order, with a commit after each: build the constructed proposal, write my claims file (by hand), build the packet, approve it, hand it off, the changed-field demonstration in a throwaway copy with its console output and receipts saved to review/, and the real Stripe packet (K8); anything my contract, decisions or cases did not cover; and what you did not check. No sealed ids, titles or posting text anywhere.
Do not stage or commit. I run the tests myself and commit.