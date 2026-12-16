# The controlled failure (Step 3.1)

## 1. The prediction, written before the failure was triggered (Dec 16, 2026, about 12:15 PM EST)

**The failure I expect:** a posting that the notes say is "listed" is **already dead** when the shortlist is released, and it reaches `approved/` with Hemanth's yes on it.

**Why this one:** the notes can be stale. On Dec 6, 63 Anthropic postings were carried over as "listed when last seen" because the liveness budget ran out. Today, Dec 16, 13 more were deferred for the same reason. A bug or a hand edit could also mark an entry "listed" by mistake. The proposal is built **from the notes**, so it would carry the wrong status straight into the shortlist.

**The independent check that should catch it:** the release-time check in `js5/gate.py` (`live_check`). Just before anything is copied to `approved/`, it asks the employer's own system again:
- **Greenhouse:** each item's **own job endpoint**;
- **Ashby:** the board's **full listing**.

This is a different source from the notes and a different code path. If **any** item is not live, the **whole release is refused** (APPROVAL.md section 3).

**How I'll trigger it (SEEDED):**
1. In a copy of today's notes (`memory-seeded/js5-controlled-failure/notes.json`), I set one posting that **returned HTTP 404 today** to "listed" and "kept". The posting is `greenhouse:anthropic:4887959008`, "Senior Software Security Engineer". The real notes are not touched.
2. I build a proposal from that copy. Hemanth approves it by fingerprint, like a real one.
3. I run the release.

**What I expect to see:**
- the predicate passes (P1–P7), because the yes is valid;
- the release-time check gets HTTP 404 for that item, and the release is **refused**;
- nothing is written to `approved/`.

**The reviewed recovery:**
- the seeded notes entry is corrected from the release record ("gone", HTTP 404);
- a new proposal is built from the corrected notes. It has a different fingerprint, so the old yes doesn't carry over;
- Hemanth reviews the difference (one item removed, one added from the queue) and approves the new fingerprint;
- the release then passes.

## 2. What happened

*(appended after the run; the prediction above is unedited)*

**Correction to the heading of section 1:** it says "about 12:15 PM". The commit of the prediction is **12:07:36** (`235f144`). The time was my estimate, and it was wrong. The order still holds: the prediction was committed at 12:07, and the failure was triggered at 12:18.

| Time (Dec 16, EST) | What | Record |
|---|---|---|
| 12:07 PM | SEEDED proposal `12dc7534…` built from the seeded notes; the dead posting is item 1 | `proposals/…-SEEDED-dead.json` |
| 12:18 PM | Hemanth: "approve cb7dd8eb, approve 12dc7534" | `approvals/approvals.jsonl` |
| 12:18 PM | release: **P1–P7 all held** (the yes was valid); release-time check: `greenhouse:anthropic:4887959008` **own job endpoint HTTP 404**; the other 9 live. **Verdict: refused**; nothing written (`approved-seeded/` doesn't exist) | `releases/…-SEEDED-dead--…121842….json` |
| 12:19 PM | recovery: the seeded notes entry corrected from the release record ("gone", HTTP 404); new proposal `ef432942…` built: the dead item is gone and the queue's next item (Software Engineer, Security) moves in. **Different fingerprint, so the old yes doesn't carry over** | `memory-seeded/js5-controlled-failure/notes.json`, `proposals/…-SEEDED-recovered.json` |
| 12:27 PM | Hemanth reviewed the difference (one item out, one in) and replied "approve ef432942, agree, narrow, defaults". Release: **P1–P7 held, 10/10 live, released** (into `approved-seeded/`, since it is a SEEDED run). The recovered list is identical to the real one | `releases/…-SEEDED-recovered--…122752….json` |

**Matched the prediction:** yes, on every point. The predicate passed and the release-time check refused. It refused the whole release, not just the one item.

**What the reviewer added (F8):** the dead item reached the proposal through a path where G3 and G4 never ran, because there was no text in this run. The release-time check caught it anyway, but G1 should have deferred it.


**After the review fix (F8, Dec 16):** the same SEEDED notes now give **"defer by G1"** for the dead posting, because its text isn't in this run's response. It no longer reaches a proposal at all. The release-time check stays as the second layer.
