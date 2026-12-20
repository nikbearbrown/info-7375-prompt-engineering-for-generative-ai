# Contributions

Drafted by Claude on 2026-12-13 from FRICTIONAL.md and the git history. The sections marked for Smit are his to write.

**Starting sources and licences:** course starter: none (new repository, first commit `a8dde5d`). Data: Wikivoyage
(CC BY-SA 4.0), Wikimedia Commons photos (artist and licence shown), OpenStreetMap via OSRM and Open-Meteo (ODbL / CC BY),
OurAirports (public domain), ECB rates via Frankfurter, GSA per diem, SerpApi (Google Flights, Events, Hotels; key
needed). Libraries: see backend/requirements.txt and frontend/package.json. Full list with dates: SOURCES.md.

**What I personally attempted or built:** I chose the browser flow, set up the provider keys and decided which parts of the original pitch to keep. I asked for a hotel on the map because a name in the Stay tile didn’t tell me how far I’d be traveling each morning.

**What Claude contributed:** Claude Code (model Claude Opus 5.5) wrote most of the code, tests and first drafts of the
docs in Smit's sessions on 2026-12-07, 2026-12-10 and 2026-12-13, at Smit's direction. Inside the app, Waypoint calls
Claude Haiku 5.5 (Opus 5.5 before 2026-12-07 afternoon) to draft plans and edits.

**Accepted, changed, or rejected (decisions recorded in FRICTIONAL.md):**
- Rejected Claude's proposal to narrow to a Python CLI; kept the full web app (2026-12-07).
- Approved the contract and acceptance tests provisionally before implementation (2026-12-07).
- Chose to wire the UI before adding a Claude key; added the keys himself (2026-12-07).
- Asked for events only if "very good and famous"; accepted the Wikipedia/Wikivoyage notability rule (2026-12-07).
- Switched the default model from Opus to Haiku for cost (2026-12-07).
- Chose MCP servers, one agent instead of an orchestrator, SQLite instead of Postgres; approved the live eval spend (2026-12-10).
- Chose to remove source links from the page, against Claude's note about the professor's feedback (2026-12-10).
- Chose to hide unknown prices and hours on the schedule, and the unpriced-items banner (2026-12-10, 2026-12-13).

**Other people:** none recorded.

**What I can explain / what remains unclear:** I can trace a day edit from the proposed stops through the comparison and the version check. I’m less sure about room pricing for three adults. The search assumes two per room, so I wouldn’t quote that group a final price.

**Evidence:** commits in `git log` (all authored by Smit Patel; every commit except `b4c8749`, the launch configuration
added 2026-12-13, carries a `Co-Authored-By: Claude Opus 5.5` line because Claude made it at Smit's request); FRICTIONAL.md entries; eval/README.md.
