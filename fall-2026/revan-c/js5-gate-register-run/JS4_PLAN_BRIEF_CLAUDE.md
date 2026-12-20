# JS4 design brief (Claude, 2026-11-28). This is not PLAN.md

I wrote this so Revan can write PLAN.md. **It is not the plan.** PLAN.md is Revan's: Revan writes it and commits it before any JS4 code runs, and then Claude reviews it as first reviewer. Revan verifies each of the review's criticisms. Every "Decide:" line below is open. SOURCES.md should cite this file as Claude's contribution.

Fixed by Revan on 2026-11-28:
- PLAN.md: Revan writes it, Claude reviews it.
- Two days: day 1 is the saved JS2 snapshot `evidence/js2/2026-11-10T06-33-08Z_*.body`, replayed and **labeled seeded**. Day 2 is a live GET of the same three boards, run after PLAN.md is committed.
- Two watchers, one per ATS: **W-GH** (klaviyo + duolingo, Greenhouse) and **W-LV** (patchmypc, Lever). Both use the JS3 filter v1, and both write to one notes file.

Facts from the repo that the plan can rely on (I checked them on 2026-11-28):
- The snapshot has 149 / 61 / 5 postings (klaviyo / duolingo / patchmypc). The same counts are in `jsfilter.filter.EXPECTED_COUNTS`.
- Greenhouse jobs have `id, title, location.name, content, absolute_url, updated_at, first_published`. They have **no structured pay field**, so pay can only come from the `content` text. Lever postings have `salaryRange` and `workplaceType`.
- JS2 already enforces an exact-URL allow-list, GET only, no redirects, a 4-request / 45 s budget, and an 8 s timeout (`jsloop/policy.py`, `jsloop/budget.py`). Its seen-state `state/js2/seen_ids.json` has **no version**, so JS4 needs a new state file rather than a change to that one.

---

## 1. Steps the plan has to name (a suggested order; Revan decides)

| # | Step | Input | Output | Permission |
|---|---|---|---|---|
| S0 | Preflight | config, allow-list, budgets | ok / `error` | read config only |
| S1 | Load day-1 (seeded) | snapshot bodies | observations labeled `seeded` | read `evidence/js2` |
| S2 | Fetch day-2 (live), per watcher | allow-listed URLs | raw bodies + sha256 | network GET (allow-list), write `evidence/js4` |
| S3 | Parse + filter (per watcher) | raw body | postings + JS3 fates | none |
| S4 | Extract claims | postings | claim records with excerpt + field path | none |
| S5 | Check claims (the evidence matrix) | claims + raw body | pass/fail per claim | read raw bodies; **Decide:** per-posting liveness GETs or not |
| S6 | Propose memory write (per watcher) | checked claims, version read | write request `(expected_version, ops)` | none |
| S7 | Commit memory write | write request | new version, or **rejected stale** | write `state/js4` only, with an approve flag |
| S8 | Diff day 1 → day 2 | two versions | diff report | write `runs/js4` |
| S9 | Summary + planted-error check | trace, summary | report; any mismatch → refuse | write `runs/js4` |

**Decide:** is "acyclic" also "runnable" here? For example, S7 for W-LV depends on the version that W-GH's S7 produced. Running both watchers in parallel is acyclic, but one of them will always hit a stale version. That is a good thing to write down as the answer to "is this order executable?". The order is acyclic, but it is runnable only if the stale-write rejection carries a defined next step (re-read, then re-propose once), not an identical retry.

## 2. Edge evidence: suggested testable conditions

- S2→S3: HTTP 200; body sha256 recorded and the file saved before parsing; the parser's count is >0 and equals the count of `id`s in the raw body.
- S3→S4: every posting has a non-empty `id`, `title`, and `url`, and the fates add up to the total.
- S4→S5: every claim carries `(board, id, field_path, excerpt)`, and the excerpt is a substring of the raw body after normalization.
- S5→S6: every claim marked `supported` names the check that passed. Claims that fail are not written as facts.
- S6→S7: `expected_version` equals the version the watcher read at its start.
- S9: every number in the summary equals the same number recomputed from the trace. Otherwise the run status is `refused`, not `finished`.

## 3. Claim → check matrix (Decide: Revan fills in the "why it fails differently" column in their own words)

| Claim | Producer | Candidate check | What it catches |
|---|---|---|---|
| still live | memory says seen and not gone | presence of `id` in the day-2 live listing (or a per-job GET, which then needs new allow-list entries) | closed postings that memory still calls live |
| new | memory diff | recompute set difference from the two raw bodies, not from state | state corruption / lost writes |
| location / remote | parser `location.name` / `workplaceType` | excerpt lookup in raw body at field path | JS2's Lever `workplaceType` bug class |
| work authorization / sponsorship | keyword hit in content | excerpt must contain the phrase; negation window ("not able to sponsor") | "mentions sponsorship" read as "offers sponsorship" |
| pay | regex on content / `salaryRange` | recompute range from raw field; currency + period present | wrong posting's pay, hourly vs annual |
| counts in summary | summary writer | recompute from trace | **planted "42 vs 99" error** |

The assignment requires at least three checks to be run. The planted-error case can be a seeded summary in which one count (for example new postings on klaviyo) is changed by hand. The check must refuse that summary.

## 4. Memory

- A suggested file is `state/js4/postings.json` with `{version, written_at, written_by, records{board:id → {status, first_seen, last_seen, facts[], source}}}`.
- Every fact carries a `source`: `seeded:evidence/js2/...body#sha256` / `live:evidence/js4/...body#sha256` / `derived:<check name>`.
- The revision rule is compare-and-swap: a write states `expected_version`. If the file's version differs, the write is rejected and logged, and the file is unchanged. **Decide:** after a rejection, does the watcher re-read and re-propose once, or stop and report?
- Fresh-is-not-true: after day 1, memory says `live` for every snapshot posting. If day 2 lacks an id, the record becomes `gone (live:…)`. The case to show is one posting where memory, **before** day 2, said live but the source says gone.

## 5. Two watchers, independence, premortem

- Honest independence statement (Decide wording): the two watchers see **different data** but run **the same rules and code**. A bug in `jsfilter` hits both of them. They are not two opinions about any single posting.
- Premortem candidates. **Revan picks one and writes it in PLAN.md before the run.** That is the order the assignment's honesty rule requires.
  1. Lost update: both watchers read v1, and the second write overwrites the first watcher's records. The design should reject it as stale.
  2. Cross-board ID collision: two boards share an id, and one record overwrites the other. Keying records as `board:id` should prevent it.
  3. Notes injection: a posting title or description contains a newline plus a fake notes record (for example a line that marks other postings gone). The notes must store it as an escaped string, with no new record created.
  4. Partial write: a crash mid-write leaves a truncated file. Atomic rename should prevent it.
- Injection as data: no model reads the notes in this design, so the risk is **structural** (the notes format being parsed as commands), not a prompt. Say that plainly.

## 6. Budgets and stops (Decide: numbers, and who can change them)

- JS2's budget was 4 requests / 45 s. Day 2 needs 3 requests, or 3 plus N if per-job liveness GETs are chosen.
- The JS2 exits are `finished / incomplete / budget-exhausted / error`. JS4 probably adds `refused` (the summary failed its check, or a write was rejected twice).
- A failed check is never retried identically. The plan should say what changes before a second attempt, or that there is none.

## 7. Counterexample from review

This has to come from the actual review of Revan's PLAN.md. I will not supply one in advance.
