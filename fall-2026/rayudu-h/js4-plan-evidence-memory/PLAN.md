# PLAN.md: one search run of Job-Search Agent 4

**Version 1, Dec 6, 2026. Written before any JS4 code or run.**
- **Who decided:** Hemanth delegated the content ("today is the due date, work on js4 please"), so every choice below is **Claude's recommended default, accepted by delegation**. Section 8 records that, the review, and every change after it.
- **Starting point:** JS3 at commit `879f70e`, copied unchanged as `32c2de8`. That includes FILTER.md v1.2, the JS2 loop and policy, the MCP server, and the three live snapshots of Oct 31, Nov 7 and Nov 20.

**What a run does.** Two **workers** watch the boards and write to one shared **notes file**, the agent's memory:
- worker **A**: Greenhouse (Anthropic);
- worker **B**: Ashby (Notion and Perplexity).

A run finds what is new and what is gone since the notes were last written. It filters with FILTER.md v1.2, asks Claude to state claims about each newly kept posting, **checks every claim** against the source, and only then writes the notes and the report.

**The two days:**
- **Day 1** is a **REPLAY**: the agent run over the saved live response of **Nov 20**.
- **Day 2** is a **live** run on **Dec 6**.

The notes start empty before day 1.

## 1. Steps

| Step | Who | Input | Output | Permission |
|---|---|---|---|---|
| **S0** Read the notes | each worker | `memory/notes.json` | the entries and their **version V** | read inside this folder |
| **S1** Fetch the boards | A: `greenhouse:anthropic`; B: `ashby:notion`, `ashby:perplexity` | the board list (`boards.json`) | the raw response per board, gzipped, with SHA-256 | HTTPS GET to the JS2 allow-list only (`boards-api.greenhouse.io`, `api.ashbyhq.com`); writes under `runs/` |
| **S2** Parse | each worker | raw bytes | postings `{key, title, location, text, url}` | none |
| **S3** Filter | each worker | postings, FILTER.md v1.2 | a decision per posting | read FILTER.md |
| **S4** Diff against memory | each worker | today's keys (from **S2**, not from any report), the notes from **S0** | **new** (today, not in notes), **gone?** (in notes as listed, not today), **still listed** | none |
| **S5** Liveness check | each worker | every **gone?** key, at most 15 per run | `live` / `gone` / `unknown` per key, with the HTTP status | GET on the allow-listed hosts only |
| **S6** Claims (the producer) | Claude, `claude -p`, one call per posting | each **new and kept** posting, at most 10 per run | per posting: location/remote, sponsorship, pay and experience required, each with a verbatim quote | no tools; the posting text goes in as data |
| **S7** Checks (evidence matrix, section 3) | code | the claims from S6, the source text, and the S4/S5 results | per claim: `verified` / `contradicted` / `unverified` | none |
| **S8** Write the notes | each worker, one at a time | **V** from S0, its entries, the S7 results | the notes at version **V+1**, or a **stale-write rejection** | write `memory/` only, and only if the current version is still **V** |
| **S9** Report | the run | the notes, S4, S7 | `runs/<id>/report.md` with counts and claims | write under `runs/` |
| **S10** Reconcile | code, independent of S9 | the report, the trace, the raw files | `ok`, or a list of numbers that differ | none |

## 2. Dependencies (no cycles), and whether the order can actually run

```
S0 ─────────────────────────────┐
S1 → S2 → S3 → S4 → S5 ───────────┼→ S8 → S9 → S10
               └→ S6 → S7 ────────┘
(once per worker; the two workers run S0–S7 independently; S8 is serialized by the version check)
```

**Acyclic:** every arrow points to a later-numbered step.

**Runnable is a separate question:**
1. **S4 needs memory from an earlier run.** So day 1 must run (and write the notes) before day 2. On the very first run the notes are empty, so S4 reports every posting as new. That is a baseline and is labeled as one.
2. **S5 needs network budget.** With the 15-key cap and 3 boards, a run makes at most 3 + 15 + 3 retries = 21 requests, under the budget of 25.
3. **S6 needs Claude.** If `claude -p` is unavailable, S6–S7 are skipped and the report says the claims are unchecked. It never invents claims.
4. **S8 for two workers is only runnable because of the version check.** Without it, the order of A's and B's writes would decide what survives. That is the premortem in `PREMORTEM.md`.

## 3. Evidence on the edges: what each step must hand to the next

Each condition can be tested by a stranger from the files.

| Edge | Condition |
|---|---|
| S1 → S2 | HTTP 200; the raw file exists; its SHA-256 matches the trace; the body parses as JSON with a jobs list |
| S2 → S3 | every posting has a non-empty key, title and URL; the number of postings equals the length of the parsed jobs list |
| S3 → S4 | one decision per posting, and FILTER.md's SHA-256 is recorded |
| S4 → S5 / S6 | new = today's keys minus the notes' keys, **recomputed from the raw file** by S10; new ∩ gone? = ∅ |
| S5 → S8 | every **gone?** key has a status; `gone` needs HTTP 404 from the source or absence from a full, non-empty board listing; `unknown` is never written as `gone` |
| S6 → S7 | every claim has a verbatim quote, or is labeled "not stated" |
| S7 → S8 | every claim carries a check result; `contradicted` or `unverified` claims are written with that status, never as fact |
| S8 → S9 | the notes version went from V to V+1, and the history log has one entry for that write |
| S9 → S10 | every number in the report is recomputed from the trace and the raw files and is equal |

## 4. Stop conditions and refusal paths

**A failed check is not retried identically.**

| When | The agent | Reports |
|---|---|---|
| A board fails (4xx, timeout after one retry, bad JSON, an empty list where the notes had postings) | stops **for that board**; doesn't diff it and doesn't write it | "no result for *board*", never "nothing new" (the JS2 error policy) |
| The S5 budget is used up | stops checking liveness | the unchecked keys stay **"listed when last seen"**, never "live" |
| An S7 check fails | **declines to state the claim**; it doesn't re-ask Claude the same question | the claim as `contradicted` or `unverified`, with the source quote |
| S8 finds a newer version (a stale write) | **re-reads** the notes, **recomputes** its changes on top, and tries once more; on a second rejection it **refuses** | the rejection and both versions |
| S10 finds a mismatch | **refuses to publish** the report | each number that differs: the report's value against the recomputed one |
| The request, Claude or time budget runs out | stops | `budget-exhausted`, and what was left undone |
| Text from a posting looks like an instruction | nothing happens: posting text is **data** wherever it goes (S6 input, notes field `untrusted_text`) | — |

## 5. Budgets (per run), and who can change them

| Budget | Limit |
|---|---|
| HTTP requests | 25 |
| Liveness lookups (S5) | 15 |
| Claude calls (S6) | 10 |
| Wall clock | 300 s |
| S8 retries after a stale write | 1 |

**Who can change them:** only Hemanth, by a dated edit to this file committed before the run that uses the new number.

## 6. The claims, and the check for each (the evidence matrix in brief)

The full matrix, with the failure each check catches, is in `EVIDENCE.md`.

| Claim | Produced by | Checked by | Why the check fails differently |
|---|---|---|---|
| still live | memory (seen before) | S5: a lookup at the source (job endpoint or full listing) | memory only knows the past; the source knows now |
| new | S4 set difference | S10 recount from the raw files | the report could be miscounted or edited; the raw files can't |
| location / remote | Claude (S6) | the structured `location` field, plus a verbatim quote | Claude reads prose; the field is the employer's own data |
| sponsorship | Claude (S6) | the quote, found verbatim, plus the JS3 conflict rule | a model can summarize "we do sponsor… however…" as "yes" |
| pay | Claude (S6) | a regex over the source text for the stated range | Claude can round, convert or invent; the regex reads the digits |
| experience required | Claude (S6) | FILTER.md R17's years reader (`score.years_asked`) | a different reader of the same text: code, not a model |

## 7. One counterexample the review found (filled in after the review)

To be completed after the review in section 8.

## 8. Decisions and review log

| When | What | Who |
|---|---|---|
| Dec 6, 2026 | Plan v1, all defaults | Claude; delegated by Hemanth |
