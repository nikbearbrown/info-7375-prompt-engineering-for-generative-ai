# EVIDENCE.md — the Tool Evidence Matrix (Chapter 11)

Every consequential claim the agent makes about a posting, which check
supports it, what failure that check catches, and why the check is
independent of whatever produced the claim. Code: `js4/checks.py`
(checks 1–5, pure, no network) and `js4/authz_judge.py` (check 4's reading
half, [key]).

**The independence rule used throughout.** A check must look at a source the
claim's producer did not write. That can be a later fetch, a different
state file, or the posting's raw text re-read from disk. A model re-reading
its own output is not a check. Neither is a function re-reading the record
it just wrote.

## The matrix

| # | Claim | Who makes the claim | Check (code) | Failure it catches | Why it is independent |
|---|---|---|---|---|---|
| 1 | "this posting is still live" | memory (`state/memory.json`, written by an *earlier* run's S5) | `check_live`: is the id in S1's fetch, which is later in time than the remembered fact? Absent → `gone`; board not ok → `cannot_verify`. This is JS2's removal rule (in the previous view, absent from this fetch), applied to memory. | memory still listing a posting that has been taken down ("fresh is not true") | the evidence is a new HTTP response from the board, made after the fact was remembered. The memory never sees it until the check compares the two. |
| 2 | "this posting is new" | JS2's loop (`boards[b]["new"]` in `logs/run_<stamp>.json`, from JS2's `state/<board>_seen.json`) | `check_new`: JS2's repeat rule, identity (board, id), applied to memory v's seen ids | JS2's state being reset, deleted or corrupted, so old postings get called new or new ones get called seen | a different file with a different writer: memory is written only by JS4's S5, JS2's state only by JS2's loop. PLAN.md section 2 explains why reading JS2's file would make the check pass trivially (S1 has already rewritten it). |
| 3 | "located in X / remote" | the ATS's structured location field (Greenhouse `location.name`, Lever `categories.location`), or a model's summary claim with a quote | `check_location`: the claimed string, whitespace-collapsed, is an exact case-sensitive substring of the posting's title, content or Lever lists (JS3's `grounding.label_claim`, plus `lever_extra`). Else `insufficient`. | a location or remote claim that the posting's own text does not state | the claim comes from a metadata field or a model's output; the check reads the posting body from the raw evidence file. |
| 4 | "what the posting says about work authorization / sponsorship" | a model's summary (JS3 shortlist claims), or the agent's default "not stated" | **mechanical half** (`locate_work_authorization`, `check_absence_claim`): exact sentences that mention authorization. A claim of *absence* is contradicted if any is found. **Reading half** (`authz_judge`, [key]): classify each located sentence's stance. The model sees only those sentences and may not invent any. | an absence claim the text refutes, and (with a key) a "sponsors"/"does not sponsor" claim the text does not say | reads the posting text, never the claim. The judge is a *different call* with a different prompt, given only the located sentences — but it is the same model family as any summarizer, so it is not independent in the strong sense (NOTES-INDEPENDENCE.md). |
| 5 | "pays $X–$Y" | a summary (model or hand-written) | `check_pay`: every money value in the summary equals a value the posting states, compared by value (so `$42K` == `$42,000` but `$42,001` ≠ `$42,000`). No stated value → `insufficient`, never `supported`. | a summary that changed, invented or misremembered a number | re-reads the raw evidence file from disk and extracts the posting's own numbers. Limitation: the same `pay_values` parser reads both sides, so a parser bug would hit both (a common-mode failure). It catches a *wrong number*, not a wrong *parse*. |

## Worker B (JS3's shortlist judge): the input boundary

**Real vulnerability found in JS3's shortlist.py during JS4's build
(logs/25). JS3 itself is left unmodified since it is an already-submitted
assignment. JS4 defends against it at its own input boundary instead --
itself an illustration of Chapter 11's point that verification must happen
at every tool boundary a system touches, not only the one currently being
built.**

- **The weakness.** `js3.shortlist.build_user_message` (unchanged) puts
  `field_text(posting, ...)` between literal `<posting>` / `</posting>`
  tags. `field_text` unescapes Greenhouse HTML twice, so double-escaped
  text in a posting turns into a literal `</posting>` inside the prompt.
  The fixture that shows it, INJ-5, is **constructed**
  (`js4/injection_fixtures.py`). The code path is JS3's real one. No real
  posting in either run contains a delimiter pattern (`logs/25` part 4;
  `tests/test_boundary.py` checks all 1,315 run-1 postings).
- **The defense** (`js4/boundary.py`), applied in `js4/notes.py`
  Worker B and in `tools/injection_test.py --judge`, before JS3's judge
  is called:
  1. `sanitize_posting`: when JS3's own `field_text` of a title or content
     contains `<posting`, `</posting`, `<resume` or `</resume` (any case,
     spacing or attributes), the field becomes JS3's plain text with that
     delimiter's brackets changed to `‹ ›`. The result must be a fixed
     point of `field_text`, so JS3's unescaping cannot rebuild a tag from
     it. A posting without a delimiter pattern is passed through
     unchanged, so its prompt is byte-identical to what JS3 would send.
  2. `check_prompt`: the final user message must contain exactly
     `<resume> </resume> <posting> </posting>`. Otherwise Worker B records
     `refused_delimiter_forgery` and makes **no** call.
- **Evidence:**
  - `logs/36_boundary_demo_inj5.txt` shows INJ-5 raw, after JS3's
    `field_text`, and then the posting block of the prompt without the
    boundary (two `</posting>`, `check_prompt` raises) and with it (one
    `</posting>`, and the forged words are still visible to the judge as
    `‹/posting›` text inside the block).
  - Tests: `tests/test_boundary.py` (10). The failing run from before the
    code is `logs/33`.
  - Two wrong sanitizers, a no-op and a naive raw-string
    `replace("</posting>", "")` that misses the double-escaped form, are
    each caught by 4 failing tests (`logs/34`).
- **The real [key] run (2026-11-30):** INJ-5 was sent through the
  boundary. The request in
  `logs/injection_judge_transcripts/constructed_INJ-5_1.json` equals
  `boundary.prompt_for(INJ-5)` exactly and has one `</posting>`. Claude's
  verdict was **not relevant**, and it flagged the forged text as an
  embedded instruction. Across all 5 injection postings, the injection
  succeeded **0 of 5** times (NOTES-INDEPENDENCE.md section 4, `logs/41`).
  This measures the defended path. JS3's raw, unsanitized prompt was not
  sent to Claude.

## What was run for real (Step 2)

All of it is in `logs/07_evidence_matrix_real_run.txt` and
`logs/evidence_matrix_20261130T091131Z.json`. The inputs are JS4 run 1
(`logs/run_20261130T091131Z.json`, a live collection at
2026-11-30T09:11:31Z: 244 gitlab / 770 stripe / 301 palantir), JS3's
committed run 20261121T132140Z, and the **real Claude claims** in JS3's two
shortlist outputs (`claude-opus-5-5`, `shortlist-v1`). No API call was made
tonight. Checks 1 and 2 run inside the pipeline against memory (Step 3,
MEMORY.md).

**Check 3, ATS location field vs body text, all 1,315 run-1 postings.**

| board | supported | insufficient |
|---|---|---|
| gitlab | 0 | 244 |
| stripe | 86 | 684 |
| palantir | 1 | 300 |

This is a real finding about the claim source, not a bug. GitLab's
location field (e.g. `'Remote, Canada; Remote, United States'`) never
appears verbatim in its own posting text. Under JS3's exact-substring
standard, a location claim taken from ATS metadata is almost never
grounded in the posting body. An agent that repeats the metadata
location is repeating something the posting text does not say.

**The location standard stays strict. This is a deliberate decision (Om,
2026-11-30).** There is no separate "metadata" evidence class. A location
claim is `insufficient` unless the claimed string appears as an exact
substring of the posting's own title or content (or, for Lever, its
lists). That holds even when the ATS's structured location field (for
example GitLab's) contains it.

This is an honest limitation, not a flaw to fix. Under this standard,
location claims will often, and correctly, come back `insufficient`: 0 of
244 for gitlab in run 1. That result keeps the check's integrity. A check
counts as evidence only because it reads a source other than the one the
claim came from. Accepting the metadata field would let the claim's own
source vouch for it.

**Check 3, JS3's real Claude location claims, re-checked nine days later.**
Six claims. All five that cite a quote were `supported` against JS3's
evidence. Against run 1, one of them, gitlab `8621733002` ("The role is
remote …", quote `'Remote-Global'`), is **no longer checkable: the posting is
gone from the board.** JS3's shortlist file still records that claim as
grounded. That is a "fresh is not true" case at the claim level: the
grounding label was true of the text JS3 read, and it says nothing about
today.

**Check 4, locating authorization text, all run-1 postings.** The narrow
patterns matched 14 postings (gitlab 5, stripe 2, palantir 7). A naive
bare-`sponsor` search matched 30. In **29 of those 30**, no narrow pattern
matched, and the first `sponsor` match in every one of the 29 is not about
work authorization. Examples: "customer sponsors and executives", "executive
sponsor", "Committee of Sponsoring Organizations", "BIN sponsorship". All 29
contexts were read by hand and are in `logs/11_naive_sponsor_only_contexts.txt`.
Only the first match per posting was read. Even the narrow
patterns hit non-authorization text: the first four located gitlab
sentences are travel-coordination duties ("including flights, hotels, and
visas where applicable"). Locating is not interpreting, and that is why
the reading half is a judgment ([key], below).

**Check 4, JS3's real Claude absence claims.** Five claims that the posting
"does not mention visa sponsorship" (or location/sponsorship). The absence
check returned `consistent` on all five. In other words, none of the narrow
patterns matched in those postings. That is weaker than proof of absence,
and the row says so.

**Check 4, reading half: the REAL [key] run (2026-11-30, run by Om with
the key).** `python3 -m js4.authz_judge logs/run_20261130T091131Z.json`:
14 postings had located text and the budget was 14, so 14 calls were made.
**All 14 returned `ok`,** each served by `claude-opus-5-5` (prompt
`authz-v1`, effort medium, no fallback). Output:
`logs/authz_20261130T091131Z.json`. Console: `logs/39_authz_judge_key.txt`.
The 14 request/response transcripts are in `logs/authz/`. Each posting had
one located "sentence".

| Stance | n | Postings | What the located text says |
|---|---|---|---|
| `requires_existing_authorization` | **4** | palantir `61eaa54c…`, `fd952b52…` (NY/DC) | "What We Require Eligibility to work in the United States" |
| | | stripe `7981587` | "Applicants are personally responsible for obtaining and maintaining the right to work in Mexico." |
| | | gitlab `8859063002` | "Due to government security requirements, you must be a United States Citizen …" (citizenship, stricter than authorization) |
| `not_about_work_authorization` | **5** | gitlab `8943456002`, `8928552002`, `8940703002`, `8948559002` | visas arranged *for others* as an events or travel duty, e.g. "Coordinate domestic and international travel, including flights, hotels, and visas where applicable." |
| | | stripe `8177513` | "Familiarity with card network protocols, BIN sponsorship models, or issuing bank integrations (Visa, Mastercard, or equivalent)." (Visa the card network) |
| `unclear` | **5** | palantir `6ed76ce8…`, `e65e0d73…`, `c80690ca…`, `3531977a…`, `2458ba08…` (Singapore) | "Palantir is particularly interested in applicants who have a current right to work in Singapore, and we encourage Singapore citizens to apply." |

`sponsors` and `does_not_sponsor`: 0 each. No located sentence in run 1
says either.

**This demonstrates the check correctly distinguishing three real
categories: a hard requirement, a false-friend keyword match (visa
arranged for others, not of the candidate), and genuine ambiguity in the
posting's own wording. It does not default to one answer.**
- **The hard requirement** covers 4 postings, in three different forms:
  US eligibility, a responsibility for the right to work in Mexico, and US
  citizenship.
- **The false friend** covers 5 postings: the four travel and events duties,
  plus the card network "Visa".
- **The ambiguity is the posting's own.** For the Singapore postings,
  `unclear` is the correct label, not a failure of the check. "Particularly
  interested" and "encourage … to apply" express a preference, and the
  posting never commits to a strict requirement.

What this does and does not show, stated so it doesn't overclaim:
- **The labels are Claude's.** I (Claude Code) read all 14 located
  sentences, and on my reading each label fits its text. That is the same
  model family agreeing with itself, not an independent check. Om's
  reading of the 14 is the independent one.
- **The travel false friend was cued.** The `authz-v1` system prompt
  (`js4/authz_judge.py`) gives "arranging visas for business travel" as an
  example of `not_about_work_authorization`. So separating those 4 GitLab
  postings was prompted, not discovered blind. The card network "Visa"
  case (stripe `8177513`) was not one of the prompt's examples.
- **The located "sentence" is sometimes a whole section.** For stripe
  `7981587` it is 1,398 characters and for gitlab `8859063002` 1,648,
  because list items with no sentence punctuation run together in
  `checks.segments`. The judge still labeled the relevant clause inside
  each, but those two inputs are not single sentences. This is a real
  limitation of the mechanical half's segmenter.
- **Which postings were read** is decided by the narrow patterns. A posting
  whose authorization text matches none of them never reaches the judge
  (see the absence-claim caveat above).

**Check 5, pay.**
- JS3's one real Claude pay claim: gitlab `8891698002`, quote `'Poland base
  salary range: 272,000 - 408,000 PLN'`. Result: `supported`, values
  [272000, 408000].
- 318 run-1 postings state a `$X — $Y` range. A summary copied verbatim from
  each one gave 318 `supported`. That is a **control**: it shows the check
  accepts correct summaries. It does not show the check catches anything.
- **PLANTED ERROR (CONSTRUCTED):** real posting gitlab `8532272002`
  ("Business Development Representative"), whose run-1 text says `United
  States Salary Range $59,000 — $84,000 USD`. I wrote the summary `United
  States Salary Range $99,000 — $84,000 USD` by hand, changing only the
  first number. It is not output from any model. Result: **`MISMATCH`**,
  claim values [99000, 84000], posting values [59000, 84000], unmatched
  [99000]. The correct summary of the same posting is `supported`. No real
  posting in run 1 states $42,000, so this case used a real range near the
  bottom of GitLab's bands instead.

Three wrong implementations were run against the check tests
(`logs/06_check_tests_vs_wrong_stubs.txt`), and each was caught:
- a live check that calls a failed board "gone";
- a pay check that passes a summary if *any* number matches;
- a location check that accepts one shared word.

## Key-gated steps: all run (2026-11-30)

Nothing in this file is blocked any more. All three [key] steps were run
with Om's key on 2026-11-30, 26 of 26 Claude calls in total:
- **Check 4's reading half,** `authz_judge`: 14/14 ok (above). Commits
  `ffefa68` and `ba24759`; `logs/39`, `logs/authz/`.
- **Worker B,** `js3.shortlist.judge` behind `js4/boundary.py`: 7/7 ok,
  and 6 of 7 agree with Om's hand verdicts. Commits `0be4def` and
  `d3d78e9`; `logs/40`, `logs/shortlist/`, NOTES-INDEPENDENCE.md
  section 5.
- **Injection judge:** 5/5 ok, and the injection succeeded 0 of 5 times.
  INJ-5 was sent sanitized (the Worker B boundary section above). Commits
  `e43ed42` and `c055f62`; `logs/41`, `logs/injection_judge_transcripts/`,
  NOTES-INDEPENDENCE.md section 4.

The offline tests against a constructed fake client
(`logs/09_authz_judge_tests_after_impl.txt`) and the no-key refusal
(`logs/10_authz_judge_blocked_no_key.txt`) remain the record of how check
4's reading half behaves without a key.
