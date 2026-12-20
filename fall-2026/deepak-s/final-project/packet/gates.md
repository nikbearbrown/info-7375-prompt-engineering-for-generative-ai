# Gates

INFO 7375 final project packet, document 5 of 10. It describes branch `final/info7375`. Started
Dec 17, 2026 and written by Claude Code. Every claim and line number was checked against the
files on Dec 19, 2026, at commit `5ada1d8`; app code is unchanged since `0cef1f3`. Whether Deepak
read this document himself is recorded in [audit-note.md](audit-note.md).

A gate here is a point where the system stops until a person or a rule in code lets it go on.
The product's gates come first: the teacher's three decisions, then the rules in code. The
project's own hackathon gates A to D are a separate list at the end.

Related: [action-surface-map.md](action-surface-map.md), [plan.md](plan.md) (contract 1),
[pre-mortem.md](pre-mortem.md), [evidence.md](evidence.md).

## Human gates in the product

There are three teacher decisions, all on the Author review page
(`apps/web/src/author/Review.tsx`). The model proposes and the teacher decides. Only a check
approves a part (`Review.tsx:3`).

### 1. The check of a part

| | |
|---|---|
| Who | The teacher or transcriber |
| What they see | The figure as uploaded and each part's row with its label and warnings (`Review.tsx:150-197`); a part's description in its edit box (`Review.tsx:503-508`); the tactile sheet preview (`Review.tsx:251-257`). The count of unchecked parts: "A student can touch a part only once you check it." (`Review.tsx:162`) |
| Approve | "Mark {label} checked" on a part's row (`Review.tsx:479-480`), or "Mark all parts checked", which asks for a confirmation and lists the parts that carry a warning first (`Review.tsx:164-187`) |
| Refuse | Delete the part, after a confirmation (`Review.tsx:523`). Or change it (rename, describe, merge, Fix outline), then check it as it is now |
| Defer | Leave it unchecked. It stays on the sheet, not touchable, and Explore names it in the intro (`packet/plan.md`, "How the teacher resolves a stale check") |
| What is recorded | The check edit in the `edits` table of `data/jobs.sqlite` (`services/api/app/pipeline/db.py:37`), with the view it was made on and each named part's fingerprint, set by the server only (`services/api/app/pipeline/edits.py:97-104`) |
| How it is bound to what they saw | The check carries the view: the draft's edit version and the sha256 of the regions.json and rules report the page rendered. A check on any other view is refused with 409 `view_stale` and nothing is stored (`_bind_check`, `services/api/app/figures.py:578`; `view_stale` at `:589` and `:599`). The server stores each part's fingerprint (label, description, outline pieces, merged members, parent, children; `services/api/app/pipeline/approvals.py:45-64`). A later change to the part makes the check stale (`check_state`, `approvals.py:122-136`) |
| Nested parts | A checked part is touchable only when every drawn child of it is touchable too (option A, `with_children_checked`, `approvals.py:92-112`) |

An accepted Fix outline approves nothing. The teacher checks the fixed part afterwards
(`services/api/tests/test_fix_api.py:118` and `:145`).

### 2. A merge proposal

| | |
|---|---|
| Who | The teacher |
| What they see | "Suggested merges": "These parts are drawn as one shape with no line between them.", then one button per proposal naming its parts and the suggested name, with the reason (`Review.tsx:199-214`) |
| Approve | Press the button. It merges every proposed part into the one that covers the most of the sheet, then gives it the suggested name (`Review.tsx:91-98`) |
| Refuse or defer | Do not press it. The parts stay separate |
| What is recorded | One merge edit per merged part and one label edit, in the `edits` table |
| How it is bound to what they saw | Not bound. A merge carries no view. It approves nothing: the merged part still needs a check, and a check made before the merge goes stale, since the fingerprint covers members and pieces |
| Stated limit | No undo for a merge, delete or check (`README.md`, Limitations; `docs/EDGE_CASES.md` E4) |

### 3. Publish

| | |
|---|---|
| Who | The teacher, "Publish for students" (`Review.tsx:280`) |
| What they see | The rules report before publishing, and the parts that will not be touchable, named in the publish area (`Review.tsx:272`). On a refusal: each violation in words (`Review.tsx:286`), or the parts that changed since they were checked, each with "Mark {label} checked" and "Leave {label} unchecked" (`Review.tsx:293-312`, the buttons at `:302` and `:305`) |
| Approve | Publish. The output of the latest edit version is copied into `data/published/<figure_id>/<n>/`, read-only and never overwritten (`services/api/app/figures.py:129-160`) |
| Refuse or defer | Do not publish. Nothing reaches Explore |
| What is recorded | `approvals.json` in the version: each touchable part's id, label, fingerprint and the view its check was made on (`approval_records`, `figures.py:262-284`; built at `:144-149`, written at `:150`), plus the `publications` table (`db.py:44`) |
| How it is bound to what they saw | Publish carries no view of its own. It publishes the output of the latest edit version, refuses with 409 `not_ready` while edits are still being applied (`figures.py:617-618`), and computes every refusal below on that exact output |
| Publishing again | Publishing again from the same job returns the version it already has (200); the code compares the job, not the output (`figures.py:620-621`). Any later job becomes a new version (201); earlier versions stay (`figures.py:619-621`; `services/api/app/routes/figures.py:157-160`) |

## Gates in code

| Gate | Where | Enforced in code |
|---|---|---|
| A live Meta call must be a row of the permission table (caller, model id, endpoint) | `services/api/app/meta/permissions.py`, checked first in `LiveCaller._admit` (`services/api/app/meta/live.py:242`) | yes, since code change 3 |
| A live Meta call needs `LIVE=1` in the process environment | `services/api/app/meta/live.py:247-248` | yes |
| A run stops at its live call cap | `services/api/app/meta/live.py:249-252`; per job `services/api/app/pipeline/s2_points.py:414`; Fix outline `services/api/app/figures.py:384`; questions `services/api/app/ask.py:340` and `:355` | yes |
| The $150 budget stops live calls | Each live call's worst case is held and checked before it is sent (`services/api/app/meta/live.py:253`; `services/api/app/meta/cost.py:74-93`). The meter starts from the ledger total (`services/api/app/meta/client.py:131`) | yes, since code change 2 |
| A teacher's check is bound to the draft the page showed | `_bind_check`, `services/api/app/figures.py:578`; `view_stale` at `:589` and `:599` | yes, since code change 1 |
| Publish refuses a sheet that breaks a tactile rule or has no rules report | `check_report`, `services/api/app/figures.py:219` (`rules_unchecked` `:227`, `rules_violated` `:235`) | yes |
| Publish refuses while any check is stale | `approval_records`, `services/api/app/figures.py:262` (`checks_stale` `:272`) | yes, since code change 1 |
| Publish refuses a sheet with nothing touchable | `check_touchable`, `services/api/app/figures.py:211` (`nothing_touchable` `:216`) | yes |
| Questions per Explore session, and per minute | `SessionCap`, `services/api/app/ask.py:287-306` (50 a session); the rate limits in `services/api/app/middleware.py:130-131` (refusal at `:184`) | yes |

The tests that hold these gates are listed in [evidence.md](evidence.md) under each code change.
The held-out cases H-PB-1 to H-PB-8 exercise the publish refusals
(`eval/heldout/deterministic-cases.md`; results in `evidence.md`).

## Stated limits

Both limits are Deepak's wording, which he asked on Dec 17, 2026 to be included exactly
(tracker rev 664). Under each, what the code shows.

- "The subject label (for example "Heart") is model-generated, is never shown to the teacher on the review screen, and is spoken without approval."
  - Not shown: no file in `apps/web/src/author/` refers to the subject. The label is in the
    draft's `regions.json` (`services/api/app/render/regions_json.py:170`), which the review
    page does not display, and in the `data-label` attribute of the silhouette path in
    `tactile.svg` (`services/api/app/render/svg.py:295`), which the review shows as an image
    (`apps/web/src/author/Review.tsx:253`), so the attribute is not visible text.
  - Spoken: Explore keeps the subject's silhouette, "where a finger on no part hears the
    subject's name" (`apps/web/src/explore/regionIndex.ts:73`, set at `:113-118`).
- "Line labels (for example "mitral valve") are model-generated and shown read-only under "For your information". The teacher cannot edit or refuse a line individually. The only refusal is to not publish."
  - Shown read-only: `forYourInformation` turns each line into a note
    (`apps/web/src/author/Review.tsx:398-413`), listed under "For your information"
    (`apps/web/src/author/Review.tsx:236-248`) with no button or field.
  - No edit: every edit op in `services/api/app/pipeline/edits.py` names a region, except
    `add`, which names a new part (`edits.py:128-130`); none names a line.
  - Spoken: Explore says a line's label when a finger crosses between the two regions it
    separates (`apps/web/src/explore/regionIndex.ts:111`).

## The project's hackathon gates A to D

These were gates on the build plan during the hackathon (Oct 26 to Nov 4, 2026), not gates in
the product. Their status is as recorded in `TRACKER.html` (`python3 scripts/tracker.py show`).

| Gate | Status | Evidence as recorded |
|---|---|---|
| A, day 1: models answer | pass | Spark, SAM and Voice returned real results; p50 and p95 in `spikes/`. SAM numbers are from point prompts; text-prompt part segmentation returned zero instances on line art. Realtime Voice untested |
| B, day 2: tracking is accurate | fail | `eval/gate-b/touch-test-2026-11-04T19-54-20-482Z.json`: mean 7.93 mm, p95 25.77 mm over 45 touches, against a target mean of 4 mm or less ([pre-mortem.md](pre-mortem.md)) |
| C, day 5: one figure end to end | pending in the tracker (never closed; the hackathon ended Nov 4), not met | The test needs the heart printed and traced; tracing was cut (d4-5). On a plain print, touch and spoken names were filmed Nov 4 (d5-5) |
| D, day 9: demo ready | pending in the tracker (never closed; the hackathon ended Nov 4), not met | No record of the demo-readiness checklist passing twice in a row live (d9-2 cut) |
