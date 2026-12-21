# CONTRACT.md — the final project's gate, written before any new code

Varnika M · INFO 7375 · Final project · written 2026-12-20, about 14:55 Eastern, **before anything in `final/` existed**
(git shows this file committed before `final/` and before `tests/test_final.py`).

**Who chose what.**
- **Varnika chose** (in Claude Code's question dialog, about 14:50): local commits only (never push); close JS5's open
  gaps; a new supervised live run today; no stranger is available, so the README is tested from a clean clone instead.
  *(Review finding 8: the live run was not supervised. Claude Code ran it; Varnika did not watch it.)*
- **Claude Code chose** the three follow-up settings below (the controlled failure, the held-out size and pass line, and
  how a decision is bound at apply). Varnika had asked "what to select?", and then said "please do everything on your
  own" (about 14:54). They are Claude Code's recommendations, recorded as such. They are not her decisions.
- **Unchanged from JS5** (her choices of 2026-12-13): only Varnika M may decide; attention budget 10; expiry 24 hours;
  one live fetch per step that needs fresh data (APPROVAL.md v1.2). *Not kept today: the live fetch ran without
  Varnika's per-fetch yes ([packet/05-gates.md](packet/05-gates.md), G3).*

## 1. Design

| Part | What it is | Whose choice |
|---|---|---|
| Workflow | read three public job boards, filter for one candidate, put at most 10 postings in front of a person, write the approved ones to a local list | Varnika (JS1–JS5) |
| Owner | Varnika M, who runs the tool and is the only approver | Varnika |
| Affected person | Aarav Patel, **fictional** (persona file); in a real use, the candidate. Employers' postings are read, not changed | Varnika (JS1) |
| Approved data | Greenhouse `anthropic`, Lever `palantir`, Ashby `linear` public job lists (HTTPS GET); the fictional persona | Varnika (JS1, JS2) |
| The one action that matters | writing `approved/apply-later-<RUN>.json`, a local file for the candidate to read | Varnika (JS5) |

The agent **never** applies, emails, messages, logs in, posts, or opens a posting page. No code path does any of these.

## 2. What must hold

Everything in [APPROVAL.md](APPROVAL.md) (JS5, v1.2, A1–A9) still holds. The final project adds three things.

**A1 at apply (closes JS5's open hole).** JS5 checked A1 (a real terminal, the approver's name typed) only at `decide`;
`apply` trusted whatever the decision file said. From now on, `python3 -m final.gate apply` counts a decision only if:

- **A1a**, the log binding: `state/gate-log.jsonl` holds a `decide` event, written by `final.gate decide` at a terminal,
  whose `decision_sha256` equals the SHA-256 of the decision file's bytes **now**, with the same fingerprint and time; and
- **A1b**, the terminal at apply: `apply` itself runs at a real terminal and the approver's name is typed there.

So a decision file **written by any other program**, or **edited after** `decide` wrote it, never writes the list, and
the plain `apply` command refuses a shell with no terminal, such as Claude Code's. This is still a speed bump, not
proof of who typed: anyone with the same login could append a log line or type the name. **And so could the agent**
(review finding 2, after the build): code running as the same user can import `final.gate` and pass its own `isatty`
and `ask` (the controlled failure's step 4 does exactly that, labeled SEEDED), or run the command under `script(1)`,
which gives it a terminal. Then the log says `terminal: true` and the trail audit cannot tell. It is recorded as a
limit, not solved. What would close it: a secret only Varnika holds and the agent cannot read, or the agent running as
another operating-system user.

**Flag v4 (closes JS5's "Active TS" miss; v4.1 after the review).** The escalation flag must also catch a requirement written as "Active TS",
"active Secret", "Top Secret" without the word "clearance", or "polygraph". It must still **not** flag "beneficial but
not necessary" (JS5 F1), and must not read "TypeScript (TS)" as a clearance. v4 is tuned on the **development** set
only. The held-out set is chosen after v4 is committed (eval/PLAN.md). *Review finding 4: v4 caught "Top Secret" only
after "active" or before "clearance"; v4.1 adds "Top Secret" alone. It flags the same postings as v4 on both fetches.*

**An independent trail audit.** `python3 -m final.trail` reads every written apply-later list, after the fact, and
checks that each one traces back: list → proposal (fingerprint recomputed) → a decision → a terminal `decide` log
event with that decision's hash → every written posting approved and unflagged → a re-check run after the decision and
before expiry that still lists each posting with the same raw hash → an apply event that passed. It imports nothing
from `agent/`, `js3/`, `js4/`, `js5/` or `final/gate.py`. It **shares** the gate log with the gate: a forged log line
fools both. That shared assumption is written down here and in the audit note. *After the review (finding 3), T4
also compares each written posting's fields with the proposal, and T6 needs the list's bytes to match the SHA-256 that
apply logged.*

## 3. Wrong versions my checks must catch

| # | Wrong version | Caught by |
|---|---|---|
| W1 | JS5's gate applies a forged decision and writes a list nobody approved | `final.trail` (the controlled failure) |
| W2 | a decision file edited after `decide` (one "refuse" turned into "approve") | A1a in `final.gate apply`; `final.trail` |
| W3 | `apply` run from a shell with no terminal, with a genuine decision | A1b |
| W4 | a flag that escalates everything (so the gate refuses by accident, not by judgment) | tests on "beneficial but not necessary" and "TypeScript (TS)"; the held-out FIT line |
| W5 | a held-out set that was looked at while tuning | git order: `final/flags.py` v4 committed before the held-out set is drawn from a fetch made after it. *Review finding 1: this shows the fetch is newer, not its postings; 9 of 11 had been fetched before (eval/PLAN.md, Amendment 3)* |

## 4. What a failure looks like (the lead pre-mortem entry)

The controlled failure is W1, staged on a **SEEDED** sandbox copy, never on the real list. The prediction is in
[controlled-failure/PREDICTION.md](controlled-failure/PREDICTION.md), written and committed before the trigger.
It is **Claude Code's** prediction: Varnika did not write one.

## 5. What this build may claim

A bounded local result under recorded conditions: that on the saved data and today's fetch, these checks refused
these cases and passed these others. It may not claim that the agent finds good jobs, that it works for a real
candidate, another board or another day, that the gate proves who typed a decision, or that the held-out labels
(made by a Claude judge, not by a person) are correct.
