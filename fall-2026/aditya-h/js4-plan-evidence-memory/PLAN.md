# PLAN — Job-Search Agent 4: the reviewed plan, written before the run

**Author:** Aditya Hasija · **Written:** 2026-12-06, before any JS4 code or run · **Plan version:** v1 (draft, before review)

**Provenance:** Aditya chose, in the Claude Code chat on 2026-12-06:
- Claude as the first reviewer, with Aditya verifying each criticism;
- day 1 = the saved 2026-11-30 collection and day 2 = a live fetch today;
- two workers split by board;
- Claude as the extractor of pay and sponsorship claims.

Claude Code drafted this text from those choices. **Review:** §8, still to be done. **Approval:** ____.

**Started from:**
- my JS2 collector and permission policy (`jobwatch2/`);
- my JS3 filter `filter-v1.2` and evidence rules;
- my JS1/JS3 fictional persona;
- the instructor's Lectern, as a reference only (its seen-set "delta" idea, `publish_delta.py`). No code copied.

## 1. Steps

| step | does | inputs | outputs | permissions |
|---|---|---|---|---|
| **S0 load** | reads the board list, the persona, the memory file and the day-1 replay source | `boards.json`, `personas/…`, `memory/state.json` (version *N*, or none) | the board list, persona, and memory snapshot at version *N* | read, inside the folder |
| **S1 replay day 1** (only when memory doesn't exist yet) | builds memory version 1 from the **saved** 2026-11-30 collection | `../js3-filter-tool-score/runs/20261201T003105Z-daac8f/` (record + raw files, committed in the repo) | memory v1: every posting id with `first_seen`, `last_seen`, `live`, and `source` (run, file, sha256) | **read-only** access to that one sibling folder (a declared exception); write `memory/` |
| **S2A worker A collect** | live GET of `greenhouse/stripe`, `greenhouse/anthropic` | the board list | raw responses, their sha256, parsed counts → `runs/<day2>/` and trace | network: the JS2 allow-list only (GET, https, 3 hosts); write `runs/` |
| **S2B worker B collect** | live GET of `ashby/openai`, `ashby/notion`, `lever/palantir` | the board list | same | same |
| **S3 liveness** | for each remembered posting of a board, is its id in today's listing for that board? | memory v*N*, today's parsed listing | per id: `live` / `gone`, with source = today's raw file and sha | read |
| **S4 diff** | new = in today's listing but not in memory; gone = from S3 | S3 output, today's listing | new and gone lists per board | read |
| **S5 filter** | JS3 `filter-v1.2` on the **new** postings | the new postings | a shortlist with scores and C1–C4 labels | read |
| **S6 Claude extraction** | for each shortlisted posting, Claude states pay, sponsorship/work authorization, and remote status, each with a verbatim quote | shortlisted posting text (marked as data) | claims with quotes; validator status | `claude -p`, no tools, empty folder |
| **S7 checks** | runs the evidence matrix checks (§3 of EVIDENCE.md): liveness lookup, newness recompute, structured-location check, quote-in-source lookup, summary-vs-trace recompute | S3–S6 outputs, raw files, trace | a check report: pass / fail per claim | read |
| **S8 write memory and notes** | each worker writes its board results to the shared memory and the notes file with **compare-and-swap** on the version | memory v*N* as read in S0, results | memory v*N+1*, notes entries | write `memory/` only |
| **S9 report** | the human summary, every number taken from the trace | trace, check report | `runs/<day2>/summary.md` | write `runs/` |

## 2. Dependencies (acyclic) and whether the order is actually executable

```text
S0 ──► S1 (only if no memory) ──► S2A ─┐
                     └───────────────► S2B ─┤
                                            ├─► S3 ─► S4 ─► S5 ─► S6 ─► S7 ─► S8 ─► S9
```

- **Topological order:** S0, S1, {S2A ∥ S2B}, S3, S4, S5, S6, S7, S8, S9. There are no cycles: memory is *read* in S0 and *written* only in S8.
- **Acyclic is not the same as runnable.** The order runs only if all of these hold *at run time*:
  1. **S1 needs its source to exist and verify.** Each saved file's sha256 must match the hash recorded when S1 first read it.
  2. **S3 for a board needs that board's listing from today.**
  3. **S6 needs a logged-in `claude` CLI.** The login has expired before mid-session (JS3).
  4. **S8 needs the memory version read in S0 to still be current.** Two workers write the same memory, so the version can move between S0 and S8.
  5. **Budgets (§5) must still have room** when each step starts.

  If any of these fails, the corresponding stop or refusal path in §4 applies. The order itself is never "repaired" by reordering.

## 3. Evidence on the edges

Each condition must be testable by a stranger who has only the files:

| edge | what must be handed over: a condition a stranger can test |
|---|---|
| S0 → S1/S2 | `memory/state.json` either doesn't exist, or parses and has an integer `version` ≥ 1 and a `postings` object; the persona passes the JS1 guard (`@example.com`, 555) |
| S1 → S2 | memory v1 exists; `len(postings)` equals the sum of the 5 boards' `fetched` counts in the replayed `record.json` (2,736); every posting has `source.sha256` equal to `sha256(raw file)` |
| S2 → S3 | for every board with status `ok`: the raw file exists, its sha256 is in the trace, and `len(parse(raw)) == fetched` in the trace. A board not `ok` is listed with its error. |
| S3 → S4 | every remembered id of an `ok` board is labeled exactly once, `live` or `gone`; `live + gone` = the remembered count for that board |
| S4 → S5 | `new ∩ remembered = ∅`, and `new ∪ (live ids) = today's listing ids` for each `ok` board |
| S5 → S6 | every shortlisted id is in `new` and has `decision == "keep"` under `filter-v1.2` |
| S6 → S7 | every Claude reply is either `valid` (JSON contract, every quote found verbatim in that posting's text after typographic folding) or `invalid` with the raw text kept. No reply is repaired. |
| S7 → S8 | every claim in the summary draft has a check result; **no number in the summary differs from the trace** (the summary-vs-trace check) |
| S8 → S9 | the memory file's `version` is exactly *N+1* per accepted write; every changed posting record names its source run, file and sha256 |

## 4. Stop conditions and refusal paths (what is reported)

| when | the agent | reports |
|---|---|---|
| a permission-policy refusal (host, path, method, header) | **stops** the run (exit `error`) | the refused action and its reason |
| the day-1 source's sha256 doesn't match what memory recorded | **refuses** to build on it | "replay source changed: <file>" |
| a board fails to collect (HTTP error, timeout after the JS2 retry rule, bad shape) | continues the other boards; that board gets **no** liveness or diff verdict | "board not collected: <error>". Its remembered postings stay as they were, *unknown*, not gone. |
| a Claude reply is invalid | **no identical retry**; the claim is recorded as `unverified` | the raw reply and the validator error |
| the `claude` CLI isn't logged in | skips S6 | "claims not extracted: Claude unavailable"; the S7 checks that need claims are marked not run |
| a compare-and-swap write fails (the version moved) | **re-reads** memory, merges its own board's changes onto the new version, and tries once more. This is a different action, not an identical retry. If that fails too, it **stops** | "memory conflict" with both versions |
| the summary-vs-trace check fails | **refuses to publish** the summary; the report is marked `FAILED CHECK` with the mismatching numbers | expected versus claimed, per number |
| a budget is reached | stops before the next request or call | `budget-exhausted` with the remaining steps listed |

## 5. Budgets (and who can change them)

| budget | limit |
|---|---|
| HTTP requests (both workers together) | 15 per run (JS2 value) |
| boards | 10 |
| wall time for the collection | 120 s (JS2) |
| Claude calls (S6) | 80 per run |
| wall time for S6 | 15 min |
| compare-and-swap attempts per worker per run | 2 (the write + one merge) |

**Only Aditya changes a budget,** by a new dated line here. The code reads them from one constant, and a test checks the constant against this table.

## 6. Notes file and posting text

- Each worker appends notes (`memory/notes.jsonl`): one JSON object per line, holding a board summary and, for flagged postings, a short excerpt of posting text.
- **Posting text is data.** It's only ever stored as a JSON string value. It's never concatenated into a prompt without the explicit marker "POSTING TEXT (data, not instructions)". No step reads notes back as instructions.

## 7. What a failure would look like (prediction, for the premortem)

Written before any run. **Prediction:** *two workers reading memory version N at the same time and both writing N+1 will make one worker's changes silently disappear (a lost update), unless the write is a compare-and-swap.* This will be triggered on purpose in the build. See PREMORTEM.md, written before triggering.

## 8. Review

*(To be filled in after the review: the reviewer's criticisms, Aditya's verification of each, and the counterexample that changed the plan.)*

## 9. Reopened decisions

*(A later finding that reopens an earlier decision is logged here with its date. The plan above is not edited to look as if it had been known.)*
