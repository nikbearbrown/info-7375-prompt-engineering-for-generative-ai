# FRICTIONAL.md

Added 2026-12-13: setup facts and findings from Claude's notes of 2026-12-12. Relabelled to the course template 2026-12-13, content unchanged.

**Date and what I was working on:** 2026-12-11 (retrospective, written 2026-12-12) — the final project's baseline: Claude Code's orientation report against the brief's rubric, installing Frictional, and the first audit on JS5's folder.

**I tried / expected:** read Claude Code's orientation report against the brief's rubric; installed Frictional; ran the first audit on JS5's folder as the final's baseline. I expected format complaints; I didn't expect 0 entries recognized — JS5's FRICTIONAL.md existed and read fine to a human.

**What happened:** Frictional cloned to ~/frictional at commit ad1df6f1, run with Python 3.13.17. Report created 2026-12-12T01:42:22Z (Dec 11, 20:42 local), saved in ~/frictional-reports/js5-baseline-2026-12-11. Audited HEAD 90e350c4; the JS5 folder's last commit is c292bad. Check: `find -newer` and `git status` printed nothing, so the audit didn't change the folder. Findings: the one top-priority (P1) item — FRICTIONAL.md had 0 entries recognized: no dates, no template labels, and "2694bf72" in parentheses wasn't read as a commit. P2 items: no LICENSE file, no Install section in the README; of the README headings only "usage" was recognized. PREDICTIONS.md, VERIFICATION.md and CONTRIBUTIONS.md: no evidence. The container checks didn't run — no Docker or Podman. Follow-up: it scanned 374 files on disk against 367 tracked, so it reads ignored files too (tests/.DS_Store, a 5.9 MB saved board file). No prediction was on record before the run.

**What I did next:** I ran every command. I objected to Claude's "guesses about JS5" framing, since the work is the final and JS5 is submitted; Claude explained the run as the final's baseline, and I ran it.

**What Claude or another person contributed:** proposed the commands; read the report, the course pages and the tool's skills.

**What I understand now / still do not understand:** the tool reads structure, not prose — dates and template labels are the entry, everything else is invisible. Still open: whether PREDICTIONS/VERIFICATION/CONTRIBUTIONS earn their keep or just satisfy the tool.

**Evidence and next step:** ~/frictional-reports/js5-baseline-2026-12-11; Frictional commit ad1df6f1.

**Date and what I was working on:** 2026-12-12 — creating final-project from JS5's commit, checking the copy, cutting the JS4/JS5 records.

**I tried / expected:** create final-project from JS5's commit, check the copy, cut the JS4/JS5 records. I expected the count to stay 367 after the tests.

**What happened:** The copy, made from c292bad with `git archive`, had 367 files. Tests: 693 OK in 3.703 s. The count after the tests was 378 — 11 cache files (.pyc) in agent/__pycache__ and tools/__pycache__, all ignored by .gitignore line 1. The likely cause, that child processes don't inherit -B, isn't confirmed; the re-check couldn't test it because valid cache files already existed. FINAL-CP1: the staged tree 8afe833c equals c292bad's JS5 tree. Commit 13e0645a at 18:46. Claude's experiments, in a Linux scratch copy: Python 3.13.18 and 3.12.16, 693 OK. Python 3.11.18: one test failed (test_hand_and_heldout_cannot_be_combined), so the README's "3.11 or later" was false. Only GATE.md is needed by a test (H18). The combined cut left 137 files, with 693 OK. FINAL-CP2: commit 161a2f59 at 19:35, 230 files removed, 693 OK.

**What I did next:** I ran each step and checked the output. 378 looked like the copy had gone wrong until the 11 .pyc files explained it.

**What Claude or another person contributed:** proposed copying from the commit, the experiments, the cut list and keeping state version 4. Claude traced the 378 count, read-only, to the 11 cache files.

**What I understand now / still do not understand:** about -B: it may not reach child processes, so "no cache files" is a claim I can't yet make. Unresolved: the cache cause, untested because valid cache already existed.

**Evidence and next step:** FINAL-CP1 commit 13e0645a; FINAL-CP2 commit 161a2f59; 693 tests OK.

**Date and what I was working on:** 2026-12-13 — reviewing CP3, closing the gaps before labeling, Build 1, and labeling the 20 sealed postings.

**I tried / expected:** review FINAL-CP3 in the morning; then the labeling build; then blind labels. I expected 20 quick calls; each one needed the three parts checked in order, and rushing was the main risk.

**What happened:** The review found missing attribution, two claims ahead of the commit, and three gaps to close before labeling. I fixed them in FINAL-CP4, 2949c628, at 14:20: the SEAL.md amendment; judge prompt v1 (JS1's revision, hash 45c7d524…, matching the source file); the sealed file's hash, 62174255…; label_final_cases.md; the saved Build 1 prompt. Claude Code's Build 1: I accepted its plan with its nine defaults, plus three changes of my own — one fixed refusal line; the two rules it can't enforce listed in its report; list kept. Tests went from 693 to 701, verify printed ok. It broke its own code 7 ways in a scratch copy, and each break was caught by a new test. Independent check: 701 OK on Python 3.13 and 3.12; on 3.11, 700 pass plus the one known failure; 0 of the 20 sealed ids appear in the changed files. FINAL-CP5, a2ab358f, at 14:46, after my own test run. Labeling: 20 postings labeled in ~/final-vault, check printed ok, file made read-only. Hash eac8039b…, FINAL-CP6 eaf35ae8, at 19:26.

**What I did next:** I told Claude it was rushing, and that I didn't know how to do step B; we slowed down to small steps. I chose VS Code over nano; we disabled its extensions so no AI tool would see the labels, and made the Tab characters visible and real.

**What Claude or another person contributed:** the review, the Build 1 prompt, the lists of facts, the labeling walkthrough, the VS Code precautions, and the independent checks. Mine: every decision, the amendments, the labels.

**What I understand now / still do not understand:** Blindness is mostly precautions around the tool, not in it — extensions off, tabs visible, read-only file. Still open: the judge chats and what they do to prediction #2.

**Evidence and next step:** FINAL-CP4 2949c628; FINAL-CP5 a2ab358f; FINAL-CP6 eaf35ae8; labels' hash eac8039b…. Next: the evaluation build.

**Date and what I was working on:** 2026-12-14 — the MCP gate tools (Build 2) and the two-live-writer demo.

**I tried / expected:** decide whether Claude gets an "ask" tool through MCP, write the expected cases before the build, then run two real agent runs at the same time against state version 4. I expected at least one run to misbehave; both behaved exactly as the code said they would.

**What happened:** The contract's three MCP tools only read. I added a fourth, request_shortlist: it writes exactly one new create-only request file under requests/ and nothing else, carries no authority, and takes effect only if I act through tools/approve.py on the command line (FINAL_CONTRACT.md §2 amendment). Expected cases M1–M10 written before the build (tests/expected/mcp_gate_cases.md). One slip: the escalated status word was decided in chat before Build 2 started but written after it ran — committed as FINAL-CP8b b7900b55 with the timing stated honestly, one minute before FINAL-CP9 49b745f9, 711 tests passing. The two-writer demo then ran as predicted (80% confidence, committed before anything ran): Run 1 read version 4, saved version 5, exit 0, proposal-v5.md empty, 214 notes entries; Run 2 read version 4, rejected as stale, exit 3, no proposal, no notes, rejected state in evidence/. Prediction held on every point. Prediction #3 missed: the saved run found 97 new postings, kept 0, outside the strict 80–90 — judged "no" by the rule written before the run. A note explaining the 8-day gap was drafted before the run but never made it into the file, so it stays out; the miss stands clean.

**What I did next:** renamed the console files from A/B to writer 1/2, since A and B are JS4's notes watchers inside every run, not these two runs.

**What Claude or another person contributed:** the ask-tool argument, the M1–M10 pointers, the prediction drafts, and the interval arithmetic that arrived too late to use. Mine: every decision, the amendments, the runs.

**What I understand now / still do not understand:** A prediction record is only as honest as its commit order: decided, written, committed, then run — CP8b is what it looks like when one step slips and gets labelled instead of hidden. Still open: packet/outbox, Python 3.11, and whether the evaluation shows anything.

**Evidence and next step:** FINAL-CP8b b7900b55; FINAL-CP9 49b745f9; 711 tests; evidence/state_rejected_2026-12-14T184000Z.json; review/two_writers_1_2026-12-14.txt and review/two_writers_2_2026-12-14.txt. Next: packet and outbox, the Python 3.11 fix, README stranger path.

**Date and what I was working on:** 2026-12-15, the judge chats for the sealed-set evaluation.
**I tried / expected:** 17 fresh incognito chats with judge prompt v2; expected 1 to 4 first replies to fail the checker.
**What happened:** 17 of 17 failed, 2–3 problems each.
**What I did next:** stopped before retrying any position, ran shape-only checks under a SEAL clarification, and decided D6: fix the checker to match the frozen prompt, re-check once.
**What Claude or another person contributed:** Claude.ai's v2 draft dropped v1's one-value-per-line sentence, which caused the failures; Claude also wrote the shape-check scripts and the D6 options.
**What I understand now / still do not understand:** v2 carried over v1's format block but not the rules paragraph below it: of v1's four rules it kept one and dropped three, and the only dropped rule the checker enforces — one value per line, never a whole list — is what failed all 17 replies. v2 was drafted from FILTER.md §2 and §5 on purpose (D5), so lessons that lived only in v1's wording were left behind. The plan was one chat first, then a check; running all 17 first meant the shared cause showed up 17 times instead of once. Still open: what else v2 dropped that shape checks cannot see, because the other dropped rules affect evidence quality, not checker passage.
**Evidence and next step:** review/ shape-check outputs, DECISIONS.md D6; next, the checker build, then the one-time re-check.
Added 2026-12-15 after the reveal: the one worth label (position 14) was my slip — minimum requirements 8+ years, evidence cited only title and location. Two arms built separately both rejecting it for the same quoted reason is what sent me back to re-read it. My label check never asked for evidence per part, so a worth label with no years evidence passed; that is a concrete change for the transfer reflection, not a fix now.

**Date and what I was working on:** 2026-12-16 — Build 4, packets and handoff (K1–K10), and the three packet runs.
**I tried / expected:** decide D7 (both postings) and D8 (I write the claims), write K1–K10 before the build, then run the main constructed packet, the changed-field hold, and the real Stripe packet (K8).
**What happened:** Build 4 landed at 743 tests on Python 3.11.16, 3.12.16, 3.13.17 and 3.16. All three runs matched their predictions: approval counted and handoff wrote the outbox copy byte-identical (cmp); the changed field was held with both values and fingerprints in the receipt; the Stripe approval was refused on expiry alone and its handoff held for "record". A terminal display made a receipt look broken; awk showed the file was fine.
**What I did next:** restored supervised/p1/shortlist.tsv and justifications.tsv byte for byte from JS5's commit, since CP2 had cut them and K8 needed them; installed Python 3.12 so K10 could be checked as written; ran every check myself and pasted outputs, since Claude could not reach my Mac.
**What Claude or another person contributed:** the D7/D8 options and leans, the K1–K10 pointers, and the finding that packets drop the labels check, which came from Claude's K4 lean. Claude Code built Build 4 and found the 3.11 argparse cause. Mine: every decision, the claims, the runs.
**What I understand now / still do not understand:** check the file, not the screen — the receipt was fine and the terminal display was the artifact. Still open: the controlled failure, the stranger run record, and the packet wording issues carried to Thursday.
**Evidence and next step:** FINAL-CP24–CP27 and the run commits; review/build4_packets_report_2026-12-16.md. Next: controlled failure, packet documents, stranger run.
Added 2026-12-16, afternoon: the prefers/requires pair. I expected the rules to reject both on C4 and the judge to split them. The first row-31 reply was lost to a clipboard slip: copying the save command replaced the reply on the clipboard, save stored the command's own text, and the chat was already closed. D9: I committed the slip as recorded rather than deleting it, and spent the one E7 retry. The guard that made the retry safe was pre-typing the save command with --retry before copying the reply, then pressing Enter only. The two prompts differed by one character, confirming the matched pair. I checked the judge's reasons, not only its verdicts: it read the Preferred/Required heading on both postings.
Added 2026-12-16, evening: the controlled failure. A planted claim citing max_years_required with its exact value but misreading it as Alex's experience built without refusal, was caught at approval beside the field's full value, refused with my reason, held at handoff, and recovered with a one-line correction approved and handed off byte-identical. Two usability findings, each with a real mistake behind it: the approval prompt asks for "the proposal's full fingerprint" even for a packet, so I typed the source proposal's; the refusal prompts were written for shortlists, so I put my reason where a board and id belonged. What I understand now: code can check that a citation exists and matches, but not what a sentence means — that judgment is the reader's, by design.

### 2026-12-17 — Deferral, escalation, verification and README

**Date and what I was working on:** 2026-12-17 — the deferral
and escalation scenes, Build 6 and the final README.

**I tried / expected:** I expected a blank pay reading to defer
packet 5, a completed reading to allow its approval, and an email
address in packet 6 to trigger escalation. I also wanted one
verification command that could check the project without changing
its files.

**What happened:** Packet 5 was deferred when I left its pay
reading blank, approved after I typed my reading, and handed off.
Packet 6 was escalated because its pay quote contained an email
address.

I also discovered that my first CP58 commit message contained the
unreplaced CLOCK_VALUE placeholder. I used a soft reset of the
two local, unpushed commits and recommitted them with the correct
clock and packet fingerprints. The underlying files were unchanged.

Build 6 added the offline verifier and corrected the misleading
packet approval prompts. The test count increased from 749 to
760. My local verification run passed all 12 checks and confirmed
that the project tree was unchanged.

**What I did next:** I reviewed the README and the summaries of
all nine inherited documents, corrected their attribution and
line-number references, and committed the documentation in
FINAL-CP66.

**What Claude or another person contributed:** Claude Code
implemented Build 6 and drafted the README and nine summaries.
AI-assisted reviews helped identify factual and documentation
issues. I checked the summaries, made the decisions and ran the
verification myself.

**What I understand now / still do not understand:** An escalation
does not mean that a packet can be approved once someone answers
the question. Under my contract, the escalation ends with a
recorded refusal. I also understand why accurate commit messages
matter: a placeholder can break traceability even when the code
and data are correct. Still unresolved at the end of this day:
the peer's response and whether someone else could run the
standalone project.

**Evidence and next step:** FINAL-CP57 to FINAL-CP66;
review/build6_verify_report_2026-12-17.md;
review/readme_report_2026-12-17.md. Next: independent stranger run.


### 2026-12-18 — Stranger run and second Frictional audit

**Date and what I was working on:** 2026-12-18 — the peer's
independent run, blind claim check, escalation response and
comparison of the two Frictional audits.

**I tried / expected:** I gave Manan Gandhi the committed CP66 ZIP
after committing my predictions. I expected the clone instructions
to cause some confusion, the verifier to pass ten checks and skip
two, and Manan to identify the false experience claim.

**What happened:** Manan completed the run without getting
confused or requiring my assistance. He ran the project on Debian
GNU/Linux 13.3 using Python 3.13.5. Verification passed ten checks,
skipped two and exited 0. The unittest suite reported 760 tests,
OK (skipped=1).

He correctly identified the unfair claim in packet 3 and found
no unfair claims in packet 1. His answer to the escalation question
was recorded as my refusal reason, and the subsequent handoff
was held.

The second Frictional audit recognized all six dated log entries,
compared with zero in the baseline. It recognized all seven README
headings. However, it reported thirteen missing prediction results.

**What I did next:** I checked the prediction headings and found
that only the test-count prediction genuinely lacked an After
entry. The tool did not reliably pair the other results with their
original predictions. I preserved both audit reports and recorded
my responses in FRICTIONAL-RESPONSES.md.

**What Claude or another person contributed:** Manan independently
ran the project, reviewed the packets and answered the escalation
question. AI-assisted checks helped compare the audit reports and
identify the prediction-parser limitation. I reviewed the evidence,
recorded the outcomes and made the rulings.

**What I understand now / still do not understand:** A successful
stranger run provides stronger usability evidence than the presence
of an Install heading alone. The Frictional finding also showed
that a reviewer can be wrong because of how it reads the evidence,
not because the evidence is absent. I still cannot establish
universal portability or how frequently humans will detect unfair
claims from one reviewer and one additional environment.

**Evidence and next step:** FINAL-CP67 to FINAL-CP70;
STRANGER-RUN.md; review/frictional_baseline_2026-12-11.md;
review/frictional_run2_2026-12-18.md; FRICTIONAL-RESPONSES.md.
Next: complete the packet documents and final verification.

### 2026-12-19 — Completing the submission documentation

**Date and what I was working on:** 2026-12-19 —
completing the supporting documentation, sign-off
and final README updates.

**I tried / expected:** I wanted the final
documentation to explain what was actually
demonstrated, rather than simply satisfy the
submission checklist.

**What happened:** The document critique found
that the README still described completed
documents as missing and incorrectly stated
that the agent runs on a schedule. It also
identified an overly broad approval-record
condition and a missing claim-audit measurement.

The README and gate description were corrected.
The missing measurement was retained as a
limitation in the audit note.

**What I did next:** I accepted the audit findings,
recorded the outcomes of the three document-audit
predictions and retained my NARROW decision.
I completed the supporting documentation and
committed it in FINAL-CP74.

**What Claude or another person contributed:**
AI-assisted drafting and review helped consolidate
the existing evidence, identify inconsistencies
and prepare the documentation. I reviewed the
content and retained responsibility for the
rulings and release decision.

**What I understand now / still do not understand:**
A document can have working links and still make
an unsupported claim. Verification must examine
what the evidence establishes, not merely whether
the evidence exists.

**Evidence and next step:** FINAL-CP72 to FINAL-CP74;
packet/audit-note.md; SIGN-OFF.md; VERIFICATION.md.
Next: final link review, demo recording and
submission verification.

## Unresolved at submission

- The held-out evaluation cannot establish reliable
  fit detection because no suitable postings
  remained after the label recheck.
- Mechanical field validation cannot ensure that
  a claim fairly represents its source.
- The aggregate count of struck claims promised
  in the premortem was not produced.
- The standalone ZIP excludes the sibling corpus,
  so two verification checks cannot run.
- The standalone folder has no separate LICENSE.
- Container verification and a live Claude-client
  MCP session were not performed.
- The original cause of the cache files observed
  on December 12 was not independently established,
  although the later verifier demonstrated
  unchanged project trees.

These limitations are why I decided to narrow
WorthLoop's scope rather than present it as a
production-ready application agent.