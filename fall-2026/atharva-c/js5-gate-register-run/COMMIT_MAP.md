# COMMIT_MAP

The JS5 work was built in a local repository and copied onto this branch on 2026-12-11 with `git cherry-pick -x`, the same way as JS4. Cherry-picking gives every commit a new hash but keeps its original author date, message and content; the folder on this branch is identical to the local one (same git tree). The documents in this folder cite the **local** hashes. This table maps each one to its commit on this branch, and every commit message on this branch ends with `(cherry picked from commit <local hash>)`. This file was added after the signature; it changes no signed content.

| Local hash (cited in docs) | This branch | Date | Commit |
|---|---|---|---|
| `f223640` | `73f81152` | 2026-12-06 | JS5: start from JS4 (agent/, tests, labels, state v2, notes, saved Nov 23 seed and Nov 30 runs copied unchanged); persona gets work_authorization 'not stated'; owners.json; APPROVAL.md v1.0 written before any gate code |
| `3ef9edf` | `dedc4be1` | 2026-12-06 | JS5: gate tests (31) and the should-skip evaluation set (85 rows: 79 from my JS3 reject labels, 5 real Nov 30 404s, 1 synthetic injection), committed before agent/gate.py, fingerprint.py, screen.py, propose.py exist (tests fail on import) |
| `d44f6b1` | `9abfd6b5` | 2026-12-06 | JS5: gate code (fingerprint, screen, propose, gate, recheck, approve, evalset); 31/31 gate tests pass; 6 more tests written after the code (test_js5.py); run.py refuses to start with PAUSE; policy: approved/ writable, approvals/ not; evalset: JS4 pipeline skips 79/85, with gate 82/85 |
| `9db43ff` | `60f74d47` | 2026-12-06 | JS5: seeded gate demo (one planted pay edit on affirm:8016866003 -> REFUSED, names the posting; batch 1 yes on batch 2 -> REFUSED); CONTROLLED_FAILURE.md prediction committed before the trigger and before today's live run |
| `f7e8c9c` | `492cd1a9` | 2026-12-06 | JS5: Day 3 LIVE run run-20261207-045410Z (422 postings, 55 new, 1 relisted, 33 not listed, 20 liveness GETs: 16 live, 4 gone; verify WITHHELD 2/151: relisted affirm:8012584003, a Nov 30 404, is back and verify v1.3 cannot recount relisted); proposal 18 items in 3 batches, 2 held ESCALATED; control recheck 8/8 live unchanged; gate REFUSED P8. Controlled failure triggered: Nov 30 list + simulated old yes -> REFUSED P3 only (all 14 live and unchanged: content prediction wrong); old yes on today's batch 1 -> REFUSED P2 P3 P4 P5 (names affirm:8207833003). gate v1.1: recheck rows after expiry still count as evidence; rechecks merged across files |
| `40d7375` | `dca89f44` | 2026-12-06 | JS5: verify v1.4 tests (relisted recount from every earlier run), committed before the fix; 2 of 3 fail |
| `1b27160` | `935cffa7` | 2026-12-06 | JS5: verify v1.4 recounts new/relisted against every earlier run (run.py passes them; agent.verify --reverify writes reverify-v1.4.json beside the untouched verify.json); Day 3 re-verified 151/151; gate v1.1 P8 uses the re-verification when present -> today's batch 1 now DEFERRED (no approval yet); 102/102 tests |
| `c5d6759` | `76452b5d` | 2026-12-06 | JS5: CONTROLLED_FAILURE results (prediction partly wrong: 14/14 Nov 30 items live and unchanged; caught by P3, and by P2/P4/P5 on today's list; unplanned relisted failure caught by P8 and recovered with verify v1.4); APPROVAL.md results: v1.1 changes, skip rates 96.5%/95.7%, eval set 79->82 of 85, what fooled it |
| `5b4587f` | `eb175e74` | 2026-12-06 | JS5: REGISTER.md (data labels, owners and pause, never-list, people and consent, deferral case) |
| `8305b85` | `c1dbbd6e` | 2026-12-06 | JS5: claim graph tool + final report DRAFT (packet/08-artifact.md) with 19 tagged claims; claimgraph: 18 supported, C15 'every shortlisted job on Dec 7 was live when proposed' UNSUPPORTED (kept in this commit on purpose); test log 102/102 |
| `8bd85f6` | `01a19b84` | 2026-12-06 | JS5: orphan claim C15 removed from the final report and replaced by the supported 14-of-18 claim; claimgraph json_count check; 19/19 supported |
| `5d84984` | `ee5a26c1` | 2026-12-07 | JS5: ten-document packet (packet/) linking JS1-JS4; agent.linkcheck opens every link and checks says-notes (caught its own silent pass on escaped quotes; now fails unparsed notes); 5 packet-tool tests (after code) |
| `d77f8b4` | `eaa87132` | 2026-12-07 | JS5: AUDIT_NOTE predicted findings (A-F), committed before the reviewer runs |
| `1ce0245` | `13bd7241` | 2026-12-07 | JS5: README, SIGNOFF draft (unsigned, with my to-do), SOURCES, FRICTIONAL session record |
| `ea05848` | `032f8601` | 2026-12-07 | JS5: Claude reviewer report, verbatim, with its prompt (review/) |
| `3d3ae25` | `0991e016` | 2026-12-07 | JS5: test for reviewer finding 1 (edited item details in proposal.json must be refused), committed before the fix; fails |
| `cd90006` | `12da0c36` | 2026-12-07 | JS5: gate v1.2 after review: stored items must equal the raw rebuild (finding 1), approve shows rebuilt items, approved/ gets rebuilt items, decisions record gate_version; pause stops propose/recheck (finding 5); --created-at labels the proposal, backdated proposal labeled (finding 3); REGISTER/CONTROLLED_FAILURE/APPROVAL corrections (findings 2, 6, 7); claims C2/C12 strengthened, C18 108 tests (findings 8, 9); AUDIT_NOTE findings table and Gap Account; 108/108 tests |
| `76aff54` | `8913036f` | 2026-12-07 | JS5: my real approval of Dec 7 batch 1 (agent.approve 05:56:59 UTC, 8/8 reviewed) and the gate's APPROVED (05:57:41 UTC, v1.2) -> approved/480573eeaf24...json; docs, claim C19 and packet updated; 108/108 tests, 19/19 claims, 86/86 links |
| `b055fc0` | `0733ebb7` | 2026-12-07 | JS5: my ruling on verify v1.4 (1b27160): accepted with reservation (P8 trusts reverify-v1.4.json by filename, no provenance/run-hash check) |
| `2e0e969` | `d9d1db9f` | 2026-12-07 | JS5: batch 1 review took about 25 minutes (estimated); nothing on the pages differed from the agent's items |
| `5868d74` | `011cdd9f` | 2026-12-11 | JS5: slot for my own finding-4 prediction (empty, to be written and committed before the trigger); synthetic US-citizen persona; trigger commands (simulated clock/approval, no network) |
| `ff018a1` | `00339a25` | 2026-12-11 | JS5: my own finding-4 prediction, before the trigger |
| `bf37643` | `fb4de3f3` | 2026-12-11 | JS5: finding-4 trigger run by me (2026-12-11): run A ESCALATED (P10), run B DEFERRED with P10 gone, same batch 64f159de9d54 and approval, only --persona differs; outputs verbatim; Claude's created-at setup error noted; my reading still to write |
| `cda0fac` | `dcae65f6` | 2026-12-11 | JS5: finding-4 record: steps 2-4 were run twice with identical results (4 gate lines, 2 identical simulated approvals) |
| `057805e` | `ef72477a` | 2026-12-11 | JS5: finding-4 reading in my words (2026-12-11) |
| `d859614` | `eb0293fb` | 2026-12-11 | JS5: finding-4 reading revised, recovery decision (stated limit, not fixed) and 2026-12-11 FRICTIONAL entry, all in my words |
| `cea3231` | `fd64b85b` | 2026-12-11 | JS5: rulings on the nine review findings (all genuine); wording drafted by Gemini, disclosed in AUDIT_NOTE and SOURCES |
| `ce7992d` | `907fc00d` | 2026-12-11 | JS5: my decision (narrow) and transfer reflection, in my words; Not-ship point updated with the ~25 min batch-1 review |
| `051915d` | `d8bac4c7` | 2026-12-11 | JS5: my own re-run of tests, claimgraph and linkcheck (2026-12-11) recorded in SIGNOFF |
| `ae7ac6e` | `66466667` | 2026-12-11 | JS5: tick finished to-dos in SIGNOFF |
| `14f2a65` | `1e8104e4` | 2026-12-11 | JS5: REGISTER section 5, why the citizenship decision stays mine, in my words |
| `ee89f73` | `31b7b1fb` | 2026-12-11 | JS5: SOURCES 'Me' column in my words |
| `a94b5f9` | `9092ea82` | 2026-12-11 | JS5: align the Gemini disclosure: my draft rulings, phrasing cleaned up by Gemini |
| `3edd66a` | `8ee19413` | 2026-12-11 | JS5: bring README What-ran and FRICTIONAL Still-open up to date; premortem row for finding 4; label the Dec 6 prediction and the Gap Account as Claude-drafted |
| `de7b5c0` | `0799de19` | 2026-12-11 | JS5: my confirmation of audit predictions A-F (2026-12-11) |
| `4f51bf2` | `d745ac36` | 2026-12-11 | JS5: signed (Atharva, 2026-12-11) |
