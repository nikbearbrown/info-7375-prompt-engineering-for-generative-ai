# fp-3 "kind versus amount" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An experience line that names a kind of experience with no number of years is recorded and compared on its field; a line that asks for an unstated amount ("deep", "significant", "strong", "extensive", "proven") still goes to a person.

**Architecture:** Three code changes and one prompt version, in the existing modules: the record shape (`fineprint/tools.py`) accepts an experience record with a field and no years; the record check (`fineprint/checks.py`) flags an amount word on a field-only experience record; decide (`fineprint/decide.py`) treats that flag as unclear and reads "or" in an experience field as "any one is enough"; the prompt (`fineprint/prompt.py`) becomes fp-3.

**Tech Stack:** Python standard library only; `python3 -B -W error -m unittest` on 3.10, 3.12, 3.13, 3.14.

**Spec:** the short design the student approved on 2026-12-14 with "Build it" (Claude Code's message after D2, "The fix I'd build: kind versus amount"); D2's score `eval/DEV-2.md`; the misses and their causes in `eval/PROMPT-LOG.md`.

**Execution:** native, in this session. The student said "Build it", and D3 must start before 19:00 EST, so there is no separate review round before building.

## Global Constraints

- Test first: a `test(final): …` RED commit with its failing log, then a `fix(final): …` GREEN commit; logs in `evidence/test-runs/` with a README row; first line `$ cmd`, last `exit=N`, the home path as `~`.
- Every commit ends `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Never amend, never push.
- `PROMPT_VERSION = "fp-3"`; fp-2's hash `01eada6c79bf40ecf7e5607f7b724d98cf20e0084c530c5dd530a6c8e4df4631` must change.
- Records with a number of years behave exactly as before: the change touches only field-only experience comparisons and fields containing the word "or".
- No live call while building. D3 runs only after the student's own-words approval.

## Review Focus

1. "deep learning", "deep neural networks", "deep reinforcement learning" in an experience quote name techniques, not amounts: no flag.
2. A number settles the amount: "5+ years of deep experience" is compared on its years, no flag.
3. An either_or record with a field-only path and an amount word ("deep expertise in ML, or 5+ years") gets the flag, so the field-only path cannot clear Alex.
4. "or" inside a word ("for", "work", "information") never splits a field.
5. A worded preference with an amount word still never rules Alex out; an unworded one cannot clear him.

---

### Task 1: The fix, test first

**Files:**
- Modify: `fineprint/tools.py` (REQUIRED_VALUE_KEYS, the experience branch of the value check)
- Modify: `fineprint/checks.py` (docstring bullet, `FLAG_UNSTATED_AMOUNT`, `AMOUNT_WORDS`, `has_amount_word`, `check_record`)
- Modify: `fineprint/decide.py` (docstring, `field_alternatives`, `_experience`, the decide loop)
- Modify: `fineprint/prompt.py` (docstring, `PROMPT_VERSION`, `VALUE_NOTES["experience"]["years"]`, `_value_lines`)
- Test: `tests/test_fp_tools.py`, `tests/test_fp_checks.py`, `tests/test_fp_decide.py`, `tests/test_fp_prompt.py`
- Docs in the GREEN commit: `CONTRACT.md` (dated block after "Rule 3's other direction"), `INTERFACE.md` (dated bullet)

**Interfaces:**
- Produces: `checks.FLAG_UNSTATED_AMOUNT = "asks for an amount of experience without a number"`; `checks.AMOUNT_WORDS = ("deep", "significant", "strong", "extensive", "proven")`; `checks.has_amount_word(text) -> bool`; `decide.field_alternatives(field) -> list[str]`.
- Shape message: `"malformed: the experience value needs 'years' or 'field'"`.
- fp-3 prompt lines, exactly:
  - `    - years (a number): the number of years asked for. Leave it out when the posting asks for a kind of experience without a number.`
  - `    A required or preferred experience record needs years or a field.`
  - `    When the posting asks for an amount of experience without a number, such as "deep", "significant", "strong", "extensive" or "proven" experience, abstain: the amount is unclear.`

- [ ] **Step 1: Write the failing tests**
  - tools `test_experience_needs_years_or_a_field`: `{"field": "backend systems"}` required and preferred → `[]`; `{"basis": "any"}` → `["malformed: the experience value needs 'years' or 'field'"]`; an either_or with two field-only paths → `[]`.
  - checks `UnstatedAmountTest`: the flag's words and `AMOUNT_WORDS`; each amount word on a field-only record → `[FLAG_UNSTATED_AMOUNT]`; L06's kind of line ("Experience building large-scale backend systems or infrastructure.") → `[]`; a number → `[]`; the three techniques → `[]`; either_or with a field-only path → flagged, with only years or degree paths → not; an education record with "strong" → `[]`; decide: flagged record whose field is Alex's → needs a person with "(rule 9)" in the reason; flagged worded preference → worth a look; flagged plus a non-US location → ruled out.
  - decide `ExperienceFieldTest`: field only, Alex's → worth a look; field only, not Alex's → follows answer 2c; "large-scale backend systems or infrastructure" → worth a look under `rules("needs a person")`, with "'infrastructure'" in the reason; "frontend or mobile development" → needs a person; `experience(4, "any", field="ML or data")` → ruled out; `field_alternatives("backend systems or infrastructure") == ["backend systems", "infrastructure"]`, `field_alternatives("information for platform work") == ["information for platform work"]`.
  - prompt: `PROMPT_VERSION == "fp-3"`; the three lines above are in `system_prompt().splitlines()`, the second and third right after the experience field line; the hash is neither fp-1's nor fp-2's.
- [ ] **Step 2: Run them on 3.12 and see them fail** (log `evidence/test-runs/2026-12-14-kind-versus-amount-RED.txt`); commit RED.
- [ ] **Step 3: Implement** the four modules as the Interfaces block names; decide sets status unclear when a record carries `FLAG_UNSTATED_AMOUNT`, before the preference branch.
- [ ] **Step 4: Run the whole suite on four Pythons and `scripts/check_carried.py`** (log `…-GREEN.txt`): every test OK, 24 of 24.
- [ ] **Step 5: Commit GREEN** with the CONTRACT.md and INTERFACE.md records.

### Task 2: Offline recheck and the prompt log

- [ ] Run `scripts/recheck_saved_records.py` on `runs/2026-12-14-dev-3` (log `evidence/live/2026-12-14-dev-3-recheck.txt`). Expected: no saved record has a field-only experience comparison, so only a field containing "or" can change; report any posting whose decision changes.
- [ ] Add fp-3's row and section to `eval/PROMPT-LOG.md` (the student's answer quoted, the change word for word, expected not measured). Commit.

### Task 3: Request D3

- [ ] `approvals/REQUEST-D3.md`: run `2026-12-14-dev-4`, the 30 development postings, fp-3, at most 89 calls (61 of the day's 150 used), no lookups, before 19:00 EST, scored into `eval/DEV-3.md`. Command: `python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-4 --approve 2026-12-14-dev-4:89 --labels labels/labels.tsv`. Commit; ask the student in their own words.
