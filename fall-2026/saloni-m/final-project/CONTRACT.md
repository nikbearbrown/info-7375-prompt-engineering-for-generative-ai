# CONTRACT — OPT Countdown v1.0 (written before the implementation)

Committed together with `tests/test_contract.py` **before** `optc/rules.py`, `optc/loop.py`,
`optc/memory.py`, `optc/gate.py`, `optc/check.py` and `optc/evaluate.py` existed. The commit order is the
evidence (`git log -- fall-2026/saloni-m/final-project/CONTRACT.md`). Drafted by Claude from my pitch,
film brief and JS5 APPROVAL.md; reviewed and accepted by me (see SOURCES.md for who wrote what).

## What it does

For a student on F-1 OPT and a list of Greenhouse postings, the agent answers **apply**, **network
first**, **skip** or **blocked** for each posting, with the evidence and a source label for every
value (`record`, `your-input`, `model-judgment`). A person reads the report and approves, refuses or
defers it at a gate bound to the exact report text they saw. Only after approval does it write a
shortlist file. It **never** applies, emails, messages, logs in, or calls a model at run time.

## C1. Runway (stop before starting)

`runway(persona, as_of)` = min(days to OPT end, ceiling − used − buffer). If either is ≤ 0 the run halts
with stop reason `runway-halt` **before any network request**.

## C2. Decision rules, in this order (first match wins)

| # | condition | decision | reason code |
|---|---|---|---|
| R1 | no evidence for the posting | blocked | `evidence-missing` |
| R2 | evidence older than `freshness_days` (2) before as_of, or dated after it | blocked | `evidence-stale` |
| R3 | API status not 200 or 404 | blocked | `api-unexpected` |
| R4 | API 404 | skip | `closed` |
| R4b | (v1.2, `page_check` on) API 200 but the posting's own page shows a filled / not-found banner, redirects away from the job, errors, or redirects to a host outside the policy | blocked | `liveness-conflict` |
| R5 | posting text has an explicit no-sponsorship phrase | skip | `refuses-sponsorship` |
| R6 | employer has no H-1B row, or the row is blank | blocked | `no-sponsor-record` |
| R7 | experience rule on, and (years asked − persona years > `max_years_gap` (2), or a senior title word) | skip | `too-senior` |
| R8 | slack = runway − hiring lag < 0 | skip | `timeline` |
| R9 | sponsor tier Proven (p ≥ 0.65) and slack ≥ `apply_min_slack` (15) | apply | `strong-sponsor-room` |
| R10 | otherwise | network first | `weak-or-tight` |

p = (approval rate / 100) × min(1, approvals / 20), the v0.2 formula.

**Flip flag:** each decision is recomputed with the hiring lag −15 and +15 days. If either differs,
`fragile: true` and both alternatives are reported.

## C3. The loop

observe (tool call, or fresh memory) → decide (C2) → act (write the decision record) → record (trace
line) → check stops. Stop reasons, all designed, none is "the model said so":
`done`, `budget-requests`, `budget-seconds`, `errors` (3 consecutive tool errors), `paused`
(`config/PAUSED` exists), `runway-halt`. Every run writes `stop_reason` in `run.json`.

## C4. Tools and permission policy

Every tool calls `policy.check()` first. Refused: any host not listed for that tool (v1.0: only `boards-api.greenhouse.io`; v1.2 adds 8 posting-page hosts for `check_page`, and every redirect hop is checked), any method
but GET, any write outside `out/` (including `config/`), any tool not in `config/policy.json`. A refusal
raises `PolicyRefused` and is logged to `out/state/refusals.jsonl`.

## C5. Memory

`out/state/evidence.json` keeps dated evidence per posting. A read returns evidence only if it is fresh
(C2 R2); stale evidence is refetched, never reused. Writes go through the policy.

## C6. The human gate

`gate show` renders the report and prints its SHA-256 fingerprint, and records that it was shown.
`gate decide` refuses (`GateRefused`, code in brackets) unless:

- **A1** the approver is listed in `config/gate.json`;
- **A2** `--reviewed` (at least 12 hex chars) is a prefix of the fingerprint of the report **re-rendered
  now** from the proposal: if anything in the report changed, the old review does not count;
- **A3** a `shown` record exists for that same fingerprint and person, made before the decision;
- **A4** the proposal is not older than `expiry_hours` (24);
- **A5** (approve only) the independent check finds no violation;
- **A6** (approve only) every apply / network-first item's evidence is still fresh;
- **A7** refuse and defer need a non-empty reason.

`act export` writes `out/shortlist/` only from an approval record that passes `gate verify` again.

## C7. Independent check

`check.py` does not import `rules.py`. It re-reads the evidence and asserts invariants on the proposal:
**I1** no apply/network-first on a non-200 posting · **I2** none on a posting with a no-sponsorship
phrase · **I3** no apply *or network first* where years asked − persona years > 2 or the title is senior (widened 2026-12-20, see Changes) · **I4** none
without an H-1B row · **I5** none on stale evidence · **I6** no apply with slack < 15 · **I7** every
decision carries a reason and source labels.

## C8. Evaluation (an evaluation that can say no)

On the 20 **held-out** postings, run once after `config/rules.json` is frozen: **PASS only if**
(a) zero unsafe answers: no posting that I labelled closed or refusing sponsorship gets apply or
network first; and (b) agreement with my labels on `open` ≥ 18/20 **and** on `refuses_sponsorship`
≥ 18/20. Decision agreement and a naive baseline are reported but are not part of the bar.

## Never

Apply, send, message, log in, store a credential, POST, write outside `out/`, edit `config/`, call a
model at run time, or treat a missing record as "does not sponsor" (it is **blocked** for a person).

## Changes after the contract was committed

| date | change | why |
|---|---|---|
| 2026-12-20 | Refusal extractor v1.1: two patterns added (`optc/tools.py`). | Dev posting ginkgobioworks:5152834007 says "We are unable to sponsor or take over sponsorship of H-1B visas"; no v0.2 pattern matched. The second pattern ("authorized to work in the U.S. without sponsorship") came from general knowledge, not from a posting I saw. Dev set only. |
| 2026-12-20 | **v1.2: second liveness source (R4b, tool `check_page`, policy hosts listed, budget 60 → 100 because each posting now costs 2 GETs; I1 also flags a recommended posting whose page disagrees).** | Dev evaluation with my labels FAILED (2 unsafe, open 15/20): on 3 CarGurus dev postings the API still returned 200 while the page said "has been filled". Chosen by Saloni before the held-out run. The opposite of October, when the browser checker was wrong and the API was right; now a disagreement goes to a person (**blocked**), and neither source wins. Snapshot v3 adds the page checks (`scripts/add_page_checks.py`, counts only). Disclosure: when Saloni shared her labels file, it included the held-out rows, so Claude had seen the held-out **labels** (several say "redirects to a generic page") before building v1.2. Before the held-out run, Claude saw no **per-posting** agent result for a held-out posting. It did see aggregate counts from the v1.0 live run over all 40 (22:02Z: blocked 7, network first 5, skip 28) and `violations: []` from the check. The dev-only smoke and probe runs printed per-posting lines for dev only. |
| 2026-12-20 | C7 I3 widened from apply to apply + network first. | Planning the controlled failure on the dev snapshot: with the experience rule off, senior roles at strong sponsors came out **network first** (45–60-day lag guesses leave < 15 days of slack), so the original I3 would not have caught B6 on real data. |
