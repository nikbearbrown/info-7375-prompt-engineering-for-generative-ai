# Job-Search Agent 4: The Plan, the Evidence, and the Memory

INFO 7375 Prompt Engineering and Agentic AI, fall 2026. Student: Deepak Kumaran T S. Fictional
persona on GitHub: Riley Okafor (@example.com).

**Due date.** The brief says Tuesday, December 1, 11:59 pm ET. Deepak's information (decision 5,
chosen from options drafted by Claude Code) is that the instructor moved the JS4 due date to
Sunday, December 6, 2026, 11:59 pm ET.

**Started from:** my JS3 agent, personal repo commit 25da6f5 (folder
fall2026/deepak-kumaran-ts/js3-filter-tool-score/). It was imported by `git archive` with every
blob identical (commits e339ff6 and 9e9085d), and 738 tests passed after the import. Lectern and
the Reallocation Engine were not used.

## Language and toolchain
- Python 3.15.0 (macOS 26.6.2, arm64), standard library urllib, fcntl, threading.
- requirements.txt, pinned: anthropic 2.3.0 (imported by JS1 and JS3 code, unused by JS4),
  jsonschema 4.26.0, pytest 9.2.0.
- curl 8.7.1 (the manual capture only), git 2.51.2.
- Claude Code 2.1.337, model claude-opus-5-5. It is used for building and for the plan review. No
  model is called by the agent in JS4, and there is no API key.

## Commands (run from this folder; one per line)
Set up and test:

    python3.15 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/python -m pytest -q

Check the plan, and re-derive the committed results offline:

    python3 scripts/plan_check.py PLAN.md
    python3 scripts/edge_check.py runs/20261206T190004Z
    python3 scripts/fresh_is_not_true.py runs/20261206T190004Z
    python3 scripts/two_day_diff.py runs/20261206T190004Z
    python3 scripts/check_outputs.py runs/20261206T190004Z
    python3 scripts/naive_notes_control.py

The pre-submit check needs a git clone with history. It cannot run from the zip, which has no .git:

    bash scripts/presubmit_check.sh

A new live day uses the network (GET only, allow-listed hosts) and writes new files. The memory is
now at version 2, so a new day commits with `--expect-version 2`. Replace R with the new run's id.

    .venv/bin/python -m jobwatch loop --config config/boards.json
    .venv/bin/python -m jobwatch dataset --run runs/R
    .venv/bin/python -m jobwatch diff --run runs/R
    .venv/bin/python -m jobwatch liveness --run runs/R
    .venv/bin/python -m jobwatch claims --run runs/R
    .venv/bin/python -m jobwatch check --run runs/R
    .venv/bin/python -m jobwatch memory commit --run runs/R --expect-version 2
    .venv/bin/python -m jobwatch workers --run runs/R
    .venv/bin/python -m jobwatch report --run runs/R

## What ran (all on 2026-12-06; every item is a committed file)
1. **Manual capture.** curl made 7 GETs: evidence/manual-capture/20261206T174236Z/, written up in
   CAPTURE.md.
   - Two ids guessed to be gone returned 200. Two ids known to be gone by list comparison
     returned 404.
   - A Greenhouse 404 body for a missing job is byte-identical to the one for a missing board.
2. **The plan.** PLAN.md was drafted, then reviewed in two rounds by a separate `claude -p`
   session (evidence/plan-review/).
   - Deepak verified each criticism: 19 accepted (2 only in part) and 1 rejected.
   - It was committed as "js4: PLAN.md reviewed, before the first run" (2357c98) before any run.
   - Seven later findings are logged in PLAN.md section 8.
3. **Memory version 1.** `memory init` from the imported day-1 run 20261125T200226Z (a real fetch
   of 2026-11-25): 1285 postings (a108abb).
4. **Day 2.** A real `python -m jobwatch loop` at 2026-12-06T19:00:04Z gave run 20261206T190004Z
   (826dbe2).
   - Exit INCOMPLETE (3): only the deliberate greenhouse:stripe-js2-nonexistent 404 failed.
   - 6 requests; 1266 postings.
5. **S4 to S8** (dbd63d2).
   - The two-day diff: 83 new, 102 gone candidates, 16 changed fields.
   - Liveness made 6 per-posting GETs: 6 were 404 and are recorded as `gone (404)`. 10 Ashby
     postings are `gone (list membership)`, and 86 stay `unverified (budget)`.
   - 7698 claims; the recount was ok.
   - The guarded write took memory from version 1 to 2.
6. **Stale write.** `--expect-version 1` after version 2 existed was rejected with exit 6, and the
   state stayed byte-identical (b8a9942, MEMORY.md).
7. **Fresh is not true.** Memory version 1 listed 6 postings as live that the source now says are
   gone (9274ab6, evidence/memory/fresh_is_not_true.txt).
8. **Checks on real data** (EVIDENCE.md, evidence/checks/real_check_outputs.txt).
   - The recount caught a SEEDED summary with one planted wrong number ("the trace says 6, the
     summary says 99", exit 7).
   - Real data showed the sponsorship check passing card-network "Visa" text. This is recorded,
     not fixed.
9. **Premortem.** Committed (92a7d36) before the failure was triggered.
   - The two workers raced on notes version 0. One write was rejected as stale and then accepted
     on a second attempt. The notes ended at version 2 with 50 entries, and no update was lost
     (55d222d, WORKERS.md).
   - A SEEDED control without compare-and-swap lost an update.
10. **Edge conditions.** All 23 of PLAN.md's edge conditions were evaluated on the day-2 run: 20
    passed, and 3 that can be tested only at hand-off time passed on recorded proxies. 0 failed
    (evidence/plan-review/edge_check_20261206T190004Z.txt; PLAN.md section 8, entries 8 to 10).
11. **Tests.** 797 pass: the 738 from JS3 plus 59 new ones (tests/js4/ and source-scan cases for
    the new modules). All were written by Claude Code.

## Contents
- PLAN.md: the plan and its review.
- CAPTURE.md: the hand capture of the endpoints.
- EVIDENCE.md: the tool evidence matrix and the check outputs.
- MEMORY.md: the versions, the stale write, the two-day diff, fresh is not true and provenance.
- WORKERS.md: the two workers, independence, the premortem, the triggered failure and injection as
  data.
- SIGNOFF.md: the sign-off and the driver's seat.
- SOURCES.md, FRICTIONAL.md.
- jobwatch/: the agent. JS4 adds js4cas.py, js4steps.py and js4cli.py, and changes loop.py,
  tools.py and cli.py.
- tests/: tests/js4/ is new.
- scripts/: plan_check.py, edge_check.py, fact_check.py, presubmit_check.sh and the re-derivation scripts.
- config/: boards.json and budgets.json from JS3; js4_budgets.json.
- state/seen.json (memory, version 2) and notes/notes.json (notes, version 2).
- runs/: 20261125T200226Z (day 1, imported) and 20261206T190004Z (day 2).
- data/: the two datasets.
- evidence/: the captures, the plan review, memory, checks and workers.
- fixtures/seeded/: every SEEDED file is named SEEDED_*.

## Credits
- **Claude Code 2.1.337, model claude-opus-5-5, 2026-12-06.** It wrote all JS4 code, tests,
  scripts and fixtures, and the document drafts. It ran every command and fetch. It drafted the
  options in every AskUserQuestion.
- **Plan reviewer: two fresh `claude -p` sessions, model claude-opus-5-5, 2026-12-06.** They
  produced the criticisms in evidence/plan-review/.
- **A claude.ai chat drafted the master prompt Claude Code followed.** Its model ID and date were
  not recorded (decision 73).
- **Deepak Kumaran T S.** Every decision, verification, judgment, FRICTIONAL entry and sign-off in
  these files comes from his AskUserQuestion answers (private log, decisions 1 to 82), quoted with
  provenance.
  - Almost all are options he chose from drafts by Claude Code.
  - The only answer he typed in his own words is "Due date changed to tonight" (decision 1).
  - None of the tests or code is his.
- **JS1 to JS3 code.** It was carried over from my earlier assignments, as credited in those
  folders.
