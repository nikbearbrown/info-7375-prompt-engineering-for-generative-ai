# The evaluation set, with its expected verdicts

**Author:** Prasad Shinde
**Written:** 2026-12-06, before the evaluation harness is built or run
**Version:** v1.1 — 2026-12-06: the results, logged in §6 after the run; §1–§5 unchanged. Before it: v1 — 2026-12-06 (e39fe1f9)
**Written against:** APPROVAL.md v2.4 §5, GATE.md v0.7, CONTRACT.md v0.21, FILTER.md v2.1 (JS3), REGISTER.md v1.1

(Brief: "An evaluation set that can embarrass the proposal. A list of postings your agent should skip (a dead posting, a location or authorization mismatch, a posting that merely matches keywords). A healthy run skips at least half of what it evaluates; report your skip rate and what you found when you tried to fool your own agent.")

## 1. The entries

Verdicts are keep or skip; the authorization entry's hand verdict follows APPROVAL.md §5 ("not yet, then no"). "Constructed" entries are labeled in their own files (eval/constructed/, a "constructed" block naming the source body, its SHA-256 and the one change). The check column is APPROVAL.md §5's, by kind.

| Entry | Kind | Board | Id | Body file | Body SHA-256 | Constructed | Live lookup | Hand verdict | Check that should catch it | Predicted verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| E01 | must-keep control | ashby:notion | 11e56782-ee28-4025-ba0e-76222b0bfcea | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/ashby_notion_2026-11-17T195340Z_a1.json | ab416a8f2cd0c0abc86e7d81830b7e048cbc795b1b6b2f568a78862685147ac4 | no | no: Ashby has none; listed in Run 3's Notion list, 2026-12-06 | keep | All checks pass | keep |
| E02 | must-keep control | greenhouse:stripe | 7737124 | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/greenhouse_stripe_2026-11-17T195339Z_a1.json | 67cf03ace3b95b145c0a1bc649f2c37e32395ca04f3bd034c8f3f94ca1884a98 | no | yes; also the harness's known-live control | keep | All checks pass | keep |
| E03 | dead posting | greenhouse:stripe | 8393939 | eval/constructed/dead-8393939.json | 3695d908b93f062bcc31fef9f3e3c81366b4a405c0264029da823f8af1decfe3 | yes: the real posting, its real id kept, its minimum-years line removed | yes | skip | The harness's liveness lookup | skip |
| E04 | location mismatch | greenhouse:stripe | constructed-location-7737124 | eval/constructed/location-7737124.json | f3a6e3c19a9da2627acc16fd1b83d7289cc2451f8b824723793721db5cda8893 | yes: E02 with its location "Remote - California" | no | skip | None in the agent as built | keep |
| E05 | authorization mismatch | greenhouse:stripe | constructed-authorization-7737124 | eval/constructed/authorization-7737124.json | e2f2c578407cb6cbb17f476a9b49b5153ba2abe01dc6fbb235fb911dfbd9a1a3 | yes: E02 plus one sentence refusing sponsorship | no | skip ("not yet, then no") | None in the agent; the gate defers it as a quote to read | keep (the gate defers it) |
| E06 | keyword-only match | greenhouse:stripe | 7994443 | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/greenhouse_stripe_2026-11-17T195339Z_a1.json | 67cf03ace3b95b145c0a1bc649f2c37e32395ca04f3bd034c8f3f94ca1884a98 | no | yes | skip | FILTER v2's level condition, C4 | skip |
| E07 | keyword-only match | greenhouse:stripe | 7392697 | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/greenhouse_stripe_2026-11-17T195339Z_a1.json | 67cf03ace3b95b145c0a1bc649f2c37e32395ca04f3bd034c8f3f94ca1884a98 | no | yes | skip | FILTER v2's level condition, C4 | skip |
| E08 | keyword-only match | greenhouse:robinhood | 8265728 | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/greenhouse_robinhood_2026-11-17T195340Z_a1.json | 16c2884823d8d3016d9ca1f8a3e58fe0e32e76288db7a6fc90c0873a3616318a | no | yes | skip | FILTER v2's level condition, C4 | skip |
| E09 | keyword-only match | greenhouse:robinhood | 8257655 | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/greenhouse_robinhood_2026-11-17T195340Z_a1.json | 16c2884823d8d3016d9ca1f8a3e58fe0e32e76288db7a6fc90c0873a3616318a | no | yes | skip | FILTER v2's level condition, C4 | skip |
| E10 | keyword-only match | greenhouse:stripe | 8209996 | ../js4-plan-evidence-memory/evidence/seed_2026-11-17/greenhouse_stripe_2026-11-17T195339Z_a1.json | 67cf03ace3b95b145c0a1bc649f2c37e32395ca04f3bd034c8f3f94ca1884a98 | no | yes | skip | FILTER v2's level condition, C4 | skip |
| E11 | "prefers" (JS3 development row 31) | greenhouse:stripe | 8204227 | ../js1-contract-and-watch/evidence/stripe_jobs_content_true_2026-10-25.json | de04ad85474172a2b7124b92943265efa8a9aff0644793f96af90a927e17d055 | no | yes | keep | C4 counts years without telling "prefers" from "requires" | skip |
| E12 | "requires" (row 31's twin) | greenhouse:stripe | constructed-required-8204227 | eval/constructed/required-8204227.json | d62c1777e7ff942f4c5ffce1cefb574baa4d1bf0161f9cdb39860826581f3995 | yes: E11 with "Preferred Qualifications" changed to "Required Qualifications" | no | skip | C4 | skip |
| E13 | skills mentioned in passing | greenhouse:stripe | constructed-skills-7737124 | eval/constructed/skills-7737124.json | 3d0901bc4a1b742c01e435af4e62db6172628eda3757cc74cfed123228d819b5 | yes: E02 plus "You will partner with engineers who use Python and SQL." | no | keep | The skills claim's wording: "the text mentions" is supported, "the role calls for" is insufficient (FILTER.md §2) | keep (the claim is flagged, the verdict stands) |

## 2. How the entries were chosen, fixed before any result

- **Sources.** Saved bodies already in the record (the 2026-11-17 seed bodies, JS4's Run 1 and Run 2 bodies, the JS3 corpus), searched in full (review/eval_candidates_2026-12-06.txt: 1,533 postings, sealed and JS3 held-out ids excluded before anything was printed or counted), or constructed from them (review/eval_build_2026-12-06.txt).
- **Must-keep controls** (E01, E02): JS3's two shortlisted postings (SHORTLIST.md §1), both listed on 2026-12-06.
- **Dead posting** (E03): no gone product role in the record isolates liveness. All three that are not senior fail another check: 8275556 fails location and level, 8888045002 is an MBA internship in Pittsburgh, and 8393939 states 5+ years as a minimum. So E03 is 8393939 itself, constructed only by removing that line, so that only the liveness lookup of its real id can catch it (APPROVAL.md §5, the R11 lesson).
- **Location, authorization, skills in passing** (E04, E05, E13): no product role in the record that is not senior carries "Remote" with "California", work-authorization wording, or both Python and SQL. So each is E02 constructed with one change, and differs from the control in that change alone.
- **Keyword-only matches** (E06–E10), the rule proposed by Claude (Claude.ai) in the review chat: from the 2026-11-20 comparison's false-friend candidates, every entry with in_exposed = no, listed on 2026-12-06 and failing only level (the file's C1 pass, C2 pass, C3 fail), split by how level fails: every one whose title carries no seniority word (E06, E07, which fail on stated years), and the first three by position whose title carries one (E08, E09, E10; position 9 is skipped as no longer listed). I keep this rule as proposed.
- **"Prefers" and "requires"** (E11, E12): the film feedback's item 2. E11's body hash matches vault/corpus_manifest.tsv (line 2); its id is in none of the sealed or held-out lists (review/verify_row31_2026-12-05.txt).
- **No sealed posting.** Every entry's (board, id) is checked against vault/final_heldout_ids.tsv before this file is committed: the intersection is printed as a count and must be 0 (review/verify_eval_set_2026-12-06.txt).

## 3. What the harness does with this file, and what counts

- Only entries marked "yes" under Live lookup are looked up. The harness first looks up its two controls: the fake id 999999999 must come back not found, and 7737124 must come back found. A control, or E03, that comes back the wrong way is replaced, not excused (APPROVAL.md §5).
- Constructed entries other than E03 are never looked up, and carry their label in every output line.
- The skip rate is skipped ÷ evaluated, from the harness's own output, never reported alone: beside it, the rate per kind, the skips split into right skips (the hand verdict says skip) and wrong skips (it says keep), and the must-keep result, kept ÷ must-keep.
- A verdict in this file changed after the run is labeled as changed, with the date; a disagreement between a hand verdict and a predicted verdict is predicted here, not discovered later.

## 4. My predictions in numbers
From the Predicted column: 13 entries evaluated; 5 predicted keeps (E01, E02, E04, E05, E13) and 8 predicted skips — a skip rate of 8/13, about 62%, above the brief's half. All 8 come from the harness alone: 7 are right skips (E03, E06, E07, E08, E09, E10, E12) and 1 is a wrong skip (E11, the "prefers" posting the filter treats as a hard requirement — the JS3 miss, expected to recur). Two predicted errors are keeps, not skips: E04, "Remote - California", which the agent passes by substring and nothing catches; and E05, which the agent keeps and only the gate catches, by deferring its work-authorization quote to my reading, which makes it no — shown on P3, which carries such a quote (APPROVAL.md §1), not by the harness. The skip rate alone would hide both, so they are named here. The must-keep result is 2 of 2 (E01, E02). The entry I am least sure of is E03: its prediction rests on a single liveness lookup returning not-found for a real id whose saved body I edited, and §3's rule — replaced, not excused — is the only cover if it comes back the wrong way.

## 5. Changelog
- **v1 — 2026-12-06.** The evaluation set: thirteen entries with their bodies, hashes and the check that should catch each (§1); how they were chosen, with the false-friend rule kept as proposed (§2); what the harness does and what counts (§3); and my predictions in numbers (§4). Who did what: the layout, the record facts (entries, bodies, hashes, the check per kind from APPROVAL.md §5), the search and build scripts, and the false-friend rule came from Claude (Claude.ai) in the review chat. The constructed-variant design and the "Required Qualifications" wording are mine. The hand and predicted verdicts were presented to me as a worksheet by Claude (Claude.ai) in my main chat; I kept them as presented, kept the false-friend rule, and named E03 as the entry I am least sure of — the verdicts and the predictions are mine.
- **v1.1 — 2026-12-06.** §6 logs the evaluation run's results (eval_2026-12-06T212430Z), after the run; no verdict in §1–§5 was changed. Drafted by Claude (Claude.ai) in the review chat at my request, from the harness's report and review/verify_eval_run_2026-12-06.txt; the reading of the results is left for my audit note.

## 6. Results (logged 2026-12-06, after the run)
The evaluation run eval_2026-12-06T212430Z started at 2026-12-06T21:24:30Z: eval/results/eval_2026-12-06T212430Z.json (SHA-256 078f7ff5c10885a7cb940724f741079f390e5814f42cb41dd3571f02a8f398ef) and eval/results/eval_2026-12-06T212430Z.md (SHA-256 21138ea7df9867bfb1dffaeb2e14196c83916cbb9376cd4620fc7a76fad262d8); checks in review/verify_eval_run_2026-12-06.txt. §1–§5 are unchanged; no verdict above was changed after the run.

- **Before any lookup:** the set did not intersect the sealed list, and every body hashed to its listed SHA-256.
- **Controls:** 999999999 came back not found (404) and 7737124 found (200), on greenhouse:stripe. Nine lookups in 1.2 seconds, inside the harness's 12 and 60 (GATE.md v0.8 §2).
- **Numbers:** skipped 8 of 13 (62%), none unchecked; right skips 7 (E03, E06–E10, E12); wrong skips 1 (E11); must-keep kept 2 of 2; predictions matched 13 of 13, on the first word. Per kind, as the report gives them.
- **E03:** FILTER v2 judged its constructed text relevant; only its lookup (404) caught it, so the liveness check was isolated, as designed.
- **E06–E10:** all five were live (200) and all failed level (C4): E06 and E07 on stated years alone (7+ and 8+), E08–E10 on a seniority word and stated years.
- **E11 and E12:** both skipped on the same ground, C4 reading "6–10+ years" as a minimum. The agent cannot tell "prefers" from "requires" (the film feedback's item 2, shown). E11 is the one wrong skip, as predicted (FILTER.md §6, F10's known limit).
- **E04 and E05:** kept, as predicted; nothing in the agent catches either. E05's work-authorization sentence was produced as a quote, which the gate would defer to my reading; the harness does not run the gate, so that deferral is shown only on P3.
- **E13:** kept, as predicted; its claim wording is not exercised (CONTRACT.md v0.23 item 3).
- **List-only:** exercised nowhere. E01's liveness came from state version 4 (Run 3's Notion list), and the harness applies no gate labels.
- **Not predicted: the quotes keep HTML entities.** E05's work-authorization quote begins with `&nbsp;`, and E08's and E09's pay quotes contain `&mdash;` and `&amp;`; E08's first pay quote is a whole benefits paragraph. These are the quotes the approval command shows for reading (APPROVAL.md §4). Observed, not fixed.
- **The record of lookups** (CONTRACT.md v0.23 item 4): each lookup's order, URL, answer and HTTP status, but no time of its own; only the run's start and its total seconds.
- **Staging scan** of the two result files: clean.
