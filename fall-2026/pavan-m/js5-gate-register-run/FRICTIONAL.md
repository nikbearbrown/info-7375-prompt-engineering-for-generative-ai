# FRICTIONAL — Job-Search Agent 5

## Entry 1 — December 9, 2026: Starting point
Dec 9, 2026: Started JS5 from my own JS4 (`10292a07`). Copied the existing code, tests, config, data, scripts, and FILTER.md unchanged, along with JS4 PLAN, EVIDENCE, and PREMORTEM as reference copies in `evidence/`. Carried over memory at v3 and notes at v6 from the Nov 30 run, leaving a nine-day gap. All 86 tests passed. Based on my JS2/JS3 grades, I will make my own decisions in APPROVAL.md and REGISTER.md before requesting reviews. I will maintain FRICTIONAL in my own words. I am not using Madison because the link is unconfirmed, and I am keeping my résumé out of the repository. I noticed other students' JS4 and JS5 folders in the class pull but did not open them. Commit: `161935b4`

## Entry 2 — December 9, 2026: Live run 1
Ran JS5 live for the first time at 23:34, with output saved in `out/js4/2026-12-09T233454/`. The per-board diff showed memory advancing from v3 to v4 and notes from v6 to v8. S9 found 0 mismatches; exit code 1 came only from the bad board. I noticed the liveness check reported "nothing to check" with 0 requests despite 18 gone Glean postings. Further investigation showed that `evidence/js4/` does not exist, although `agent/run_js4.py` references two validation JSON files inside it. I decided to leave this unfixed for now and retain the run as evidence. Commit: `8f7f3070`
