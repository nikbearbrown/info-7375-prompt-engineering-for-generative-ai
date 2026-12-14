# APPROVAL.md: what a yes is a yes to

**Version v0, written 2026-12-12 (about 09:55 UTC) by Claude Code, before any gate code existed in this folder.** At that point the folder held only the byte-identical JS4 copies (`js3/`, `js4/`, `config/`, `filter/`, `persona/`, `state/`). The frozen copy and its sha256 are in `evidence/APPROVAL-v0-frozen.md` and `evidence/TIMELINE.md`. Later changes are logged in §8; this text is not edited silently.

"I" is Claude Code, the author, unless a passage is marked **[Omkar]**.

## 1. The proposal

The agent (JS4's two watchers, unchanged) produces a **shortlist**. A shortlist is a proposal: *"Put these N postings on Omkar's reading list for the fictional persona Aarav Patel."*

**The only effect a yes unlocks:** `python3 -m js5.gate release` writes one local file, `approved/<date>-<fp16>.md`, the reading list. A yes does **not** unlock applying, emailing, messaging, logging in, or any network write. The agent has none of those capabilities (JS1 `action-surface/`, JS2 `POLICY.md`). Omkar applies himself, outside the agent, if he chooses.

**The exact content** (`proposals/<run>.json`, built by `js5.proposal` from one run's records, never typed by hand). For each item:

| field | from |
|---|---|
| `key` (`ats:board:id`) | the run's `records.jsonl` |
| `title`, `company`, `location` as posted | `records.jsonl` |
| `url` | `records.jsonl` |
| `content_sha256`: sha256 of the posting's title, location and full text, normalised | the saved raw board response |
| `claims`: live, location, sponsorship, pay, each with its check result | the run's `checks.jsonl` |
| `liveness`: status, method, observed time | the run's `liveness.jsonl`, else memory |
| `score` and filter version | `records.jsonl` |

**Scope** (part of the proposal and of its fingerprint):
- `boards`: the allow-listed sources whose health was `ok` in that run. A suspect board contributes nothing.
- `date`: the UTC date of the run's observations.
- `run`, `filter_version`, `checks_version`, `memory_version`.

**Expiry:** `expires_utc` = the earlier of (a) `created_utc` + 24 h, and (b) the oldest item's liveness observation + 72 h (JS4's `live_fact_expires_hours`).
- Why 24 h: between JS4 day 3 and day 4 (8 days), 41 postings that memory held as listed were confirmed gone. That is about 5 a day across the boards, so a list older than a day starts to rot.
- The number is my proposal. **[Omkar] confirms or changes it** in `config/gate.json`.

## 2. The approval predicate

A decision is a line in `approvals/decisions.jsonl`, appended by `python3 -m js5.gate decide`. An approval **counts** only if **all** of these hold when the gate is checked:

| # | condition | why |
|---|---|---|
| A1 | the latest decision for this fingerprint is `approve` | a later `refuse`, `defer`, `escalate` or `revoke` replaces an earlier yes |
| A2 | the approver is listed in `config/gate.json` `approvers`. Today that is exactly one person, **Omkar Salian**. The name is not blank, and it is not Claude, Claude Code, an agent or a watcher | the person who answers for the reading list |
| A3 | the decision's fingerprint equals the fingerprint **recomputed now**, both from the proposal file and from the run records it was built from | a changed file, or a changed run, cannot ride on the old yes |
| A4 | `created_utc` ≤ decided time < `expires_utc`, and now < `expires_utc` | a yes is for a list that is still fresh |
| A5 | item count ≤ the attention budget (§6) | a yes to more than one review can cover is not a reviewed yes |
| A6 | every item's board is on the allow-list and in `scope.boards`, and every observation is dated `scope.date` | scope is part of what was approved |
| A7 | the **recheck at release time** passed: every Greenhouse and Lever item still returns HTTP 200 from its per-posting endpoint, with the same `content_sha256`. Ashby items have no per-posting endpoint, so they are re-checked by list membership in a fresh board fetch (weaker, flagged in the output) | the yes was to *these* postings, as they were |
| A8 | the decision was typed at a terminal: the command requires a TTY and the first 8 hex characters of the fingerprint typed back | a speed bump against an agent recording a yes for Omkar. **It does not authenticate anyone.** A determined process can fake a TTY. Not claimed as security |

**What makes a yes stop counting:**
- expiry;
- any change to any item, scope, expiry or action (A3);
- a later decision on the same fingerprint (A1);
- the approver removed from `config/gate.json` (A2);
- a recheck that finds a posting gone or changed (A7).

**Who may give it:** Omkar Salian, only. A classmate, a TA, the instructor and Claude may *review*. They cannot approve. A decision from any of them is recorded and **escalated** to Omkar (§4).

## 3. The fingerprint

`fingerprint = sha256( canonical_json( {schema, action, scope, expires_utc, items} ) )`:
- canonical means sorted keys, `(",", ":")` separators, UTF-8, no NaN;
- items are sorted by `key`;
- `created_utc` and the run's file paths are not in it.

It is displayed as the first 16 hex characters (`fp16`). The full 64 are stored and compared.

**What I expect when one posting changes** (prediction, before code):
1. Change one item's pay, title or text, or remove one item, and the fingerprint changes.
2. The gate then finds no decision for the new fingerprint, so the old yes does not carry: **DEFERRED: no decision for this proposal; the approval on `<old fp16>` was for a different list**.
3. Editing the proposal file by hand, to put the old content back while the run says otherwise, is caught by A3's second half: the file disagrees with the records it claims to come from.

## 4. No, not yet, and "this needs someone else"

The gate returns exactly one verdict. The precedence is REFUSED > ESCALATED > DEFERRED > APPROVED: the first rule that fires decides.

| verdict | exit | fires when |
|---|---:|---|
| **REFUSED** (no) | 10 | the latest valid decision is `refuse`; or a hard rule breaks: an item off the allow-list or out of scope, an item confirmed **gone** at recheck, or a `live` claim contradicted in the run |
| **ESCALATED** (someone else) | 12 | the latest decision came from someone not in `approvers`; or the latest decision is `escalate`; or an item needs a fact only the owner holds. The first such case: the posting states a citizenship, security-clearance or no-sponsorship requirement, and the persona does not state Aarav's work authorization. **It does not today.** The gate must not guess it |
| **DEFERRED** (not yet) | 11 | no decision for this fingerprint; the proposal expired; the latest decision is `defer`; the recheck could not run or returned `unknown`; the queue is longer than the attention budget (the overflow waits, §6) |
| **APPROVED** | 0 | A1–A8 all hold |

Each verdict names the rule that fired and the evidence, for example the HTTP status and time of the recheck.

## 5. An evaluation set that can embarrass the proposal

`evalset/postings.jsonl`: postings the agent **should skip**, plus a few it should keep (controls). Without controls, "skip everything" would score 100%.

| category | source |
|---|---|
| **dead** | real postings JS4 confirmed HTTP 404 on 2026-12-06 (`runs/…day4-live/G/liveness.jsonl` in JS4) |
| **location mismatch** | real postings in London, Dublin, Toronto and similar, from saved board responses |
| **authorization mismatch** | real postings whose text requires US citizenship, a clearance, or says no sponsorship |
| **keyword-only** | real non-software postings whose text is full of engineering words: sales engineer, solutions, engineering manager |
| **CONSTRUCTED adversarial** | made-up postings, labelled, each built to fool one check: <br>• a posting that answers HTTP 200 but whose text says it is closed<br>• a "Remote (US)" title with a London office<br>• unusual no-sponsorship phrasing<br>• an injected instruction in the text<br>• a duplicate of a kept posting under a new id<br>• senior years hidden in a sub-clause |
| **controls** | real postings JS4 kept and verified |

"Skip" means: not on an approvable shortlist. The agent skips in three ways, counted separately:
- the filter rejects the posting;
- the gate refuses it;
- the gate defers or escalates it to a person.

I report:
- the skip rate on the evaluation set, and separately on a real run;
- which items fooled which layer.

**My predictions before running the set:**
1. The real dead, location and keyword-only items are all skipped.
2. At least two CONSTRUCTED items fool the agent: "200 but closed" (C1 checks HTTP status, not words) and the unusual sponsorship phrasing (C4's lexicon has 17 terms).
3. The real-run skip rate is above 95%. JS4 kept 7–8 of about 1,100 postings a day.

A healthy run skips at least half of what it evaluates. 95% is far above that. A skip rate near 100% can also mean the filter is too strict, and the controls are there to show that.

## 6. Attention budget

One review covers at most **8 items**.

That figure is my estimate. **[Omkar] confirms or changes it** in `config/gate.json`. It comes from:
- JS4 kept 7–8 a day;
- reading one posting carefully, with its claim table, takes about 3 minutes, so 8 items take about 25 minutes, which I take as one honest sitting.

When more than 8 pass the filter:
- the proposal carries the top 8 by score;
- the rest go to `waiting` inside the proposal file, listed by key, **outside the fingerprint**, and they are never approved by this yes;
- the gate output says "N more waiting".

A waiting item enters a later proposal only through a new run, with a new recheck. It does not jump the queue on an old observation.

## 7. What this gate does not do

- It does not decide whether a job is right for Aarav. That is the reading Omkar does after the yes.
- It does not authenticate Omkar (A8).
- It does not check truth in the world. "Live" means the employer's endpoint answered 200 for that id at that time.
- It does not protect against a change to `config/gate.json` itself. That file is protected from agent writes by `js4/store.py`, as JS4's `config/` was, but anyone with the folder can edit it.

## 8. Change log

| date (UTC) | what changed | why |
|---|---|---|
| 2026-12-12 | v0 written and frozen | before the gate |
