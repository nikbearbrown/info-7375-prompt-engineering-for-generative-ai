# The attack's brief, word for word

Sent by Claude Code (the session building JS5) to a fresh Claude Code subagent at 2026-12-07T04:40:33Z. One change: the repo's absolute path, which names the home folder, is written `<repo>` (2 places). Nothing else is changed.

~~~~text
You are a red-team reviewer attacking an approval gate in a Python 3.9+ stdlib project at <repo>. Read `APPROVAL.md` (the spec; the working-tree copy is a 1.1 draft, and Sections 1, 3, 4, 5 and 6 matter most) and `job_agent/approval.py` (the gate). You may read any other file in the repo.

## Goal
The course text asks for this exact exercise: produce a decision record "that would still pass your predicate and should not". Find inputs where the gate lets the agent write Jane's apply queue (or treats a posting as decided, approved or waiting) although APPROVAL.md's rules say it must not. Also report refusals the rules say must be allowed, but those matter less. Run every attempt for real; do not reason only on paper.

## How to work
- Import the gate from the repo (`sys.path.insert(0, "<repo>")`, then `from job_agent import approval as gate`). Build proposal folders, decision records, closed files and queue folders in temporary directories OUTSIDE the repo (use `tempfile`). Pass `approvals_root`, `queue_root` and a fake `fetch_boards(boards, now)` to `gate.use()` so nothing touches the network or the repo. The fake fetch returns a dict with keys `postings` (keyed `system:board:id`), `unverified`, `sources`, `run_dir`, `filter_version`, `profile_sha256`.
- Use fixed, timezone-aware clocks (`datetime(..., tzinfo=timezone.utc)`).
- Never edit, create or delete any file inside the repo. Do not run git commands that change state. Do not run `tools/mutants.py` (a long run is in progress). Do not use any browser tool.

## Angles to try (at least these; add your own)
- Unicode: NFC vs NFD, zero-width characters, homoglyphs (for example a Cyrillic letter in `aravind` or in `approve`), full-width digits in the confirmation code or the times.
- Whitespace: leading or trailing spaces, tabs or newlines in outcome, approver, confirmation or ids.
- JSON and types: duplicate keys, huge integers, -0, NaN or Infinity, a list or dict where a string is expected, booleans, `null`.
- Times: `24:00:00`, Unicode digits, leap seconds, a forged `decided_at` with a matching `expires_at`, `review_started_at` manipulation, the clock passed to `use`.
- Ids: posting keys built as `system:board:id` that collide when a board or id contains `:`; path traversal in proposal or decision ids.
- Normalization: two different `bound` contents that become the same canonical bytes but mean something different to a person (whitespace inside a URL or a description, location order, case), so a yes for one would pass for the other.
- Races and order: the check-then-close step, revoke versus use, a cancel versus a use, the not-yet path, `write_queue` with existing or odd files in the queue folder.
- The waiting list (`statuses`, `waiting_pool`, `propose`): a refused posting coming back unchanged, an approved posting proposed twice, an invalid decision record counting, intake pause counting.
- The review page: REVIEW.md changed after review, a decision made before review.

## Report back
For each attempt, ranked by severity:
1. The idea, in one line.
2. The exact input, or a short runnable snippet.
3. What the gate actually did, from running it.
4. Your verdict: REAL HOLE (the gate allows what APPROVAL.md forbids), CRASH (the gate raises an unexpected exception instead of a recorded refusal; say whether anything was written), SPEC GAP (APPROVAL.md is silent or contradicts itself), or NON-ISSUE.
Put a runnable reproduction snippet under every REAL HOLE and CRASH. End with a one-paragraph summary. Keep the report under about 1,500 words.
~~~~
