# Waypoint — an AI trip planner you can edit one day at a time

## Chapter 15 submission

Read the [brief](packet/brief.md) first or go directly to the [run instructions](packet/artifact.md). Each document links to the next.

1. [Brief](packet/brief.md)
2. [Data boundary](packet/data-boundary.md)
3. [Action-surface map](packet/action-surface-map.md)
4. [Plan](packet/plan.md)
5. [Gates](packet/gates.md)
6. [Pre-mortem](packet/pre-mortem.md)
7. [Evidence](packet/evidence.md)
8. [Artifact](packet/artifact.md)
9. [Audit note](packet/audit-note.md)
10. [Transfer reflection](packet/transfer-reflection.md)

The [audit](packet/audit-note.md) distinguishes the risks recorded before implementation from predictions made before later tests.

## Executive summary

Waypoint is a web app that plans a trip (example: Boston to Los Angeles for a week) from sourced
prices and opening times, and lets the traveler change one day without disturbing the rest. Claude
agents draft the plan through tools; plain code checks the budget arithmetic, opening hours and
sources; and the traveler approves every change in the browser after seeing exactly what changed.
**Status (2026-12-10): working web app; one Claude agent (Haiku 5.5 by default) plans and edits, plain code
checks every result, and a person approves every change. "What ran" lists what has actually been run.**

## Purpose and scope
Plan a multi-day trip from sourced prices and opening times, then change one day at a time with a person approving each change. Not a booking site: nothing is bought or held.
- Course: INFO 7375 Final Project, due 2026-12-20
- Languages: Python 3.12 (backend, agents, MCP servers, checks) · TypeScript (Next.js frontend)

**New to GitHub or the command line?** Start with [First-time setup](#first-time-setup-no-github-or-coding-experience) below.

## Changed since the October pitch
The pitch was "TripMate" (Ahmedabad to Goa, React/Node/Postgres). The plan of 2026-11-21 renamed it
Waypoint (Boston to LA). On 2026-12-07 Smit decided to keep the full web-app scope for the final rather
than narrow to a command-line tool. Logged in FRICTIONAL.md.

## Architecture
```
Next.js frontend ──► FastAPI backend ──► gather (live sources, SQLite cache) ──► trip record
  search, itinerary,    /api/trips,              │
  maps, diff drawer,    /edit, /gate      Claude agent loop (one agent, read-only tools in code) ─┐
  gate (SHA-256)                          or rules planner (no Claude)                          │
                                                                                                ▼
                         validator + edit checker (plain code): budget · hours · window · grounding ·
                         notable events · only the requested day changed  ──► gate (person decides)

MCP servers (mcp/places, mcp/transport, mcp/context): the same read-only tools over stdio, for Claude
Desktop / Claude Code. The web app's agent calls those functions in-process, not through MCP.
```
Changed from the 2026-12-07 plan (decided 2026-12-10, see FRICTIONAL.md): one agent instead of a
transport/itinerary/logistics orchestrator, and SQLite cache + in-memory trips instead of Postgres.

## Toolchain (versions installed 2026-12-07)
- Python 3.12.7 · fastapi 0.165.2 · uvicorn 0.56.0 · pydantic 2.14.4 · anthropic 2.17.0
- Node 22.16.0 · npm 10.9.2 · Next.js 16.5.1 · React 19.3.1 · TypeScript 5
- mcp 2.3.0 (MCP servers) · mapbox-gl 3.36.1 (optional maps) · GitHub Actions CI (`.github/workflows/ci.yml`, not yet run on GitHub) · Docker 28.1.1 (optional; images built 2026-12-13) · no Postgres, no AWS

## First-time setup (no GitHub or coding experience)
Added after a stranger run in which a non-programmer could not install Waypoint (see STRANGER-RUN.md). These steps are for **macOS** (where Waypoint was tested). Windows was not tested; on Windows, use WSL (Ubuntu) and follow the same steps inside it.

**You do not need any API keys.** Without keys, Waypoint plans with its built-in rules planner and free public data. Keys only add extras (see step 6).

1. **Install Python and Node** (one time). Download and run the installers:
   - Python 3.12: https://www.python.org/downloads/
   - Node.js "LTS": https://nodejs.org/
2. **Get the code** without Git: on https://github.com/SmitPatel-31/waypoint click the green **Code** button, then **Download ZIP**, then double-click the ZIP to unzip it. (With Git: `git clone https://github.com/SmitPatel-31/waypoint.git`.)
3. **Open Terminal** (press Cmd+Space, type "Terminal", press Enter). Type `cd ` (with a space), drag the unzipped folder (named `waypoint-main` if you downloaded the ZIP, `waypoint` if you cloned) into the Terminal window, and press Enter.
4. **Install** (one time, takes a few minutes). Paste each line and press Enter:
   ```bash
   cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cd ..
   ```
   ```bash
   cd frontend && npm install && cd ..
   ```
5. **Run it.** Paste this to start the backend and leave the window open:
   ```bash
   cd backend && .venv/bin/uvicorn waypoint.api:app --port 8000
   ```
   Open a **second** Terminal window (Cmd+N), `cd` into the same folder again as in step 3, and paste:
   ```bash
   cd frontend && npm run dev
   ```
   Then open http://localhost:3000 in your browser. To stop, press Ctrl+C in each window.
6. **Optional: add API keys** for more features. Each comes from the provider's own website:
   - Claude planner: an Anthropic API key from https://console.anthropic.com (paid; about 1 cent per plan with the default model)
   - Flight fares, priced hotels and events: a SerpApi key from https://serpapi.com (free plan available)
   - Events, if you have no SerpApi key: a Ticketmaster key from https://developer.ticketmaster.com
   - Real maps: a Mapbox public token (starts with `pk.`) from https://account.mapbox.com

   To use them, copy the file `backend/.env.example` to `backend/.env`, open it in TextEdit, paste each key after its `=`, and save. The Mapbox token goes in `frontend/.env.local` as `NEXT_PUBLIC_MAPBOX_TOKEN=pk....`. Restart both windows afterwards. Never share or upload these files.

**If something fails:** `command not found: python3` or `npm` means step 1 is not finished (close and reopen Terminal after installing). "Address already in use" means Waypoint is already running in another window.

## Install
Needs Python 3.10+ (3.12 tested) and Node 20.9+ (22 tested). No API keys are needed to install, test or run the rules planner.
```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```
```bash
cd frontend && npm install
```

**Optional keys (added after the stranger run).** Without any key, Waypoint plans with the rules planner and free public data, and shows fares, hotels and events as "unavailable" or as a guide listing instead of guessing. To turn more on, copy `backend/.env.example` to `backend/.env` and fill in what you have:

| Key | Turns on | Without it |
|---|---|---|
| `ANTHROPIC_API_KEY` (or `ant auth login`) | Claude planner and free-text edits | Rules planner; only "make day N more relaxed" edits |
| `SERPAPI_KEY` (free tier at serpapi.com) | Flight fares, hotel search with prices, events | Fares "unavailable"; lodging from the travel guide; events from Ticketmaster if keyed, else none |
| `TICKETMASTER_API_KEY` | Events (if no SerpApi key) | Events "unavailable" |
| `GSA_API_KEY` | US per-diem lodging estimates at a higher rate limit | Public `DEMO_KEY` |

Where each piece of data comes from is listed under [Data sources](#data-sources-all-keyless-unless-noted).

## Tests
```bash
cd backend && .venv/bin/python -m unittest discover -s tests -v
```
```bash
cd frontend && npx tsc --noEmit && npx eslint app
```
What the tests cover and what they do not: see VERIFICATION.md.


## Usage (run it)
Start the backend, then the frontend in a second terminal, then open http://localhost:3000.
```bash
cd backend && .venv/bin/uvicorn waypoint.api:app --port 8000
```
```bash
cd frontend && npm run dev
```
Optional: copy `backend/.env.example` to `backend/.env` and add keys, or run `ant auth login`, to turn on the Claude agent.
`WAYPOINT_MODEL` picks the model (default `claude-haiku-5-5`, about 1 cent per plan).
Optional: for real day maps, put a Mapbox **public** token (starts with `pk.`, ideally URL-restricted to your
site) in `frontend/.env.local` as `NEXT_PUBLIC_MAPBOX_TOKEN=pk....` and restart `npm run dev`. Without it, or if
Mapbox refuses the token, each day shows a coordinate sketch instead.

Optional, not required: `docker-compose up --build` starts both parts (http://localhost:3000) without installing
Python or Node; `backend/.env` is used if present. Both images were built and started on 2026-12-13/14 (see "What ran").
MCP servers: see `mcp/README.md`. Eval: `backend/.venv/bin/python eval/run_eval.py dev` (see `eval/`).

### Example: the live API (any city)
```bash
jar=$(mktemp)
curl -s -c "$jar" -X POST localhost:8000/api/trips -H 'Content-Type: application/json' -d '{"origin":"Boston, MA","destination":"Los Angeles, CA","start_date":"2027-03-08","end_date":"2027-03-11","travelers":2,"budget":2500,"pace":"moderate","interests":["museums","food","views"]}'
```
Keep the same cookie for each follow-up request with `curl -b "$jar"`. Delete the temporary cookie file when finished.
Then `POST /api/trips/{id}/edit` with `{"day":2,"request":"make day 2 more relaxed"}`, and
`POST /api/trips/gate/{gate_id}/decide` with `{"decision":"approve","seen_sha256":"<sha256 shown>","by":"<name>"}`.
The Next.js page (http://localhost:3000) uses these same endpoints: plan form, transport cards, itinerary (sources are kept in the API response, not shown on the page since 2026-12-10), budget lines, a day map sketch, before-you-go, the edit box, and the gate panel that shows the diff and its SHA-256.
The budget can be typed in USD, EUR, GBP, INR, JPY and 12 other currencies (`"currency":"INR"` in the API). It is
converted once to USD at the ECB reference rate (Frankfurter), and the rate and its date are stored with the trip;
planning, the checks and the approval hash all use USD, and the page shows amounts back in the typed currency at that rate.
Add `"engine":"rules"` to either request to use the free rules planner/editor instead of Claude (for testing the UI
without API cost). Trips live in memory; `http://localhost:3000/?trip=<id>` reopens one until the backend restarts.

## Data sources (all keyless unless noted)
| Need | Source | Notes |
|---|---|---|
| Geocoding | Open-Meteo geocoding (GeoNames) | |
| Weather | Open-Meteo forecast / archive | Dates more than 15 days out show last year's observations, labeled as not a forecast |
| Driving | OSRM public demo server | Paced to 1 request/s; fuel cost comes from your mpg and gas price |
| Places, hours, prices, lodging, guide text | Wikivoyage (CC BY-SA 4.0) | Every fact cites page and revision id; free-text hours and prices parsed, otherwise "unknown"/"unavailable" |
| Currency | ECB reference rates via Frankfurter | Dated rate written into each converted price |
| US lodging fallback | GSA per diem (DEMO_KEY or `GSA_API_KEY`) | Labeled ESTIMATE |
| Events | Google Events via SerpApi (`SERPAPI_KEY`), else Ticketmaster (`TICKETMASTER_API_KEY`) | Only events with their own Wikipedia article or named in the guide are scheduled (`notable.py`); the rest are listed |
| Event notability | Wikipedia search API (keyless) | Exact title match; never classes, workshops or meetups |
| Flights | SerpApi Google Flights (needs `SERPAPI_KEY`, free tier) + OurAirports nearest airports | Without a key: fare unavailable, time is a great-circle estimate. Search only, never books |
| Hotels | SerpApi Google Hotels (same `SERPAPI_KEY`) | One search per trip; the stay is the cheapest 3-star+ hotel rated 4.0+ (50+ reviews) within 3 km of the planned stops, per night x rooms (2 adults per room). Without a key: a lodging listing from the guide. Search only, never books |
| City type-ahead | Open-Meteo geocoding (`GET /api/suggest?q=`) | Shows each place's nearest airports |
| Planner/editor | Claude `claude-haiku-5-5` by default; `WAYPOINT_MODEL` in backend/.env picks Sonnet/Opus (needs credentials) | Otherwise the rules planner; "relaxed" edits only |

## What ran (2026-12-07, in Smit's session, run by Claude)
- `python -m unittest discover -s tests` in `backend/`: 61 tests OK (27 contract + 34 backend). The Claude
  loop tests use a scripted fake client, so they check our loop, policy and budget, not real model behavior.
- Live `gather` + rules planner, returning plans with sourced places: Boston→Los Angeles, Boston→New York City,
  Boston→Kyoto, Chicago→Austin, Seattle→Portland (Oregon), Boston→Portland (Maine), Boston→Paris,
  Boston→Springfield (Illinois).
- Live HTTP: `/api/trips` create → edit → gate approve (version 1→2). An unsupported edit without Claude is
  refused with a message. An unknown city returns 404.
- In the browser (Next.js on :3000): Boston→Los Angeles and Boston→Kyoto planned; Kyoto "make day 2 more
  relaxed" → diff showed only day 2 changed (2 stops removed, 1 added, budget $198.95 → $192.71) → approved
  under the name "Claude (UI test, not a human approval)" → trip v1 → v2, decision listed with its hash.
  `npx tsc --noEmit` and `eslint app` clean.
- Live Claude (`claude-opus-5-5`), after fixing a schema the API rejected: Kyoto plan done in 3 calls
  (35,426 in / 2,455 out tokens); edit "swap day 2 to museums and keep lunch" done in 2 calls, only day 2 changed.
- Failures seen and handled: Overpass places API overloaded (not used); Wikimedia HTTP 429 (Retry-After
  honored; a failed district page is recorded and the plan continues); OSRM has no route Boston→Kyoto
  (recorded; flight only).

## What ran on 2026-12-10 (run by Claude in Smit's session)
- `cd backend && .venv/bin/python -m unittest discover -s tests`: all suites OK (contract, backend, MCP stdio tests).
- Eval (Haiku 5.5, `eval/README.md`): on 10 trips, the agent and the rules planner never used a place or price that is
  not in the sources; the one-shot baseline did on 3. Held-out, run once: agent 4/4 plans with 0 check errors,
  baseline 3/4, rules 3/4 (one over budget). Every edit in every system changed only the requested day. Total ≈ $0.32.
- The eval found 5 bugs, now fixed with tests (eval/failures F9-F13), one of them only on the held-out set: the
  routing server's impossible "drive" Boston→Lisbon.
- Clean-clone self-test (STRANGER-RUN.md): tests and a no-key plan pass from a fresh clone after one fix.
- MCP servers answered live calls and are connected to Claude Code on Smit's machine.

## What ran on 2026-12-13/14 (run by Claude in Smit's session)
- Frictional audit (nikbearbrown/frictional `ad1df6f`) with `--run`: in a clean `python:3.12-slim` container the README's
  install command, all 75 backend tests and the server start passed. Reports: `evidence/frictional/`.
- Deliberate failure cases (`eval/deliberate/`): 12 inputs built to make it fail, written and committed before the
  run; 12/12 failed safely on the rules planner (no Claude, no SerpApi).
- Docker: `docker compose build` built both images (Docker 28.1.1). They were started by hand on ports 18000/13000
  (3000/8000 were in use), with no keys: `/api/health` answered, the frontend served, and a Boston→Los Angeles trip
  planned through the frontend container (rules, 13 stops, $528.00). `docker-compose up` itself, on its own ports,
  was not run.

## What did not run / is not built
- [Two people attempted setup](STRANGER-RUN.md). The revised guide still needs a retry. See [demo details](DEMO.md) and [browser failure and personal approval](packet/evidence.md).
- [Review verdicts and remaining limits](evidence/review/2026-12-14-independent-review.md) cover all ten findings.
- Hosted CI status was not checked for this packet. No AWS deployment is claimed.
- 10 eval trips is a small sample; the held-out set had no notable events, and Claude, not Smit, wrote the cases.
- Return-flight times are not looked up. Google lists mostly the coming weeks, so trips further out often show no
  events. Train/bus has no data. Travel time between stops is an estimate, not routed. Many Wikivoyage listings lack
  hours or prices; they show as unknown or unavailable. Open failure cases: eval/failures/README.md.
- Trips and pending approvals are in memory and are lost when the backend restarts.

## Where the agentic parts live
| Part | Where | Status |
|---|---|---|
| Loop (observe, decide, act, record, stop) + budget | `backend/waypoint/claude_agent.py:139` `Agent._loop` (`max_steps=10`, `max_tokens=16000` per call) | built; run live on Opus and Haiku |
| Tools + permission policy enforced in code | `policy.py:15` `authorize` (deny by default, read + propose only), called on every tool call in `claude_agent.py` and in every MCP tool (`mcp/*/server.py`); network allow-list in `net.py` | built |
| Memory / state | trip versions in memory (`trips.py` `TRIPS`); SQLite API cache (`net.py`); decision log `backend/var/decisions.jsonl` | built; trips are lost on restart |
| Stop condition (not "the model said done") | only an accepted `submit_*` (zero checker errors) is `done`; budget, refusal or truncation stop otherwise | built |
| Independent checks, enforced | `edit.py` `check_edit` + `validator.py`; a failing edit never opens a gate (`trips.py:102`) and approval re-checks (`trips.py:133`) | built 2026-12-10 |
| Gate bound to the proposal and creating session | `gate.py:19` SHA-256 of the proposal, `gate.py:28` decide (stale view if the hash differs), `GatePanel.tsx` drawer | built |
| Controlled failure switch | `faults.py` (`WAYPOINT_FAULT=edit_touches_other_day`), test `ControlledFailure` | tested in the browser on December 15 |

## Packet
The ten documents are in `packet/`. Also: STRANGER-RUN.md, SOURCES.md, FRICTIONAL.md, DEMO.md, ROADMAP.md.

## AI use (disclosure)
- **Building it:** most of the code, tests and first drafts of the docs were written by Claude (Claude Code, model Claude Opus 5.5) in Smit's sessions, at Smit's direction. Smit chose the scope and the trade-offs, added the API keys himself (they never went through chat), reviewed the app in the browser and asked for each commit. Who decided what, with dates and commits: CONTRIBUTIONS.md and FRICTIONAL.md.
- **Inside the app:** Waypoint calls Claude (Haiku 5.5 by default) to draft plans and edits. Plain code checks every result, and a person approves every change at the gate.
- Approvals in this repository were never made by Claude on Smit's behalf. Gate tests in the browser by Claude are labelled "UI test, not a human approval".

## License
Code: MIT (see LICENSE). Data shown by the app keeps its own licence: Wikivoyage text is CC BY-SA 4.0, photos carry their
Wikimedia Commons licence, map and weather data are ODbL / CC BY; see SOURCES.md. The MIT licence does not cover them.

## Review limits (2026-12-15)

Both edit routes check proposals before review and again at approval. A signed session cookie ties the decision to the browser that created the trip. It can’t establish who read the proposal. Paid searches have daily limits. Keep the demo local.

### Local access and usage limits

Use one backend process. Trips and the signing key live in memory. Restarting the backend clears both. Docker Compose publishes the two ports on loopback only. Keep the frontend local too. For an optional password, set `WAYPOINT_PASSWORD` in the backend environment, restart and authenticate as `waypoint` (HTTP Basic). Use TLS outside localhost. Health stays public. A shared password does not identify individual reviewers.

Daily limits reset at midnight UTC. The SQLite cache stores counts across restarts. Cache hits skip the search charge. A failed provider attempt can still consume a slot.

| Provider | Shared attempts | Per browser session |
|---|---|---|
| SerpApi | `WAYPOINT_SERPAPI_DAILY=30` | `WAYPOINT_SERPAPI_SESSION_DAILY=15` |
| Anthropic planner/editor | `WAYPOINT_ANTHROPIC_DAILY=60` | `WAYPOINT_ANTHROPIC_SESSION_DAILY=30` |

Set either shared limit to zero to disable new calls for that provider. MCP uses the shared search count when it shares the cache. Separate evaluation scripts can make their own model calls. Each app model run stops at 32,000 output tokens, checks cumulative input use before the next call at 150,000 tokens and processes at most 32 tool calls per response. A single call can cross the input threshold. These limits don’t guarantee a dollar ceiling.

A first plan with validation errors is saved as a draft with run status `draft_with_errors`. Review its issues before relying on it. Ambiguous hours and prices stay unknown. A GSA ceiling is an estimate excluded from the known total.
