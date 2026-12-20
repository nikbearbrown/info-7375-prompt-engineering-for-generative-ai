# 05 · Gates

## The gate

There is one human gate, between the proposal and any use of it.

**What the approver sees**
- `runs/<run>/REVIEW-SHEET.md`: each item's title, location, link, scores and the keyword sentences. For the live run I also had `FULL-TEXT.md`, the full stored text of each item.
- The fingerprint and its first 12 characters (the confirm code).

**What the fingerprint binds**
- The scope: run, mode, rules, boards, fetch time, partial flag.
- The expiry.
- For each item: key, title, location, URL, filter decision, and **the SHA-256 of its text**. The text itself is stored in the proposal.
- If any of these change, the old decision no longer applies (P1).

**Who may decide**
- A name in `config/approvers.json`, never claude/agent/assistant.
- Typed in an **interactive terminal**.
- With **the passphrase**, checked against a salted hash.
- With `--confirm` equal to the fingerprint's first 12 characters.

## The verdicts (`check`)

| Code | Condition |
|---|---|
| P1 | the decision is for this exact fingerprint |
| P2 | the approver is allowed, and the record's **proof** (an HMAC keyed by the passphrase hash, which is never published) matches the passphrase on this machine. A hand-written or altered record fails |
| P3 | not expired (24 h after the run) |
| P4 | live run, rules v5, allow-listed boards, every listed board read. **A synthetic run can never be approved** |
| P5 | not revoked |
| P6 | every item passes the item checks **at check time**: the deadline on the check date, location, and (on approval) a fresh liveness lookup |
| P7 | every item's stored text still matches its hash |

The decisions are approve, refuse (optionally `--reject-items`, remembered), defer and escalate. Changing the passphrase needs the current one. Escalated postings have no command of their own: they are listed on the sheet, and the owner of the question is me (and, for real use, an international student office) (review finding 19).

## My decisions in this project

| Run | Fingerprint | Decision | Note (mine) |
|---|---|---|---|
| `final-live-20261219` | `93aa3f07eb5c` | **refuse**, item 9 rejected | "Item 9 requires a U.S. person; items 1-8 and 10 are acceptable (1-6 judged as in JS5, 7, 8, 10 read today)" |
| `cf-trigger-v4` (the controlled failure) | `ae6562483062` | **refuse**, item 3 rejected | "Item 3 deadline passed 2026-12-11; caught by the gate check; v5 rules now skip it" |

The next live run (`final-live-20261219b`) skipped item 9 with the reason "rejected by yudan on 2026-12-20".

**Not through the gate:** before the first final run, Claude copied my three JS5 item verdicts (#1, #4, #9) into memory with `runs/import_js5_rejections.py`, from my JS5 decision record. Those three rejections were never typed with a passphrase (review finding 5).

**What the gate cannot check:** that I read the items. For this run I kept my JS5 judgement on items 1–6 without re-reading, and I first named item 10 for a sentence that is in item 9; Claude pointed to the right item (review finding 6).

## Links

- [my live decision record](../runs/approvals/final-live-20261219-93aa3f07eb5c-2026-12-20T012708Z.json) — "Item 9 requires a U.S. person"
- [my controlled-failure decision record](../runs/approvals/cf-trigger-v4-ae6562483062-2026-12-20T012748Z.json) — "caught by the gate check"
- [the check after my decisions](../runs/terminal/gate-checks-after-decisions.txt) — "\"verdict\": \"REFUSED\""
- [the second run remembers my rejection](../runs/terminal/final-live-run-2.txt) — "rejected by yudan on 2026-12-20"
- [the passphrase rules, written before the code](../FINAL-PLAN.md#2-the-rules-with-examples-each-example-is-a-test) — "G-PASS"
