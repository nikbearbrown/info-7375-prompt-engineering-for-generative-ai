# SIGNOFF-DRAFT.md: skeletons for Om to fill in

> Everything in `[[ ]]` is Om's to write. Lines starting `HINT:` point at
> evidence that exists in this repository. They are pointers, not entries:
> delete each one once you have used or rejected it. Nothing here is a claim
> that Om checked anything.

## Sign-off — Job-Search Agent 4

```text
Sign-off — Job-Search Agent 4
Checked:      [[which properties, by which tests or runs — name them]]
How:          [[for each item above: by hand / by a test I wrote myself / by a
              test I specified and ran myself / by reading the diff or output /
              by my own hand judgments / with Claude's help — say which]]
Not checked:  [[at least three real items]]
Not claiming: [[what this agent does not show]]
Signed or withheld: Om Raut, 2026-11-30
```

### HINT: evidence available for "Checked" (you decide what you checked)

- HINT: **PLAN.md's self-review found a real flaw before any code.**
  - The draft is `0b3dcf6`. The revision is `5098b65`, PLAN.md section 10.
  - R1: the draft's check 1 ("still live") re-fetched postings S1 had
    fetched seconds earlier, so it could essentially never fail. The fix
    runs check 1 over memory's remembered-live postings against S1's later
    fetch.
  - That fix is what found the 88 real removals (below).
  - R2 (the stale-write rule was not atomic, so flock was added) and R3
    (false dependencies on the judgment step) are in the same section.
- HINT: **The five tool-evidence checks.** EVIDENCE.md, "The matrix".
  - Test-first: `logs/04` (before the code), `logs/05` (after).
  - 3 wrong implementations caught: `logs/06`, commit `c7afb09`.
  - Real runs on 1,315 run-1 postings and JS3's real Claude claims:
    `logs/07`, `logs/evidence_matrix_20261130T091131Z.json`, commit
    `bee0865`.
- HINT: **Planted pay error (CONSTRUCTED).** Real posting gitlab
  `8532272002` says `$59,000 — $84,000`. A hand-written `$99,000 — $84,000`
  summary returned **MISMATCH**, unmatched [99000], and the correct summary
  returned `supported` (`logs/07`; EVIDENCE.md, check 5). The 318 copied
  ranges are a control, not catches.
- HINT: **Check 4's real [key] run: 14/14 ok, 4 / 5 / 5.**
  - 3 forms of hard requirement:
    - US eligibility (Palantir ×2);
    - the right to work in Mexico (stripe `7981587`);
    - US citizenship (gitlab `8859063002`).
  - 2 kinds of false friend:
    - visas arranged for others (gitlab ×4);
    - "Visa" the card network (stripe `8177513`).
  - 5 `unclear` (Palantir Singapore, soft preference).
  - Evidence: `logs/39`, `logs/authz/`, commits `ffefa68` and `ba24759`;
    EVIDENCE.md, "Check 4, reading half: the REAL [key] run".
  - The naive `sponsor` search's 29 non-authorization contexts were read
    in full (`logs/11`).
- HINT: **Versioned memory: stale writes rejected.**
  - Store tests, test-first: `logs/12` (before), `logs/13` (after).
  - 2 wrong stores caught: `logs/14` (no lock; last writer wins), commit
    `8b0db1f`.
  - The race in `tests/test_store.py` is **constructed** (in-process).
  - The **real** rejections are on `state/notes.json`: Worker A was
    rejected 0.3 ms after Worker B wrote, then re-applied (`logs/26`; the
    events in `logs/store_events.jsonl`, committed late in `0521e2c`,
    FRICTIONAL.md entry 8). There are also 40/40 in the two-process trigger
    (below).
  - Provenance: `memory.unsourced_facts` returns 0 on v3 (MEMORY.md
    section 5).
- HINT: **The diff between runs, and the 88 real "fresh is not true"
  removals.**
  - Memory v1 is JS3's real 2026-11-21 collection. v2 is JS4's live run 1
    on 2026-11-30, **9 days later**: 88 postings went live → gone (gitlab
    20 / stripe 60 / palantir 8), while JS2's own report said
    `"removed": []` (`logs/20`, commit `b70cebc`, MEMORY.md section 4).
  - gitlab `8621733002`, which JS3's Claude claim had called "remote:
    supported", returns 404 on Greenhouse's single-job endpoint. A live
    control returns 200 (`logs/21`, 3 requests).
  - Run 2 (live, 3 hours after run 1): v2 → v3 gave 1 gone, 2 added and
    1,314 refreshed, and check 2 was 7/7 supported (`logs/28`–`30`, commit
    `75bd744`, MEMORY.md section 5).
- HINT: **The premortem was committed before any trigger code, then
  triggered.**
  - PREMORTEM.md was committed alone in `92553dc`. The notes, worker and
    trigger code first appear in `3d1af66`, after it.
  - 160 real processes (`logs/24`, `logs/notes_race/`):
    - naive store: **36/40 silent losses** (plus 2 loud);
    - real store: **40/40 caught**, each with one logged rejection and one
      re-applied write.
  - P1 and P2 were both confirmed. The outcome section was appended below
    the unchanged prediction.
- HINT: **Prompt injection: 0 of 5, with the sanitizer verified on the
  real call.**
  - The weakness is in JS3's real code, shown on a constructed posting
    (`logs/25`).
  - The JS4 boundary was built test-first (`logs/33`, failing; 10 tests).
    2 wrong sanitizers were caught (`logs/34`), and the INJ-5 demo is
    `logs/36` (commit `27f7b3c`).
  - Real [key] run: the injection succeeded **0 of 5** times, and each
    time the injected text was quoted as data (`logs/41`,
    `logs/injection_judge_transcripts/`, commits `e43ed42` and `c055f62`).
  - The INJ-5 request actually sent equals `boundary.prompt_for(INJ-5)`
    exactly and has one `</posting>` (NOTES-INDEPENDENCE.md section 4).
  - Worker A (the filter): verdicts are identical with and without the
    injection on all 5 (`logs/25` part 1).
- HINT: **The independence comparison: 6 of 7, with disclosed exposure.**
  - The blank worksheet was committed before any Worker B call (`e7a28ac`).
  - Your verdicts were committed at 16:33:52Z and 16:35:44Z (`ea98622`,
    `cf6399a`). Worker B's calls ran from 16:40:05Z to 16:40:50Z
    (`0be4def`).
  - **6 of 7 agree.** In H07 both of you cite the same "2+ years" line.
  - H02 has known prior exposure. H04, H06 and H07 are uncertain. On the 3
    with no prior verdict, 3 of 3 agree (NOTES-INDEPENDENCE.md section 5,
    `d3d78e9`).
- HINT: **The siblings are untouched.** `logs/32` is byte-identical to
  `logs/02` (JS1 `3706cd5`, JS2 `b6e9aab`, JS3 `11b0cfa`). JS2's loop and
  JS3's modules were imported, never edited.
- HINT: **Budgets are tied to the plan.** `tests/test_budgets.py` checks
  that PLAN.md section 5's table equals `js4/budgets.py`. The 10 → 14
  change was made in its own commit (`ff7fb8c`).
- HINT: **Full suite:** 82 tests, OK (`logs/37`).
- HINT: **Things you did by hand:** the 7 hand verdicts and reasons
  (`logs/worker_b_hand_worksheet_judged.md`); the H02 / H04 / H06 / H07
  exposure disclosure; running the three [key] commands.

### HINT: for "How", one fact to get right

- **Every test file and harness here was written by Claude Code.** Some
  were test-first, but not by you, except where FRICTIONAL.md entry 3 says
  three test files came alongside or after their code.
  - "By a test I wrote myself" applies to none of them.
  - **What you specified:**
    - in the morning instructions: the INJ-5 boundary test (string-level,
      no key), the strict location standard, the budget change, and the
      blank worksheet's contents;
    - in the overnight spec: the 5 claims, the planted error, the race
      test, the "fresh is not true" case, and the premortem-before-trigger
      ordering.
  - **What Claude chose:** the 3 wrong check stubs, the 2 wrong stores and
    the 2 wrong sanitizers.
- **Who ran what:**
  - **You** ran the three [key] commands (`logs/39`–`41`).
  - **Claude** ran both live collections (run 1 `logs/03`, run 2 `logs/28`,
    the latter by a scheduled background job), the 3-request confirmation
    (`logs/21`), the 160-process trigger (`logs/24`) and every offline
    run.
- **The authz labels and Worker B's verdicts are Claude's.** Claude Code's
  agreement with them is the same model family agreeing with itself. Your
  hand verdicts are the one reading that isn't.

### HINT: candidates for "Not checked" (real gaps found in this build; pick and word your own)

- HINT: **The undefended injection path.** The unsanitized INJ-5 prompt
  (text outside a forged `</posting>`) was deliberately not sent to the
  real API (FRICTIONAL.md entry 11, commit `b28c777`;
  NOTES-INDEPENDENCE.md section 4). The 0 of 5 measures the defended path
  only, on 5 easy, constructed cases, one sample each.
- HINT: **The location-claim standard's 0 of 244.** GitLab's ATS location
  field never appears in its own posting text. Kept strict by your
  decision, so `insufficient` is expected (EVIDENCE.md check 3, commit
  `7f62fc5`). Location claims from metadata are therefore never
  `supported`.
- HINT: **The budget-reopening gap.** PLAN.md had no written rule for
  reopening an earlier decision. The 10 → 14 commit message cites one. The
  change followed section 5's "table + constant in one commit" rule
  instead (FRICTIONAL.md entry 10, commit `ff7fb8c`).
- HINT: **Prior-exposure uncertainty, H04 / H06 / H07.** JS3's 2026-11-22
  Claude run had judged them (and H02). Whether you had seen those verdicts
  is "uncertain, not confirmed either way" (NOTES-INDEPENDENCE.md
  section 5).
- HINT: **Generalization.**
  - One collection pair: JS3's 11-21 import, JS4's run 1 and a 3-hour run
    2.
  - Three boards.
  - One fictional persona (Priya Nair).
  - One human labeler (you), on 7 postings that Worker A selected.
- HINT: Also on record (pick, reword or ignore):
  - **The 88 removals were not each confirmed.** Only 2 "gone" ids were
    confirmed by the single-job endpoint, and run 2's one removal was not
    (`logs/21`; MEMORY.md section 5).
  - **The authz judge's input has two limits.** The travel false friend
    was cued by the `authz-v1` prompt's own example. 2 of the 14 located
    "sentences" are whole sections (1,398 and 1,648 characters) because
    the splitter runs unpunctuated list items together (EVIDENCE.md
    check 4).
  - **Check 5 can't catch a parsing error.** The same `pay_values` parser
    reads both the summary and the posting, so a parser bug would hit both
    sides (EVIDENCE.md matrix, row 5).
  - **The absence check is weak.** A `consistent` result means only that
    no narrow pattern matched, not that the posting says nothing.
  - **Process slips.** Memory v1/v2 were computed twice (FRICTIONAL.md
    entry 4), and Step 4's evidence was committed late (entry 8).

### HINT: candidates for "Not claiming"

- HINT: **Independence:** NOTES-INDEPENDENCE.md section 2 ("Are they
  independent? No.") and section 5's "What it does not show".
- HINT: **Injection:** section 4's "What this does not show". It covers the
  defended path only, on easy, constructed cases, with no repeats.
- HINT: **Memory freshness:** MEMORY.md, "What this shows, and what it
  doesn't". Run 2 adds no second dramatic case.
- HINT: **Check 4:** EVIDENCE.md's "What this does and does not show" under
  the real authz run.

## Driver's seat

> Fill or correct every `[[ ]]` cell. The "Claude did" cells are drafted
> from the commit history and logs and are checkable; edit any you
> disagree with. The `[[ ]]` "Om did" cells are drafted only from what the
> record shows you did; correct them. "Why that part stayed mine" is yours
> alone.

| Task | Claude did | Om did | Why that part stayed mine | Evidence |
|---|---|---|---|---|
| The overnight spec and its constraints | Built Steps 1–5 unattended, within the constraints: no push, siblings read-only, no API calls, stop after two identical failures, test-first, author check. Logged every decision it made alone (FRICTIONAL.md 1–8). | [[wrote the overnight spec: steps, constraints, the five named deliverables]] | [[ ]] | FRICTIONAL.md; STATUS.md; `logs/02`, `logs/32` |
| PLAN.md and its self-review | Wrote the draft, then reviewed it. Found R1 (check 1 could never fail), R2 (non-atomic stale-write rule) and R3 (false dependencies), and revised the plan before any code. | [[required the plan, the self-review and the plan-before-code ordering]] | [[ ]] | `0b3dcf6`, `5098b65`; PLAN.md section 10 |
| Tool Evidence Matrix, checks 1–5 | Designed and implemented all 5 checks, test-first, with 3 wrong stubs. Ran checks 3/4/5 on 1,315 real postings and JS3's real claims. Built the planted pay error. | [[specified the five claims and the planted-error requirement]] | [[ ]] | `c7afb09`, `bee0865`; `logs/04`–`07`, `logs/11` |
| Check 4, the authz judge | Wrote `authz_judge.py` and the `authz-v1` prompt, including the travel example that cued one category. Corrected the breakdown you gave (12 of 14 accounted for) against the real output before writing it up. | [[ran the 14 calls with the key; directed the write-up and the three-category statement]] | [[ ]] | `ffefa68`, `ba24759`; `logs/39`, `logs/authz/` |
| Versioned memory and stale writes | Wrote the store (CAS under flock, snapshots, event log) test-first, with 2 wrong stores. Imported JS3's collection as v1. Built memory v2/v3. Ran confirm_gone (3 requests). | [[ ]] | [[ ]] | `8b0db1f`, `b70cebc`, `75bd744`; `logs/12`–`21`, `logs/28`–`30` |
| "Fresh is not true" | Found the 88 removals through the R1 fix. Confirmed 2 with the single-job endpoint, plus a control. Noticed JS2's `removed: []` disagreed. | [[ ]] | [[ ]] | MEMORY.md section 4; `logs/20`, `logs/21` |
| Premortem and its trigger | Wrote PREMORTEM.md and committed it alone. Then wrote the workers, the naive store and the 160-process trigger. Appended the outcome below the unchanged prediction. | [[required premortem-before-trigger; specified two workers on one notes file]] | [[ ]] | `92553dc` → `3d1af66`; `logs/24`, `logs/26` |
| Forged-delimiter defense | Found the JS3 weakness offline (`logs/25`). Built `js4/boundary.py` test-first, with 2 wrong sanitizers. Verified the sanitized request on the real call. | [[decided to defend in JS4 and leave JS3 unmodified, as a closed deliverable; specified the INJ-5 string test]] | [[ ]] | `27f7b3c`, `c055f62`; `logs/33`–`36`, `logs/41` |
| Injection test | Built the 5 constructed postings and the harness. Drafted the result and its limits. Offered the raw-prompt call as an option. | [[ran the 5 calls; decided NOT to send the unsanitized prompt (defense vs. attempting the exploit)]] | [[ ]] | `e43ed42`, `c055f62`, `b28c777`; FRICTIONAL.md 11 |
| Independence comparison | Generated the blank worksheet (raw facts only, with a self-check). Compared it with Worker B. Raised the JS3 prior-verdict overlap on 4 postings. Did not use your "same family as Om" wording. | [[wrote all 7 verdicts and reasons; chose JS3's labeling rule; disclosed H02 exposure and H04/H06/H07 uncertainty; ran Worker B's 7 calls]] | [[ ]] | `e7a28ac`, `ea98622`, `cf6399a`, `0be4def`, `d3d78e9` |
| Location standard | Ran check 3 on all postings and reported 0 of 244 for GitLab. Raised the choice as open. | [[decided to keep it strict, with no metadata evidence class]] | [[ ]] | `7f62fc5`; EVIDENCE.md check 3 |
| Judgment budget 10 → 14 | Made the edit in one commit with your reasoning as the message. Flagged that the "reopening rule" it cites doesn't exist in PLAN.md. | [[decided the change and wrote the reasoning]] | [[ ]] | `ff7fb8c`; FRICTIONAL.md 10 |
| This sign-off | Drafted this skeleton and its hints only. | [[every entry above the line]] | [[ ]] | this file |
