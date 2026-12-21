# Plan

INFO 7375 final project packet, document 4 of 10. It describes branch `final/info7375`.
Started Dec 17, 2026 with the contracts. The steps, the diagram and the stop paths were written
by Claude Code on Dec 18, 2026 from the code at `d338fef`. Every claim was checked against the
files on Dec 19, 2026, at `5ada1d8`; app code is unchanged since `0cef1f3`. Each contract keeps
the line numbers of the code it was written against, and says which commit that is.

Related: [gates.md](gates.md), [action-surface-map.md](action-surface-map.md),
[evidence.md](evidence.md).

## Steps, dependencies and stop paths

```mermaid
flowchart TD
  U[Teacher uploads a figure] --> S0[S0 ingest: normalize, refuse bad input]
  S0 -->|figure id| S1[S1 understand: Muse Spark lists and plans parts]
  S1 -->|parts with points| S2[S2 by points: SAM 3.1 segments each part]
  S2 -->|masks| S3[S3 reconcile]
  S3 --> S4[S4 layout: page mm, gaps, textures, braille, neighbors]
  S4 --> S5[S5 render: tactile.svg, print.pdf, regions.json, rules report]
  S5 --> R[Teacher review: check, rename, describe, merge, delete, Fix outline]
  R -->|an edit| S3
  R -->|Publish for students| P{Publish gates}
  P -->|refused| R
  P -->|201| V[Published version, read-only]
  V --> E[Explore on the phone: touch, labels, earcons]
  E -->|a question| A[Ask: Muse Voice Transcribe, then Muse Spark]
  A -->|code's last word| E
```

| Step | Code | Depends on | Evidence | Stops or refuses when |
|---|---|---|---|---|
| S0 ingest | `services/api/app/pipeline/s0_ingest.py` | the upload | held-out H-S0-1 to H-S0-13 (`evidence.md`) | too large, wrong type, unreadable, wrong page, blank, blurry, too thin (415, 413 or 422) |
| S1 understand | `services/api/app/pipeline/s1_understand.py` | S0's image; grade band and page | `eval/plan/RESULTS.md` (live recordings) | a Meta call fails or is refused (permission table, `LIVE`, budget, call cap): the job fails at S1 |
| S2 by points | `services/api/app/pipeline/s2_points.py` | S1's plan | `eval/plan/RESULTS.md`; `eval/s2-bakeoff/` | the per-job call cap (`s2_points.py:414`), or a refused or failed call |
| S3 reconcile | `services/api/app/pipeline/s3_reconcile.py` | S2's masks; the teacher's edits | unit tests in `services/api/tests/` | no stop of its own |
| S4 layout | `services/api/app/pipeline/s4_layout.py` | S3's parts with the edits; S1's plan | unit tests; neighbors in `services/api/tests/test_neighbors.py` | no stop of its own |
| S5 render | `services/api/app/pipeline/s5_render.py` | S4's sheet | the rules report; held-out H-TR-1 to H-TR-14 | writes violations to the report; publish refuses them |
| Review | `apps/web/src/author/Review.tsx` | S5's draft | [gates.md](gates.md) | a check on a stale view: 409 `view_stale` |
| Publish | `services/api/app/figures.py:608-626` (`publish`) | the latest edit version's output | held-out H-PB-1 to H-PB-8 | `not_ready`, `rules_unchecked`, `rules_violated`, `checks_stale`, `nothing_touchable` (409) |
| Explore | `apps/web/src/explore/` | a published `regions.json` only | Gate B (`eval/gate-b/RESULTS.md`); the e2e scripts | an unchecked part is not touchable and is named in the intro |
| Ask | `services/api/app/ask.py`, `services/api/app/routes/ask.py` | the published version, the question | `eval/qa/RESULTS.md`; held-out H-AG and the 15 live questions | 50 questions a session, 2 calls a question, the rate limit; a malformed reply is 502 `answer_failed`; an off-figure or unsure answer is replaced by a fixed sentence |

A teacher's edit re-runs the pipeline with a per-stage cache. An accepted Fix outline re-runs
S3 to S5 only, with S0 to S2 from the cache (`services/api/tests/test_fix_api.py:105-113`).
Two edits call a Meta model: Fix outline, under its own cap, and a part added by name, which S2
segments with SAM (the permission row "S2 parts, the subject, a part added by name",
`services/api/app/meta/permissions.py:43`).

## The product contracts and when they were written

`docs/regions.schema.json`, `RULES.md` and `config/tactile_rules.yaml` are in the repository's
first commit, `8cf10c9` (Oct 24, 2026, 01:43 -0400). The code they govern came later the same
day: the regions models in `f435df1` (12:34, `services/api/app/models/regions.py` and
`apps/web/src/shared/regions.ts`) and the rules validator with its tests in `15d6759` (12:59,
`services/api/app/geometry/validate.py`, `services/api/tests/test_validate.py`). Source:
`git log --diff-filter=A` on each file, Dec 18, 2026.

## Contracts written before the implementation

Each contract below was committed together with its tests, before any implementation code.
Who wrote them: Claude Code wrote the contract text and the tests from Deepak's decisions, and
Deepak approved each commit. Asked on Dec 19, 2026, he first answered "I wrote them" (tracker
rev 647); shown that Claude Code's own write calls created the three test files, he chose
"Claude typed, I decided" (rev 648).
The tests are marked `xfail(strict=True)`; the implementation commit removes the mark, so a
test that starts passing early, or never passes, fails the suite.

### Contract 1: the check is bound to what the teacher saw

Tests: [`services/api/tests/test_gate_binding.py`](../services/api/tests/test_gate_binding.py).
Decisions: `TRACKER.html`, Dec 17, 2026, "INFO 7375: code change priority 1, gate binding",
"stale check rule", "merge after check", "seen view", "what counts as approval", "stale check
at publish", "approval records".

**Why.** Before code change 1 (Dec 17, 2026), a check was a part id in the edit log, and nothing ever removed it
(`annotations()` in [`services/api/app/pipeline/edits.py`](../services/api/app/pipeline/edits.py)).
Part ids are positions in S2's list (`reconcile.py`, `r{i+1}`). A probe on Dec 17 checked
`r1` on a letter-size job, then made an A4 job of the same figure: `r1`'s outline moved and it
stayed touchable. The published `regions.json` records nothing about what was reviewed.

**Inputs.**

- `PATCH /api/figures/{id}/regions/{rid}` with `{"op": "check", "also": [...], "seen": {...}}`.
  `seen` is required: `edit_version` (the draft's edit version), `regions_sha256` and
  `report_sha256` (the ETags of the exact `regions.json` and `report.json` responses the
  Author page rendered; the server already sends each file's sha256 as its ETag).
- New op `{"op": "uncheck", "also": [...]}`: the teacher withdraws a check (defer).

**Part fingerprint.** One function, `fingerprints(parts)` in a new module
`services/api/app/pipeline/approvals.py`, over plain part records (`PartView`: `id`, `label`,
`description`, `pieces` as polygons in mm, `members`, `parent`). For each part it returns the
sha256 of canonical JSON holding:

- its label and its description;
- the `polygon_mm` of every region piece of that part, sorted;
- the sorted ids of the parts merged into it;
- its parent's id;
- for each child, sorted by id, the child's id and a sha256 of the child's sorted pieces.

Parent and children are in it because what a finger inside the part hears changes when the
nesting changes: Explore takes the smallest region under the finger
(`apps/web/src/explore/regionIndex.ts`, lines 109 and 151), so a part's audible area is its
outline minus its children's. A child's geometry hash is in it because a child's outline fix
moves that area with no change to the parent's own fields. A part swallowed by a new parent
also changes its fingerprint, so its check clears, though its own outline and audible area did
not change. That is deliberately conservative: the teacher looks again. The result does not
depend on the order of the input. Texture, braille and neighbors are not in it: they can
change when another part changes, and the teacher does not approve them part by part.

**Outputs.**

- A check is stored with the fingerprint of each part it names, computed from the draft the
  teacher saw, and with `seen`.
- At render (S5), a part is checked, so `touchable` and `verified_by_teacher`, only when the
  latest check or uncheck naming it is a check, and that check's fingerprint equals the
  part's fingerprint now. Only a check approves. A rename, description, merge, added part or
  accepted Fix outline no longer marks a part verified.
- Option A (decided Dec 17, 2026, see below): a part with a fresh check is touchable only when
  every drawn child of it is touchable too, all the way down.
- A check is stale when the latest check or uncheck naming the part is a check and the
  fingerprints differ. This covers a later edit, merge, add or delete that changes the part,
  a pipeline re-run that changes it, and a part id that now names a different part.
- Publish writes `approvals.json` into the published version, next to `regions.json`, and
  lists it with its sha256 like the other files: `figure_id`, `version`, `edit_version`, and
  per approved part `part`, `label`, `fingerprint`, `seen`. `regions.json` schema version 3
  does not change; Explore never reads `approvals.json`.

**Refusals.**

| Case | Answer |
|---|---|
| A check with no `seen` | 422 `invalid_request` |
| A check that carries its own `fingerprints` (only the server sets them) | 422 `invalid_request` |
| A check sent while the latest edit is still being applied | 409 `not_ready` |
| A check whose `seen` is not the current draft (edit version, or either sha256) | 409 `view_stale`, nothing stored |
| Publish while any check is stale | 409 `checks_stale`, naming the parts |
| Existing refusals (rule violations, no report, nothing touchable, not ready) | unchanged |

**How the teacher resolves a stale check.** Check again (approve the part as it is now),
delete the part (refuse), or uncheck it (defer: it stays on the sheet, not touchable, and
Explore names it in the intro, as for any unchecked part).

**Option A: a parent waits for its children.** Explore speaks the smallest region under the
finger (`apps/web/src/explore/regionIndex.ts`, lines 109 and 151) and drops untouchable regions
when it loads a sheet (`apps/web/src/explore/loader.ts`, line 94). So a checked parent with an
unchecked child inside it would speak the parent's name over the child's area: a label the
teacher never approved for that spot. Under option A the parent is not touchable until every
drawn child is touchable. The rule is `with_children_checked` in
[`services/api/app/pipeline/approvals.py`](../services/api/app/pipeline/approvals.py), applied
in S5 after the fingerprint rule.

- **Cost.** Deferring a child defers its parent. A teacher who leaves one small part unchecked
  also loses touch on the part around it. Publish still goes ahead with the parts that are
  touchable; the Author page says on the parent's row which parts inside it wait for a check.
- **Exempt.** Spill suggestions (`s1`, ...) are drawn for the teacher and never touchable;
  S5 gives them no parent, `part_views` leaves them out, and `with_children_checked` ignores
  any id passed as a suggestion. The subject silhouette is a top-level field, not a region,
  and lines are not regions; neither is a child in this rule.
- **Which paths the tests exercise.** The synthetic figure has one nested pair, `r2` (inner
  core) inside `r1` (outer chamber), and no spill suggestion. The API test
  `test_a_checked_parent_waits_for_its_unchecked_child` exercises the parent waiting for an
  unchecked child, both becoming touchable once the child is checked, and the parent waiting
  again after the child is unchecked; `test_a_delete_never_moves_a_check_to_other_content`
  exercises deleting a checked child. Grandchildren, a parent cycle, a part added by the
  teacher as a parent, and the suggestion exemption are covered only by the unit tests in
  [`services/api/tests/test_approvals.py`](../services/api/tests/test_approvals.py), on plain
  records. No published demo sheet has nested regions, so no demo sheet shows option A.
- **Option B, the better future design, not built.** Explore would keep unchecked drawn
  regions in its index as silent holes: inside one it says nothing, or plays a short "not
  checked" tone, and the parent stays touchable outside the child. It is more exact, but it
  changes `loader.ts`, `regionIndex.ts` and the touch state machine, and needs its own
  vitest, keyboard and accessibility checks.

**Tests (15), as first written in `88b7173` (amended below for option A).** In [`services/api/tests/test_gate_binding.py`](../services/api/tests/test_gate_binding.py),
through the API in mock mode on the synthetic figure (10): a check without `seen`; a check on
an outdated view; the normal path, with the approval records in the published version; an
edit after a check; a merge into a checked part; a re-run after a check; uncheck, then
publish; only an explicit check approves; an edit to another part leaves a check standing; a
delete never moves a check to other content (check `r1`, `r3` and `r5`, delete `r2`, which is
`r1`'s child; `r1`'s check clears because its children changed, `r3` and `r5` keep theirs;
the synthetic figure has no `r4`, so `r5` stands in).

In [`services/api/tests/test_fingerprint.py`](../services/api/tests/test_fingerprint.py), unit
tests on part records with no SAM and no pipeline (5): sha256 and independent of input order;
each reviewed field changes the fingerprint; adding a child changes the parent's fingerprint
and not a bystander's; a child's outline fix changes the parent's; a part swallowed by a new
parent changes too, while a new part beside it changes nothing.

**Honest limit of these tests before the implementation.** Run on Dec 17, 2026 with the
xfail mark taken off (the code at `219bf15`), and rerun on Dec 19, 2026, which corrected the
first count: 2 fail on behavior, not 1, and 8 only at `seen`, not 9
([`evidence/raw/2026-12-19-88b7173-e69b2de-contract1-rerun.txt`](evidence/raw/2026-12-19-88b7173-e69b2de-contract1-rerun.txt)). Of the 15 tests:

- **2 fail on behavior as written:** `test_only_an_explicit_check_approves_a_part`: today a
  description, a rename and a merge make `r3`, `r5` and `r7` touchable with no check. And
  `test_a_check_without_the_view_it_was_made_on_is_refused`: a check with no `seen` is
  accepted (202), where the contract refuses it.
- **8 fail only at `seen`:** the other 8 API tests stop at their first `check` call with 422
  `check.seen: Extra inputs are not permitted`, because the field does not exist yet. That
  shows the interface is missing, not the behavior.
- **5 fail only at the import:** the unit tests stop at `ModuleNotFoundError: No module named
  'app.pipeline.approvals'`, because the module does not exist yet.
- Of the 8 that stop at `seen`, one was also run with `seen` left out of the request: the
  delete test fails on behavior (after `r2`, its child, is deleted, `r1` stays touchable). Its
  first assertion passes today: a delete does not renumber part ids (`apply_edits` removes
  the part and keeps the others), so no check moves to other content now. That part guards
  the rule after the change. The other 7 were not run that way.
- The re-run case is shown failing on behavior by the Phase 2 probe:
  [`packet/evidence/raw/2026-12-17-phase2-gate-probe.txt`](evidence/raw/2026-12-17-phase2-gate-probe.txt),
  probe B.
- A part id that comes to name a different part (S2 returns its parts in another order after
  a re-run) is not reproduced by any test: the mock replays one fixed order. The fingerprint
  rule covers it by construction, because the check holds the reviewed content, not the id.

**Contract amendment for option A.** Written after commit `88b7173`, following Deepak's
option A decision (`TRACKER.html` rev 510, Dec 17, 2026, "INFO 7375: nested parts (option
A)"), and committed before the implementation, with the same xfail(strict=True) marks.

- Under option A, `r1` alone is never touchable on the synthetic figure, because its child
  `r2` is unchecked. So five tests that checked `r1` alone now use `r3` and `r5`, which have no
  children: the normal path, the edit after a check, the re-run, uncheck, and the edit to
  another part. The delete test now also checks `r2`, so that `r1` is touchable before `r2` is
  deleted, and its clearing shows the fingerprint rule.
- Added to `test_gate_binding.py`: `test_a_checked_parent_waits_for_its_unchecked_child`
  (option A) and `test_a_version_published_before_approval_records_answers_404_for_them` (a
  version published before Dec 17, 2026 has no `approvals.json`; asking for it must be a 404,
  not a server error).
- New file [`services/api/tests/test_approvals.py`](../services/api/tests/test_approvals.py):
  five unit tests of the option A rule on plain records. Each imports the module inside the
  test, so the file collects before the module exists.

**Honest limit of the amendment, run on the code at `88b7173` on Dec 17, 2026** (the amended
tests copied into an export of that commit, run with no xfail mark; rerun on Dec 19, 2026 with
the same results, in the same raw file):

- The 6 amended tests and the 2 added API tests fail only at their first check, with 422
  `check.seen: Extra inputs are not permitted`. That shows the interface is missing, not the
  behavior.
- The 5 unit tests fail only at `ModuleNotFoundError: No module named
  'app.pipeline.approvals'`.
- One more test was written with the amendment and **passes** on the code at `88b7173`:
  `test_a_check_may_not_carry_its_own_fingerprints`. A check that sends its own `fingerprints`
  already gets 422 `invalid_request`, because the old check edit forbids any field it does not
  know. So it is not in this commit: it comes with the implementation, unmarked. It guards the
  rule after the change, when the check edit gains a `fingerprints` field that only the server
  may set.
- After the implementation: 13 API tests, 5 fingerprint tests, 5 option A tests.

**Added parts and a neighbor's outline.** An added part takes only pixels no other part
holds, or nests inside one part (`edits.py` docstring, lines 13 to 15 at `88b7173`, 16 to 18 today), so an add does not move
a neighbor's pixels as the code stands; when it nests, the parent gains a child, which the
unit test `test_adding_a_child_changes_the_parent_and_not_a_bystander` covers. An accepted
Fix outline runs S3 again, and S3 gives contested pixels to the smaller mask, which can change
a neighbor's polygon; `test_each_reviewed_field_changes_the_fingerprint` shows a change of
pieces changes the fingerprint. No API test builds either case end to end with the mock: it
has no recorded SAM answer for an added part or a new outline on this figure.

**Consequences, to change in the implementation commit.** The Author page sends `seen` with
each check (the ETags of the `regions.json` and `report.json` responses it rendered), and
"Mark X checked" sends a check where it sent a rename to the same label. A publish refused
with `checks_stale` lists the parts, each with "Mark X checked" and "Leave X unchecked" (the
uncheck op). `app/demo_sheets.py` replays its edits with the checks last and checks the merged
aortic arch (`r10`) by name, where version 4 counted its rename as a check, so the published
sheets keep the same touchable parts and the recorded question answers still match.
`ask_e2e.py` describes the two parts before Mark all parts checked. `explore_e2e.py` expects
one part fewer to be checked after its rename and its check, because the rename approves
nothing. `fix_e2e.py` and `plan_e2e.py` already press Mark all parts checked after the Fix
outline and the merge, so they do not change. Existing tests that check parts send `seen`;
tests that expected a rename, description, merge or accepted outline to make a part touchable
check it; the test that lists a published version's files gains `approvals.json`.

**Not covered.** The check binds a part to its fingerprint, not to the teacher's identity:
there are no accounts (`PLAN.md` section 10). Nothing proves a person looked at the screen;
the record proves which draft the page had loaded when the check was sent.

### Contract 2: the budget stop

Line numbers in this contract are for the code at `d3fe926`, as written before the
implementation. The implementation moved some: at `a0fc964`, `LiveCaller._admit` was at
`services/api/app/meta/live.py:227-243` and `LiveCaller._done` at `live.py:271-278`; today they
are at `live.py:234-255` and `live.py:283-290`.

Tests: [`services/api/tests/test_budget_stop.py`](../services/api/tests/test_budget_stop.py).
Decision: `TRACKER.html`, Dec 17, 2026, "INFO 7375: budget stop" (Deepak's Phase 2 answer
"Enforce it (small fix)", refined by his step 5 spec the same day: a worst-case check before
every live call; and by his answer of the same day that the meter starts from the ledger's
total, so a restart does not reset the budget).

**Why.** Found in Phase 2 (Dec 17, 2026, code inspection): `CostMeter.check()`
(`services/api/app/meta/cost.py:61`) is never called in `app/`; only the unit test
`tests/test_meta.py:116` calls it. A live call records its cost after the response
(`LiveCaller._done`, `services/api/app/meta/live.py:245-251`), so nothing stops a call before
it is sent. The cost module's docstring (`cost.py:1-3`) and `docs/SECURITY.md:38` describe a
budget stop that does not run.

**Inputs.** `LiveCaller.post_json`, `post_sse` and `post_multipart` gain a required
keyword-only argument `worst_case`: the call's largest possible price in cost meter units
(`input_tokens`, `cached_tokens`, `output_tokens`, `images`, `audio_seconds`). Required, so no
call site can leave it out.

**Rule.** In `LiveCaller._admit`, before the call counts against the run's cap and before
anything is sent, the meter prices `worst_case` for the model and refuses the call when that
price is more than what is left: the budget (`meta.budget_usd`, 150, in
`config/tactile_rules.yaml`) less what this process has spent, less the worst cases of calls
still in flight. A call that goes ahead holds its worst case until it ends. Then the hold is
released and the actual price is recorded from the usage, as today. A call that ends in an
error answer, a broken connection or a malformed body releases its hold and records nothing,
as today.

**Worst case for each call site.**

| Call site | Worst case | Exact? |
|---|---|---|
| S2 and Fix outline, `sam-3.1` | `images: 1` | yes: one image a call, priced per image |
| Spoken question, `muse-voice-transcribe-1.0` | `audio_seconds`: the clip's length rounded up, as the units function prices it | yes: known before the call |
| S1 list and locate, and answers, `muse-spark-1.3` | output: the call's `max_completion_tokens`; input: the request's text bytes plus a ceiling per image (below) | a bound, on the stated assumption |

**The Spark worst case.** Decided by Deepak on Dec 17, 2026 (AskUserQuestion, "Cap S1
output"). Why a cap is needed: the answer call already sends `max_completion_tokens` 2000
(`ASK_MAX_TOKENS`, `services/api/app/meta/live_client.py:55`), but the S1 list and locate calls
send none (`live_client.py:243-249` and `:256-262`), so their output has no bound the code
knows.

**No documented maximum.** Searched on Dec 17, 2026: every tracked text file (docs, spikes, the
Meta client, the recorded requests and responses) for a maximum output or completion token
count, a context window or a token limit for `muse-spark-1.3`. None exists. The Spark docs read
on Oct 24, 2026 give only team rate limits: "Limits: 3,000 RPM and 4M TPM per team"
(`spikes/muse-spark.md:23`). The only output caps in the repo are the ones this code sends
(`live_client.py:55`; `eval/qa/VOICE.md:93` and `:104`). So the worst case cannot be a
documented maximum times the output price, and the cap stays.

- Every Spark call sends `max_completion_tokens`: the S1 list and locate calls send
  `meta.spark_limits.s1_max_completion_tokens`, and the answer keeps `ASK_MAX_TOKENS`.
- `spark_worst_case(body, rules)` in `services/api/app/meta/live_client.py` gives the units:
  `output_tokens` is the body's `max_completion_tokens`; `input_tokens` is the UTF-8 length of
  `json.dumps(body, ensure_ascii=False)` with each image's data URL emptied, plus
  `meta.spark_limits.image_input_tokens` for each image. A body with no
  `max_completion_tokens` is refused (`ValueError`), not guessed.
- The cap joins S1's cache key, because a cap that cuts a plan short changes S1's answer.
- **Assumption, stated:** one token is at least one byte of text, so the request's bytes bound
  its text tokens. The image ceiling is an empirical bound from the ledger, not a documented
  limit.

**The numbers: empirical bounds from the ledger, not documented limits.** Approved by Deepak
on Dec 17, 2026 (AskUserQuestion, "25,000" and "8,000"; `TRACKER.html` revs 517 and 518). They
go into `config/tactile_rules.yaml` in the implementation commit. Derived on Dec 17, 2026 from
`eval/live/ledger.jsonl` and `fixtures/recorded/` by the script in
[`evidence/raw/2026-12-17-step5-ledger-bounds.txt`](evidence/raw/2026-12-17-step5-ledger-bounds.txt)
(no call made). Ledger line numbers count from 1.

Largest completion for each Spark call type (status 200, cache miss):

| Caller | Calls | Largest completion (tokens) | Ledger line |
|---|---|---|---|
| `ask` (answers) | 489 | 1,876 | 731 |
| `s1`, list | 8 | 2,633 | 292 |
| `s1`, locate | 8 | 12,220 | 293 |
| `latency_spike` (the S1 list request, Oct 29) | 10 | 2,498 | 70 |
| `s2_armav2` (an S2 Arm A v2 test tool; deleted in `6460df6`) | 7 | 7,915 | 107 |
| `s2_bakeoff`, list (`s2_bakeoff.py` today) | 3 | 3,120 | 36 |
| `s2_bakeoff`, points (`s2_bakeoff.py` today) | 3 | 1,789 | 37 |
| `s2_bakeoff`, name_regions (Arm B; its code deleted in `6460df6`) | 3 | 21,052 | 66 |
| `smoke` | 2 | 384 | 1 |

- `s1_max_completion_tokens`: **25,000**, at least 2× the largest S1 completion
  (12,220, line 293: the flower's locate call of Oct 30, 2026, also the costliest S1 call at
  $0.0566). It exceeds no known model limit: none is documented (above), and the only known
  limit is 4M tokens a minute per team. The calls the code can still make are all far under
  it: the bake-off tool today makes only list and points calls (largest 3,120, line 36). The
  21,052 of line 66 came from Arm B's naming call, whose code was deleted in commit
  `6460df6`; `s2_bakeoff.py:296` at `d3fe926` (`:301` today) says it "is recorded there too
  and never asked for now". 25,000 covers it, but not by 2×. The bake-off tool sends this same
  cap (Deepak, Dec 17, 2026, AskUserQuestion, "S1 cap 25,000"; `TRACKER.html` rev 519). His
  first answer, an own cap of 43,000, rested on my wrong statement that the tool still makes
  the 21,052-token call; he answered again once I corrected it.
- `image_input_tokens`: for each recorded Spark call with an image, prompt tokens minus the
  request's text bytes (counted as above), per image. On Dec 17, 2026, 110 recordings in
  `fixtures/recorded/` held a request body with an image (125 since the 15 held-out answer
  recordings of `d338fef`); the ledger lines hold no body, so only these can be
  counted. Largest: 3,571 (line 66, `bakeoff_japan_regions_name_regions.json`, Arm B's deleted
  naming call, 2 images, 8,300 prompt tokens, 1,158 text bytes). Largest from a product call, S1 or an answer: 2,824 (line
  310, `plan_japan_s1_list.json`). Ceiling **8,000**, at least 2× 3,571 (7,142). 74
  of the 110 came out at or below zero, so their text bytes alone exceed the whole prompt:
  all 73 answer recordings and the flower's locate call (line 293). Rerun on Dec 19, 2026: 89
  of 125 (the 88 answer recordings and the same locate call); the maxima are unchanged. Two of these recordings, `fixtures/recorded/private_brain_s1_list.json` and
  `private_brain_s1_locate.json` (a private test figure), are git-ignored (`.gitignore:27`), so a
  clone holds 108 and 123 of them, and 89 of its 123 at or below zero. Every figure is sent at
  2048 px on its longest side (`services/api/app/pipeline/s0_ingest.py:224`,
  `config/tactile_rules.yaml:40`), the size these calls used.
- At these numbers an S1 list call's worst case is 1,545 + 8,000 input tokens and 25,000 output
  tokens: $0.118, about twice the costliest S1 call in the ledger.

**Mock replay and the cap.** Mock mode finds a recorded answer by the
request, not by the cache key. `ReplayTransport._handle`
(`services/api/app/meta/record.py:182`) matches on method, path and the sanitized request body
(`:194`), and otherwise answers HTTP 599 "no recording" (`:198`). The mock wires it in at
`services/api/app/meta/mock.py:100-103`. None of the 12 S1 recordings (10 in a clone, without the 2 private ones) holds
`max_completion_tokens`; only the answer recordings do (`qa7_ask_*`, and since `d338fef` the
`heldout_ask_*` ones). Proof, Dec 17, 2026
([`evidence/raw/2026-12-17-step5-replay-proof.txt`](evidence/raw/2026-12-17-step5-replay-proof.txt)):
in a scratch copy with only the cap (25,000) added to both S1 requests and to S1's cache key,
`make demo-sheets` stopped at S1 with HTTP 599 on both eval figures, and `make eval` failed
(the plan eval got 599 on each of the 4 public figures; the question eval did not run, with no
published sheet). The unchanged copy passed both. So the cap as specified breaks mock mode, the
replay tests that run S1, and `make eval`. The dev tools that call Spark
(`services/api/app/meta/smoke.py:73`, `latency_spike.py:95`, `s2_bakeoff.py:207`, line numbers
at `d3fe926`) sent no cap either, and needed a worst case once it was required. Since `a0fc964`
all three send the S1 cap (`smoke.py:41`, `s2_bakeoff.py:151`, and `latency_spike.py` through
`s2_bakeoff.s1_list_body`).

Decided by Deepak on Dec 17, 2026 (AskUserQuestion, "Replay skips the cap";
`TRACKER.html` rev 516):

- When a request carries `max_completion_tokens` and a recording's body has none,
  `ReplayTransport` compares the bodies without the cap. It serves that recording only if the
  recording's `usage.completion_tokens` is at most the cap sent, so a replay never returns an
  answer the cap would have cut. Otherwise it answers 599, as now.
- A recording made with a cap (the `qa7_ask_*` and `heldout_ask_*` answers, 2000) still needs that same cap.
- Every other part of the body must still match exactly.
- The recordings and the committed eval results stay as they are. The recorded S1 answers were
  made with no cap; each is served under the cap only because it fits (the largest, 12,220, is
  under 25,000).
- The dev tools that call Spark (`smoke.py`, `latency_spike.py`, `s2_bakeoff.py`) send the S1
  cap and pass `spark_worst_case` of their body, like the product calls; their recordings
  replay under the same rule.
- Tests: [`services/api/tests/test_replay_cap.py`](../services/api/tests/test_replay_cap.py),
  3 tests. The existing replay tests and `make eval` then check the S1 recordings end to end
  with the cap sent.

**Refusals.**

| Where | Answer |
|---|---|
| `LiveCaller` | `BudgetExceededError`, naming the model, the call's worst case in USD, what is left and the budget. Nothing is sent, no ledger line, the call cap is not used |
| A pipeline job | job error code `budget` (`services/api/app/pipeline/runner.py:105`, unchanged) |
| `POST /api/ask` | 429 `budget`, not retryable, with a sentence that says the budget is used up |
| Fix outline preview | 429 `budget`, not retryable |

**A response cut at the output cap.** Added at Deepak's request in his step 5 review (Dec 17,
2026). The cap counts reasoning tokens too ("counting both visible output and reasoning
tokens", `eval/qa/VOICE.md:95-96`), and a live cap of 400 cut 3 of 12 answers (`VOICE.md:93`).

- **Today (code inspection, Dec 17, 2026).** No code in `services/api/app/` or its tests reads
  `finish_reason`. A cut S1 response whose content still parses is used as if whole
  (`live_client.py:224-234` parses the content and nothing else). A cut that does not parse
  fails as `stage_failed` with a JSON decode error. A cut answer that parses is returned and
  spoken (`live_client.py:370-376`). No recorded response in `fixtures/recorded/` reports
  `finish_reason` "length", so the tests below use real recorded responses edited to report
  the cut: fixture output, not a live cut.
- **What a normal completion reports.** Every recorded Spark response, 111 choices in
  `fixtures/recorded/` on Dec 17, 2026 and 126 on Dec 19 (with the held-out answers; 109 and 124 in a clone, without
  the 2 private ones), has
  `"finish_reason": "stop"` (for example
  `fixtures/recorded/plan_heart_s1_list.json:112`); the smoke spike saw the same
  (`spikes/muse-spark.md:46`, "`finish_reason: stop`").
- **The cut value is assumed.** No recording and no document in the repo shows what a cut
  response reports. The three live answers that a 400-token cap cut were not recorded
  (`eval/qa/VOICE.md:86`, "Not recorded"). "length" is assumed from the OpenAI-compatible
  shape the docs describe (`spikes/muse-spark.md:46`), not quoted. "The real API's signal for a response cut at the output cap" is a "Not checked"
  candidate in [audit-note.md](audit-note.md), for Deepak's sign-off.
- **Rule: two triggers, either one is a cut.** `LiveMetaClient` checks before reading the
  content, for the S1 list and locate calls and the answer: (1) `choices[0].finish_reason` is
  "length"; (2) `usage.completion_tokens` is at least the `max_completion_tokens` the request
  sent, whatever reason the response reports. Either raises `OutputCapError`, a
  `MalformedResponseError` in `services/api/app/meta/live.py`, naming the model, the call and
  the cap it sent. This holds even when the content parses. The second trigger does not
  depend on the assumed value.
- **Cost.** The ledger line and the meter are already written with the real cost by
  `LiveCaller._done` (`live.py:245-251`, the ledger line at `:250`) before the client reads the body. Unchanged.
- **A pipeline job.** `meta_failure` (`services/api/app/pipeline/runner.py:114`) maps
  `OutputCapError` to `meta_output_cap`, checked before `meta_malformed`, with a sentence that
  says Muse Spark stopped at its output cap and its answer was cut short. Not retryable: it is
  not added to `_RETRYABLE_JOB_ERRORS` (`services/api/app/figures.py:86`), because the same
  request would most likely stop at the cap again. The stage fails before its output is
  stored, so nothing is cached and the next job calls again.
- **A question.** `OutputCapError` is a `MalformedResponseError`, so `/api/ask` answers 502
  `answer_failed`, as for any unreadable reply (`services/api/app/routes/ask.py:83-84`).
  Unchanged.

**The budget across runs (Deepak's step 5 answer, Dec 17, 2026).** Every live call appends one
line with its cost to `eval/live/ledger.jsonl` (`services/api/app/meta/live.py:6-8`; the path,
`services/api/app/paths.py:14`; `Ledger.append`, `live.py:125-128`; `LiveCaller._done`,
`live.py:245-251`). The API process does too: `make_client` gives every caller one shared
`Ledger()` and one `CostMeter` (`services/api/app/meta/client.py:127-132`). So the meter starts
from that file's total spend, not from $0:

- `LiveCaller.from_env` and `make_client` build the meter from the ledger they append to: the
  sum of `cost_usd` over its lines. A failed call's `cost_usd` is null and counts 0.
- `make_client` names the ledger path as `LEDGER`, imported from `app.paths` into
  `client.py`, so a test can point it at a temporary file.
- Mock replay keeps its own empty ledger and its own meter (`mock.py:91`, `:98`): mock calls
  are free.
- The ledger's total on Dec 17, 2026: $5.42 ($5.416195) over 1,038 lines, one a cache hit, the
  last on Nov 4, 2026 (computed in this session). Since the 15 held-out questions of Dec 18,
  2026: $5.53 ($5.533716) over 1,053 lines. The ledger is committed, so a fresh clone starts
  from that total.

**Docs to correct in the implementation commit.** Each says a budget stop exists or runs:
`services/api/app/meta/cost.py:1-3`; `docs/SECURITY.md:38`; `packet/REQUIREMENTS-MATRIX.md:20`
and `:23`; and two review records, `docs/review/QA.md:300` and `:358`, and
`docs/review/TRIAGE.md:56` and `:90`. The review records are dated history: each line gets a
dated note under it and the review text stays as written (Deepak, Dec 17, 2026,
AskUserQuestion, "Dated note").

**Added beyond the spec, kept by Deepak (Dec 17, 2026, AskUserQuestion, "Keep it").** Calls in
flight hold their worst case. Jobs,
questions and Fix outline can run at the same time in one process, and without the hold two
calls could each pass the check and together pass the budget.
`test_calls_in_flight_count_against_the_budget` and
`test_a_failed_call_gives_back_its_share_of_the_budget` cover it.

**Tests (24).** 21 in [`services/api/tests/test_budget_stop.py`](../services/api/tests/test_budget_stop.py),
on `LiveCaller` with a mock transport that counts requests: every live call method requires
`worst_case`; a call over the remaining budget is refused with nothing sent, no ledger line
and the call cap unused, once for each method (3); a call under it goes ahead, once for each
method (3); the refusal names the model, the worst case, what is left and the budget; calls in
flight count; a failed call gives back its hold. Through the API: a question past the budget
and a Fix outline past the budget each get 429 `budget`. For Spark: the worst case is the
output cap plus the input bound, and a body with no cap is refused; every Spark call sends its
cap and passes `spark_worst_case` of its body; S1's cache key holds the cap. From the ledger: a
new `LiveCaller` from a ledger whose total is near the budget starts from that total and
refuses a call, with nothing sent and nothing appended; the client `make_client` builds for the
API starts from the ledger it writes to. A response cut at the cap: an S1 job whose list call
is cut fails at S1 with `meta_output_cap`, caches nothing (a second job calls again) and
leaves each call's full price in the ledger, once with content that parses and once with
content cut mid-string (2); an answer cut at the cap raises `OutputCapError` even though its
content parses, and the ledger keeps its full price (1); a recorded response edited only in its
usage, with completion tokens equal to the cap and its recorded "stop" kept, still raises
`OutputCapError` and an S1 job on it caches nothing (1). 3 in
[`services/api/tests/test_replay_cap.py`](../services/api/tests/test_replay_cap.py): a capped
request replays an uncapped recording whose completion fits under the cap; a recording the cap
would have cut is not served; a recording made with a cap still needs that cap.

**Honest limit of these tests before the implementation.** Run on Dec 17, 2026 with the xfail
mark taken off, on the code at `d3fe926`
([`evidence/raw/2026-12-17-step5-contract-tests-unmarked.txt`](evidence/raw/2026-12-17-step5-contract-tests-unmarked.txt)).
All 21 in `test_budget_stop.py` fail, and 1 of the 3 in `test_replay_cap.py`:

- **9 fail on behavior:** the question route and the Fix outline route do not catch
  `BudgetExceededError`, so it reaches the server as an unhandled error, not a 429; S1's cache
  key has no `max_completion_tokens` (`KeyError`); and both ledger tests find a meter that
  starts at $0 (`assert 0.0 == 149.99975`). Of the three cut tests, the S1 job with a cut that
  parses goes on to the locate call (`meta_unreachable` from the test's 500, not
  `meta_output_cap`); the S1 job with a cut mid-string fails as `stage_failed` with a JSON
  decode error; the cut answer is returned (`DID NOT RAISE`); and the usage-only cut is
  accepted, so the call goes on to locate and gets the test's 500 (`LiveCallError`, not
  `OutputCapError`).
- **12 fail at the missing interface:** the signature test finds no `worst_case`; 9 stop at
  `TypeError: ... got an unexpected keyword argument 'worst_case'`; 2 stop at `ImportError:
  cannot import name 'spark_worst_case'`. That shows the
  interface is missing, not the behavior; the Phase 2 inspection above is the evidence for the
  behavior.
- **1 fails on behavior in `test_replay_cap.py`:** a capped request gets 599 from an uncapped
  recording that fits (`assert 599 == 200`). It carries `xfail(strict=True)`.
- **2 pass today, by design, and carry no mark:** a recording the cap would have cut is not
  served, and a recording made with a cap still needs that cap. Today's replay already
  refuses both; they guard that the new rule stays this narrow.

**Corrections in the implementation commit.** Changes to tests written before it, each because
the test, not the code, was wrong or had to name the new argument:

- `test_a_call_that_would_pass_the_budget_is_refused_and_nothing_is_sent`: the contract left
  `SAM_CALL / 10` ($0.00025) in the budget. The voice case's worst case, 2 s of audio, is
  $0.0001, so the voice call rightly went ahead. The test now leaves a tenth of the voice
  call's worst case, less than all three. Before the implementation this test failed only at
  the missing argument, which hid the error.
- `tests/test_live_ledger.py` and `tests/test_live_record.py` (written before contract 2) pass
  `worst_case=FREE`, an empty worst case: they check the ledger and recordings, not the budget.
  The multipart record test used a made-up model id, "m", which the meter cannot price; it now
  uses the configured voice model.
- `tests/test_latency_spike.py`: the bake-off's S1 list body now carries the S1 cap, so the
  expected body is the recording's plus the cap.

**Stated limits (Deepak, Dec 17, 2026).**

- A figure that always needs more than 25,000 completion tokens at S1 cannot be processed. The
  teacher gets `meta_output_cap`, not a sheet.
- The meter reads the ledger total at startup. Two processes running at once can each spend up
  to the remaining budget.
- `eval/live/ledger.jsonl` is tracked in git. A live run from any clone starts from the
  committed total and appends to a tracked file.

**Not covered.** Spending the ledger file does not show: calls from another clone or machine,
or a ledger edited or deleted by hand. A call whose actual price comes
out above its worst case is still recorded at its actual price; the next call then sees less
room. Spending outside this repo's code, such as a request made by hand with the key.

### Contract 3: the permission allowlist

Tests: [`services/api/tests/test_allowlist.py`](../services/api/tests/test_allowlist.py).
Decisions: `TRACKER.html`, Dec 17, 2026: one module of allowed (caller, model id, endpoint)
pairs enforced at the Meta client choke point, the Contributor refusal kept, a test that every
call site goes through it (Deepak's Phase 1 answer); the four dev tools are named dev rows and
anything not in the table is refused (Phase 2); the table refuses ask plus SAM, with no
narrower interface (Phase 2). Line numbers are for the code at `a0fc964`.

**Why.** Before code change 3 (Dec 17, 2026), any code holding a `LiveCaller` could send any
model to any endpoint under any caller name. `LiveCaller._admit` (`services/api/app/meta/live.py:227-243`) checks the
recorder, `LIVE=1`, the call cap and the budget, never what is called. The only model rule is
the Contributor refusal in config (`services/api/app/config.py:166-175`).

**The table.** `services/api/app/meta/permissions.py` holds one table, `ALLOWED`. Each row is
a caller name, a model role (`spark`, `sam` or `voice`, resolved to its id from
`meta.models` in `config/tactile_rules.yaml`), an endpoint relative to the API base, and
whether it is a product or a dev row:

| Caller | Model | Endpoint | Kind | Call site |
|---|---|---|---|---|
| `s1` | spark | `/chat/completions` | product | S1 list and locate (`live_client.py:267`) |
| `s2` | sam | `/responses` | product | S2 parts, the subject, a part added by name (`live_client.py:318`, `:350`) |
| `fix` | sam | `/responses` | product | Fix outline (`live_client.py:350`, `kind="fix"` from `runner.py:546-548`) |
| `ask` | spark | `/chat/completions` | product | an answer (`live_client.py:412`) |
| `ask` | voice | `/asr/transcribe` | product | a spoken question (`live_client.py:382`) |
| `smoke` | spark, sam, voice | each model's endpoint | dev | `app/meta/smoke.py` |
| `latency_spike` | spark, voice | `/chat/completions`, `/asr/transcribe` | dev | `app/meta/latency_spike.py` |
| `s2_bakeoff` | spark, sam | `/chat/completions`, `/responses` | dev | `app/meta/s2_bakeoff.py` |
| `sam_diagnostic` | sam | `/responses` | dev | `app/meta/sam_diagnostic.py` |

Not in the table, so refused: `ask` with sam (Deepak, Phase 2), any other caller name, any
other model id (a Contributor id among them), any other endpoint.

**Rule.** `LiveCaller._admit` checks the table first: before the recorder check, `LIVE=1`,
the call cap and the budget, and before anything is sent. A call whose (caller, model id,
endpoint) is not a row raises `PermissionRefusedError`, a class of its own, naming the three.
Nothing is sent, no ledger line is written, the call cap is not used and nothing is held on
the meter.
`LiveCaller` takes the model ids from config by default (a test may pass its own
`MetaModels`). A model id holding "contributor" is refused with the Contributor reason, on
top of the config refusal, which stays as it is.

**Replay.** Mock mode replays through a `LiveCaller` on a `ReplayTransport`
(`services/api/app/meta/mock.py:93-101`), so the same table applies offline: a refused pair is
refused in mock mode before the transport is asked.

**One way in.** A static test reads every module under `services/api/app/` (Python's `ast`,
no import) and fails when:

- a call to `post_json`, `post_sse` or `post_multipart` is outside `app/meta/live.py`,
  `app/meta/live_client.py` and the four dev tools;
- `LiveCaller` is imported outside `live_client.py`, `client.py` (makes the API's client),
  `mock.py` (replay), `cache_check.py` (a dev check through `LiveMetaClient`) and the four
  dev tools;
- the Meta API host, `api.meta.ai`, appears outside `app/meta/live.py`.

**The log line.** A refusal writes one log line, on the logger `app.meta.permissions`,
naming the caller, the model id and the endpoint. It holds no key, no headers and no request
body.

**A refusal in the product.** No product call site sends an unlisted pair, and a test shows
it. A refusal would be a code error, so it keeps the code-error paths (Deepak, Dec 17, 2026):

- A job fails as `stage_failed` at its stage. The job's error message (`error_message`, from
  `jobs.fail` at `services/api/app/pipeline/runner.py:320`) holds the same detail as the log
  line: the caller, the model id and the endpoint.
- A request gets the server's 500 (`services/api/app/errors.py:71-74`). Its body says only
  that the request failed: code `internal`, message "Something went wrong.". It does not name
  the caller, the model or the endpoint.
- `PermissionRefusedError` is not a subclass of any Meta call error, so no route maps it to a
  Meta answer (for example `answer_failed` in `services/api/app/routes/ask.py:90`).

**Tests (24 cases in this contract; 2 more added in the implementation commit, below, 26 in
all).** In [`services/api/tests/test_allowlist.py`](../services/api/tests/test_allowlist.py).

- In the contract commit, marked `xfail(strict=True)` (9): the table is exactly the rows
  above; each kind of unlisted call (unknown caller, wrong model, wrong endpoint, a
  Contributor id) is refused with nothing sent, no ledger line, the call cap unused and
  nothing held, before the budget check, with no budget left (4); ask with SAM is refused; a
  refused pair is refused in mock replay; a refused call fails its job as `stage_failed` with
  the caller, model id and endpoint in the job's error message; a refused call in a question
  request is a 500 whose body is exactly the generic one. Each refusal test asserts the
  exception type, `PermissionRefusedError`, and exactly one log line from
  `app.meta.permissions` naming the three; and that no captured log holds the test key,
  "Bearer", "Authorization" or a marker string sent in every request body.
- In the implementation commit, unmarked (15), because they pass on the code at `a0fc964`:
  every row goes ahead (13), every product call site sends a listed pair (1), and one way in,
  the static test (1). They pass there because the code already makes only these calls from
  only these modules. They guard the implementation against refusing a listed call, and the
  code against a new way in.
- The existing `tests/test_config.py::test_a_contributor_model_is_refused` (:219) covers the
  config refusal and stays.

**Honest limit of these tests before the implementation.** Run on Dec 17, 2026 on the code at
`a0fc964` with every mark taken off
([`evidence/raw/2026-12-17-step6-contract-tests-unmarked.txt`](evidence/raw/2026-12-17-step6-contract-tests-unmarked.txt)):
9 failed, 15 passed.

- **1 fails at the missing interface:** the table test stops at `ImportError` (no
  `app.meta.permissions`).
- **8 fail on behavior:** with no budget left, the unknown caller is refused by the budget
  (`BudgetExceededError`), not the table; the wrong model and the wrong endpoint fail when the
  meter cannot price the worst case for that model (`ValueError`, no output price for SAM, no
  image price for Spark); the Contributor id fails as an unpriced model (`KeyError`); ask with
  SAM is sent (`DID NOT RAISE`); the mock replay asks the transport, which answers 599; the
  job's call is sent, so its error message names none of the three; and the question
  request's call is sent (1 request, where 0 is required). Each of the first four stops before
  sending, but for a reason other than the table, so the table's own check must come before
  the meter.
- **What already holds there:** the request test's 500 and its generic body pass at
  `a0fc964` (any unexpected error gets them); that test fails only on the request being sent
  and on the missing log line.

**How the implementation keeps the contract.** `services/api/app/meta/permissions.py` holds
`ALLOWED` (13 rows: 5 product, 8 dev), `allowed(models)`, `check()` and
`PermissionRefusedError`. `LiveCaller._admit` calls `check()` first
(`services/api/app/meta/live.py:242`), before the recorder check, `LIVE=1` (`:248`), the call
cap (`:249-252`) and the budget hold (`:253`). `LiveCaller` takes an optional `models`; by
default it uses the cost meter's, `CostMeter.models` (`services/api/app/meta/cost.py:65-68`),
which come from `meta.models` in config, so the prices and the table use the same ids.

**Corrections in the implementation commit.** Changes to tests written before it, each
because the test, not the code, had to keep to the new rule:

- `tests/test_live_ledger.py` and `tests/test_live_record.py` (written before contract 3) sent
  their calls under a made-up caller name, "t", which the table now refuses (11 tests failed
  with `PermissionRefusedError`; rerun on Dec 19, 2026:
  [`evidence/raw/2026-12-19-0cef1f3-old-caller-tests.txt`](evidence/raw/2026-12-19-0cef1f3-old-caller-tests.txt)). Each call now uses the listed caller for its model and
  endpoint: `s1` for Spark on `/chat/completions`, `s2` for SAM on `/responses`, `ask` for
  voice on `/asr/transcribe`. No assertion read the caller name.
- `docs/review/` holds no finding about unchecked callers, so it has no dated note.

**Direct calls to the Meta API (added in the implementation commit, Deepak's review, Dec 17,
2026).** The first static test, one way in, checks the `post_*` calls, the `LiveCaller`
imports and the host string. It does not see a module that reaches the API with its own
client and the base URL constant, `requests` or `urllib`. Deepak's condition for "met" on
requirement row 21: the static test must fail on any module outside `permissions.py` and
`live.py` that calls the Meta API host directly. Two tests were added:

- `test_no_module_calls_the_meta_api_directly`. Every module under `services/api/app/` but the
  gate is read with `ast`. It fails on an import of `requests`, `urllib.request`,
  `http.client`, `aiohttp`, `socket` or `websocket`; on an httpx request or client that is not
  in-process (an `ASGITransport` or `MockTransport` is in-process); on `DEFAULT_BASE` used
  other than as `LiveCaller`'s `base_url`; and on the host, `api.meta.ai`, or its env name,
  `META_API_BASE`, in the source. Import aliases are followed. Every other tracked Python file
  in `scripts/`, `spikes/`, `eval/` and `apps/web/`, tests apart, and every TypeScript file in
  `apps/web/src/`, may not name the host or its env name.
- `test_the_known_direct_callers_still_exist_and_still_name_the_host`, which keeps the
  exception list true.
- Shown on temporary modules, then removed
  ([`evidence/raw/2026-12-17-step6-direct-call-check.txt`](evidence/raw/2026-12-17-step6-direct-call-check.txt)):
  with a host string, both tests fail; with no host string (the base constant, an alias, an
  attribute, `urllib`, `requests`), one way in passes and the new test fails with 6 findings.
- The condition is not met for the whole repository: four pre-event spike files call the API
  directly (`spikes/meta_common.py`, `spark_spike.py`, `sam_spike.py`, `voice_spike.py`). They
  are the test's named exception, so row 21 reads "met for calls through the live client" and
  the gap is stated in `action-surface-map.md`, as Deepak set out.
- Stated limit: a static scan. A host or env name built at run time from pieces (for example
  `"META_API" + "_BASE"`) is not seen by the host check in files outside `app/`; inside `app/`
  the network import or the httpx client is still caught.

**Line numbers after the change.** The code at `5a44735` plus this commit moves
`LiveCaller._admit` to `services/api/app/meta/live.py:234-255` and the meter's check, hold and
release to `services/api/app/meta/cost.py:74-93`. The drafts `gates.md` and
`action-surface-map.md` and the requirements matrix now cite these lines. The line numbers
earlier in this contract are for `a0fc964`.

**A limit found in review, Dec 19, 2026** (finding F10 of the fresh-context review, which
Deepak judged "Genuine", tracker rev 631). The table checks the caller name, and the caller
name comes from the client method, not from the module that calls it: `segment` sends `"s2"`
(`services/api/app/meta/live_client.py:318`). `app/ask.py` holds the full client, so a
`segment` call from the question path would be admitted as the s2 row. Nothing in `app/ask.py`
calls `segment` today. The decision "the table refuses ask plus SAM" holds for a call sent as
caller "ask", which `test_ask_with_sam_is_refused` checks; it does not stop the question path
from reaching SAM through the client. Not fixed in code.

## Step 7: `make final-verify` and the fresh-clone fix

No contract. Deepak, Dec 17, 2026, verbatim (tracker rev 602): "No contract needed, since this
is scripting, but put a short spec in artifact.md first." The spec is in
[`artifact.md`](artifact.md). Git does not show which came first: the spec and the code were
first committed together, in `cecba32`. What changed:

- `eval/run.py`: when the question eval stops because its sheets are not in `data/` (the
  message ends "Run make demo-sheets."), `make eval` runs `make demo-sheets` once, says so, and
  runs the eval again. If demo-sheets fails, the row says "did not run" and names the command.
  `make eval` now exits 1 when a replay suite did not run, not only when it changed.
- `scripts/final_verify.py` and the `final-verify` target in the `Makefile`, as specified.
- `scripts/course_packet_validator.py`: the course repository's
  `lessons/15-supervised-capstone/code/main.py` at `fa20c708`, byte for byte after a header
  comment with its source URL, the commit and the upstream blob id; a test checks the blob id.
- `scripts/check_links.py`: the link checker.
- `scripts/test_final_verify.py` (12 tests), added to the pre-commit hook's list, and to the
  hook test's file list in `scripts/test_pre_commit.py`.
- Added after the review (Deepak, Dec 17, 2026): the draft guard, a `make final-verify` step
  that fails while any of the ten packet documents starts with "DRAFT, not final"
  (`drafts()` in `scripts/final_verify.py`; 2 more tests, 14 in all). Since Dec 19, 2026, 17:
three redaction tests came with `dc11762`.
