# Sign-off

Part of the packet ([index](README.md)). Claude drafted the checked / not checked lists from the
evidence on 2026-12-20. **Signing or withholding is Isaac's.**

## What was checked, and how

| Checked | How | Evidence |
|---|---|---|
| Tests pass | `pytest -q`: 178 passed | `evidence/gate-per-card-pytest.txt` |
| Audit bugs F2-F7, F17 fixed | each has a test that failed before the fix and passes after | `evidence/audit-fix-<id>-before.txt`, `-after.txt`; commit `ba146ac` |
| Fixes after held-out changed no evaluation verdict | `scripts/redecide_saved.py` re-decides the 90 saved rows | `evidence/audit-fix-F7-F17-redecide.txt` |
| Evaluation numbers | recomputed by `eval/recompute.py`, which imports no agent code | `evidence/f11-recompute.txt` |
| R36 order: contract and tests before code | `git log` | `f174f8a` before `0dd086f` |
| R29 order: split before tuning, held-out once | `git log` | `e7e0a95` → `ca74168` → `6c70a98` |
| Controlled failure order | `git log -- failure/` | `a30929e` → `3a2cd04` → `798104f` → `aeb5f4d` |
| Audit predictions before the reviewer | `git log -- audit/` | `e18d34f` before `87ef6fc` |
| Packet links resolve; brief sub-items present | `scripts/check_links.py`, `scripts/check_packet.py` | `evidence/f11-check-links.txt`, `evidence/f11-check-packet.txt` |
| No real personal data in tracked files | grep for Isaac's name and email in `git ls-files` | only the course folder name `hsuan-t` appears (required path) |

## Not checked

- **A live daily run.** No `python -m agent run` against the live boards is in this folder; the
  evaluation rebuilt postings from the saved capture.
- **Multi-day behaviour on real days:** queue, waiting cards, 24-hour expiry. The audit fixes for
  F2 and F6 are tested on SEEDED runs of two days, not on a real week.
- **Value faithfulness of extractions:** that `years`, `salary` and `role_kind` match their quotes
  (audit F1). The "0 made-up quotes" line does not cover it.
- **The `claude -p` flag list** has no test; its effect (no tools) is read from the CLI's
  documentation, not observed in our logs.
- **The read side of the file policy** has no test.
- **Companies' own website terms** beyond the API documentation pages.
- **The stranger run:** no one else ran it ([STRANGER-RUN.md](../STRANGER-RUN.md)). A clean copy of the
  tracked files passes the README test steps (`evidence/clean-copy-pytest.txt`).
- **Model variation size:** one run per side.
- **Isaac's labels** were checked by nobody else.
- **The Claude-time clock during sleep** (`time.monotonic`): whether it counts time while the Mac
  sleeps was not checked (audit F5).

## Known limits, left as they are

- **Rule questions found after held-out** (ISSUES 3.1 years under "You might thrive", 9.1 machine
  learning / security titles passing step 1, 9.2 a clearance only under "Nice to have"): left
  unchanged so held-out stays a clean test (D29).
- **A real quote with a wrong value** beside it is not caught (audit F1).
- **The action policy guards only the names the code passes**; no code path can apply or send
  mail, and that absence is the real limit. The prompt and the concept table are read without
  `check_read` (audit F14).
- **The approval file binds to the cards, not to a person**: any process that can write the run
  folder could write an approval (audit F15).
- **Title matching is word-order free**, so "Security Engineer, Infrastructure Security" can pass
  a target such as "infrastructure engineer" (audit F17, ISSUES 9.1).
- **Prompt injection is untested**: a posting could hold text that steers the extraction toward a
  skip, and a skip is never shown (audit F17).
- **Board requests get one retry only**: a board that fails twice (timeout, dropped connection, 429 or 5xx) is skipped for the day and the run ends `incomplete` or `error` (audit F12, one retry added 2026-12-20).

## What is not claimed

- Not that the agent is ready to use without reading its list: precision missed the line.
- Not that it beats plain rules: the gap is one posting.
- Not that it never misses a good job: recall 1.00 is 5 of 5.
- Not that it works for other companies, other days, or a real résumé (one trial on Isaac's own
  résumé, judged by him, not measured).
- Not that the gate proves who approved: it proves what was shown.

## Signed or withheld (Isaac)

Decision: **signed**

Why (Isaac's words, translated):

> 原話：「我覺得可以 ship 可以用了 是用下來 還不錯」
> (I think it can ship. It is usable. I tried it, and it works well.)

The limits above stay true: read the list before acting on it, and the gate stays with Isaac.

Isaac Tai, 2026-12-20 (typed by Claude at Isaac's request; 原話：「幫我sign-off」)
