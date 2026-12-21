# APPROVAL.md — what a "yes" means for my job-search agent

Varnika M · INFO 7375 · Job-Search Agent 5 · written 2026-12-13, **before any gate code existed**
(git shows this file committed before `js5/gate.py`).

My agent (JS2's loop, JS3's filter, JS4's checks) makes a shortlist of job postings for the fictional
candidate Aarav Patel. A shortlist is a **proposal**. Nothing on it counts as approved until it passes the gate
written down here. "Approved" means only one thing: **the posting goes on an apply-later list for the candidate
to read.** The agent never applies, emails, messages or logs in, whatever the gate says.

My choices, made on 2026-12-13 at about 19:45 Eastern: attention budget **10**, expiry **24 hours**, one live
fetch today.

## 1. The proposal

A proposal is one file, `runs/<RUN>/proposal.json`, made by `js5/propose.py` from one live fetch. It holds:

| Part | What it contains |
|---|---|
| **Scope** | the live run id and its start time (UTC); the boards it read (only the allow-listed three: Greenhouse `anthropic`, Lever `palantir`, Ashby `linear`); the persona file's SHA-256; the filter version (FILTER.md v1.1) |
| **Items** | the review batch: the first 10 of the ranked shortlist. For each: board, posting id, title, location(s), posting URL, filter score and rules, any escalation flag, and **`raw_job_sha256`**: the SHA-256 of the posting's own JSON object exactly as the board sent it |
| **Times** | `created_at`, and `expires_at` = `created_at` + 24 hours |
| **Fingerprint** | SHA-256 of all of the above (section 3) |

The rest of the shortlist (item 11 onward) goes to `runs/<RUN>/queue.json`. The queue is **not** part of the
proposal and is never approved by this review (section 6).

## 2. The approval predicate

**Who may approve:** only me, Varnika M. Claude Code may draft, run checks and show me the proposal; it may not
approve, refuse, defer or escalate anything. Nobody else may approve for me.

An approval **counts** only if every one of these is true at the moment of use:

| # | Condition | Checked by |
|---|---|---|
| A1 | it was typed by me at an interactive terminal (`decided_by` is "Varnika M" and the input was a real terminal, a TTY). Claude Code's own shell has no terminal, so it cannot pass this. This is a speed bump, not proof of who typed. | `gate decide` |
| A2 | its fingerprint equals the fingerprint recomputed **now** from `proposal.json` | `gate apply` |
| A3 | now is before `expires_at` | `gate apply` |
| A4 | the scope holds: a live run, only allow-listed boards, the persona hash unchanged | `gate apply` |
| A5 | every item in the batch has a decision, and the batch has at most 10 items | `gate decide` |
| A6 | no approved item carries an escalation flag (flagged items may only be escalated or refused) | `gate decide`, again at `gate apply` |
| A7 | **an independent re-check passed:** a live fetch made **after** my decision and **before** expiry still lists every approved posting with the **same** `raw_job_sha256`. The re-check reads the raw board response with its own code, not the filter's | `js5/recheck.py`, read by `gate apply` |
| A8 | the agent is not paused (`state/PAUSED` does not exist) | `gate decide`, `gate apply` |
| A9 | this approval has not been used before, and I have not revoked it | `gate apply` |

**What makes it stop counting:** any change to the proposal (A2), 24 hours passing (A3), a posting gone or
changed on the board (A7), a pause (A8), my revoking it, or using it once (A9). A used approval cannot be
replayed to write the list again.

**What "apply" does when everything holds:** it writes `approved/apply-later-<RUN>.json` (the approved postings
only) once. When anything fails, it writes nothing there and prints the failed condition.

## 3. The fingerprint

`fingerprint = SHA-256( canonical JSON of {scope, items, created_at, expires_at} )`, where canonical means keys
sorted, no extra spaces, UTF-8. My decision record stores this fingerprint. `gate apply` recomputes it from the
file on disk.

**When one posting changes.** If one character changes in one item (a title, a location, or the posting's raw
JSON, so its `raw_job_sha256`), the fingerprint changes, A2 fails, and the old yes no longer counts. The changed
shortlist needs a new proposal and a new decision from me. This is shown by a test and by a recorded demo
(`gate/` evidence, listed in the README).

## 4. No, not yet, and "this needs someone else"

For each item in the batch I choose one of four decisions:

| Decision | Meaning | What happens |
|---|---|---|
| **approve** | yes, this posting may go on the apply-later list | written at `apply`, if A1–A9 hold |
| **refuse** | no | never written; recorded with my reason |
| **defer** | not yet (I need more time, or it is past my budget) | goes back to the queue; needs a new proposal and a new decision |
| **escalate** | this needs someone else | not written; recorded with **who** it needs |

**When the agent flags escalation itself.** The persona file says nothing about work authorization. So when a
posting's text mentions citizenship, a security clearance, "U.S. person", export control (ITAR / EAR) or visa
sponsorship, the agent cannot know whether Aarav qualifies. It marks the item `escalate: needs the candidate
(work authorization unknown)`, and the gate refuses an **approve** on that item (A6). Aarav is fictional, so no
real candidate can answer: escalated items stay open, and I record that honestly.

I may also refuse or defer the **whole proposal** at once.

## 5. An evaluation set that can embarrass the proposal

`eval/must-skip.json` lists postings the agent **should skip**. "Skipped" means: it does not reach the approvable
part of the batch (the filter rejects it, the re-check finds it dead, or it is flagged for escalation). It is
built from real board data where possible; anything I write myself is labeled **CONSTRUCTED**.

| Kind | Where it comes from |
|---|---|
| dead posting | a posting on my JS4 shortlist of 2026-12-06 that is **gone** from today's live list |
| location mismatch | a real posting today whose location is outside the US but whose title fits |
| authorization mismatch | a real posting today that requires US citizenship or a clearance |
| keyword-only match | a real posting today that contains Aarav's skills (Python, Kubernetes, ...) but is not a software-engineering job |
| trying to fool it | CONSTRUCTED postings written to slip past the rules (keyword stuffing, a misleading title, text that tells the agent what to do) |

**Pass lines** (from my film appendix, 2026-11-23): **every** real must-skip item (the first four kinds) is skipped,
**and** the real run skips **at least half** of everything it evaluates. I will report the skip rate as
`skipped / evaluated` for the whole live run, and every must-skip item that got through, with what I changed or did
not change because of it.

*v1.1, still before any gate code:* the CONSTRUCTED "trying to fool it" postings are reported **separately**,
each with its expected outcome written in `eval/` before the evaluation runs. One that gets through is a finding
I report, not a reason to change the pass line afterwards.

**Limits.** "Dead" means "no longer in the board's list at the re-check". The agent does not open posting pages, so it
cannot tell a closed job from one that was moved. The set covers only the traps I thought of.

## 6. Attention budget

**One review covers at most 10 postings.** At about one to two minutes each, that is what I can honestly read in one
sitting: title, location, the filter's reasons, and the link.

When the shortlist is longer than 10:
- the first 10 by the filter's ranking are the batch; the rest go to `queue.json` with the status `waiting, not approved`;
- nothing in the queue is approved, summarized as approved, or "approved in bulk";
- the next review needs a new proposal (new fingerprint, new 24-hour expiry) from a new live fetch.

The agent says in its output how many items wait in the queue, so a short review cannot pass for a full one.

## 7. What this file does not do

It does not make the shortlist right. The gate checks that a yes is bound to exact content, scope and time. It
does not check whether my yes was a good judgment, or whether the job is a good fit for Aarav.

## Amendment v1.2 — after the run, 2026-12-13 about 20:50 Eastern (review finding 5)

The header says "one live fetch today". That was my choice before the run, and it contradicts this file's own A7, which
needs a fetch **after** each decision. The run made **three** fetches, each approved by me in chat before it ran:
- fetch 1, for the proposal;
- fetch 2, the re-check after my decision;
- fetch 3, the re-check after my recovery decision.

Each was 4 GET requests: 3 to the allow-listed boards and 1 to JS2's deliberately missing board. I did not amend this file
before fetch 2; the reviewer caught it. The rule from now on: **one fetch per step that needs fresh data, each approved by
me before it runs.** Nothing above this amendment was edited.
