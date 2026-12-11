# Job-search agent: the lab case

Every in-class lab works on this one case. The person is fictional, the postings are real public postings, and every file is copied unchanged from the public [Reallocation Engine](https://github.com/nikbearbrown/the-reallocation-engine/tree/522711db1cd433461f40a360e6483bbb970ff612) (MIT licence) at commit `522711d`, dated 2026-11-16. A lab page shows the parts it uses, so nobody needs a private file or a network connection to follow it.

## The four files

| File | What it is | Copied from (commit `522711d`) |
|---|---|---|
| `aarav-patel.resume.json` | The résumé of **Aarav Patel, a fictional persona**: MS Information Systems, Boston, open to remote, F-1 STEM OPT, aiming at backend and platform roles. His contact details use `example.com` and a 555 number. | `search/examples/aarav-patel/resume.example.json` |
| `airbnb-board-2026-09-16.json` | Three real Airbnb postings from Airbnb's public Greenhouse board, with the ad text trimmed, captured 2026-09-16. Job ids 8189374, 8192330 and 8184174. | `.claude/skills/greenhouse-watch/tests/fixture-board.json` |
| `airbnb-second-run-2026-09-16.json` | The record of one real run of the `greenhouse-watch` skill on Airbnb's full board (163 postings) for Aarav. It is a **seeded second run**: 25 ids were removed from the state file to stand in for a later day, so 25 postings count as new. The rule kept 7 and skipped 18. The ad text is not in this file, only titles, locations, scores and reasons. | `.claude/skills/greenhouse-watch/examples/airbnb-aarav-2026-09-16/run-second-run.json` |
| `scheme.default.json` | The written matching rule (`default-0.1`, threshold 3.0) that produced those verdicts. Every rule is a string match a person can apply by hand. | `.claude/skills/greenhouse-watch/scheme.default.json` |

## The rule's verdicts are a record, not a judgment

The run record says which postings **matched the rule**. It does not say which jobs are worth Aarav's time. That is a person's decision, and several labs are about the gap between the two. The engine's own notes name one known weakness on purpose: a Staff Software Engineer post located in China clears the bar at 4.5 because the default rule only subtracts a point for a location miss.

## What this case is not

- Not a real person's data. Never put a real résumé, real contacts or a real application history in this folder or in any lab record.
- Not a live board. The postings were open on 2026-09-16 and may have closed since. A lab that needs a live check says so and marks the step **not run** when it cannot run.
- Not complete ad text. The three postings in `airbnb-board-2026-09-16.json` are trimmed to about 150–200 words each, so a claim about something the trimmed text leaves out can't be checked against this file.

## Running the stored script offline

With the engine cloned beside this repository:

```bash
python3 ../the-reallocation-engine/.claude/skills/greenhouse-watch/scripts/greenhouse_watch.py \
  --board airbnb --resume fixtures/job-search-agent/aarav-patel.resume.json \
  --state learning-artifacts/run/state.json --out learning-artifacts/run/out \
  --fixture fixtures/job-search-agent/airbnb-board-2026-09-16.json
```

The first run is a baseline: `seen=3 new=0`. It reads the two input files and writes only the state file and the `out/` folder. Nothing is fetched while `--fixture` is given.
