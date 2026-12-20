Frozen on Dec 18, 2026, with Deepak's model questions (`eval/heldout/model-questions.md`), in one
commit, before anything ran on them. SHA-256 hashes of both files are in `eval/heldout/MANIFEST.sha256`.
Prepared by Claude Code on Dec 17, 2026. Deepak's own cases are D1 to D5 (H-TR-6, H-TR-7 and H-TR-9 to
H-TR-12). After freezing, a case that fails is reported as a failure, not fixed quietly.

# Held-out set: the deterministic layer

Each case is an input and the outcome the code should give, read from the code at `cecba32`
(file:line in each section; no file under `services/api/app`, `apps/web/src` or `config`
changed between `cecba32` and `33e4199`, the commit before the freeze). None needs a model or the network: the API runs on the mock
client, the intent parser and the answer guard are plain functions. The expected outcomes are
Claude Code's reading of the code; a case whose expectation is wrong will show as a failure too,
and the report will say which it was.

These cases were written by Claude Code after the implementation, from its reading of the code.
They show whether the code matches that reading. They are not independent validation; Deepak's
model questions are the independent part.

Checked against the development tests on Dec 17, 2026: no case below uses the same input as a
development test. The cases that did, and what replaced them, are listed in "Duplicate check" at
the end. Several cases still exercise the same check as a development test with a different
input; those are named there too.

## S0: upload rejections (`services/api/app/pipeline/s0_ingest.py`, statuses in `services/api/app/errors.py:16`)

| ID | Input (to `POST` upload, page 1 unless named) | Expected |
|---|---|---|
| H-S0-1 | `fixtures/heart.png` saved as TIFF (starts `II*\0`) | 415, code `unsupported_type`, "Upload a PNG, JPEG or PDF file." (`:86`) |
| H-S0-2 | A HEIC photo from an iPhone | 415, code `unsupported_type` (`:86`; only PNG, JPEG and PDF signatures are read, `:35-39`) |
| H-S0-3 | The JPEG signature `FF D8 FF` padded with zero bytes to 10,485,761 bytes (10 MiB plus 1) | 413, code `too_large`, "The file is over 10 MB." (`:199-200`; `max_upload_mb: 10`, `_BYTES_PER_MB` 1024 x 1024, `:40`) |
| H-S0-4 | A PNG, 1200 x 900, every pixel RGB (240, 240, 240) | 422, code `blank` (`:217-218`; range 0, at most 16) |
| H-S0-5 | `fixtures/heart.png` after a Gaussian blur with sigma 5 px | 422, code `blurry` (`:219-223`; `config/tactile_rules.yaml:44` notes 4 px blur at 0.09 to 0.13 against `min_sharpness` 0.15) |
| H-S0-6 | A PNG, 4000 x 100, black lines on white | 422, code `too_thin` (`:213-216`; 100 x 2048 / 4000 = 51 px, under 64) |
| H-S0-7 | `fixtures/heart.png` saved as JPEG, sent with page 3 | 422, code `bad_page`, "An image has one page. Leave the page number at 1." (`:205-207`) |
| H-S0-8 | A two-page PDF sent with page 3 | 422, code `bad_page`, "The PDF has 2 pages. Pick one of them." (`:118-124`) |
| H-S0-9 | The first 4 KB of `fixtures/heart.png` only (a cut file) | 422, code `unreadable`, "The image file could not be read." (`:105`) |
| H-S0-10 | At the threshold. The JPEG signature `FF D8 FF` padded with zero bytes to exactly 10,485,760 bytes: `max_upload_mb: 10` (`config/tactile_rules.yaml:41`) times 1024 x 1024 | Expected from Claude Code's reading of the code: not `too_large` (the check is `>`, `:199`); 422, code `unreadable`, "The image file could not be read." (`:104-105`) |
| H-S0-11 | At the threshold. A PNG, 3200 x 100, white with black horizontal lines 4 px thick every 10 px across the full width. Its short side at the normalized size is exactly 64 px: 100 x 2048 / 3200, with `normalize_max_side_px: 2048` (`config/tactile_rules.yaml:40`) and `MIN_SHORT_SIDE_PX` 64 (a code constant, `:60`) | Expected from Claude Code's reading of the code: not `too_thin` (the check is `<`, `:213`); the upload is accepted, 202 |
| H-S0-12 | At the threshold. `fixtures/heart.png` given to `ingest(data, 0, rules.pipeline)` with `s0_ingest.sharpness` replaced by a function that returns exactly 0.15, the `min_sharpness` (`config/tactile_rules.yaml:43`). An image that scores exactly 0.15 cannot be found without running the scorer before the freeze, so this case checks the comparison, not the scorer | Expected from Claude Code's reading of the code: not `blurry` (the check is `<`, `:220`); `ingest` returns without an error |
| H-S0-13 | At the threshold. A PNG, 1200 x 900: the left half RGB (240, 240, 240), the right half RGB (224, 224, 224). Its intensity range is exactly 16, `_BLANK_RANGE` (a code constant, `:54`) | Expected from Claude Code's reading of the code: 422, code `blank`: the check is `<=` (`:217`) |

## Tactile rules (`services/api/app/geometry/validate.py`, limits in `config/tactile_rules.yaml`)

Each input is a sheet built by hand: page `a4`, grade band 9 to 12 unless named, square areas
given as (x, y, side) in mm from the top left corner of the A4 figure area (25.4, 25.4, width
159.2, height 246.2), no parents, no textures unless named. Textures listed in the sheet's key
carry their meaning and earcon from `config/explore.yaml`. The expected result is the list
`validate_sheet` returns (`:343`).

| ID | Sheet | Expected |
|---|---|---|
| H-TR-1 | Areas "m" (0, 0, 30) and "n" (33.0, 0, 30): 3.0 mm apart | one violation, rule `min_gap`, regions m and n, measured 3.0, limit 3.2 (`:108`, `:130`; `min_gap_mm: 3.2`) |
| H-TR-2 | Areas "m" (0, 0, 30) and "n" (33.3, 0, 30): 3.3 mm apart | no violation |
| H-TR-3 | Area "e" (135.2, 50, 30): its right side is 6 mm past the figure area | one violation, rule `inside_page`, region e, measured 180 mm2 (`:87-88`) |
| H-TR-4 | Three areas all with id "q": (0, 0, 30), (50, 0, 30), (100, 0, 30) | one violation, rule `ids`, region q, measured 3, limit 1 (`:46-47`) |
| H-TR-5 | Area "g" (0, 0, 30) with texture `grid`; the key lists only `dots` | one violation, rule `texture_unknown`, region g (`:184-185`) |
| H-TR-6 (Deepak's D4) | Grade band K to 5; areas at (0, 0, 22), (34, 0, 22), (68, 0, 22) with textures `dots`, `lines`, `grid`, all three in the key | At the threshold. Expected from Claude Code's reading of the code: no violation: 3 is `max_area_textures_lower_grades` (`config/tactile_rules.yaml:11-12`), and the rule fires only above the limit, `count > limit` (`:204`) |
| H-TR-7 (Deepak's D4) | Grade band 6 to 8; areas at (0, 0, 22), (34, 0, 22), (68, 0, 22), (102, 0, 22), (136, 0, 22) with all five textures `dots`, `lines`, `grid`, `cross`, `solid`, all in the key | At the threshold. Expected from Claude Code's reading of the code: no violation: 5 is `max_area_textures` (`config/tactile_rules.yaml:10`), and the rule fires only above it (`:204`). There are only five texture ids (`:13`), so 6 cannot be built |
| H-TR-8 | As H-TR-7 with grade band K to 5 | one violation, rule `texture_count`, measured 5, limit 3 (`:203-211`; `max_area_textures_lower_grades: 3`, `lower_grade_bands: [k5]`) |
| H-TR-9 (Deepak's D1) | At the threshold. Areas "m" (0, 0, 30) and "n" (33.2, 0, 30): exactly 3.2 mm apart, the `min_gap_mm` (`config/tactile_rules.yaml:6`) | Deepak's expectation: PASS if the minimum is inclusive. Expected from Claude Code's reading of the code: PASS, no violation. The boundary is inclusive, to within 1e-6 mm: the rule fires only when `d < need - _EPS`, `_EPS` 1e-6 (`:127`, `:27`) |
| H-TR-10 (Deepak's D2) | Areas "m" (0, 0, 30) and "n" (33.19, 0, 30): 3.19 mm apart | Deepak's expectation: FAIL. Expected from Claude Code's reading of the code: FAIL, one violation, rule `min_gap`, regions m and n, measured 3.19, limit 3.2 (`:127`) |
| H-TR-11 (Deepak's D3) | Areas "m" (0, 0, 30) and "n" (33.21, 0, 30): 3.21 mm apart | Deepak's expectation: PASS. Expected from Claude Code's reading of the code: PASS, no violation (`:127`) |
| H-TR-12 (Deepak's D5, stand-in approved by Deepak, Dec 17, 2026) | No braille size is compared with a threshold in code (see the note below), so this case uses the nearest braille rule that is: clearance. Area "a" (0, 0, 30); one braille placement for "a", kind `label`, `inside` false, block at x 34.7, y 10, 12 mm wide, 6 mm tall: exactly 4.7 mm from the outline of "a". The clearance is `clearance_to_line_mm: 3.7` (`config/tactile_rules.yaml:20`) plus `outline_width_mm: 1.0` (`:93`) | Expected from Claude Code's reading of the code: PASS, no violation: `braille_clearance` fires only when `d < clearance - _EPS` (`:221`, `:241`) |
| H-TR-13 | At the threshold. One square area "s" (0, 0, 6.4): 6.4 mm across, the `point_symbol_min_mm` (`config/tactile_rules.yaml:7`). Its enterable area, 5.4 x 5.4 = 29.16 mm2 inside the 0.5 mm half outline, is larger than a 6.4 mm point symbol's | Expected from Claude Code's reading of the code: no violation: an area's size is the longest side of its smallest rotated rectangle (`services/api/app/geometry/layout.py:83-90`), and the rule fires only when it is below the minimum by more than 1e-6 (`:150`, `:164`); the enterable-area check needs less than a point symbol's area (`:153`) |
| H-TR-14 | At the threshold. Areas "a" (0, 0, 30) and "b" (100, 0, 30); braille placements, kind `label`, `inside` false: for "a" at x 40, y 50, 12 x 6 mm, and for "b" at x 55.2, y 50, 12 x 6 mm. The two braille blocks are exactly 3.2 mm apart, the `min_gap_mm` (`config/tactile_rules.yaml:6`), and each is more than 4.7 mm from every outline | Expected from Claude Code's reading of the code: no violation: `braille_gap` uses `min_gap_mm` (`:222`) and fires only when `d < gap - _EPS` (`:268`) |

## Publish and check refusals (`services/api/app/figures.py`), on the mock API, synthetic figure

| ID | Steps | Expected |
|---|---|---|
| H-PB-1 | Check r3, uncheck r3, publish | 409, code `nothing_touchable` (`:216`; publish runs the report check, then stale checks, then this one, `:621-623`) |
| H-PB-2 | Check r1 with the current view, describe r1, publish | 409, code `checks_stale`, the message names r1 (`:272`, message `:252-258`) |
| H-PB-3 | Rename r3, then check r3 sending the view from before the rename | 409, code `view_stale` (`:589` or `:599`) |
| H-PB-4 | Check a part that does not exist, r99 | 422, code `edit_invalid`, "There is no part r99 to check." (`:605`) |
| H-PB-5 | Check r1 sending `seen` with `edit_version` -1 | 422, code `invalid_request` (`seen.edit_version` is a `NonNegativeInt`, `services/api/app/pipeline/edits.py:92`; envelope at `services/api/app/errors.py:59-64`) |
| H-PB-6 | Check r1, then overwrite the version's `report.json` with the text `[{`, publish | 409, code `rules_unchecked` (`:224-228`) |
| H-PB-7 | Replace the rules report with one holding one violation, publish | 409, code `rules_violated`, the violation listed (`:232-240`) |
| H-PB-8 | As H-PB-2, then uncheck r1 (the defer path) and check another part, publish | 200; in the published `regions.json` r1 is not touchable and the other part is |

## The local intent parser (`apps/web/src/explore/intents.ts`), heart sheet labels

Run on the touchable parts of `fixtures/qa/heart_v4_regions.json` with `min_label_similarity`
0.75 (`config/explore.yaml:40`).

| ID | Said | Expected |
|---|---|---|
| H-IN-1 | "hush" | `stop` (`:20`) |
| H-IN-2 | "pardon" | `repeat` (`:21`) |
| H-IN-3 | "go on please" | `more`; the trailing "please" is filler (`:17`, `:22`) |
| H-IN-4 | "what part is this" | `here` (`:23`) |
| H-IN-5 | "help me find the left atrium" | `where`, region r13 (`:26`) |
| H-IN-6 | "guide me to the aortic arch" | `where`, region r10 |
| H-IN-7 | "where is la" | `where`, region r13, by its braille abbreviation |
| H-IN-8 | "where is the left ventrical" | `where`, region r14 (1 minus 2 edits over 14 letters is 0.86) |
| H-IN-9 | "where is the pancreas" | `where_unknown`, name "pancreas"; no part guessed |
| H-IN-10 | "stop the heart" | `ask`; a command word inside a question is not a command (`:44-53`) |
| H-IN-11 | At the threshold. "where is the right abcdum" | Expected from Claude Code's reading of the code: `where`, region r5. Against "right atrium" the spelling score is 1 - 3/12 = 0.75 (three substitutions; the longer string has 12 characters), and the sound-key score is 1 - 3/10 = 0.7, so the similarity is 0.75 (`intents.ts:77-84`), exactly `min_label_similarity` (`config/explore.yaml:40`). A match needs `s > score`, or `s === score` with no match yet (`:63`, `:67`); every other label and abbreviation scores lower |

## The answer guard (`services/api/app/ask.py`), heart sheet

Each input is a reply as Spark might send it, given to `SparkAnswer.model_validate` and then
`final` (`:267-284`), with `fixtures/qa/heart_v4_regions.json` (r5 and r14 have teacher
descriptions; r8 does not exist: it was merged into r10).

| ID | Reply | Expected |
|---|---|---|
| H-AG-1 | source `figure`, cites `["r14", "r8"]`, one sentence | the sentence spoken; cites `["r14"]`, the unknown r8 dropped (`:270-272`) |
| H-AG-2 | source `off_figure`, text "The heart beats about 70 times a minute." | "This figure does not show that. Ask your teacher.", cites none (`:279-280`) |
| H-AG-3 | source `teacher_description`, described part r6 (no description), cites `["r6"]` | "I am not sure from this figure. Ask your teacher.", source `unsure`, `rule_fallback` true (`:274-275`, `:377`) |
| H-AG-4 | source `figure`, text "" | the unsure sentence, source `unsure` (`:277-278`) |
| H-AG-5 | source `figure`, three sentences | the first two only (`:283-284`, `MAX_SENTENCES = 2`) |
| H-AG-6 | source `figure`, text with an em dash (U+2014) between two clauses | the dash spoken as ", " (`:119`, `:276`) |
| H-AG-7 | a reply with no `cited_part_ids` | `MalformedResponseError` (`:373-375`); the route answers 502, code `answer_failed` |
| H-AG-8 | source `guess` | as H-AG-7 |
| H-AG-9 | `answer_schema` for the heart sheet | `described_part_id` may be only r5 or r14; `cited_part_ids` items only the sheet's part ids (`:58-95`) |
| H-AG-10 | At the threshold. source `figure`, cites `["r14"]`, text "The left ventricle is at the lower right. It is the largest part." (exactly two sentences, `MAX_SENTENCES = 2`, a code constant, `ask.py:36`) | Expected from Claude Code's reading of the code: both sentences spoken, unchanged; source `figure`; cites `["r14"]` (split at `:118`, kept at `:284`) |

## Duplicate check (Dec 17, 2026, Claude Code)

Each of the 33 non-intent cases was compared with the development tests under
`services/api/tests/`. Test paths below are relative to that folder.

Same input as a development test, replaced:

| Case | Old input | Same as | New input |
|---|---|---|---|
| H-S0-1 | a GIF | `test_ingest.py:122`, `test_api_figures.py:491`, `test_runner.py:281` | the heart as TIFF |
| H-S0-3 | 11 MB of PNG | the size check runs before any decode (`s0_ingest.py:199`), so this is the PNG signature plus zeros of `test_ingest.py:96` and `test_api_figures.py:476-485` | the JPEG signature plus zeros, 1 byte over the limit; and H-S0-10, exactly at the limit |
| H-S0-7 | a PNG with page 2 | `test_ingest.py:198-208` (index 1) | the heart as JPEG with page 3 |
| H-TR-1 | a 2.0 mm gap on the synthetic sheet | `test_validate.py:54-60` (2.0 mm); the synthetic sheet also plants a gap of about 2.0 mm (`:176-183`) | hand-built A4 sheet, 3.0 mm |
| H-TR-7 | the unchanged synthetic sheet, expected clean | wrong, not a duplicate: the synthetic sheet has planted violations before S4 (`test_validate.py:1-2`, `:176-183`) | five textures at grade band 6 to 8, expected clean |
| H-PB-1 | upload, wait, publish | `test_api_figures.py:1015-1020` | check r3, uncheck r3, publish |
| H-PB-5 | a check with no `seen` | `test_gate_binding.py:53-58` | `seen.edit_version` -1 |
| H-PB-6 | delete `report.json`, publish | `test_api_figures.py:744-756` | overwrite `report.json` with `[{` |

All the tactile-rule cases moved from the synthetic sheet to hand-built A4 sheets, because every
development test of the validator uses the letter page (`test_validate.py:38`). H-TR-2 (3.3 mm)
and H-TR-6 (exactly 3 textures at K to 5) are new boundary cases.

Same check, different input (kept):

- H-S0-4 blank: `test_ingest.py` uses 600 x 800 at levels 0, 128 and 255 with noise; the case is
  a flat 1200 x 900 gray.
- H-S0-5 blurry: `test_ingest.py:140` blurs the synthetic image; the case blurs the heart.
- H-S0-6 too thin: the tests use 3 x 20000; the case is 4000 x 100.
- H-S0-8 PDF page: the tests use a one-page PDF; the case is a two-page PDF.
- H-S0-9 cut file: the tests cut the synthetic PNG to a third; the case keeps 4 KB of the heart.
- H-TR-3 to H-TR-5, H-TR-8: the same rules as `test_validate.py:93-132`, on a different page,
  ids, positions and textures.
- H-PB-2: `test_gate_binding.py:97-110` edits r3's label; the case describes r1.
- H-PB-3: `test_gate_binding.py:62-73` describes r9 and checks r1; the case renames r3 and checks r3.
- H-PB-4: `test_api_figures.py:390-393` names r99 in `also`; the case checks r99 itself.
- H-PB-7: `test_api_figures.py:722-735` plants a violation through a label edit; the case
  replaces the report file.
- H-PB-8: `test_gate_binding.py:137-149` unchecks r3 after a label edit; the case unchecks r1
  after a description edit and checks a third part.
- H-AG-1 to H-AG-9: `test_ask.py` runs the same guard on the synthetic figure (`GOLDEN`); the
  cases use the heart sheet, other ids and other text. H-AG-4 (empty text) and H-AG-8 (source
  `guess`) have no development test.

## Threshold cases (Dec 17, 2026, at Deepak's request)

Every numeric threshold in `config/tactile_rules.yaml` that a case above tests, and the case that
sits exactly on it. Each expected outcome is from Claude Code's reading of the code.

| Threshold | Config line | Below or above it | Exactly at it |
|---|---|---|---|
| `min_gap_mm: 3.2` | `:6` | H-TR-1 (3.0, violation), H-TR-10 (3.19, violation), H-TR-11 (3.21, none), H-TR-2 (3.3, none) | H-TR-9 (3.2, none) |
| `clearance_to_line_mm: 3.7` plus `outline_width_mm: 1.0` | `:20`, `:93` | none | H-TR-12 (4.7, none) |
| `max_area_textures: 5` | `:10` | none above: only five texture ids exist | H-TR-7 (5 at 6 to 8, none) |
| `max_area_textures_lower_grades: 3` | `:11-12` | H-TR-8 (5 at K to 5, violation) | H-TR-6 (3 at K to 5, none) |
| `max_upload_mb: 10` | `:41` | H-S0-3 (1 byte over, `too_large`) | H-S0-10 (exactly 10 MiB, not `too_large`) |
| `normalize_max_side_px: 2048` with the code constant 64 | `:40` | H-S0-6 (51 px, `too_thin`) | H-S0-11 (64 px, accepted) |
| `min_sharpness: 0.15` | `:43` | H-S0-5 (blurred heart, `blurry`) | H-S0-12 (scorer stubbed at 0.15, not `blurry`) |
| `point_symbol_min_mm: 6.4` | `:7` | none | H-TR-13 (6.4 mm square, none) |
| `min_gap_mm: 3.2` for braille | `:6` | none | H-TR-14 (3.2, none) |

Thresholds outside this file, added at Deepak's request (tracker rev 541):

| Threshold | Line | Exactly at it |
|---|---|---|
| blank range 16 | `services/api/app/pipeline/s0_ingest.py:54`, `:217` | H-S0-13 (range 16, `blank`) |
| `MAX_SENTENCES = 2` | `services/api/app/ask.py:36`, `:284` | H-AG-10 (two sentences, both spoken) |
| `min_label_similarity: 0.75` | `config/explore.yaml:40`; `apps/web/src/explore/intents.ts:67` | H-IN-11 (0.75, matched) |

Deepak's rule for this set (tracker rev 541): no more cases after these.

Braille size (Deepak's D5). The braille size values, `dot_base_diameter_mm`, `cell_to_cell_mm`,
`dot_to_dot_mm` and `line_spacing_mm` (`config/tactile_rules.yaml:17-21`), are not compared with
anything when a sheet is validated. Code uses the low end of each range to size and draw the
braille (`services/api/app/braille/cells.py:28-38`, `services/api/app/render/svg.py:254`,
`:331-333`), and the config loader only checks that the ranges are ordered and leave room
between dots (`services/api/app/config.py:98-103`). So a braille size cannot sit at a
validation threshold. Braille size is fixed by config, not validated. D5 as written could not be
built; Deepak approved H-TR-12 as its stand-in (tracker rev 539).

Neighbors for D2 and D3. Sheet coordinates are written to two decimals
(`coordinate_decimals: 2`, `config/tactile_rules.yaml:104`; used in `services/api/app/render/regions_json.py:100` and `services/api/app/render/svg.py:267`), so 3.19 and 3.21 mm are the
nearest gaps a published sheet can hold on either side of 3.2. Kept as Deepak wrote them. 