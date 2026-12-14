# PREDICTIONS.md: written before the JS5 run

Pavithra Prasad · INFO 7375 · JS5

I wrote these lines before any gate code existed and before the JS5 live run. They are committed on their own, so the commit hash shows they came first. After that commit they are never edited. Anything I learn later goes in FRICTIONAL.md and the audit note.

My answers are in my own words, written on 2026-12-12 at about 13:00 ET. Claude Code wrote the headings, the questions and this paragraph.

## 1. Expected

I expect the shortlist to become smaller after my review. A posting passing the JS4 filter does not necessarily mean it is suitable for Rohan.

## 2. The controlled failure I expect, and the independent check that should catch it

I expect C1 to trust the replayed Pinterest data because the posting appears in the supplied list. However, the independent live check should detect that the job is no longer available and prevent release. Without this check, a valid fingerprint and approval could allow outdated information through.

## 3. If the gate approved something it should not, what I would see

Rohan receives a job recommendation that is no longer actionable, despite passing the approval gate.

## 4. Tests I want the gate to pass

I wrote these in my own words before any gate code. Claude Code will turn each line into a unittest, and each test will name the line it comes from.

1. Changing the salary or location after approval must invalidate my decision.
2. A deferred posting must remain blocked until I review it again.
3. An approval from an unauthorized person must be rejected.
4. If the live check cannot confirm a posting's availability, nothing should be released.
5. Changing the proposal's expiry must not extend an existing approval.

## 5. My attention budget

I will review four postings per sitting, spending approximately three minutes on each. I want enough time to verify the original posting rather than simply trust Claude's assessment.

## 6. Expected for L2, the second live run

Added 2026-12-13, after L1, the drill and the audit, and committed alone before L2 ran.

Expected for L2: I expect the results to be similar to L1, but with fewer or the same number of approvals because I will spend more time checking the actual requirements. I expect to reject roles requiring skills Rohan lacks and expect the new scope check to pass if the proposal remains unchanged.

## Note added after both runs

Added 2026-12-13 by Claude Code; the lines above are unchanged. The paragraph at the top says these lines were written before any gate code existed and that the commit hash shows they came first. What the records show is narrower: they were committed alone at 2026-12-12 13:05 ET (`9b1993f6`), and the first JS5 code ran at 13:17 ET, 11 minutes later (SOURCES.md). Git shows the commit order, not the drafting order, and it cannot show whether gate code was being written, uncommitted, at the same time. The gate code itself was committed on 2026-12-13 (`afc0c93a`).
