# Review of PLAN.md (JS4), first reviewer, 2026-12-06

## 1. The verbatim-quote rule makes some claim types impossible to support

**Section:** §4, edge S7 → S10, together with S6's claim types (live, new, location/remote, sponsorship, pay).

**Counterexample:**
- **"new" claims.** S6 claims `new = true` for Greenhouse id `4012345`. That claim rests on the id being *absent* from Day 1. No verbatim text in any raw bytes can show that something is absent. So every true "new" claim fails the edge condition, or gets marked "not supported".
- **"not stated" claims.** A posting says nothing about pay. The claim `pay = not stated` has nothing to quote, for the same reason.
- **JSON escaping.** The raw bytes contain `"Boston \u2013 Remote"` or `"https:\/\/..."`. A quote taken from the parsed text is `Boston – Remote`, which is not a byte substring of the raw file. A correct "supported" verdict then fails the edge.

**Change:**
- Give each claim type its own evidence form:
  - presence claims: a JSON path plus a value from the *decoded* JSON;
  - absence claims ("new", "not stated"): the full id set or field list that was searched, plus its SHA-256.
- State that "verbatim" means verbatim after JSON decoding, with the file hash named.

## 2. The S4 count identity breaks on the very boards §5 says to handle, and failed edge checks have no action

**Section:** §4, edge S4 → S5/S6; §3 "If missing" table; §5.

**Counterexample:**
- Day 2: Ashby answers `ok` with zero postings. §5 says to mark it suspect and *not* record its postings as gone, so gone = 0 and still-there = 0.
- The edge requires gone + still-there = Day 1 count = 33, and 0 ≠ 33. The plan's own correct behaviour fails its own edge check.
- The same happens for a board that returns 404: it has no Day 2 count at all.
- More generally, §5 says what happens for hash mismatch, policy refusal, budget, stale write, a failed claim, and a bad summary. It says nothing for:
  - S3 → S4 count mismatch,
  - an S6 source pointer that does not resolve,
  - a claim with no verdict,
  - a notes version mismatch.
- Nobody can tell whether the run should stop, refuse, or continue.

**Change:**
- Apply the S4 identity only to boards that are `ok` and non-empty.
- Require the diff to list excluded boards with a reason.
- Add one §5 row per edge in §4: "edge X fails → stop / refuse step Y / continue and mark Z", with the report text.

## 3. SHA-256 is defined two incompatible ways

**Section:** §4, edges S1 → S4/S7 and S2 → S3/S7; §2 S2 outputs.

**Counterexample:**
- S1 hashes the *decompressed* bytes. S2's edge hashes "the raw file", and the stored file is `*.body.gz`.
- If JS2's `raw_sha256` is the hash of the body, then `sha256(foo.body.gz)` never equals it, so every `ok` board fails the S2 edge.
- If instead the trace hashes the gzip file, the value depends on the gzip header, which holds an mtime and a filename. Recompressing identical bytes gives a different hash, so a stranger re-checking cannot reproduce it.

**Change:** Define one rule in both edges: `raw_sha256 = SHA-256 of the decompressed response body`. Check that JS2's record actually used this rule before S1 relies on `ff2a4167…`.

## 4. The seconds budget's scope is undefined, and the Claude budget has no exhaustion path

**Section:** §6; S9; §5.

**Counterexample:**
- **Scope.** "Seconds: 120 per run." If "run" means the JS4 run, S9's 60 `claude -p` calls at about 10–20 s each need 600–1,200 s, so S9 can never finish. If it means S2 only, S9 and the rest have no time limit at all.
- **Exhaustion.** Say the shortlist is 45 postings and 20 replies fail the JS1 validator. Any re-ask pushes past 60 calls. §5 has no row for "Claude budget exhausted": nothing says whether the remaining postings are skipped, reported, or count as "not run".
- **Unconfirmed.** The Claude budget is still "for me to confirm", so the run as written has no approved limit for S9.

**Change:**
- State which steps each budget covers. Add a separate time budget for S9.
- Add §5 rows for "Claude calls exhausted" and "S9 time exhausted", reporting the postings not scored.
- State that rejected replies are not re-asked, or that a re-ask counts against the 60.
- Block S9 until the budget is confirmed in **Changes**.

## 5. The shortlist and posting text are not produced by any step that feeds S8/S9

**Section:** §2, S6 outputs and S8/S9 inputs; §3 graph.

**Counterexample:**
- S6's only output is `claims.json`, but S8 and S9 take "shortlist (S6)" as input. The shortlist's file, format, and size are never defined.
- S9 must put the posting text into the prompt, and that text exists only in S3's output. There is no S3 → S9 edge, and S6 → S9's condition says nothing about text.
- An implementation that follows the plan exactly can give Worker B ids with no descriptions. Claude's "judgment" would then rest on nothing, and no edge would catch it.

**Change:**
- Make S6 output `shortlist.json`: the ids plus the filter v1.1 result per id.
- Add the edges S3 → S8 and S3 → S9 with the condition: "every shortlisted id has its full posting text, and that text's SHA-256 matches the bytes in the S3 output."

## 6. The stale-write retry is incoherent and contradicts the S5 edge

**Section:** §5, stale-write row; §4, edge S5 → S10.

**Counterexample:**
- S5 reads memory v7. Something else writes v8, and S5's write naming v7 is refused.
- The plan says "re-read, recompute the diff". But the diff is Day 1 vs Day 2 and does not depend on memory, so recomputing it gives the same diff. The new v8 facts are never merged, and the write either loses them or is the same payload again, which is the retry the assignment forbids.
- If the retry succeeds, the memory is at v9. The edge requires "exactly 1 more than before S5", which is now ambiguous: is the baseline v7 or v8?
- "may try once more … or stops" lets the agent choose freely, so a stranger cannot test which outcome is correct.

**Change:**
- On a stale write: re-read v8, merge S4's diff into v8's facts (per-board, per-id rules stated), and write naming v8.
- If that write is also stale, stop and report both versions.
- Redefine the edge as: "the final version = (the version last read) + 1, and the history contains every version in between."

## 7. The "live" check is not independent and can be fooled by substring matches

**Section:** P2; S7 ("by a method different from the one that made it").

**Counterexample:**
- Under P2, S6 calls a posting live because its id is in the Day 2 list. S7 can only check that against the same Day 2 list, which is the same method on the same data.
- If S7 implements the check as "the id appears verbatim in the raw bytes", the claim `live: 4012345` is "supported" by the text `40123456`, or by `4012345` inside another posting's `absolute_url`.

**Change:**
- State honestly that the live check is a consistency check, not independent evidence.
- Implement it as a lookup of exact equality on the decoded `id` field at the top-level jobs array. Never use a byte search.

## 8. The "independent count" of ids will over-count, and duplicate ids are not handled

**Section:** §4, edges S3 → S4 and S4 → S5/S6.

**Counterexample:**
- **Over-counting.** The obvious parser-free count is a regex for `"id":` in the raw bytes. Greenhouse jobs carry nested `departments[].id` and `offices[].id`, and Lever has `categories` objects. The regex returns, say, 2,031 for 677 jobs, so the edge fails on correct data. Tuning the regex until it matches defeats the independence.
- **Duplicates.** If a board lists the same id twice (for example, once per location), the parser counts 305 entries. The set-based diff gives new + still-there = 304, so the S4 identity fails, or the count silently means something else.

**Change:**
- Define the independent count precisely, for example `jq '.jobs | length'` per board using a tool other than the parser.
- Define all diff counts as counts of *unique* ids, and report duplicates as a separate number.

## 9. The notes edge does not test coverage, and the notes writer is unspecified

**Section:** §4, edge S8/S9 → S10; S8/S9; §3 (the "deterministic" claim).

**Counterexample:**
- **Coverage.** Worker A writes notes for 3 of 40 shortlisted postings and crashes. Version rose by 3, 3 writes were accepted, and every note names its worker. The edge passes.
- **Writer rules.** Versioning, stale-write rules, and history are defined for memory (S5), not for `notes.json`. "Version rose by exactly the writes accepted" has no defined writer behind it.
- **Determinism.** Running S8 then S9 in sequence fixes the write order, but `claude -p` output is not deterministic. Calling the notes "deterministic" is wrong, and a re-run will not reproduce them.

**Change:**
- Require: "every shortlisted id has exactly one Worker A note, and either a Worker B note or a recorded rejected or not-run status."
- Give the notes writer the same versioned-write and stale-refusal rules as S5, and say so in §5.
- Replace "deterministic" with "deterministic order; Worker B content reproducible only from the saved replies".

## 10. Summary numbers from notes and memory cannot be recomputed from the listed sources, and the planted error has no expected outcome

**Section:** S10; §4, edge S10 → done; S7 ("Includes the planted error").

**Counterexample:**
- **Unrecomputable numbers.** The summary will report counts such as "Worker B rejected 4 replies" or "memory now holds 1,120 postings". The recomputation draws only on the trace, diff, and `checks.json`. Those numbers either go unchecked or make the refusal fire on a correct summary.
- **Planted error.** The planted error is never named. If S7 marks it "supported", nothing in the plan says that is a failure, so the run passes.

**Change:**
- Add `notes.json`, the memory history, and the raw Claude reply folder to S10's recomputation inputs.
- Require the recomputation to be code separate from the summary writer.
- Write the planted error into the plan: which claim, its wrong value, and the expected verdict "not supported". Add a §5 row: "planted error not caught → refuse the summary."