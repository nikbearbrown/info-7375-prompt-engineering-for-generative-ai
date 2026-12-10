# EVIDENCE-MATRIX.md: every claim the agent makes about a posting, and what checks it

**Runs.** The numbers come from two runs, with their outputs:
- **Day 1:** `runs/2026-11-30T10-26-58Z-day1-replay`, a **REPLAY** of JS3's real responses saved at 2026-11-26T02:20:27Z.
- **Day 2:** `runs/2026-11-30T10-28-55Z-day2-live-p1`, **live**, 2026-11-30.

**Who makes the claims.** Claude Haiku 5.5 (`claude-haiku-5-5`, via `claude -p`, no tools) made the location, remote, sponsorship and pay claims. That is 30 postings per day: 15 kept Anthropic postings plus seeded samples of 5 HubSpot and 10 Notion. Every response is saved verbatim with its UTC time under `runs/<run>/<watcher>/claims/`.

**Which check counts as independent is my decision** (driver's seat, SIGNOFF.md). Claude Code filled the "Independent?" column with its suggestions (★). On 2026-12-06 I read each one and agreed with every row (`notes/decisions-chat-2026-12-06.txt`).

| Claim the agent makes | Produced by | Check that supports it | What failure the check catches | Why it fails differently from the producer | What both still share | Ran? (output) | **Mine: agree.** Independent? (★ Claude's suggestion / **mine**, 2026-12-06) |
|---|---|---|---|---|---|---|---|
| **Still live** (Greenhouse) | presence in the board list (S2) | `GET /v1/boards/{b}/jobs/{id}` (S5): 200 with the same id = listed, 404/410 = gone, anything else = uncertain | a list that is stale or cached; a "missing" that was only a list glitch; a posting closed but still listed | a different resource (one job, not the list), fetched later, judged by HTTP status, not by reading | the same company's Greenhouse back end, and the same public API | **Yes.** Day 2: 3 Anthropic + 2 HubSpot missing → all 5 **gone (404)**. 5 still-listed controls → all **200** (`liveness.json`) | **Mine: agree.** ★ partly: independent of the list endpoint, not of Greenhouse |
| **Still live** (Notion) | presence in the board list | a second fetch of the **same** list (S5) | only a transient glitch in the first fetch | it doesn't really: same endpoint, seconds apart | everything | **Yes.** Day 2: 1 missing → **gone** (`list-recheck`) | **Mine: agree.** ★ **no**, and it is labelled `list-recheck` in memory |
| **Gone** ("fresh is not true") | absence from today's list against memory's "listed" | the same detail GET / recheck as above. Memory keeps "listed" only as "listed at T per source S" | memory reporting a posting as live after it has closed | memory never says "is live", only "was listed at T" | as above | **Yes.** `greenhouse/anthropic/5397751008`: listed at 2026-11-26T02:20:27Z (REPLAYED), 404 at 2026-11-30T10:29:09Z (`state/memory.json`) | **Mine: agree.** ★ partly, as above |
| **New** | memory diff (S4): an id not in memory for this board | (a) S11 recomputes "new" from the memory version file the watcher read and from `records.jsonl`, with different code; (b) the posting's own `first_published` / `publishedAt` | (a) a diff bug; (b) "new to my memory" being read as "newly posted" | (a) a separate code path over the saved files; (b) the employer's own field, not my memory | (a) both trust the same memory file | **Yes.** (a) passes on both days. (b) The only "new" posting on day 2, HubSpot `8043166`, has `first_published` **2026-07-02**: new to memory, **not** newly posted | **Mine: agree.** ★ (a) no (same files, my code); (b) yes, for what it measures |
| **Location** | Claude reading the text | the employer's structured fields: Greenhouse `location.name` + `offices`; Ashby `location`, `secondaryLocations`, `address`. Read raw, never the parser's joined string (review C10) | a place Claude invented, or a misread city | the fields come from the employer's ATS form, not the prose, and are compared as strings | both come from the same employer; neither says whether the office really exists | **Yes.** 27 supported and 3 contradicted on each day. The contradictions are Claude writing prose into the value ("Berlin or Dublin office (location field: …)") | **Mine: agree.** ★ yes, for the claim's format; no, for its truth |
| **Remote status** | Claude reading the text | structured fields: Greenhouse metadata `Location Type`; Ashby `workplaceType` + `isRemote`. If they disagree → `conflicting-source` | Claude calling an on-site job remote | structured fields versus prose | the employer | **Yes.** Day 1: 13 contradicted, 5 conflicting, 12 unverifiable. The 13 are **the source contradicting itself**: Anthropic's metadata says "On-Site" while its text says "Location-based hybrid policy… at least 25% of the time" | **Mine: agree.** ★ **the check is not ground truth here.** It is a second reading of an inconsistent source (decision E2) |
| **Sponsorship / work authorization** | Claude reading the text | (a) the quote must be in the text after one normalization; (b) **phrase rules** (`config/claim-rules.json`, approved with the plan) read the **whole** text and must give the same value (review C1) | (a) an invented quote; (b) a real quote whose meaning Claude misread, e.g. "We do sponsor visas!" quoted while the next sentence hedges it | string lookup plus fixed regexes: they cannot be persuaded and cannot paraphrase | both read the same text. If the employer's text is false, both repeat it (P2 case B) | **Yes.** Day 1: 29 supported, **1 contradicted**: H1, where Claude was right and the rules missed "not currently able to sponsor". Day 2: 30 supported | **Mine: agree.** ★ yes, against Claude's misreading; no, against the employer's own words |
| **Pay** | Claude reading the text | (a) every amount found by regex in the text; (b) on Greenhouse, the detail endpoint's `pay_input_ranges` when present | a number Claude invented, mistyped or swapped | a regex and a structured field, versus reading | the same employer | **Yes.** 26 supported and 4 contradicted per day. All 4 day-1 contradictions are **the checker's errors**: "4,615 USD" (currency after the number), "€110.896" (European separator) (decision E1). (b) `pay_input_ranges` came back for 3 controls on day 2 (e.g. 17000000–21500000 cents EUR) | **Mine: agree.** ★ yes, but the regex is weaker than Claude on formats it has no rule for |
| **Summary numbers** | S10 (code) and the narration (Claude Haiku) | S11 recomputes each number from the trace, records, memory version, liveness and checks files, with separate code. Every narration number must equal a recomputed value | a summary or narration number that differs from the trace | the files, not the report the summary was built from | both trust that each watcher wrote every file it says it wrote | **Yes.** Real summaries pass on both days. **Planted:** the copy `runs/planted/summary-PLANTED-632-to-699.md` → **FAIL**, claimed 699, recomputed 632, exit 1 (`runs/planted/summary-check-PLANTED.json`) | **Mine: agree.** ★ yes, for numbers. **No, for meaning:** day 1's narration says W-GH "wrote 2 memory versions" (2 is a version *number*) and it passed |
| **Memory write accepted** | the store (`store.write`) | `verify-run` reads the version file (`parent_version`, `written_by`) and `state/rejections.jsonl` | a write claimed but not made, or a stale write hidden | reads the files the store wrote, not the store's return value | the same code wrote both files | **Yes.** Every edge passes on both days (`edge-checks.json`) | **Mine: agree.** ★ no (same author) |

## The four things Chapter 11 says to keep apart

For one claim, the sponsorship value of `greenhouse/anthropic/5436826008` on day 1:

1. **Request accepted:** `claude -p` exited 0, and `subtype: success` is in `claims/greenhouse__anthropic__5436826008.json`.
2. **Tool executed:** the CLI returned `structured_output` matching the schema (`claims.parse` → ok).
3. **Result returned:** Claude said `case-by-case`, quoting "We do sponsor visas. However, we aren't able to successfully sponsor visas for every role and every candidate."
4. **Final claim verified:** S7 found the quote in the text, and the phrase rules read `case-by-case` → `supported`. Only now is it a fact in memory (`sponsorship_claim_checked`, source `claude-claim-checked`).

A matching response id at step 1 or 2 says nothing about step 4.

## What the checks got wrong (they fail differently, not never)

- **Pay regex:** it can't read the currency after the number ("4,615 USD") or a European thousands separator ("€110.896"). Every pay "contradicted" on day 1 was this.
- **Sponsorship rules:** they don't cover "We are **not currently able to** sponsor visas for fellows" (H1). The check called a correct Claude claim wrong.
- **Remote:** the source disagrees with itself. Structured fields are not ground truth.
- **Summary check:** it checks numbers, not what the sentence says about them.

**What I decided (E1/E2, 2026-11-30 05:40 ET; PLAN §10 change 1):**
- I fixed the pay regex and the sponsorship phrase as checker v0.3. The tests were written first: 4 of 6 failed before the fix, and 6 of 6 pass after.
- Remote stays report-only.

**The recheck.** The saved claims of both days were re-checked offline with v0.3, with no new Claude calls (`runs/recheck-v0.3/report.md`). 8 verdicts changed:
- 7 pay rows went from contradicted to supported. The 4 day-1 rows are the Fellows posting and 3 HubSpot DACH postings; the 3 day-2 rows are HubSpot euro postings.
- The Fellows sponsorship row went from contradicted to **unverifiable**. The posting says both things, so it goes to me (H1).

**What is still open:**
- 1 pay contradiction (H6, "€132,82", malformed as printed);
- the pay period, which isn't checked (H2);
- the 13 remote contradictions.

The runs themselves stay as they ran under v0.2. The hand-check (`labels/hand-check-sheet.md`) is my own reading of ten of these cases.
