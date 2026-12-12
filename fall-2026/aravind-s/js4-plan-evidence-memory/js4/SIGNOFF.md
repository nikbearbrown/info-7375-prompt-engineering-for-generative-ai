# Sign-off and driver's seat: Job-Search Agent 4

My sign-off of 2026-11-28, after the second live run, checked against the record. The checks, the ten independence
calls and the decision to sign or withhold are mine; my notes are kept word for word outside the repo.

## Sign-off

**Sign-off: Job-Search Agent 4**

**Checked:**
- My own fake-board test, `tests/test_aravind_fake_board.py`, passed. It confirmed that an unsuccessful fake-board
  response (HTTP 404 on W2's real day 2 run, replayed in a temporary folder) leaves the overall run incomplete and does
  not change that board's memory, while the two real boards are still read.
- The independent checker passed all checks on the live runs: 207 on day 1, 18 on day 2, and 4 on the outage attempt
  (each run's `evidence.json` under `runs/`).
- The day 2 results come back the same when I rerun the checker myself: my recomputation, below.
- The planted error was caught. The modified code claimed 99 new postings when the saved answer had 0. The checker
  caught the incorrect count on both boards, and the run was refused without writing anything
  (`runs/demos/js4-planted-error/`).
- The stale-write test confirmed that when two runs built the same next version of Verkada's memory, the run that
  tried to create it second was refused and wrote nothing (`runs/demos/js4-stale-write/`).
- The shared-notes collisions happened on both live days, and no notes were lost (`9653959`, `780d855`).
- My premortem prediction was made before the failure was staged (`dab3d60`, triggered in `5e4b894`). All four parts
  of the prediction held (`runs/demos/js4-premortem/`).
- The posting-instruction test confirmed that instructions inside posting text were treated as data rather than
  followed (`runs/demos/js4-injection/`).
- I reviewed the 12 plan-review findings, qualified item 3, and made ten calls about whether the checks were
  independent (`js4/plan-review/`, `dca35b1`; my calls in `js4/EVIDENCE-MATRIX.md`).

**How:**
- **By hand:** I reviewed the 12 plan findings, qualified the approval requirement in item 3, made the premortem
  prediction before the staged failure, and judged the ten checks for independence.
- **By a test I wrote before reading Claude's code:** `tests/test_aravind_fake_board.py`. I wrote the situation and
  the five expected results (my own prediction) and ran it myself on 2026-11-28 at 8:14 PM ET: it passed.
- **By recomputation:** on 2026-11-28 at 8:26 PM ET I reran the independent checker myself on both day 2 runs. Its
  output was byte for byte the same as the saved results: W1's 6 checks and W2's 12, all passed.
- **With Claude's help:** I built the agent, the independent checker, the plan, the staged demonstrations and the
  automated tests with Claude Code's help, and had it run the live watchers under my approved plan and report their
  results.

**Not checked:**
- A job reposted under a different ID may appear to be a new posting.
- A posting missing for only one day may be incorrectly treated as gone.
- A job that is closed but still marked as listed may be treated as live.
- The correctness of the filter's keep, reject, and cannot-tell decisions is not independently verified by the
  checker.
- Work-authorization wording outside both sets of recognized patterns may be missed.
- Pay information that is not included in the posting text cannot be checked.
- The two watchers are not independent because they share the same program, laptop, and internet connection.
- A run that stops after writing notes but before updating memory can leave those files out of sync until the next
  run. My staged failure covered only a posting that was still listed at that next run; if the posting disappears
  first, the two would stay out of sync. This has not been fixed.
- The evaluation covered only three real job boards (OpenAI, Verkada and Palantir) and two live days (2026-11-26 and
  2026-11-28).

**Not claiming:** This agent does not guarantee that a listed job is actually open. Two postings listed on November 26
were gone by November 28, one at OpenAI and one at Verkada. It does not prove that Jane is legally eligible for a job,
guarantee that the filter makes the right decision, or provide two independent opinions through its two watchers. It
does not apply for jobs, send emails, or log in to job-board accounts.

**Signed or withheld:** Signed: Aravind Sundaravadivelu, 2026-11-28. (My notes withheld it pending my
recomputation; I signed once it matched, at 8:36 PM ET.)

## Driver's seat

| What Claude should do | What I should do | Why the decision stays mine |
|---|---|---|
| Run the watchers and collect job postings. | Decide which jobs are worth considering. | The agent cannot fully understand my career priorities. |
| Run the checker and show the evidence behind each claim. | Decide whether each check is truly independent. | Both the agent and checker were built with Claude Code, and they still share some assumptions and source data. |
| Stage failures in a sandbox and report what happened. | Predict the failure before it is staged, then review the failures and decide whether the fixes are acceptable. | I need to understand the remaining risks before trusting the system. |
| Explain which files and sources each check uses. | Decide whether the evidence is sufficient and whether to sign off. | Only I can take responsibility for accepting the results and their limitations. |

I rated only two of the ten checks as independent. Claude can explain how the checks work and identify what they
share, but deciding whether that is enough evidence is my responsibility. I should not treat a separate checker as
automatically trustworthy just because it runs in a different program.
