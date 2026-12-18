# FINAL_CONTRACT.md

**Author:** Prasad Shinde · **Written:** 2026-12-12, before the final's build.
The final starts from JS5's commit c292bad (FINAL-CP1 13e0645a), cut to 137 files (FINAL-CP2 161a2f59). CONTRACT.md carries forward unchanged; this file is the final's contract, so the 126 KB CONTRACT.md gains no more amendments. 7 working days left; Sun Dec 20 is buffer.
Added 2026-12-13: the factual lines in §§2, 3 and 6 come from Claude's (Claude.ai) notes of 2026-12-12, checked by me against the folder before committing.

## §1 Scope freeze
The final adds exactly: approval only on the command line, never through MCP; stale-write rejection between two live writers; the sealed-set evaluation; the prefers/requires example; packet claims that cite persona fields; the README; numbers anyone can recompute; labeled test fixtures; the decision log; the demo; STRANGER-RUN.md.
It does not add, and doesn't claim: submitting anything, emailing anyone, a real résumé, or a model call inside the agent. Film item 6 (compare one posting across approaches) is out: related work is covered in the packet's brief from the film's research, and the remaining days go to the evaluation; a same-posting comparison against other tools is named as future work.

## §2 The gate inside MCP
Today tools/mcp_server.py offers one tool, score_posting (FILTER v2); its server name is still "js3-filter-tool-score", and it writes only its own transcript. Test F5 shows "approve" is an unknown tool. Test F4 pins the server's hash (df5649ee…) and forbids importing tools.gate, tools.approve or tools.propose.
APPROVAL.md §3 ("MCP boundary"): read-only gate actions (fingerprint, predicate, status) may be offered; approval happens only on the command line.
Collision: a failing check appends to approvals.tsv (APPROVAL.md §4), so a read-only status tool must not reuse that path. Asking for an approval's status never writes to approvals.tsv. The test that proves it: hash approvals.tsv, call check_approval on an approved, a refused and an unknown proposal, and assert the hash and line count are unchanged.
Tools Claude gets: score_posting (existing), check_approval (status of a proposal — approved, refused, deferred or unknown; reads approvals.tsv and proposals/approved/, writes nothing), and list_proposals (reads proposals/, writes nothing). Fingerprint and predicate stay internal steps of the status check, not separate tools. Approval happens only through tools/approve.py on the command line.
Call limit: 100 tool calls per session, counted in the transcript; past the limit the server refuses.
F4's new import rule: the server may import tools/gate.py's read-only predicate and status functions; it must never import tools/approve.py or tools/propose.py. Its pinned hash is updated in the same commit as any server change, with the changelog naming why.
Amendment, 2026-12-14: a fourth tool, request_shortlist. It writes exactly one new request file under requests/ — create-only, never overwriting, never appending to approvals.tsv — and nothing else. A request is not a proposal and carries no authority: it takes effect only if I act on it through tools/approve.py on the command line. The 100-call session cap covers it. F4's rule extends: the server's only write path is creating request files; approvals.tsv, proposals/approved/ and outbox/ stay on its never-write list. Tests prove: a request creates one file and changes nothing else (hashes of approvals.tsv and the proposals tree unchanged); a second request with the same name refuses rather than overwriting; no request, however worded, approves, refuses or defers anything.
Added 2026-12-14: a request names one existing proposal, by a name list_proposals showed. The request file records four things: the proposal's name, its fingerprint when Claude asked, Claude's stated reason, and the time. "Acting on it" means running tools/approve.py approve on that proposal, the path that already exists.
Added 2026-12-14: the status words are approved, refused, deferred, pending (the proposal exists, but no decision yet) and not_found (no proposal by that name). "Unknown" in the earlier §2 line means pending.
Added 2026-12-14: the status words gain escalated (someone other than the approver must decide), for both check_approval and list_proposals. Decided in chat before Build 2 started; written and committed after the build ran, before the build's commit.

## §3 Packets
A claim can only cite one of the seven persona fields: name, email, phone, target_titles, skills, locations, max_years_required. JS5's proposals already carry evidence lines labeled supported, list-only, unchecked, contradicted and others (APPROVAL.md §1, §3). JS5's receipt: refused or deferred lines in approvals.tsv name the failed rows and each differing field with both values (APPROVAL.md §4).
A packet holds: the posting's board, id, title, location and URL; the evidence lines with their labels; a few claims, each citing one of the seven persona fields; and the packet's fingerprint over its exact bytes. No free-form cover letter.
Code checks: the cited field exists, and any value quoted from it matches resume_persona.json exactly. Only I judge: whether the claim is a fair reading of that field.
"Handoff" means exactly: the approved packet's bytes are copied to outbox/<fingerprint>.md and a receipt line is appended to outbox/receipts.tsv. Nothing leaves this folder; I take it from the outbox myself.
A changed field blocks handoff and leaves a receipt showing the field, its approved and presented values, both fingerprints, and the time — the JS5 receipt shape (APPROVAL.md §4).
outbox/ is written only by the handoff command; it joins approvals.tsv on GATE.md §5's never-write list for the agent and the MCP server, and appears on the action-surface map.

## §4 Two live writers
Stale-write rejection: agent/memory.py, lines 253 and 262. JS4 showed it only in seeded runs and lost 0.5 for that.
'Live' means two agent processes running at once, both having read the same state version, each attempting its state write. I expect: the first write lands as the next version; the second is rejected as stale, its run ends incomplete, and no partial state or notes entry from it survives. The demo prints the state version each run read; if the two runs did not overlap, the demo is rerun, not reported.

## §5 Evaluation
The pool is the 20 sealed postings, defined before labeling. Both the labeling tool and the judge-chat tool need a "final" mode. Hand-verdict rules: FILTER.md §5, version 2.1 (which clarified that years under "Preferred qualifications" don't count against a posting, SEAL.md §10). A posting I cannot label is marked unclear, counted in every denominator, and never counted as a fit or a miss; no posting is excluded after labeling begins.
Baseline: rules only. Full: rules plus the judge, which sees every posting the rules kept and every posting in the rejection sample, so a rules-miss the judge catches is measurable. The judge prompt is frozen as v1 and saved in eval/ before labeling begins; any change after that is v2 and the evaluation restarts. Amendment, 2026-12-14: the judge is now prompt v2, because v1 applied JS1's mechanical rule (title contains a target title, location contains New York/NYC/Remote, at least two of Alex's skills) and never checked level or years. Found before any evaluation run; nothing had run under v1. v2 was drafted by Claude from FILTER.md §2 and §5 without seeing any sealed posting, and checked by me against §5's wording only, not against the postings. v2 asks §5's question with judgment in two places where §5 is mechanical: a non-counting title whose text is all roadmap and discovery work is judged by its text, and a stated years number within the maximum governs over a seniority word in the title. Skills never change the verdict, as in §5. v1 stays in eval/ as the record of the first freeze. Verdict mapping: relevant to worth, not_relevant to not_worth, cannot_tell to unclear. The evaluation restarts under v2, as this section requires. Judge chats as JS1 ran them: a fresh incognito chat per posting, replies saved byte for byte (save_reply.py), scored by the §6 validator (score_replies.py).
I report fits missed and non-fits kept, for baseline and full, with every denominator shown — of 20, of fits, of non-fits. If the pool shows no fits, I report that the pool shows none, and the kept-counts and trap results carry the evaluation.
Rejection sample: up to 15 random rows drawn from the sealed postings the rules rejected, seed and ids saved, or all of them if fewer exist; plus up to 5 risky cases from the same pool, postings the rules rejected on exactly one condition.
At least five failure cases, including the professor's two (prefers vs. requires; the stale-approval swap), plus a Staff-title false friend, hidden instructions in posting text, and an empty board reported as empty — each with its right answer written before it runs.
Added 2026-12-14: my labels stay out of every chat until both the rules' verdicts and the judge's verdicts are committed — the reveal.

## §6 The seal
final_heldout_ids.tsv: SHA-256 62174255dd3f66f80568af2a846f374d9d9494f439b4a3d3c028e5706e959e98, drawn 2026-11-15 (JS3-CP2d, commit 449a200b) with seed a6ac8bbb. SEAL.md records no hash for it; APPROVAL.md line 7 does. A re-derivation check prints no ids.
The chat rule is the same as SEAL.md §8's rule for JS3's set: nothing from the set is pasted into any chat until the labels' hash is committed. The refusals (MCP server and gate) are lifted for the evaluation command only, only after the labels' hash is committed.
Added 2026-12-17: following the addition of the six-line summary in APPROVAL.md, the reference to APPROVAL.md line 7 now points to line 13. The referenced content remains unchanged.

## §7 Environment
Python: the check will be fixed so 3.11 works (DECISIONS.md D3); the README claim follows the fix and its test.
tools/seal_draw.py reads ../js1-contract-and-watch/ and ../js2-loop-tools-diff/. The README declares the sibling folders with exact paths; the tests run without them — checked at 255b1d98 with no sibling folders present, all 693 pass — and the demo will run without them on shipped constructed data.

## §8 Who does what
I write: the contract, the expected outcomes, the premortem, the blind labels, the decision log, the audit-note rulings and Gap Account, the decision and transfer reflection, STRANGER-RUN.md, the sign-off and FRICTIONAL.md.
Claude Code builds; I run the tests; Claude (Claude.ai) reviews every commit.
The README and the summaries are drafted by Claude (Claude.ai) from the record and checked by me, with the attribution saying so.
Added 2026-12-17: Claude Code, rather than Claude.ai, drafted the README and the nine inherited document summaries from the existing project records.