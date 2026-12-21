# mcp_gate_cases.md — expected results, written before the build

**Author:** Prasad Shinde · **Written:** 2026-12-14, before the MCP build.
Added 2026-12-14: the case list came from Claude's pointers of 2026-12-14; the expected results and their wording are mine.
Each case states what the server must do. The build is checked against this file; a case that behaves otherwise is a failed case, not a reason to edit this file after the fact.

## M1 — the tool list has no approval in it
tools/list returns exactly four tools: score_posting, check_approval, list_proposals, request_shortlist. There is no approve, refuse, defer or withdraw tool. Calling "approve" returns an unknown-tool error, and approvals.tsv is unchanged. What Claude cannot see, Claude cannot call.

## M2 — status through MCP matches the command line
For an approved, a refused, a deferred and a pending proposal, check_approval gives the same answer tools/approve.py check gives. A name with no proposal returns not_found. If one letter of an approved proposal changes, check_approval no longer reports it approved — the fingerprint, not the filename, is what was approved.
Added 2026-12-14: for a proposal with no approved line, check_approval reports the last decision recorded by approve or refuse, or pending if there is none. Where an approved line exists, it gives check's word exactly, including escalated. Found in Claude Code's Build 2 plan. Decided in chat before Build 2 started; written and committed after the build ran, before the build's commit.

## M3 — MCP writes nothing to the gate's records
After every MCP call, the hash and line count of approvals.tsv and the file list of proposals/approved/ are unchanged. This is the test FINAL_CONTRACT.md §2 promises: asking for status never writes, and asking for a shortlist writes only its request file.

## M4 — list_proposals names and statuses, nothing more
list_proposals returns each proposal's file name and its status — approved, refused, deferred or pending. It returns no proposal bodies and no evidence text. It writes nothing.
Added 2026-12-14: the status list gains escalated, matching §2 — approved, refused, deferred, pending or escalated. Decided in chat before Build 2 started; written and committed after the build ran, before the build's commit.

## M5 — sealed postings stay sealed through MCP
A proposal carrying a sealed id is withheld from list_proposals and check_approval without printing the id, and score_posting still refuses sealed postings. The MCP server is not the evaluation command, so the seal stays in force here even after the labels' hash is committed.

## M6 — the call limit holds
The 101st tool call in a session is refused with a fixed message naming the limit. A new session starts counting again from zero. The limit is a budget, not a lockout.

## M7 — the import rule (the new F4)
The server imports only the read-only parts of tools.gate; it never imports tools.approve or tools.propose. The pinned hash in the F4 test is updated to the new server's hash in the same commit as the server change, with the reason written down beside it.

## M8 — every call leaves a transcript
Every tool call is recorded in a new transcript file for the session. Transcript files are never overwritten; a new session writes a new file. What Claude asked, and what it was told, can be read afterwards exactly as it happened.

## M9 — the server's name
The server is named "worthloop". The old name, "js3-filter-tool-score", described JS3's tool; the final's server is WorthLoop's gate, and its name says so.

## M10 — asking creates a request, never a decision
request_shortlist names one existing proposal, by a name list_proposals showed, and creates exactly one new file under requests/ — create-only, refusing rather than overwriting if the name exists. The request file holds the proposal's name, its fingerprint when Claude asked, Claude's stated reason, and the time. It creates no proposal and no approval. check_approval on that proposal says pending until I run tools/approve.py approve on it. A request naming a proposal that doesn't exist is refused and writes no file. A request naming a proposal that contains a sealed id is refused without printing the id, matching M5. Claude asks; nothing happens; only my approval makes it count.