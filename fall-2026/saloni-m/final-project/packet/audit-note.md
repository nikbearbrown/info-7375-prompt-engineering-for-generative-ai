# 9. Audit note

prev: [artifact](artifact.md) · next: [transfer reflection](transfer-reflection.md)

The reviewer was one Claude call (`scripts/review_packet.py`, prompt `prompts/review_packet_v1.md`).
It was read-only: no tools, no MCP, an empty temp folder, and the packet pasted in as data. It could
not run anything. The script refuses to run until §1 below is committed.

## 1. My predictions before the critique

<!-- PREDICTIONS START -->
Saloni, 2026-12-20, dictated and pasted word for word, committed before the review:

1. `README.md` and the evaluation report — held-out evaluation integrity: A reviewer may criticize the held-out evaluation because the labels for all 40 postings were visible to Claude, including the held-out labels. Although the held-out evaluation was run only once after the rules were frozen, it was not fully blind. The FAIL result (16/20 open and 17/20 refusal agreement) must remain prominent, and the report should not imply independent blind validation.
2. `CONTROLLED-FAILURE.md` and the gate implementation — independence of the checker: A reviewer may question the phrase "independent checker." The checker is separately implemented and caught the I3 violation, but that does not establish complete independence from shared assumptions, input data, or the overall system design. The documentation should explain exactly what is independent and avoid implying a fully independent external audit.
3. `LABELING-RULE.md`, `SOURCES.md`, and `eval/labels.csv` — label provenance: A reviewer may question whether the labels were genuinely produced independently by hand. The initial CSV was AI-assisted, then reviewed and corrected by me. The documentation should disclose that process accurately, distinguish my verification from the initial drafting, and avoid claiming that every label was independently hand-labeled.
<!-- PREDICTIONS END -->

## 2. The reviewer's findings and my verdicts

**[model output]** One `claude -p` call, started 2026-12-20T23:33:26Z, model `claude-sonnet-5-5` (the CLI also reported
`claude-haiku-4-5-20251001` in its usage; this packet did not ask for it). 12 findings, saved unedited:
[review/claude-review-20261220T233458Z.json](../review/claude-review-20261220T233458Z.json). Its overall verdict, verbatim:
"The strongest seams are an \"independent\" check that shares its extractor and thresholds with the rules, and a held-out
evaluation whose isolation was compromised by label leakage and a deletable once-only ledger, scored against labels that
look partly wrong."

| # | severity | finding (reviewer's words, shortened) | changed by Claude after the review (2026-12-20) | my verdict: genuine / false positive, and why |
|---|---|---|---|---|
| 1 | high | the "independent" check reads the same extracted facts as the rules and repeats R7's limits, so it cannot catch an extractor miss; I3 was widened after the failure was planned | none in code; already stated in premortem and Gap Account §4.4 | Genuine. The checker is separately implemented, but it shares the extractor and some system limits. It caught the I3 violation, but calling it fully independent would overstate its independence. |
| 2 | high | held-out isolation overstated: v1.2 was built after Claude had seen the held-out labels | CONTRACT disclosure made precise (which results were seen: counts only) | Genuine. The held-out labels were visible to Claude, so the evaluation was not fully blind. Running the evaluation only once after freezing the rules does not remove that limitation. |
| 3 | high | labels unreliable; dev corrected only where the agent disagreed; held-out PathAI not re-checked; the 3 refuses misses are label-rule artifacts, not JS pages | evidence §4 wording corrected: open misses vs refuses misses separated; numbers unchanged | Genuine. The refusal-label disagreements expose weaknesses in the labeling process. Some misses reflect labeling-rule inconsistencies, and the AI-assisted initial drafting must be disclosed. The labels should not be presented as independently validated ground truth. |
| 4 | medium | the once-only ledger lives in deletable `out/`; an earlier `--set all` live run was deleted | gates G2 limit stated; CONTRACT says exactly what was seen from that run | Genuine. The once-only ledger is not tamper-proof if records can be deleted. The earlier all-40 live run was deleted, which limits the completeness and reproducibility of the evidence. |
| 5 | medium | test and failure-case counts drift across files (61 vs 68; 14 vs 15) | evidence §1/§3 and data-boundary corrected | Genuine. Inconsistent test and failure-case counts across documents were a real documentation problem, even though they have now been corrected. |
| 6 | medium | the action map's Never list and CONTRACT C4 still name one host; artifact omits `check_page`, `export_shortlist` | wording fixed in all three | Genuine. The original host-boundary descriptions were inaccurate after page-level liveness checks were added. The action surface and network boundary needed to be updated. |
| 7 | medium | export re-checks only the API status, the source shown to be wrong; the plan diagram has no page check | **code fixed**: export now re-runs the page check; diagram updated; the 23:30Z export ran before the fix (evidence §5) | Genuine. The earlier export checked only API status and did not repeat the page-level liveness check. The code fix addresses this, but the original export evidence predates that fix. |
| 8 | medium | the agent failed its own bar, yet the same rules fed a live run and an approval; the approval text doesn't mention the FAIL | none yet | Genuine. The live approval should be understood separately from the held-out evaluation failure. Approving five leads for human review does not establish that the system passed evaluation or is safe for autonomous job screening. This distinction should be explicit in the decision and approval documentation. |
| 9 | medium | ±15 days does not bound a wrong lag guess; the approval does not record which leads were FRAGILE | none yet | Genuine. A ±15-day sensitivity check does not establish that the hiring-lag estimate is accurate or bounded. The fragile recommendations and uncertainty should remain visible in the approval record and documentation. |
| 10 | medium | the controlled-failure record is unfinished (§5 placeholder); the audit-log fix rests only on a unit test | none yet | Genuine. The original §5 was incomplete, and a unit test alone does not demonstrate every aspect of audit-trail behavior in an end-to-end workflow. The corrected explanation and regression test improve the evidence, but the limitation should remain disclosed. |
| 11 | low | the worked example ran under rules 1.0; A6 and E1 have no test | worked example regenerated under 1.2; tests still missing | Genuine. The outdated worked example was a real documentation error and has been corrected. A6 and E1 remaining untested must also be stated clearly rather than implied to have passed. |
| 12 | low | cited targets outside the packet (October brief, Formlabs 0.317) cannot be checked by the reviewer | after Saloni's verdict: the October brief is now copied into the submission, `evidence/prior/october-pitch-PROJECT-BRIEF-2026-10-13.md`, and the premortem links the copy | False positive, with a qualification. The October brief is available on GitHub, so the source is not missing from the project repository. However, if it is cited as part of the submitted packet, its location should be clearly identified and accessible to the reviewer. If it is not included in the submitted materials, this remains a documentation gap. |

Verdicts above: Saloni, 2026-12-20, dictated and pasted word for word.

**How my predictions compared** (a factual mapping, written by Claude): prediction 1 (held-out not blind) → finding 2 (and 4);
prediction 2 (the checker is not fully independent) → finding 1; prediction 3 (label provenance) → finding 3. All three were found.
Not predicted: count drift (5), the boundary wording (6), export using only the API (7), the approval vs the FAIL (8),
the lag bound (9), the unfinished §5 (10), the stale worked example (11), and citations outside the packet (12).

## 3. Failed cases

| case | what happened | status |
|---|---|---|
| F13 "will not be providing visa sponsorship" | agent said **apply** to a posting that refuses sponsorship | known gap, not fixed: no dev posting used this wording, and adding patterns only for my own invented cases would be tuning to the test |
| F14 "must be U.S. persons" (export control) | agent said **apply** | known gap, not fixed: same reason |
| dev: ginkgobioworks:5152834007 | v1.0 extractor missed "unable to sponsor or take over sponsorship" | fixed in extractor v1.1 (dev tuning, [CONTRACT changes](../CONTRACT.md#changes-after-the-contract-was-committed)) |
| controlled failure B6 | with R7 off, a senior role came out network first; refused at A5 by I3. The refused attempt was **not** in the audit trail | caught; the rule restored; refusals now logged, with a regression test ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)) |
| held-out: FAIL (open 16/20, refuses 17/20, 0 unsafe) | the 4 `open` misses are JavaScript career pages (PathAI ×2, EverQuote ×2); the 3 `refuses` misses follow from the labels' "closed → no" rule (2) or break it (1) | not re-labelled; result of record stands ([evidence §4](evidence.md#4-held-out-evaluation)) |

## 4. Gap Account

What a reviewer **of this kind** (one model reading the packet's text, once, without running anything)
could never reach, and so did not check:

1. **Whether the postings say what the snapshot says.** It saw my summaries of the evidence, not the
   pages. Only re-fetching or opening the URLs on 2026-12-20 can check that, and the pages change.
2. **Whether my labels are right.** It cannot open the 40 pages, and there is no second labeller. My
   agreement numbers measure the agent against one person's judgment on one day.
3. **Whether the code does what the packet says.** It was given Markdown, not `optc/`. "The check does not import
   the rules" is checked by a test, not by the reviewer.
4. **The shared blind spot.** The independent check re-reads the same extracted facts as the rules. A refusal the extractor
   misses (F13, F14) is invisible to the rules, the check **and** the reviewer. Only a person reading the posting
   catches it, which is why the gate stays.
5. **Whether the hiring-lag guesses are anywhere near reality.** Nobody in this loop has time-to-hire data, me included.
6. **Whether I actually read each URL before approving.** The fingerprint proves which text was shown, not attention.
7. **What happens over time**: stale H-1B data, boards that move off Greenhouse, wording that changes. It
   saw one day.

The gap that worries me most is the lack of genuinely independent held-out validation: Claude had access to the held-out labels, and the labels themselves were initially AI-assisted and later reviewed by me. This limits how confidently the evaluation can establish generalization, so the held-out FAIL must be treated as a warning rather than explained away.
