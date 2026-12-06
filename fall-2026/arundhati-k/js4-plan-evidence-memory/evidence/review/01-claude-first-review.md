# First review of PLAN.md — by Claude (claude-opus-5-5), 2026-11-30

Reviewer: Claude Code, as **first reviewer** (not a classmate or TA). Reviewed PLAN.md §1–5 as written on
2026-11-30, before any run in this folder. Claude also wrote most of the code, so this review is **not
independent** of the code it criticises. Each criticism below was tested by Claude on a scratch copy outside
this folder (gate markers replaced by placeholders so the gate would open there). Those are Claude's scratch
runs, not my runs. To check them myself, use the commands at the end.

## R1 — a failed board looks like "every posting removed" in the two-day diff (breaks §4 rule 2)

§4 rule 2 says a failed board must not be treated as zero postings. `run.py day` follows that rule. But
`run.py diff` compares two raw folders and **ignores board status**.

Scratch test: copy 2026-11-25 to a fake "2026-11-26", corrupt only `notion.json.gz`, then run
`diff 2026-11-25 2026-11-26`. Output: `kept 914, added 0, removed 174`. All 174 of the "removed" postings are
Notion, the board that failed. A stranger reading the diff would conclude Notion took down every posting.

The §3 edges do not catch this, because the diff is not on any edge.

## R2 — "new" is wrong after a board failed on the previous run (counterexample)

S3 claims a posting is **new** when it is "not in memory before this run". Memory cannot tell
"never existed before" from "its board failed last time, so it was never seen".

Scratch test: day A = 2026-11-10 data with notion corrupted; day B = the real 2026-11-10 data.
- Day A: notion failed (PARTIAL), and W-ASHBY skipped.
- Day B: **155 of 155 Notion postings were claimed `new: true`**, and memory gave every one `first_seen` = day B.
  Stripe and Figma: 0 new.
- All 7 edges passed on both days.

These postings were not new. The claim is wrong, nothing in the plan stops it, and the wrong `first_seen` then
stays in memory for good.

This is the same root as R1: the plan says what to do *on* the day a board fails, but not on the **next** run,
when memory has a hole.

## R3 — 50 liveness checks cover only a small sample of memory

Memory after the two seeded days holds about 1,250 postings. A liveness budget of 50 per run checks about 4%
of them. Every other "listed" fact stays unconfirmed. That is fine if the plan and the summary say so. Right now
neither says that most "live" facts were never checked. The budget values are the same as the earlier Claude
defaults in `config/budgets.json`. Worth saying in your own words why 60 and 50 are right.

## R4 — "budget changes must be documented before the next run": where?

§5 says changes are documented, but names no place for it. `config/budgets.json` has no change log. The code
reads budgets once at start (`run.py` line 24) and never writes them, so "cannot change its own budgets while
running" does hold. Nothing records *who* changed a value or *when*.

## Not found

- No cycle in the §2 graph, and S0 makes day 1 runnable.
- The stale-write path (§4 rule 3) behaves as written in the earlier smoke test.

## How to check these myself

From the JS4 folder, in a scratch copy (never in `state/`):

```bash
S=$(mktemp -d) && cp -R config data jsagent4 run.py PLAN.md PREMORTEM.md "$S"/ && cd "$S" && sed -i '' 's/\*\*\[ARUNDHATI\]\*\*/(scratch)/g' PLAN.md PREMORTEM.md && mkdir -p data/raw/2026-11-26 && cp data/raw/2026-11-25/*.gz data/raw/2026-11-26/ && printf x | gzip > data/raw/2026-11-26/notion.json.gz && python3 run.py --no-commit-check diff 2026-11-25 2026-11-26
```

R2: same scratch folder, then:

```bash
mkdir -p data/raw/2026-11-09 && cp data/raw/2026-11-10/*.gz data/raw/2026-11-09/ && printf x | gzip > data/raw/2026-11-09/notion.json.gz && python3 run.py --no-commit-check day --date 2026-11-09 --seeded && python3 run.py --no-commit-check day --date 2026-11-10 --seeded && python3 -c "import json;c=json.load(open('out/day-2026-11-10/claims.json'));print('new=true:',sum(1 for x in c if x['kind']=='new' and x['value']))"
```

## After the fix (added 2026-11-30, later the same night)

R1 and R2 were fixed under Arundhati's new §4 rule, tests first (`evidence/logs/04-gap-tests-before-code.txt` shows 9
failing; `05-tests-after-gap-rule.txt` shows 63 passing). **Running the two commands above now shows the fixed
behaviour, not the bug.** In Claude's scratch rerun:

- R1 printed `removed 0` and `INCOMPLETE boards (not counted): {'notion': ...}`. Before the fix it printed `removed 174`.
- R2 printed `new=true: 0`. All 155 Notion postings are now `"returning after an unverified gap"`. Before the fix: `new=true: 155`.
- The real seeded diff 2026-11-10 → 2026-11-25 is unchanged (kept 892, added 196, removed 181, changed 58).
