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

The entries below were drafted by Claude Code on 2026-12-18 from the records. Entries marked "fact entry" hold
facts only; the three reflections are Nishant U's words, as marked.

## 2026-12-17 — The redaction broke a test and two hash-pinned scripts (fact entry)
- **Facts:** replacing the Faire address changed the sha256 of 10 files. `tests/test_js5_notes_redaction.py`
  failed, and so did the hash checks in `experiment/hand_labels.py` and `experiment/make_split.py`. Fixed in
  `51db9ed4`: an old → new hash mapping citing [REDACTION.md](REDACTION.md), and a test that checks absence
  with a constructed address. 37 older records still name the old hashes.

## 2026-12-17 — Four of the six new boards returned 404 (fact entry)
- **Facts:** etsy, warbyparker, whatnot (Ashby) and gopuff returned 404. Stitch Fix (10 jobs) and Rent the
  Runway (26) worked, and became held-out group A.

## 2026-12-17 — The 35-kit commit went through when the tool showed it as rejected (fact entry)
- **Facts:** commit `90cbaef2` (capture and 35-kit) landed although the tool output showed a rejection. Claude
  Code reported it in the session. You chose to reuse the capture. See the entry above on the cut to 20.

## 2026-12-17 — answers.csv was saved as Windows-1252 (fact entry)
- **Facts:** `heldout.kit check` failed on byte 0x96 (an en dash). You chose to convert the file to UTF-8. Its
  hash went from `9f3442c7…` to `e638b077…`, and the check then passed with 20 of 20 labelled. Committed as
  `37d9ce5c`.

## 2026-12-18 — Deliberate failures: 7 of 10 as expected (fact entry)
- **Facts:** F6, F8 and F9 were kept, as predicted before the run (no seniority rule; people-manager words
  read only in titles). [DELIBERATE-FAILURES.md](DELIBERATE-FAILURES.md).

## 2026-12-18 — Held-out: 0 of 20 disagreements against my guess of 2
- **Facts:** all 20 labels were "not fit", and 16 of 20 were FILTER F1 rejects, so the set measured only wrong
  keeps. After the run, Claude Code changed the report's wording and added a breakdown by check, re-rendered
  from the saved JSON with no new judging ([EVALUATION-FINAL.md](EVALUATION-FINAL.md)).
- **Reflection:** "My held-out labels were all 'not fit', so the test was weaker than I planned." (Nishant U, 2026-12-18)

## 2026-12-18 — The controlled-failure dry run found a false "changed" (fact entry)
- **Facts:** in a temporary copy, a SIMULATED replay reported Poshmark `cf124dba` as "changed: title", because
  of a trailing space in the stored title. Fixed test-first (`da8b26a1`, `a39506ca`).
  [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md).

## 2026-12-18 — Port 8765 was blocked on my Windows machine (fact entry)
- **Facts:** the review-page command prepared in [CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md)
  used `--port 8765`, which is blocked on my Windows machine. The budget-2 review uses `--port 5050` instead. The README
  now says to pass another port when 8765 is blocked.

## 2026-12-18 — The review page's years row, and the refusal of 6
- **Facts:** on the review page for proposal `41ef3f46`, Nishant U refused 6 of the 8-entry batch at 04:38:56Z:
  "Requires more than 3 years of experience (my rubric: more than 3 years is not fit)" (`35ef599d`). The same 8
  keys were the batch Nishant U approved in JS5 as `d-2026-12-12-02`. The page shows each posting's years
  sentences (`agent5/review_page.py` `essentials`); #4 showed "3+ years", #7 "5+ years"
  ([runs/2026-12-18-audit-checks/output.txt](runs/2026-12-18-audit-checks/output.txt)).
- **Reflection:** "The review page showing years made me refuse 6 jobs I'd approved in JS5." (Nishant U, 2026-12-18)

## 2026-12-18 — The controlled failure: my prediction was wrong
- **Facts:** prediction committed alone before the trigger (`ce9e32eb`): at least one approved job will have
  closed. The live `apply --live` on `d-2026-12-17-01` at 04:46:21Z was approved: both postings live and
  unchanged (`bc15696e`). The refusal was then shown SIMULATED in the snapshot (`0ad02e11`)
  ([CONTROLLED-FAILURE-FINAL.md](CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)).
- **Reflection:** "My prediction was wrong, and the real failure had to be simulated." (Nishant U, 2026-12-18)

## 2026-12-18 — Personal UI details were blurred in the demo recording (fact entry)
- **Facts:** the first take (6:16) was over the 5-minute limit and was not used. The second take (4:05) showed
  personal UI details: the Chrome bookmarks bar and profile picture during the review-page scene (1:28–2:29),
  a VS Code tab tooltip with the local file path (about 2:31–2:32), and the WhatsApp taskbar icon with an unread
  badge (whole video). At Nishant U's request, Claude Code made a copy with ffmpeg that blurs those regions:
  - the bookmarks bar and the profile picture, 1:28–2:30;
  - the whole frame, 2:30.4–2:33.2;
  - the WhatsApp icon, for the whole video.

  Audio and length are unchanged (4:05); nothing was cut. The blurred copy is
  `Upadhyay_Nishant_INFO7375_FinalProject_demo.mp4` (26,246,711 bytes, SHA-256
  `921b45ecaf706127abdb06311b9ecf12e092d726730a84c62a3c25f0320309ba`), kept outside the repo. The unblurred
  original was deleted.

## What I accepted, modified or rejected from Claude in the final project
*Drafted by Claude Code on 2026-12-18 from the records, at Nishant U's request.*

- **Accepted:**
  - Tests-first code for every feature (test and code commit pairs in [README.md](README.md#final-project-commits-in-order)).
  - The live re-check design at apply: a per-job GET for Greenhouse, one list GET for Ashby, run only after the
    gate passes (`agent5/recheck.py`; CONTRACT-FINAL item 1 is Nishant U's expectation, the design is Claude Code's).
  - Reusing the one capture instead of fetching again: the option Claude Code recommended ("Reuse capture
    (Recommended)"), chosen by Nishant U on 2026-12-17; it kept the 35-posting kit in history, marked superseded.
  - Converting `answers.csv` to UTF-8 ("Convert to UTF-8 (Recommended)"), chosen by Nishant U.
  - The SIMULATED replay fallback and the snapshot step, used for the controlled failure; `--nothing-gone`.
  - Labelling replayed applies SIMULATED (A5), one of the two options Nishant U allowed ("labeled … or refused").
- **Modified:**
  - The A2 relabelling: Claude Code applied RUBRIC.md's rules and left two no-years rows open; Nishant U
    labelled them "fit" and confirmed the rest.
  - The controlled-failure batch: prepared for 8 entries; Nishant U refused 6 on the page and approved 2, then a
    1-posting SIMULATED recovery batch instead of the default 8 the steps offered.
  - The review-page port: the prepared `--port 8765` was blocked; Nishant U used 5050.
  - The shortlist template's wording ("act on himself" → neutral), at Nishant U's request.
- **Rejected:**
  - Final-audit findings A3 and D1 (from a fresh Claude session), judged false positives by Nishant U with the
    evidence in [runs/2026-12-18-audit-checks/](runs/2026-12-18-audit-checks/output.txt).
- **Not in the records** (examples Nishant U gave on 2026-12-18 that the session records do not show):
  - "Claude Code's suggestion to re-capture": Claude Code recommended reusing the capture; re-capture was the
    other option offered, not recommended.
  - "deleting the 35-kit commit": no record shows Claude Code suggesting it; the recommended option kept the kit.
  - "the held-out size from 35 to 20": both sizes were Nishant U's own decisions (35 on 2026-12-17, then 20),
    not a Claude suggestion.
