# Sources

## Executive summary
The MIT license covers the code. The guide text, photos and map data have their own terms. I kept the credits on the page when I took the individual source links off the schedule.

## Content
What I used, what I wrote, what Claude contributed (with dates), third-party licenses.

## Links (each is a claim — open the target and confirm)
- CONTRIBUTIONS.md — decisions accepted, changed or rejected, with dates
- FRICTIONAL.md — dated record of each session
- backend/requirements.txt and frontend/package.json — packages
- LICENSE — MIT, for the code only

## Third-party data and licenses (recorded 2026-12-07)
- Wikivoyage content (place names, listing text, hours, prices, guide passages): CC BY-SA 4.0. Attribution
  is stored with the facts in the API. The schedule hides individual links. Any redistributed excerpt keeps that license.
- Destination photo: the Wikivoyage page banner ({{pagebanner}}), fetched from Wikimedia Commons with its artist and
  license (shown on the photo as a credit link to the file page). Licenses vary per file (often CC BY-SA).
- Mapbox GL JS (mapbox-gl, npm) and Mapbox map tiles: only with the user's own public token; Mapbox and
  OpenStreetMap attribution is shown on each map. Stop positions come from Wikivoyage, not from Mapbox.
- Open-Meteo (geocoding, forecast, archive): free non-commercial API; data CC BY 4.0. Geocoding uses GeoNames.
- OSRM public demo server: OpenStreetMap data (ODbL); light use only.
- ECB reference rates via Frankfurter: public.
- GSA per diem API (api.data.gov): US public data.
- Ticketmaster Discovery API: only used with the user's own key; subject to its terms.
- SerpApi Google Flights API: flight fares, only with the user's own SERPAPI_KEY (free tier); subject to SerpApi's terms.
  Fares are Google Flights prices at the time shown; search only, nothing is booked.
- SerpApi Google Hotels API: hotel names, nightly and total prices, ratings, photos (Google-hosted thumbnails shown
  as links from Google), same key; search only, nothing is booked.
- SerpApi Google Events API: events, with the same key. Wikipedia (CC BY-SA 4.0): only article titles are used,
  to decide whether an event is notable; nothing from articles is copied.
- OurAirports airports.csv (public domain), downloaded 2026-12-07 with Smit's OK and trimmed to 3,245 IATA-coded
  large/medium airports with scheduled service: backend/data/airports.csv.
- Python packages: fastapi, uvicorn, pydantic, anthropic (see backend/requirements.txt). Frontend: Next.js, React (package.json).

## What Smit wrote
My launch configuration is in commit `b4c8749`. I also set the scope for the web app and asked for the cheaper default model, a hotel pin and fewer links on the schedule. The dated log records those requests separately from the implementation.

## What Claude contributed (Claude Opus 5.5 in Claude Code, at Smit's direction; details in CONTRIBUTIONS.md and FRICTIONAL.md)
- 2026-12-07: drafted docs/CONTRACT.md and the acceptance tests (Smit approved provisionally), then wrote all backend
  and frontend code, the providers and the tests, and ran the live checks listed in README "What ran". Smit chose the
  scope (full web app, backend first, live data) and approved the contract. Also: fares, events with the notability
  rule, the UI redesign, Mapbox maps, and the switch to Haiku 5.5.
- 2026-12-10: the MCP servers and docker-compose/CI (two subagents), the enforced edit checks and the controlled-failure
  switch, the eval runner, the one-shot baseline, the dev and held-out cases (Claude wrote them, not Smit), the eval
  runs and fixes, the failure list, removal of source links and unknowns from the page (Smit's choices), and hotels.
- 2026-12-13/14: hotel map pin, Lucide icons, removal of hero badges and the unpriced banner (Smit's choices); the
  Frictional audit and its fixes (log rewritten into the course template, README sections, VERIFICATION.md,
  CONTRIBUTIONS.md, PREDICTIONS.md questions, run spec, MIT LICENSE chosen by Smit); the deliberate failure cases
  eval/deliberate (D1-D12); the docker-compose build and container check.
- Inside the app at run time: Claude Haiku 5.5 (default) drafts plans and edits; Opus 5.5 was the default until
  2026-12-07 afternoon.
- New third-party package 2026-12-13: lucide-react (ISC licence), icons.
