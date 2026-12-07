# First review of PLAN.md v1: Claude, 2026-12-06

| | |
|---|---|
| Plan reviewed | `PLAN.md` v1, commit `f5a8711d` (unchanged in this folder; v1 is preserved as `PLAN.md` until Aditya's verdict) |
| Reviewer | **Claude**, as the first reviewer the brief allows. A fresh Claude Code subagent (Opus 5.5) was given only the committed plan, the brief and the source files. It did not get the drafting session's notes or conclusions. It worked read-only: no network, no edits. |
| Verification of the review | the main Claude Code session re-ran each observed claim against the captures (§2). **Aditya has not yet verified anything in this file.** |
| Verdict | **open**: see [`VERDICT.md`](VERDICT.md) |

## 1. What the reviewer was asked (summary; local paths shortened to folder-relative)

- **Find in this plan:** (a) an input unavailable at the step that needs it; (b) a check that shares the generator's failure mode; (c) a memory update that infers something the evidence cannot establish.
- **For each:** quote the rule, give a concrete counterexample (observed in the saved captures where possible, and say so when it is hypothetical), the consequence, and a check a human can run before the run.
- **Then:** rank the findings, name the one that most changes the plan, and state old rule → new rule.
- **Data given:** `../js3-filter-tool-score/raw/`, `inherited/`, `../js2-loop-tools-diff/agent/`.

## 2. The reviewer's report, verbatim (received 2026-12-06)

> **The plan's factual claims hold up.** I ran read-only scripts on the captures and they match: 902/920 jobs with matching `meta.total`; 827 ids in both Databricks captures, 75 gone, 93 new; Figma 144; Notion 155 with only the keys `jobs` and `apiVersion`; S50's `location`, `isRemote: true`, `workplaceType: Hybrid`, "#LI-Onsite", the pay span, and no visa or sponsorship terms; 6866549002 with `first_published` 2023-09-01.
>
> The flaws are below, worst first. "Observed" means I saw it in the captures. "Hypothetical" means I did not.
>
> ### 1. (c) `closed_confirmed` is treated as final, but the data show postings coming back under the same id
> - **Rule (§6):** "`closed_confirmed` (Greenhouse per-job GET returned 404/410 at T)". Only `not_listed` is said to be "not terminal". Nothing covers a `closed_confirmed` id that shows up again.
> - **Observed:** 15 of the 93 ids new on Nov 10 had `first_published` before the Oct 30 capture. All 15 have `updated_at` after Oct 30. Examples:
>   - 6866549002, 6886281002, 8133691002 ("New Grad (2027 Start)" in Amsterdam, Berlin, Aarhus): `first_published` 2023-09-01 / 2023-09-01 / 2025-08-29, all with `updated_at` 2026-11-02.
>   - The Oct 30 capture passed the plan's completeness test (902 = 902) and still did not contain them.
>   - So a posting can be absent from a "complete" board and return 11 days later with the same id. Whether the per-job endpoint would have given 404 while it was absent is **hypothetical**.
> - **Consequence:** memory keeps "closed" for a posting that reopens. The digest's "closed" count overstates closures. The relist path is undefined for these ids.
> - **Human check:** in `js2_..._01_greenhouse_databricks_a1.json.gz`, list the ids missing from the js1 capture whose `first_published` is before `2026-10-30T21:38`. The result should be the 15 ids.
>
> ### 2. (a) R5 saves no response body, so its facts cannot carry the source the plan requires
> - **Rules:**
>   - §6: `source: {kind: liveness_get, file, body_sha256, pointer}` and "A fact with no source is not written".
>   - E13 records only "id, URL, status, utc".
>   - E14 re-opens each claim's source "by hash".
>   - E18 recomputes the diff "directly from raw captures".
> - **Problem:** R5's outputs are "per-id GET results in the trace". There is no body file or hash.
> - **Consequence:** one of two things happens.
>   - `closed_confirmed` and `unlisted_but_reachable` cannot be written, or E14 drops them as "source unresolved".
>   - Or the source rule is quietly relaxed.
>
>   Either way, E18 is bound to fail. The v0002→v0005 diff contains R5 states that no raw capture holds.
> - **Human check:** compare the R5 Outputs cell in the §2 table with the `source` schema in §6.
>
> ### 3. (a)+(b) Ashby `not_listed` has no check that fails differently, and its completeness rule is undefined for the first capture
> - **Rule (E10):** Ashby "`len(jobs)` ≥ 80 % of that board's previous complete capture".
> - **Undefined base case:** Nov 10 is Notion's first capture, so it has no "previous complete capture". If R1 cannot call it complete, Notion can never be complete at L1.
> - **Wrong deletions (hypothetical):** if the rule is read as "vacuously complete", an L1 response with 124 of 155 jobs passes. Up to 31 postings, possibly S50, would become `not_listed`.
> - **Same failure mode (b):** the only check is K1, which reads "same bytes". There is no K2 for Ashby.
> - **Consequence:** the running example's "listed / not listed" answer depends on a heuristic.
> - **Human check:** the Notion capture's top-level keys are `jobs` and `apiVersion`, with no `meta`.
>
> ### 4. (b)/(c) K4 just re-reads the field it is supposed to check
> - **Rule (§8):** generator `first_published`, check "K4: field lookup in the raw body". It is the same field, so it cannot fail differently.
> - **Also §6:** "It is new to the watch, not newly posted." The evidence cannot establish that.
> - **Observed:** 6866549002 is a 2027-start new-grad role. Its `updated_at` is 2026-11-02, and it was absent on Oct 30. For Priya's hiring cycle it was very likely just (re)opened; the 2023 date belongs to a reused requisition.
> - **Human check:** the `first_published` and `updated_at` fields of 6866549002.
>
> ### 5. (b) E8 checks the endpoint against the very inference K2 is meant to test
> - **Rule (E8):** the endpoint "behaves" only if one id absent since Nov 10 returns 404/410.
> - **Problem:** "absent ⇒ gone" is the claim K2 is supposed to test. If that id returns 200 because it was relisted or is reachable but unlisted (§6 defines that state), R5 is skipped for the whole run instead of recording the result. The calibration is also a sample of one each way.
> - **Budget gap:**
>   - The observed rate is 75 absences in 11 days, about 6.8 per day.
>   - Straight-line extrapolation (hypothetical) gives roughly 180 Databricks absences by early December.
>   - The R5 budget is "≤ 30".
>   - The plan does not say which 30 are checked, so the "closed" count is a selection of unknown bias.
>
> ### 6. (a) R9 needs a version that may not exist
> - **Rule (§5 walk, step 12):** R9 reads "v0002 and v0005".
> - **Problem:** R5 can be skipped (E8), or a watcher can exit 4. Unlike R6, R9 has no "or skipped" path, so its input is missing.
>
> ### 7. (b, weaker) K3 and the generator both key on the posting id
> - **Rule (§8):** K3 "reads captures, not memory state". But it takes its list of captures from "memory's source list", and it keys on id exactly like the generator.
> - **Observed:** gone id 8569522002 and new id 8569533002 are both "Lakebase Sales Specialist" in "Stockholm, Sweden". The plan would record one `not_listed` and one `new_to_watch` for what is probably one reposted job, and K3 would pass both.
>
> ### 8. (b, weak) K5 and K6 cannot catch errors in what they compare
> - **K5:** checks only the primary `location`. 42 of 155 Notion postings have non-empty `secondaryLocations`. S50's is empty, so it is not affected.
> - **K6:** 91 of 155 Notion postings are `isRemote: true` with `workplaceType: Hybrid`. The rule will flag most of the board as `conflicting`, which suggests `isRemote` means something other than "fully remote". The check applies the same rule it is checking, so it cannot catch that rule being wrong.
>
> ---
>
> ### The one finding that most changes the plan: #1
>
> - **Old (§6):** "`closed_confirmed` (Greenhouse per-job GET returned 404/410 at T)", final, with only `not_listed` able to revert.
> - **New:** record `gone_at_T`: a dated observation with its body saved under `raw/live/liveness/` and hashed. It is never final. If the same id appears in a later complete capture, it moves to `listed` (`relisted`) and the earlier 404 fact is kept with its date. The digest may say "returned 404 on <date>", never "closed".
>
> Adopting this also fixes #2, because R5 then has to save and hash the bodies it cites.

## 3. Verification by the main session (2026-12-06), before proposing anything

Re-run with a separate read-only script, not the reviewer's.

| # | Claim | Result | Notes |
|---|---|---|---|
| 1 | 15 of 93 ids new on Nov 10 were first published before the Oct 30 capture; all 15 updated after it; Oct 30 is 902 = 902 | **confirmed** | 15/15. Also `8908544002`: first published 2026-10-26, absent Oct 30, present Nov 10. **Partly overstated:** v1 does not say `closed_confirmed` is terminal. It defines a way back only from `not_listed`, and is silent about the rest. The flaw is that silence, plus the word "closed". The per-job 404 during an absence is **hypothetical**, as the reviewer says. |
| 2 | R5 has no body or hash, but §6 requires one | **confirmed** by reading v1's §2 R5 row, §6 and E13 | |
| 3 | Notion has no `meta`; Nov 10 is its first capture, so E10's base case is undefined | **confirmed** (top-level keys `apiVersion`, `jobs`) | The 124-of-155 truncation is hypothetical. |
| 4 | K4 re-reads the field it checks; "not newly posted" goes beyond the evidence | **confirmed** | 6866549002: `updated_at` 2026-11-02, title "(2027 Start)". "Very likely just (re)opened" is the reviewer's inference. I record it as *consistent with*, not established. |
| 5 | E8 requires the 404 that K2 is supposed to test | **confirmed** by reading E8 | The "≈ 180 absences by December" figure is an extrapolation, not data. The point about choosing which 30 ids to check stands. |
| 6 | R9 has no skipped-R5 path | **confirmed** by reading v1 §5 step 12 and the R9 row | |
| 7 | The Stockholm pair | **confirmed** (8569522002 gone, 8569533002 new, same title and location) | "Probably one reposted job" is not established. |
| 8 | 42/155 Notion `secondaryLocations` non-empty; 91/155 `isRemote: true` + Hybrid | **confirmed** (91 counted in the drafting session's earlier scan) | |

## 4. What this review proposes (Aditya decides each one)

**Δ1: memory records observations, not conclusions.** This covers findings 1, 2, 4 and 5, which have one root.
- **v1 rule:**
  - states say what a posting *is* (`closed_confirmed` from a 404), and only `not_listed` can revert;
  - "It is new to the watch, not newly posted", written from `first_published` and checked by K4 re-reading that same field;
  - R5 keeps no body;
  - E8 requires an absent id to return 404.
- **Counterexample (observed):** `6866549002`, `6886281002`, `8133691002` and 12 more Databricks ids. Each was absent from the complete Oct 30 capture, present on Nov 10 under the same id, first published before Oct 30, and updated after it.
- **Consequence under v1:**
  - a posting can reopen after memory has called it closed, with no defined way back;
  - the digest would call just-reappeared 2027-start roles "not newly posted";
  - R5 facts would have no source.
- **v2 rule:**
  - memory holds dated, sourced observations (`in_complete_capture@T`, `absent_from_complete_capture@T`, `per_job_get@T` with the saved body's sha256);
  - nothing is terminal, and any later presence is `relisted`, with the absence window kept;
  - there are no "closed" or freshness claims; employer timestamps are stored verbatim with their meaning marked "not established";
  - E8 requires only a 200 for a listed id and records whatever the absent id returns;
  - new planted wrong versions M8 and M9.
- **Exact change:** [`PLAN_v1_to_v2_PROPOSED.diff`](PLAN_v1_to_v2_PROPOSED.diff); full text in [`PLAN.v2-PROPOSED.md`](PLAN.v2-PROPOSED.md).
- **Reviewer's version vs this one:** the reviewer proposed a `gone_at_T` state. I proposed the more general "observations only" rule, because the same 15 ids also defeat v1's freshness claim (finding 4), not just its closure state.

**Δ2: Notion completeness needs a base case and says what it cannot show.** Finding 3. **Not drafted** into v2; proposed separately.
- **v1 rule (E10):** Ashby is complete if `len(jobs)` ≥ 80 % of the previous complete capture.
- **Problem:** Nov 10 is Notion's first capture, so there is no previous complete capture to compare against.
- **Proposed:**
  - the first capture of an Ashby board is `complete: unverifiable` (a baseline only);
  - an absence on an Ashby board is reported as "not in the Notion response of T (completeness unverifiable: no count in the response)";
  - the evidence matrix states that no check for Ashby absence fails differently from K1.
- **Effect on the running example:** S50's answer can be "present at T" with confidence. An absence can only be reported, never relied on.

**Noted, not proposed as plan changes yet:**
- **Finding 5 (budget):** R5 should check absent ids in a stated order, such as shortlist ids first, then ascending id, and report how many were not checked.
- **Finding 6:** R9 should diff the last version that exists and state which steps were skipped.
- **Finding 7:** reposts under a new id are a known limit. The agent will not merge ids. It can list same-title, same-location pairs as "possible repost (not established)".
- **Finding 8:** report `secondaryLocations`. Treat `isRemote` as an Ashby field whose meaning is not established, rather than as a conflict.

## 5. Check you can run yourself before the run (read-only)

From `fall-2026/aditya-r/js4-plan-evidence-memory/`:

```bash
python3 -I -c 'import gzip,json;L=lambda f:json.load(gzip.open("../js3-filter-tool-score/raw/"+f));a=L("js1_20261030T213823Z_greenhouse_databricks.json.gz");b=L("js2_20261110T232115022Z_01_greenhouse_databricks_a1.json.gz");A={j["id"] for j in a["jobs"]};B={j["id"]:j for j in b["jobs"]};print("Oct30 meta.total",a["meta"]["total"],"jobs",len(a["jobs"]),"| Nov10 meta.total",b["meta"]["total"],"jobs",len(b["jobs"]));[print(i,"in Oct30:",i in A,"| Nov10 first_published",B[i]["first_published"],"updated_at",B[i]["updated_at"],"|",B[i]["title"]) for i in (6866549002,6886281002,8133691002)]'
```

**Expected,** if the counterexample is real:
- `Oct30 meta.total 902 jobs 902`, so the Oct 30 capture was complete by v1's own test;
- each of the three ids `in Oct30: False`, with a 2023 or 2025 `first_published` and a 2026-11-02 `updated_at`.

**Not checked by anyone yet:** whether Greenhouse's per-job endpoint returns 404 for a posting that is temporarily absent. That needs the network, which the plan does not allow before your verdict (E9).
