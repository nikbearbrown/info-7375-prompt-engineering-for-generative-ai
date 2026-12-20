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
`claude-haiku-4-5-20251001` in its usage, presumably for its own internal steps). 12 findings, saved unedited:
[review/claude-review-20261220T233458Z.json](../review/claude-review-20261220T233458Z.json). Its overall verdict, verbatim:
"The strongest seams are an \"independent\" check that shares its extractor and thresholds with the rules, and a held-out
evaluation whose isolation was compromised by label leakage and a deletable once-only ledger, scored against labels that
look partly wrong."

| # | severity | finding (reviewer's words, shortened) | changed by Claude after the review (2026-12-20) | my verdict: genuine / false positive, and why |
|---|---|---|---|---|
| 1 | high | the "independent" check reads the same extracted facts as the rules and repeats R7's limits, so it cannot catch an extractor miss; I3 was widened after the failure was planned | none in code; already stated in premortem and Gap Account §4.4 | SALONI-WRITES |
| 2 | high | held-out isolation overstated: v1.2 was built after Claude had seen the held-out labels | CONTRACT disclosure made precise (which results were seen: counts only) | SALONI-WRITES |
| 3 | high | labels unreliable; dev corrected only where the agent disagreed; held-out PathAI not re-checked; the 3 refuses misses are label-rule artifacts, not JS pages | evidence §4 wording corrected: open misses vs refuses misses separated; numbers unchanged | SALONI-WRITES |
| 4 | medium | the once-only ledger lives in deletable `out/`; an earlier `--set all` live run was deleted | gates G2 limit stated; CONTRACT says exactly what was seen from that run | SALONI-WRITES |
| 5 | medium | test and failure-case counts drift across files (61 vs 68; 14 vs 15) | evidence §1/§3 and data-boundary corrected | SALONI-WRITES |
| 6 | medium | the action map's Never list and CONTRACT C4 still name one host; artifact omits `check_page`, `export_shortlist` | wording fixed in all three | SALONI-WRITES |
| 7 | medium | export re-checks only the API status, the source shown to be wrong; the plan diagram has no page check | **code fixed**: export now re-runs the page check; diagram updated; the 23:30Z export ran before the fix (evidence §5) | SALONI-WRITES |
| 8 | medium | the agent failed its own bar, yet the same rules fed a live run and an approval; the approval text doesn't mention the FAIL | none yet | SALONI-WRITES |
| 9 | medium | ±15 days does not bound a wrong lag guess; the approval does not record which leads were FRAGILE | none yet | SALONI-WRITES |
| 10 | medium | the controlled-failure record is unfinished (§5 placeholder); the audit-log fix rests only on a unit test | none yet | SALONI-WRITES |
| 11 | low | the worked example ran under rules 1.0; A6 and E1 have no test | worked example regenerated under 1.2; tests still missing | SALONI-WRITES |
| 12 | low | cited targets outside the packet (October brief, Formlabs 0.317) cannot be checked by the reviewer | none: the October brief is in the repo at `fall-2026/saloni-m/final-project-film/`, which the reviewer was not given | SALONI-WRITES |

How my predictions compared: SALONI-WRITES (which ones it found, which it missed, what it found that I did not predict).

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

SALONI-WRITES: one sentence on which of these gaps worries you most and why.
