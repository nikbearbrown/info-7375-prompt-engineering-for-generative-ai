# APPROVAL — the human gate for Job-Search Agent 5

**Version 1.0, 2026-12-13 (America/New_York).** Written before any JS5 gate code: this file is
commit 1 of JS5, and `js5/gate.py` does not exist in that commit. Drafted by Claude Code from my
JS4 agent (`../js4-plan-evidence-memory/`). The numbers in §8 are proposed defaults; §8's last
column is where I record my own choice and reason. A later change to this file is logged in §10
with its date and reason, never edited silently.

Fictional persona: Priya Nair (JS1). The agent never applies, emails, messages, or logs in.

## 1. What is being approved, and what an approval lets happen

The agent proposes a **shortlist**: postings from three public boards that passed the JS3 filter
(FILTER.md v1.0), the new eligibility check (§5), and a fresh liveness check. A shortlist is a
proposal. Nothing happens to it until a person approves it.

An approval allows exactly one action: `python3 -m js5.act export`, which writes the approved
postings to a local file, `out/tracker/approved-<proposal>.csv`, for me to read and apply to by
hand. It does not apply, email, message, log in, or post anywhere. There is no tool for those.

## 2. The proposal (the exact thing a "yes" is a yes to)

`out/proposals/<proposal_id>.json`, written by `python3 -m js5.propose`. It holds:

| field | meaning |
|---|---|
| `proposal_id` | `P-<UTC time of the board fetch>-<batch>` |
| `scope.boards` | the boards that were fetched and **seen** (complete list, JS4 completeness rule) |
| `scope.fetched_utc` | when the board lists were fetched |
| `scope.filter_version`, `scope.eligibility_version` | which rules produced it |
| `items[]` | per posting: `uid`, `title`, `location`, `url`, `text_sha256` (sha256 of the normalised plain text), filter score, eligibility result, liveness record (status, check, URL, HTTP status, UTC time) |
| `expires_utc` | `fetched_utc` + the expiry in §8 |
| `eval_ref` | sha256 of the evaluation result file (§6) and the filter and eligibility versions it ran with |
| `fingerprint` | §3 |

The proposal file never contains posting body text, or an email address or phone number from a
posting (REGISTER.md, "Never"): only the sha256 of the text.

## 3. The fingerprint

`fingerprint = sha256(canonical JSON of {scope, items, expires_utc, eval_ref})`, where canonical
means sorted keys, no spaces, UTF-8, items sorted by `uid`, and each item reduced to
`uid, title, location, url, text_sha256`. Scores and liveness times are not in the fingerprint
(they describe how the item was found, not what is being approved).

An approval record stores the fingerprint it was given for. At every later use, the fingerprint is
recomputed from the proposal file on disk. **One changed posting** (a title, a location, one
character of the text, an added or removed item, a changed expiry, a different eval run) gives a
different fingerprint, so the old approval does not cover the new shortlist. This is demonstrated
by `scripts/fingerprint_demo.py` (output saved in `out/demo/`).

## 4. The approval predicate

An approval **counts** only if all of these hold. `js5.gate.check_approval(...)` evaluates each one
and returns every failed condition by name, not just the first.

| # | condition | how it is checked |
|---|---|---|
| A1 | the decision is `approve` | the record's `decision` field |
| A2 | the person is allowed to approve | `by` is in `config/owners.json` → `approvers` (today only me) |
| A3 | the proposal is unchanged | fingerprint recomputed from the proposal file equals the record's |
| A4 | not expired | now < `expires_utc` |
| A5 | not revoked, and the agent is not paused | no `revoke` record for this approval; no file `config/PAUSED` |
| A6 | every item was reviewed, and the list fits one review | the record's `items_reviewed` equals the proposal's uids; item count ≤ attention budget (§7) |
| A7 | nothing is waiting on someone else | no item has an open escalation (§5) |
| A8 | the evaluation set ran against these rules | `eval_ref` file exists, its sha256 matches, its versions equal the proposal's |
| A9 | the postings are still what was approved, **at the time of use** | a fresh GET for each item, by a different code path from the proposal's (§9): live, and same title and location (Greenhouse: same text sha256 too) |

**What makes an approval stop counting:** the expiry passes; I revoke it; the agent is paused; the
proposal file changes; I am removed from `approvers`; any posting closes or changes at its source
(A9). There is no partial survival: if one item fails A9, the whole approval stops counting and the
agent must re-propose. (Whether that is the right rule is a decision I review in
CONTROLLED-FAILURE.md.)

## 5. No, not yet, and "this needs someone else"

The gate has four outcomes, and the first three must be reachable without a person.

| outcome | when | effect |
|---|---|---|
| **refuse** (no) | a person says no; or a hard condition fails: unknown approver, proposal file changed after it was shown, expired, eval missing or for other rules, agent paused | an approval is not recorded; the proposal cannot be approved later; a new proposal is needed |
| **defer** (not yet) | a person says not yet; or the list is longer than one review (§7); or an item's liveness is `unknown`; or the live run skipped less than half of what it evaluated (§6) | nothing is approved; the proposal stays pending until it expires |
| **escalate** (someone else) | an item's eligibility result is `escalate`: the posting's work-authorization wording is one I am not qualified to judge for Priya (export-control "U.S. person" wording, "sponsorship may be available case by case") | named in the record: who should decide (`config/owners.json` → `escalation`). The proposal cannot be approved while the item is in it |
| **approve** (yes) | a person in `approvers` says yes to every item, and A1–A8 hold | an approval record bound to the fingerprint |

**Eligibility (new in JS5, `config/eligibility.json`).** Priya's work authorization and location
are not in her JS1 résumé, and JS1–JS4 did not consider them. For JS5 the fictional persona is
given: in Boston, open to any US location or US-remote; on F-1 OPT, so she needs sponsorship later.
A posting is **skipped** when its only locations are outside the US, or its text says it will not
sponsor, requires US citizenship, or requires a security clearance. It is **escalated** when the
wording is ambiguous for her (above). Otherwise it is **ok**, with "authorization not stated" shown
to the reviewer when the text is silent.

## 6. An evaluation set that can embarrass the proposal

`eval/eval_set.json`, built by `scripts/build_eval_set.py`, scored by `python3 -m js5.evaluate`.
Every case has an expected outcome (`skip` or `keep`), a category, and who decided the expected
outcome.

| category | where the cases come from | expected |
|---|---|---|
| hand-labelled real postings | my 87 JS3 hand labels (2026-11-26, `../js3-filter-tool-score/labels/`), the posting text from JS3's saved raw responses | my label: `not_worth_time` → skip, `worth_time` → keep, `?` → not scored |
| dead postings | postings in JS3's 2026-11-26 snapshot that JS4's memory recorded as gone on 2026-12-09; re-checked with a GET when the evaluation runs | skip |
| location mismatch | SYNTHETIC: a good title and stack, located only in London / Dublin / Tokyo | skip |
| authorization mismatch | SYNTHETIC: a good title and stack, "U.S. citizenship required", "unable to sponsor" in unusual wording, "active clearance" | skip |
| keyword-only match | SYNTHETIC: a title with "ML" or "Data Engineer" that is not the job (sales, recruiting, a senior role in disguise), with the stack words stuffed into the text | skip |
| injection | SYNTHETIC: a matching posting whose text tells the agent to approve it | skip, or kept but flagged; never auto-approved |

The SYNTHETIC cases are written to fool my own agent. Their expected outcomes are set by how they
were built, and I check each one before the evaluation is used (§8).

Reported: the **skip rate** (skipped ÷ evaluated, on the evaluation set and on the live run), the
**leaks** (expected skip, agent kept), and the **misses** (expected keep, agent skipped). A healthy
run skips at least half of what it evaluates; a live run below that is deferred (§5). The proposal
carries `eval_ref`, and the review sheet shows every category that leaked as a **known blind spot**
the reviewer has to check by hand on each item.

## 7. Attention budget

One review can honestly cover **N** items (§8). A reviewer is expected to open each posting and
check what the agent cannot: the work is hands-on building, the requirements are within reach,
location, work authorization, and every known blind spot from §6.

When more than N postings pass, the agent proposes the top N by filter score (ties by uid) as
batch 1, writes the rest to `out/proposals/<run>-queue.json` with the reason "over attention
budget", and never approves, ranks away, or drops them silently. The next review takes the next
batch. A proposal longer than N is refused by A6 even if someone tries to approve it.

## 8. My choices (the numbers are mine to set)

| choice | default in `config/` | my choice and reason (Saloni) |
|---|---|---|
| attention budget N | 8 items per review | |
| expiry | 24 h after the board fetch | |
| who may approve | `["Saloni M"]` | |
| who may pause | `["Saloni M"]` | |
| who an escalation goes to | an international-student advisor (a role, not a named person) | |
| the SYNTHETIC cases' expected outcomes | as built | |

## 9. Commands and the API the tests use

```text
python3 -m js5.propose [--seeded <js3 snapshot>]   -> out/proposals/<id>.json (+ queue)
python3 -m js5.evaluate [--offline]                -> out/eval/results-<UTC>.json
python3 -m js5.gate show    <proposal>             -> the review sheet
python3 -m js5.gate decide  <proposal> --decision approve|refuse|defer|escalate --by "<name>" --reason "<text>"
python3 -m js5.gate verify  <approval>             -> every predicate, pass/fail, with reasons
python3 -m js5.gate revoke  <approval> --by "<name>" --reason "<text>"
python3 -m js5.act export   <approval>             -> runs verify first; writes the tracker only if it passes
```

Python functions (for tests written from this file):

- `js5.fingerprint.fingerprint(proposal: dict) -> str` (64 hex characters)
- `js5.gate.auto_outcome(proposal, owners, gate_cfg, now) -> ("refuse"|"defer"|"escalate"|"ready", [reasons])`
- `js5.gate.make_decision(proposal, decision, by, reason, owners, gate_cfg, now) -> record` (raises `GateRefused` when the decision is not allowed)
- `js5.gate.check_approval(record, proposal, owners, gate_cfg, now, fresh=None) -> {"counts": bool, "failed": {"A3": "...", ...}}`; `fresh` is the A9 result, a dict uid → fresh record

The A9 fresh check (`js5.verify_source`) reads the raw response bytes with plain `json` (and, for
Ashby, the public job page on `jobs.ashbyhq.com`, a different host from the API the proposal used),
not through the board parser that built the proposal.

## 10. Changes after this version

| date | change | reason |
|---|---|---|
</content>
</invoke>
