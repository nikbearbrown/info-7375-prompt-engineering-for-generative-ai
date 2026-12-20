# Frictional log

## Executive summary
I kept the web app and cut the extra infrastructure. These ten entries track the tradeoffs that came up along the way, including what I lost when I cleaned up the trip page.

I revisited these ten entries on December 20. The expectations are reconstructed from the original session notes below. The open questions are what I’d test next.

---

## Entry

**Date and what I was working on:** 2026-12-07 (retrospective, written 2026-12-13) — scope, contract and core checks

**I tried / expected:** I kept the web app because I wanted to see the proposed change before saving it. I expected the same acceptance tests to pass once the missing modules were in place.

**What happened:** The first contract test run errored on every test (27 ran, 26 ModuleNotFoundError, because no code existed yet). After the contract was approved, all 27 passed on the first implementation run with no test edits. A fixture script wrote JSON `null` inside Python, so two fixture files were never created.

**What I did next:** Kept the full web app (Next.js + FastAPI + agent + MCP) with a Dec 14 cut line in ROADMAP.md. Approved docs/CONTRACT.md provisionally ("ok good for now") before any implementation.

**What Claude or another person contributed:** Claude proposed narrowing to a Python CLI (13 days left, the rubric rewards modest evidenced work); Smit rejected it. Claude drafted the contract, 26 acceptance tests and the SYNTHETIC fixtures, then wrote policy, budget, validator, diff, edit, gate and loop. Claude added an issue code (`bad_time`) the contract did not have and logged it there.

**What I understand now / still do not understand:** A missing module tells me the test can’t start. The useful result was getting the same tests to pass once the code existed, without changing what they asked for.

**Open question:** Could someone looking at the drawer tell which stops would disappear without going back to the original schedule?

**Evidence and next step:** Commits `a8dde5d`, `ce4c148`; backend/tests/test_acceptance.py; docs/CONTRACT.md. Next: live data for any city.

---

## Entry

**Date and what I was working on:** 2026-12-07 (retrospective, written 2026-12-13) — live data for any city

**I tried / expected:** I tried planning outside the Boston to LA example. I expected a city search to return enough places with usable hours to fill a day.

**What happened:** The planned OpenStreetMap (Overpass) servers returned 502 "at capacity", and their notice says automated use should run a private instance, so that source was dropped. Running real cities exposed bugs the tests missed: "9-5" read as 9:00-23:59, lunch and dinner hours merged, a GSA URL with a space crashed, Wikimedia 429s, "cheapest lodging" in Kyoto was an internet café, New York City gave an empty plan, "Portland" hit a disambiguation page.

**What I did next:** Switched places to Wikivoyage listings (coordinates, free-text hours and prices, tied to a revision id). Each bug was fixed and the city re-run.

**What Claude or another person contributed:** Claude wrote the providers and parsers and found the bugs by running cities. Claude also made a test bug of its own (read `messages[-1]` from a list the loop keeps appending to).

**What I understand now / still do not understand:** A guide can give me a name and coordinates and still leave me guessing about Sunday hours. I’d check those separately.

**Open question:** How many stops in a new city have hours I can verify for the actual day of the visit?

**Evidence and next step:** Commit `f5d14c4`; backend/waypoint/providers/wikivoyage.py; backend/tests/test_backend.py.

---

## Entry

**Date and what I was working on:** 2026-12-07 (retrospective, written 2026-12-13) — UI on live trips, first live Claude call

**I tried / expected:** I wanted to try the page before adding a model key. I expected to be able to plan a trip and make one day lighter with the rules planner alone.

**What happened:** Next.js 16 refused to prerender (a `new Date()` default in a client component). Reading the live Kyoto page in the browser showed data bugs: HTML entities in hours ("09:00&ndash;17:00" parsed as unknown), seasonal hours, "¥100 per dish" read as a visit price. The first live Claude call failed with HTTP 400 on a strict tool schema (an enum inside a nullable type); the fake-client tests could not catch it. The rules fallback worked as designed.

**What I did next:** Smit chose to wire the UI before adding a Claude key, then added the key himself (it never went through chat). Fixes: `<Suspense>` wrapper; entity decoding; season-aware hours; unclear prices left unavailable, not guessed; schema changed to `anyOf` plus a test that walks every tool schema.

**What Claude or another person contributed:** Claude wrote the UI and the fixes. Second live run: Kyoto, 4 days, accepted on the first submission with 0 errors; 35,426 in + 2,455 out tokens, about $0.19 at Opus prices (computed, not billed). The gate was left for Smit.

**What I understand now / still do not understand:** The rules planner gave me a working page even while the model’s tool schema had a problem. Now I’d check the run details before calling that a successful model run.

**Open question:** If the model fails halfway through, can a traveler tell that the rules planner took over?

**Evidence and next step:** Commits `76ca031`, `7a9901c`; tool-schema test in backend/tests/test_backend.py.

---

## Entry

**Date and what I was working on:** 2026-12-07 (retrospective, written 2026-12-13) — flight fares and landing time

**I tried / expected:** I wanted to compare flying and driving. I expected the flight search to tell me both the round-trip cost and how much of the last day I could use.

**What happened:** No fare source existed (Amadeus Self-Service was shut down 2026-07-17). With SerpApi's Google Flights: Boston→Kyoto, 2 adults, cheapest $2,182; the same search for 1 adult was exactly half, so Google's price covers the whole party. That fare lands Jan 8, but the planner assumed arrival on day 1 at 15:00 and filled days 1-2 with stops.

**What I did next:** Picked SerpApi (free tier, self-serve key). Smit approved downloading OurAirports (12.8 MB, public domain). Planning now starts from the fare's landing time and picks the cheapest fare landing on the earliest date.

**What Claude or another person contributed:** Claude researched sources, wrote the fare provider, the city type-ahead and the landing-time fix. The first airport rule sent Springfield IL to St. Louis (133 km); changed to include medium airports within 60 km. One Claude plan (~$0.19) ran by mistake during a no-key test.

**What I understand now / still do not understand:** A round-trip price answers what I might pay. I still don’t know how late I can stay on the last day without the return time.

**Open question:** Would the last stop still fit if the return flight left before noon?

**Evidence and next step:** Commits `1bf9eb7`, `be38c50`. Open: return-flight times are not looked up (needs a second search).

---

## Entry

**Date and what I was working on:** 2026-12-07 (retrospective, written 2026-12-13) — events and the notability rule

**I tried / expected:** I asked for events worth changing my plans for. I expected the Kyoto search to turn up at least one event on my dates.

**What happened:** Google Events gives no rating or popularity number. Kyoto Jan 6-9: 28 events, none on those dates. Kyoto Dec 11-14: 11 events, 1 notable (the Arashiyama lantern festival); the first matcher missed it because of a "京都・" prefix. Placing the event exposed travel-time and dinner bugs, and the Next.js proxy cut a 40 s Claude plan at 30 s.

**What I did next:** Smit asked for events only if "very good and famous". The rule is in code: notable only with its own Wikipedia article or a mention in the Wikivoyage guide; classes, meetups and parties never count.

**What Claude or another person contributed:** Claude proposed and wrote the rule (backend/waypoint/notable.py) and the scheduling fixes. Browser run with Claude: festival at 17:00 with dinner after; about $0.58 at Opus prices.

**What I understand now / still do not understand:** A guide mention gives me a rule I can explain. It misses newer events, and a list of 28 results can still leave me with nothing on my dates.

**Open question:** Would the filter miss a local festival that’s popular in Kyoto but has no guide entry yet?

**Evidence and next step:** Commit `11bcbd9`; backend/waypoint/notable.py.

---

## Entry

**Date and what I was working on:** 2026-12-07 (retrospective, written 2026-12-13) — UI redesign, maps, cheaper model

**I tried / expected:** I wanted to check the map on my phone and try the cheaper model. I expected the page to fit the screen and the Kyoto plan to keep the festival.

**What happened:** Mobile pages were 590 px wide in a 361 px window (grid columns). A fake Mapbox token returned 403 and the first check missed it. On Haiku 5.5 the first plan cost about $0.011 (vs about $0.58 on Opus) but left out the notable festival.

**What I did next:** Smit asked for a commercial-grade UI (Duffel, Atlas), Mapbox maps, and a cheaper model. Default model is now Haiku 5.5 (`WAYPOINT_MODEL` overrides). Missing notable events became a check that sends the plan back, not a prompt change.

**What Claude or another person contributed:** Claude rewrote the design system and components, added mapbox-gl with a sketch fallback, and the model switch. Prices taken from the Claude API model reference, not a bill.

**What I understand now / still do not understand:** The Kyoto plan took four submissions to include the festival. I’d compare the cost of the whole run and look at what happens after the event. That evening still had no dinner.

**Open question:** How often does the cheaper model need another try, and what does that do to the cost per finished trip?

**Evidence and next step:** Commits `35d58d5`, `ee4046c`, `ac9f9d3`.

---

## Entry

**Date and what I was working on:** 2026-12-10 (retrospective, written 2026-12-13) — MCP servers, enforced checks, eval

**I tried / expected:** I kept one planner and SQLite. I expected a failed edit check to stop the change before anyone could approve it.

**What happened:** Building the controlled-failure switch showed the edit checker's errors were displayed but not enforced: an edit that changed another day could still be approved. Incident: a Claude subagent printed the real API keys from backend/.env into its own tool output (a redaction that did not work on macOS, then `docker-compose config`). They stayed in the local transcript.

**What I did next:** Smit chose: build the MCP servers, keep one agent and SQLite, make the README match what exists; run the eval live. Checks are now enforced before the gate and again at approval. Held-out cases were hashed and committed before any run. Keys: rotation recommended.

**What Claude or another person contributed:** Claude built the MCP servers and CI with two subagents, the eval runner, the one-shot baseline, and wrote the held-out cases (not Smit, and after the planner had been tuned on dev cities).

**What I understand now / still do not understand:** The drawer could show an error and still let the edit through. I need to check the saved version after a bad edit. A warning on screen proves very little.

**Open question:** What happens if I leave a proposal open in one tab and approve a different edit in another?

**Evidence and next step:** Commits `035a519`, `4afcf23`; eval/heldout/SEAL.md; backend/waypoint/faults.py; tests `ControlledFailure`. Open: the live controlled-failure trigger and its prediction.

---

## Entry

**Date and what I was working on:** 2026-12-10 (retrospective, written 2026-12-13) — eval results

**I tried / expected:** I wanted to see whether a second try helped. I expected fewer made-up stops and prices when the planner could see what failed.

**What happened:** Dev (Haiku, ~$0.16): agent 5/6 plans with 0 errors; baseline 1/6 free of check errors. An over-budget trip made the agent burn 20 calls; Haiku skipped the festival again; a "more relaxed" edit added a stop and passed every check. Held-out (~$0.11): agent 4/4, baseline 3/4, rules 3/4. Boston→Lisbon came back as a 41 km drive from the OSRM demo server, so every system left the $2,862 fare out.

**What I did next:** Fixed on the dev set before running held-out: over-budget accepted with a warning when transport + lodging alone exceed it; festival sent back twice; empty GSA key. The Lisbon route bug was found via held-out, so it was fixed and logged but held-out was not re-run.

**What Claude or another person contributed:** Claude ran the eval and wrote the fixes; Smit approved the spend (~$0.32 Claude total).

**What I understand now / still do not understand:** The one-shot version also made all four held-out days lighter. I’d point to the made-up places and prices when explaining why the extra checks are worth keeping.

**Open question:** Would the same gap show up on a larger set of trips picked by someone else?

**Evidence and next step:** Commit `1fc2b76`; eval/README.md; eval/failures/README.md (F1-F15). Open: the "more relaxed" edit that adds a stop (F11).

---

## Entry

**Date and what I was working on:** 2026-12-10 (retrospective, written 2026-12-13) — trip page changes and hotels

**I tried / expected:** I wanted to see where we’d stay without a link beside every stop. I expected the hotel name and nightly rate to make the cost easy to check.

**What happened:** Google Hotels, Kyoto Dec 11-14, 2 adults: 20 properties; `rate_per_night` $174 and `total_rate` $523 for 3 nights, so the total is one room for the whole stay.

**What I did next:** Smit chose to remove all source links from the page (after Claude pointed out the professor's feedback asks for dated sources), and to hide unknown prices and hours on the schedule. Sources and unknowns stay in the API, tests and eval. Added hotels with a stated choice rule (4.0+ with 50+ reviews, within 3 km of stops, 3-star+, then cheapest).

**What Claude or another person contributed:** Claude made the changes and wrote 3 hotel tests on a SYNTHETIC response.

**What I understand now / still do not understand:** I can find the hotel faster now. I also made it harder to check where a price came from. I’d put that detail one tap away from the total.

**Open question:** If three adults share one room, does the hotel still charge the rate quoted for two?

**Evidence and next step:** Commits `829a5fb`, `fa107bc`, `ae1634e`; backend/waypoint/providers/hotels.py. Open: whether Google prices 3+ adults in one room differently.

---

## Entry

**Date and what I was working on:** 2026-12-13 — hotel pin, icons, Frictional audit

**I tried / expected:** I asked for a hotel pin so I could compare the hotel with the stops on the map. I expected a pin whenever the trip had a hotel with coordinates.

**What happened:** A trip starting Dec 11 got no hotels: Google returned HTTP 400 "check_in_date cannot be in the past" (today is Dec 13), and the page fell back to the guide listing. First Frictional audit: 0 log entries recognized (the log was not in the template), no LICENSE, no PREDICTIONS.md / VERIFICATION.md / CONTRIBUTIONS.md, README without Install/Tests/License/AI-use headings.

**What I did next:** Smit asked for the hotel as a map pin, Lucide line icons instead of emoji, and removal of the "Planned by Claude"/version badges and the unpriced-items banner. Then asked Claude to run the Frictional audit and fix what it found.

**What Claude or another person contributed:** Claude made the UI changes, ran the audit, rewrote this log into the course template from the session record, restructured the README headings, and drafted VERIFICATION.md and CONTRIBUTIONS.md from what was actually run. The reasoning fields here are left for Smit.

**What I understand now / still do not understand:** If the pin is missing, I’d check the search dates first. In this case the check-in date had already passed, so there was no hotel result to plot.

**Open question:** If there’s no pin, can I tell whether the search failed or the hotel just has no coordinates?

**Evidence and next step:** Commits `9b4fd78`, `8170c4d`, `4778643`; Frictional reports in the session scratchpad. Next: Smit fills the expected/understanding fields and PREDICTIONS.md, then reruns the audit.

---

## Appendix: the original session record

Written by Claude during the sessions, in order. Kept unchanged as the source for the entries above.

- 2026-12-07 — Claude proposed narrowing to a Python CLI (reasons: course leans Claude + Python, 13 days left, rubric rewards evidenced modest work). **Rejected by Smit**: keeping the full web app (Next.js + FastAPI + multi-agent + MCP + AWS). Mitigation: strict build order and a Dec 14 cut line in ROADMAP.md.
- 2026-12-07 — Chose "Claude drafts, Smit approves" for the gate. Claude drafted docs/CONTRACT.md, backend/tests/test_acceptance.py (26 tests) and SYNTHETIC fixtures/boston-lax/*. Ran `python3 -m unittest discover -s tests` from backend/: 27 ran, 26 errors (all ModuleNotFoundError, no code yet), 1 placeholder passed. Awaiting Smit's review before implementation.
- 2026-12-07 — Smit approved the contract provisionally in chat ("ok good for now..."). Claude implemented policy, budget, validator, diff, edit, gate, loop: all 27 tests passed on the first run, with no test edits. Added the `bad_time` issue code, which the contract did not have, and logged it there. Fixture script failure: Claude wrote JSON `null` inside Python, so transport.json/places.json were not created; fixed with `None`. Next.js 16.5.1 ships its own AGENTS.md warning that its APIs differ from training data; Claude read the bundled docs for rewrites and client components before writing the UI. UI bug found while viewing it in the browser: the budget note said "whole party" twice; fixed.
- 2026-12-07 — Live backend. Smit asked for "any city ... all the relevant info" before UI work. Tried the planned free sources: the Overpass (OpenStreetMap places) public servers returned 502 "at capacity" / runtime errors, and their own message says automated use should run a private instance, so I dropped them. I switched to Wikivoyage listings, which give coordinates plus free-text hours and prices tied to a revision id. No API keys were available (Claude, Ticketmaster, fares). The Claude agent is written and only tested against a scripted fake client; fares stay "unavailable".
- 2026-12-07 — Bugs found by running real cities, each fixed and re-run: hours parser read "9-5" as 9:00-23:59 and merged lunch+dinner hours into one window; GSA URL with a space crashed (InvalidURL, which also exposed that net.py let unexpected exceptions escape); Wikimedia 429 (now honors Retry-After, paced 1 req/s); "cheapest lodging" picked an internet café in Kyoto (now median-priced); New York City gave an empty plan (geocoder name "New York" is the state guide; NYC's district heading is "Boroughs"); "Portland" hit a disambiguation page; a no-change edit still opened a gate. My own test bug: read `messages[-1]` from a list the loop keeps appending to.
- 2026-12-07 — Committed `ce4c148` at Smit's request (no push).
- 2026-12-07 — Committed `f5d14c4` (live backend, any city) at Smit's request (no push).
- 2026-12-07 — Smit: "Wire the UI first" (before adding a Claude key). Claude rewrote the frontend against `/api/trips` (components/ folder). Next.js 16 refused to prerender because the form defaults use `new Date()` in a client component; fixed by wrapping the planner in `<Suspense>`, per the bundled Next docs. Reading the live Kyoto page in the browser turned up data bugs the unit tests had missed, each fixed with a test: HTML entities left in Wikivoyage text ("09:00&ndash;17:00" parsed as hours unknown); seasonal hours ("Mar-Nov ...; Dec-Feb ...") now pick the date's season; "¥100 per dish" and "free, except during cherry blossom season ... ¥500" are no longer read as the visit price (now unavailable, not guessed); "advance warning" (Nijō Castle's squeaky floors) was flagged as "book ahead"; Kyoto's district list pulled in the "UNESCO World Heritage List" page. Tested the gate in the browser under the name "Claude (UI test, not a human approval)"; this is not Smit's approval.
- 2026-12-07 — Committed `76ca031` (UI on live trips) at Smit's request (no push).
- 2026-12-07 — Smit added an Anthropic API key to backend/.env (gitignored; the key never went through chat). First live Claude call failed: HTTP 400 "Enum value 'see' does not match declared type ['string','null']" on the strict search_places schema. The fake-client tests could not catch this. The fallback worked as designed (rules planner used, error recorded in `runs`). Fixed with `anyOf`, and added a test that walks every tool schema. Second try: Kyoto 4-day plan, engine claude, status done, 3 API calls, 7 tool calls, first submit_plan accepted with 0 errors; 35,426 input + 2,455 output tokens, 24 s. Edit "swap day 2 to museums and keep lunch": done, 2 calls, 13,202 in + 997 out, 13 s; diff changed only day 2 (3 temples out, 3 museums in). Cost at the listed Opus 5.5 price ($4 / $20 per million tokens): about $0.19 + $0.07 = $0.26. This is computed from the token counts, not read from a bill. The gate was left for Smit to decide.
- 2026-12-07 — Committed `7a9901c` (live Claude fix) at Smit's request (no push).
- 2026-12-07 — Smit: "plane tickets not visible". Cause: no fare source at all. Searched current options: Amadeus Self-Service was decommissioned 2026-07-17; picked SerpApi's Google Flights engine (free tier, self-serve key). SerpApi needs airport codes, so with Smit's OK Claude downloaded OurAirports airports.csv (12.8 MB, public domain) and trimmed it to 3,245 airports. First nearest-airport rule (large airports only) sent Springfield IL to STL 133 km away; now medium airports within 60 km count too (SPI). Smit also asked for suggestions while typing a city: `/api/suggest` plus a combobox showing nearest airports, checked in the browser ("Portl" → Portland OR/ME/TX...; arrow keys + Enter pick). Not verified yet: a live fare search (key not added yet) and whether Google's price covers all adults or one; until checked, the budget counts it per adult and says so. One extra Claude plan ($≈0.19) ran by mistake during a no-key test.
- 2026-12-07 — Committed `1bf9eb7` (fares + type-ahead) at Smit's request (no push).
- 2026-12-07 — Smit added SERPAPI_KEY. Account endpoint (free): Free Plan, 250 searches/month. Live Boston→Kyoto 2027-01-06..09, 2 adults: 8 priced round-trip options, cheapest $2,182 (JAL + Jetstar via NRT). Same search with 1 adult: the same flights at exactly half ($1,091), so Google's price covers all adults; the budget now uses it as-is. 3 searches used (247 left). The live result exposed a planning bug no test had: the cheapest fare lands Jan 8, but the planner assumed arrival day 1 at 15:00 and filled days 1-2 with stops. Now the plan uses the chosen fare's landing time (days before it are travel days, the landing day starts 2 h after), picks the cheapest fare among those landing on the earliest date ($2,184, lands Jan 7 22:20, instead of $2,182 landing Jan 8), and counts lodging nights from the landing date (3 -> 2). Return-flight times are not looked up (needs a second search), so the departure day still ends 13:30 by assumption. Checked in the browser with the Claude planner (≈$0.19).
- 2026-12-07 — Committed `be38c50` (landing-time planning) at Smit's request (no push).
- 2026-12-07 — Smit: build events with the SerpApi key, and "only add event in a planner if it is very good and famous and worth to go". Google Events gives no rating or popularity number, so "famous" needed a rule Claude does not decide: an event is notable only if it has its own Wikipedia article (top-3 search hit with the same normalized title, a short place prefix allowed) or the city's Wikivoyage guide names it; classes, workshops, meetups, open mics and drink parties never count (backend/waypoint/notable.py). Everything else is listed, not scheduled. Live Kyoto, Jan 6-9: Google returned 28 events, none on those dates (it lists mostly the coming weeks). Kyoto Dec 11-14: 11 events on the trip, 1 notable (嵐山花灯路, matched to ja.wikipedia "京都・嵐山花灯路"; the first matcher missed it because of the "京都・" prefix). Bugs fixed on the way: the event first landed on a Higashiyama day across town (now the day moves to the event's area, matched from the venue name, location marked approximate); dinner was dropped because 19:00 left no travel time after a 17:00-19:00 event (dinner now moves to 30 min after an evening event); the fill step only checked travel from the previous filled stop, not to/from fixed blocks; the Next.js rewrite proxy cut a 40 s Claude plan at its 30 s default (HTTP 500, "socket hang up"; now 3 min); suggestion lists stayed open when a field was filled without focus. Browser run with Claude: plan done, the festival scheduled at 17:00 with dinner after; 7 API calls, 126,125 in / 3,511 out tokens, about $0.58 at $4/$20 per million (computed, not from a bill). SerpApi: 5 searches used, 245 left.
- 2026-12-07 — Committed `11bcbd9` (Google Events + notability rule) at Smit's request (no push).
- 2026-12-07 — Smit: "crazy best ui like commercial project", pointing at Duffel's product UI and Atlas AI Trip Planner. Claude rewrote the frontend design system (globals.css) and every component on the same stack, with no new dependencies. The look: a warm paper grid and handwritten Caveat headings (Atlas), ink type and flight offer cards (Duffel), one blue accent. Added a search bar with a recap after planning, a destination banner photo from the Wikivoyage page banner (Wikimedia Commons, artist and license shown), stat tiles, timeline stops with kind colors, a budget meter, weather cards, and the gate as a slide-over drawer. `?trip=<id>` links reopen a trip. Every source tag, "unavailable" label and the SHA-256 gate are kept. Bugs found in the browser: mobile pages were 590 px wide in a 361 px window (chip checkboxes, then grid columns at `1fr` instead of `minmax(0, 1fr)` in the flight cards and before-you-go); hiding the search form unmounted it and lost its state (now kept mounted); "·" separators started wrapped lines on mobile. Lint: refs read during render (useId instead). To check the UI without Claude cost, `POST /api/trips` and `/edit` now accept `"engine":"rules"`. Gate drawer checked with a rules edit (day 2: +1 added, −2 removed, $171.36 → $156.38); not approved, because that decision is Smit's.
- 2026-12-07 — Committed `35d58d5` (UI redesign) at Smit's request (no push).
- 2026-12-07 — Smit: "planning to use mapbox", then "Yes, wire Mapbox". Claude added mapbox-gl 3.36.1 (npm). Each day card shows a Mapbox map with numbered pins in plan order (kind colors, popup with time and name) and a dashed line that marks the order, not a route. A map starts only when it scrolls near view, because browsers cap WebGL contexts per page. The token is read from frontend/.env.local (gitignored) at build time. No token yet, so a real tile load is not verified. Tested the failure path with a fake `pk.` token: Mapbox answered 403, the first check missed it (the code is in `error.status`, not the message), fixed; the map now falls back to the coordinate sketch and says why. The fake token was deleted afterwards. Learned: Next.js inlines `NEXT_PUBLIC_*` at compile time, so removing the value needed a dev-server restart.
- 2026-12-07 — Committed `ee4046c` (Mapbox day maps) at Smit's request (no push).
- 2026-12-07 — Smit: "my claude charging too much", then asked to switch to the cheaper of Sonnet and Haiku. Prices from the bundled Claude API model reference (not a bill): Opus 5.5 $4 / $20 per million input/output tokens, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50 for prompts up to 100K tokens ($0.50 / $2.50 above). The default model is now Haiku 5.5, and `WAYPOINT_MODEL` in backend/.env switches back. Haiku has no server-side refusal fallback, so that option is sent only to Sonnet/Opus. Each run records its model, shown in Sources. Live comparison on the trip that cost ≈$0.58 on Opus (Osaka→Kyoto, Dec 11-14): Haiku's first run cost ≈$0.011 (77,249 in / 6,435 out, 4 calls) and passed the checks, but left out the notable lantern festival that Opus and the rules planner schedule. Fix in code, not the prompt: a notable event that fits a day's window is now a `notable_event_missing` error the first time (once; a second miss is accepted as a warning), with a test. Second Haiku run ≈$0.012 (89,573 in / 6,812 out, 5 calls): 3 submissions were sent back (closed_at_time twice, then the event), and the 4th was accepted with the festival at 17:00 on Dec 11. It is weaker than Opus: no dinner after the event, and day 1 pairs Nijō Castle (Central) with Arashiyama. The checks, not the model, keep the plan valid.
- 2026-12-07 — Committed `ac9f9d3` (Haiku default + notable-event check) at Smit's request (no push).
- 2026-12-10 — Smit: "please complete all the pending tasks". Claude asked two scope questions; Smit chose (1) build the MCP servers, keep one agent and SQLite, and make the README match what exists (the multi-agent orchestrator and Postgres from the 2026-12-07 plan are cut), and (2) run the eval live (≈$0.30 Claude, ≈20 SerpApi searches). Two Claude subagents built, in parallel, the MCP servers (mcp 2.3.0; the SDK's FastMCP is now `MCPServer`; 4 stdio tests, every tool read-only and policy-checked) and docker-compose + GitHub Actions CI (not built or run: Docker's daemon was off; CI not run on GitHub). Smit asked "why docker is required": it is not; it is an optional one-command start, the normal run is venv + npm. **Incident:** while checking its work, the Docker/CI subagent printed the real ANTHROPIC_API_KEY and SERPAPI_KEY from backend/.env into its own tool output (a macOS `sed` redaction that did not work, then `docker-compose config`, which expands env_file values). The keys stayed in the local session transcript and were not sent anywhere else; Claude recommended rotating both.
- 2026-12-10 — Building the controlled-failure switch exposed a real gap: the edit checker's errors were shown in the gate drawer but not enforced, so a rules-editor proposal (or anything altered after the agent's own check) that changed another day could still be approved. Now a failing proposal never opens a gate (`rejected_by_checks`) and approval re-runs the checks (`blocked_by_checks`), with tests. `WAYPOINT_FAULT=edit_touches_other_day` (faults.py) makes the editor drop a stop from a neighbouring day; the unit test shows it caught and the trip unchanged. The live, on-purpose trigger and its prediction are left for Smit (pre-mortem first).
- 2026-12-10 — Eval built: held-out cases written and hashed before any run and committed alone (`035a519`, eval/heldout/SEAL.md); Claude wrote them, not Smit, and the planner had already been tuned on the dev cities. `waypoint/baseline.py` is the one-shot comparison: one Claude call, no tools, no feedback, same candidates and day windows, asked to give each stop's price or null. `eval/run_eval.py` scores rules / agent / baseline with the same plain-code checks and an edit "make day N more relaxed" on the same base plan.
- 2026-12-10 — Committed `4afcf23` (MCP, enforced checks, eval, CI) at Smit's request (no push). Clean-clone self-test from that commit: backend 69 tests OK with no keys; frontend `tsc` failed on `LayoutProps`, a type Next generates only during dev/build, so CI would have failed too; fixed by typing `children` directly. The clone planned Boston→LA with no keys (rules, 13 stops, fares "unavailable"). Smit asked "my mcp is working?": Claude called one tool per server live (Kyoto places, airports, weather), all answered; then, at Smit's "Yes, connect them", added the three servers to Claude Code (local scope, `~/.claude.json`), all reported Connected.
- 2026-12-10 — First dev eval (Haiku 5.5, 6 cases × rules / agent / baseline, ≈$0.16): agent 5/6 plans done with 0 errors; baseline 6/6 answered but only 1/6 free of check errors (invented place ids in 2 cases, 2 invented prices, travel/closed errors). Problems found in Waypoint itself: (1) Boston→Kyoto, budget $2,500, fare $2,184: "over budget" was an error no choice of stops could fix, so the agent burned 20 calls / 323,611 input tokens (≈$0.04) and stopped at the step limit; the rules editor's edit on that trip would also now be rejected by the enforced check. Fixed: a plan is accepted (warning kept) when round-trip transport + lodging alone exceed the budget, and an edit is blocked for budget only if it raises the total. (2) Osaka→Kyoto: Haiku skipped the notable event again and the second submission was accepted under the send-back-once rule; now sent back twice. (3) GSA per diem failed with "no api_key": an empty `GSA_API_KEY=` line overrode the DEMO_KEY default; fixed. (4) Chicago→Austin: the agent's "more relaxed" edit added a stop (4→5) and passed every check; open, only the person at the gate sees it. These were fixed on the dev set before the held-out set was run.
- 2026-12-10 — Dev rerun after the fixes (rules + agent, same saved inputs, ≈$0.05): agent 6/6 done, festival scheduled, every edit only the requested day and lighter. Held-out, hash checked (matches the seal), run once with all three systems (≈$0.11): agent 4/4 plans with 0 check errors, baseline 3/4 (invented 2 places and 1 price on Denver→San Francisco), rules 3/4 (London→Edinburgh over budget). Reading the held-out results, the Boston→Lisbon total of $304 on a $3,500 budget looked wrong: the OSRM demo server had returned a 41 km "drive" for Boston→Lisbon (1,778 km for Boston→Paris), so all three systems planned a $5.74 drive and left the $2,862 fare out. Fixed: a route shorter than the straight-line distance is rejected (test). Found via the held-out set, so it is logged in eval/heldout/SEAL.md and the held-out numbers were not re-run; a rules-only re-check is filed as not a held-out result. Eval total ≈ $0.32 of Claude.
- 2026-12-10 — Committed `1fc2b76` (eval results + fixes) at Smit's request (no push). Then Smit asked to remove the sources shown in the frontend. Claude pointed out that the professor's feedback asks for a dated source on a price and an opening time and offered three levels; Smit chose "Remove all source links". Removed from the page: the per-stop "↗ source · date" chips, the Sources / unavailable parts / agent runs section, source and date on budget lines, weather and guide-passage source links, the fare source line, and the "why it is in the plan" Wikipedia link in event text. Kept: the footer credits and the banner photo credit (required by CC BY-SA / CC BY / ODbL), Mapbox's map attribution, and "price unavailable" labels. Every fact still carries its source and date in the API response, the eval results and the tests; the dated-source evidence for grading now has to come from there, not the UI.
- 2026-12-10 — Committed `829a5fb` (source links off the page). Smit: "if price or timings unknown on schedule dont mention that". The itinerary (and the edit drawer, which uses the same stop rows) no longer shows "price unavailable", "open unknown", or the price_unavailable / hours_unknown warnings, and the trip header's "to check" count leaves them out. Unchanged: the budget panel still says how many items have no listed price and are not in the total, and the backend, API and eval still record every unknown.
- 2026-12-10 — Committed `fa107bc` (schedule hides unknown prices/hours). Smit: "hotels stay not showing, please show that also use serpapi", then "where we are staying". Before, the plan did pick lodging (a median-priced Wikivoyage listing) but showed it only as a name in the Stay tile. Claude checked SerpApi's google_hotels engine live once (Kyoto Dec 11-14, 2 adults: 20 properties; `rate_per_night` $174 and `total_rate` $523 for 3 nights, so the total is the whole stay for one room). Added `providers/hotels.py` (one search per trip, 12 h cache; no key → unavailable, guide listing used as before), a stated choice rule in `planner.choose_hotel` (4.0+ with 50+ reviews, within 3 km of the stops, 3-star or better, then cheapest), the price in the budget as per night x rooms x nights with that rule in its basis, and a "Where you'll stay" section (chosen hotel with photo, rating, distance, check-in/out, price; other options; Google Hotels link). Kyoto result: La'gent Hotel Kyoto Nijo, 4-star, 4.3 (603 reviews), 0.8 km from the stops, $55/night, $165 for 3 nights. 3 tests on a SYNTHETIC response. Not checked: whether Google's price for 3+ adults in one room differs (Waypoint always searches 2 per room).
