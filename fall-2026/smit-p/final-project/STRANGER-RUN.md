# Stranger run

## Executive summary
Two people who did not help build Waypoint tried to set it up from the GitHub README. Henil Gajjar, a software engineer, got it running without a major blocker and asked where the hotel and other data come from. A second friend with no programming or GitHub background could not install it, not knowing how to get the code, how to run the install commands, or where to get the API keys. The README assumed a developer. I added an "Optional keys" table after the first run and a step-by-step "First-time setup" guide after the second. The second tester has not yet retried with the new guide.

## Content

### Stranger run 1: Henil Gajjar (software engineer)
- **Who:** Henil Gajjar, a software engineer and my roommate. Henil did not help build Waypoint.
- **How it was set up:** I asked Henil to go to the GitHub repository (github.com/SmitPatel-31/waypoint) and set up the project by following the README. _(Smit: say whether Henil used any API keys, e.g. "no keys; rules planner")_
- **Date / commit / machine:** _(Smit to fill: date of the run, the commit cloned, the OS and Python/Node versions)_
- **Outcome:** Henil set the project up without any major issue. A software engineering background made the install steps straightforward.
- **Where Henil had questions:** how the hotel information is obtained, and which data APIs the project depends on (which ones need a key and what happens without one).
- **Help given:** I answered those questions myself. _(Smit: add anything else you helped with, or "nothing else")_
- **What I changed as a result:** the README explained the data sources only in a table far below Install, so the key question was not answered at the point where a new user needs it. I added an **"Optional keys"** table to [README.md "Install"](README.md#install): each key, what it turns on, and what the app does without it (for hotels: a lodging listing from the travel guide instead of a priced Google Hotels search). The table was drafted with Claude on 2026-12-20 from Henil's questions.

### Stranger run 2: a non-programmer
- **Who:** a friend with a mechanical engineering background, now doing a Master's in product management. No prior GitHub or programming experience; did not help build Waypoint. _(Smit: add the name if your friend agrees to be named, or leave as is)_
- **Date / machine:** _(Smit to fill: date of the run, the OS)_
- **Outcome:** **the install did not succeed.** This run failed.
- **Where the setup stalled:**
  1. GitHub itself: with no prior GitHub knowledge, it was not clear how to get the code from the repository onto a computer.
  2. Installing: it was not clear how to run the install steps. The README gave terminal commands with no explanation of where to type them or what had to be installed first.
  3. API keys: it was not clear where to get the APIs from. The README did not say that no keys are needed to run Waypoint, or where each key comes from.
- **Help given:** _(Smit: say what you told or showed your friend, or "none")_
- **What I changed as a result:** a new [README "First-time setup"](README.md#first-time-setup-no-github-or-coding-experience) section, linked from the top of the README. It covers installing Python and Node, getting the code with GitHub's **Download ZIP** (no Git needed), opening Terminal and moving into the folder, the install and run commands one at a time, that **no API keys are needed**, and the website for each optional key and where to paste it. It also states that only macOS was tested. Drafted with Claude on 2026-12-20 from this account of where the setup stalled.
- **Not yet checked:** the tester has not retried with the new guide, so I cannot yet say it fixes the problem. _(Smit: after a retry, record whether it ran and where it stopped.)_

### What the two runs show together
- The README worked for a reader who already knew Git, Python and Node, and failed for one who did not. The gap was missing context, not broken commands: Henil ran the same commands successfully.
- Both people asked about API keys, so "which keys, from where, and are they required" was the least clear part of the README for both readers.

### What the first run can and cannot show
- It shows that a software engineer can set the project up from the README alone, and that the data and key requirements were the least clear part.
- It cannot show how a less technical user would do. Henil's experience made it easy to get past steps a beginner might find hard, so "no major issue" is a statement about this tester, not about every reader.
- I did not time each step or keep a log during the run; this account is written from what Henil told me afterwards.

### Earlier: clean-clone self-test (not a stranger)
A self-test does not show what a stranger would get stuck on, because the person running it already knows the project. It is kept here because it caught a real install bug.

**Clean-clone self-test (2026-12-10, commit `4afcf23`, macOS, Python 3.12, Node 22):**
- `git clone` of the local repo into a temp folder (no `.env`, no `.venv`, no `node_modules`, no caches).
- Backend: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then
  `.venv/bin/python -m unittest discover -s tests` with no API keys set: **69 tests OK**.
- Frontend: `npm ci && npx tsc --noEmit` **failed**: `app/layout.tsx(26,50): error TS2304: Cannot find name
  'LayoutProps'`. That type is generated by `next dev`/`next build`, so it existed on Smit's machine but not in a fresh
  clone, and CI (type check before build) would have failed the same way. Fixed by typing `children` directly; after
  the fix `tsc` and `eslint` pass in the clone.
- Ran the clone with no keys (backend :8100, frontend :3100 with `BACKEND_URL`): `/api/health` says Claude off and no
  optional keys; planning Boston→Los Angeles 2027-03-08..11 through the frontend proxy returned a rules plan with 13
  stops, known cost $528.00, flight and train/bus fares "unavailable" (not guessed), drive priced from the stated
  fuel assumptions.
- Not covered then: Docker (built and started on 2026-12-13/14, see README "What ran"), the GitHub Actions run,
  Windows/Linux, a person other than the builders.

## Links (each is a claim — open the target and confirm)
- README.md — "First-time setup" (added after run 2), "Install" (the Optional keys table added after run 1), "Tests" and "Usage (run it)"
- frontend/app/layout.tsx — the `LayoutProps` fix
- FRICTIONAL.md — 2026-12-10
