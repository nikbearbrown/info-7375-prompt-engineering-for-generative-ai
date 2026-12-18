# FRICTIONAL — Job-Search Agent 5 and the Final Project (nishant-u)

JS4's log is in commit `fb983140` (this folder's first JS5 commit) and on branch
`nishant-u-js4`.

An honest log of what went wrong, what I checked, and what I accepted, changed or rejected.

## 2026-12-12 — E1 couldn't show which check skipped it
Before the evaluation run, Claude pointed out that E1 (faire:8754821002, the dead posting) is already
rejected by FILTER v2. If E1 got skipped, the run couldn't show whether the filter or the dead-posting
check did it. E2 is the entry that actually tests liveness.
- **What I did:** I left E1 in the locked table, because changing it after locking would have been editing
  the test to fit.
- **What it led to:** the skip-precedence decision below.
- **In the results:** most skips were over-determined. Only E2 (liveness) and E5 (authorization) were
  skipped by an agent5 check alone ([EVALUATION.md](EVALUATION.md)).

## 2026-12-12 — Skip precedence: record every check, report the first
When several checks apply, the agent records all of them in a fixed order (liveness → authorization →
location → keyword → filter) and reports the first as the primary reason. The test was committed first,
failing (`b34e183f`).
- **What it showed:** E6 was in the set for the "AML" false friend, but its primary reason came out as
  liveness. The keyword check fired, but it has never been the only thing that skipped a real posting.

## 2026-12-12 — Round-robin, before any approval
The first review order was by key only, and it put all 8 shown entries on faire. I amended APPROVAL.md
before any approval (`331b386f`):
- the order is round-robin across faire, instacart and poshmark, then by key;
- an approval covers only the batch I reviewed, not the deferred rest.

## 2026-12-12 — I refused E10 from the first batch
The first review batch (proposal `c89a63d6`) had faire:8623235002 as entry 8. That posting was never
audited, and its own pay claim is contradicted: the agent said "not stated", and its checker found a "$"
amount. I refused it at 15:21:59Z.
- **The record predates `--by`:** my refusal has no `decided_by` field. I didn't rewrite it; the name is
  only in its reason text.
- **What changed afterwards:**
  - refuse, defer, escalate and revoke now record who decided, and only "Nishant U" is accepted;
  - proposals leave out refused keys and say why;
  - `apply` rebuilds with the same refusals.
- **The pay bug itself:** the producer needs "$" on both amounts. It is documented, not fixed.

## 2026-12-12 — The controlled failure, and the two gaps it found
I approved d-01 (8 postings, memory v6), ran the agent live (r7, memory v6 → v8), then ran `apply`. The
gate refused with `fingerprint`, and faire:8610263002 had really left the list: its per-job GET returned
404. My prediction held.
- **The refusal proved little on its own.** Every other entry's `last_seen` had changed too, which I had
  written down before the trigger.
- **Gap 1:** the refusal was printed but not logged. `apply` now logs every outcome (`fefb1c76`). d-01's
  refusal is not backfilled; its record is CONTROLLED-FAILURE.md and my terminal.
- **Gap 2:** `apply` took body hashes from the old run, so all 8 rebuilt entries carried r6 hashes. This is
  documented, not fixed.
- **Recovery:** a new proposal from r7, my review, then d-02, which was approved and applied.

## 2026-12-12 — My P3 prediction was wrong
Before the audit I predicted the reviewer would say "a posting could change between review and approval
without the gate noticing", and I called that a false positive. The reviewer was right (A2). `apply`
rebuilds from local memory, not the boards, so if no run happens in between, a changed posting passes.
The controlled failure caught a change only because I put a live run between approve and apply.

## 2026-12-12 — My reviews leaned on summaries (A1)
APPROVAL.md says one honest review is about 5 minutes per entry, reading the posting. My reviews took
about 5 minutes for all 8 entries and relied partly on Claude's summaries in claude.ai. The only full
description I read was cf124dba's. The claim that I read it is marked UNSUPPORTED in CLAIMS.md (C12a),
because no file records it. That's why my decision is NARROW: I read every posting myself before it
reaches my list.

## 2026-12-12 — The email control
The audit asked whether the Faire contact's address had leaked into notes. Claude's check found it only in
10 verbatim raw files, not in notes or memory. But that was luck: the one posting with the address had
been rejected by the filter, and nothing removed addresses. Notes now store posting text with every
address replaced by "[email removed]" (tests `3afc4417`, code `2544fb32`). REGISTER's amendment lists
where the address still is.

## 2026-12-12 — The revoke and the defer
- **The revoke:** d-01's batch includes a posting that is gone, and restoring memory v6 would have made it
  match again. I revoked it at 16:16:16Z (A6).
- **The defer:** for the 14 entries outside my review budget (including E7 and E9, known false accepts), the
  `defer` command couldn't name them. It recorded only the reviewed batch's keys. `--entries` was added,
  tests first (`f57e0834`, `53e09130`), and I recorded the defer at 16:31:23Z, due 2026-12-19.

## 2026-12-17 — Final project: held-out sample cut from 35 to 20 after the capture (draft by Claude Code for Nishant to edit)
I first fixed the held-out sample at 35 postings (20 / up to 10 / 5; rules in `a0b00937`). The capture ran (5 GETs at
23:46 UTC) and Claude Code built a 35-posting kit (`90cbaef2`). Before I looked at it, I decided 35 was too much
labeling time and cut it to 20 (10 / up to 6 / 4, no top-ups).
- **The problem:** the new sizes came after the capture, so the 20-posting rules can't claim to be "frozen before
  capture". Claude Code had already built and scanned the 35-posting kit.
- **What I did:** I reused the capture instead of fetching again, which would have returned almost the same data and
  left the first capture in history. I recorded the change as a dated amendment in `heldout/RULES.md` (`91ed0a06`).
  It says Claude Code had seen the 35-posting kit, and that the 20 were drawn by rule only: same seed, same pools,
  smaller sizes, with no posting looked at or chosen by hand. The 35-posting kit is marked superseded and won't be
  labeled.
- **Unresolved:** a mechanical draw removes choice, but not the fact that the sizes were set after the data existed.
  The evaluation has to say so.

---

The entries below are **stubs drafted by Claude Code on 2026-12-18**. Each one gives the facts and the records.
What you tried, what you checked, and what you accepted, changed or rejected are yours to write.

## 2026-12-17 — The redaction broke a test and two hash-pinned scripts (stub)
- **Facts:** replacing the Faire address changed the sha256 of 10 files. `tests/test_js5_notes_redaction.py`
  failed, and so did the hash checks in `experiment/hand_labels.py` and `experiment/make_split.py`. Fixed in
  `51db9ed4`: an old → new hash mapping citing [REDACTION.md](REDACTION.md), and a test that checks absence
  with a constructed address. 37 older records still name the old hashes.
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-17 — Four of the six new boards returned 404 (stub)
- **Facts:** etsy, warbyparker, whatnot (Ashby) and gopuff returned 404. Stitch Fix (10 jobs) and Rent the
  Runway (26) worked, and became held-out group A.
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-17 — The 35-kit commit went through when the tool showed it as rejected (stub)
- **Facts:** commit `90cbaef2` (capture and 35-kit) landed although the tool output showed a rejection. Claude
  Code reported it in the session. You chose to reuse the capture. See the entry above on the cut to 20.
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-17 — answers.csv was saved as Windows-1252 (stub)
- **Facts:** `heldout.kit check` failed on byte 0x96 (an en dash). You chose to convert the file to UTF-8. Its
  hash went from `9f3442c7…` to `e638b077…`, and the check then passed with 20 of 20 labelled. Committed as
  `37d9ce5c`.
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-18 — Deliberate failures: 7 of 10 as expected (stub)
- **Facts:** F6, F8 and F9 were kept, as predicted before the run (no seniority rule; people-manager words
  read only in titles). [DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md).
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-18 — Held-out: 0 of 20 disagreements against my guess of 2 (stub)
- **Facts:** all 20 labels were "not fit", and 16 of 20 were FILTER F1 rejects, so the set measured only wrong
  keeps. After the run, Claude Code changed the report's wording and added a breakdown by check, re-rendered
  from the saved JSON with no new judging ([EVALUATION-FINAL.md](EVALUATION-FINAL.md)).
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-18 — The controlled-failure dry run found a false "changed" (stub)
- **Facts:** in a temporary copy, a SIMULATED replay reported Poshmark `cf124dba` as "changed: title", because
  of a trailing space in the stored title. Fixed test-first (`da8b26a1`, `a39506ca`).
  [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md).
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## 2026-12-18 — Port 8765 was blocked on my Windows machine (stub)
- **Facts:** the review-page command prepared in [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md)
  used `--port 8765`, which is blocked on my Windows machine. The budget-2 review uses `--port 5050` instead. The README
  now says to pass another port when 8765 is blocked.
- **Reflection:** **TO BE WRITTEN BY NISHANT**

## What I accepted, modified or rejected from Claude in the final project
**TO BE WRITTEN BY NISHANT**
