# Action-surface map

## Executive summary

By the time I see the review drawer, the app may already have sent searches and used paid quota. My decision controls whether the proposed edit replaces the saved itinerary.

| Action | What moves or changes | Authority and enforcement |
|---|---|---|
| Read local data | Airport CSV, synthetic fixtures, configuration and cached results | The backend process needs file access. The offline plan endpoint uses the Boston–LA fixtures. |
| Send a place query | Typed location to Open-Meteo, including suggestions before submission | Typing starts lookup. No gate. The [network layer](../backend/waypoint/net.py) checks HTTPS and host and refuses redirects. |
| Gather public facts | Send locations, dates, routes, page names and currency codes. Read guides, weather, routes, rates and per diem. | Planning starts these calls. GSA can use a demo key. Provider failure can leave missing data. |
| Search fares, hotels and events | Send dates, airports, party or city details to SerpApi. Ticketmaster is an event alternative. | Configured provider key. [Policy](../backend/waypoint/policy.py) restricts SerpApi engines. An uncached attempt can consume quota even if it fails. |
| Send a model request | Trip details, tool results or requested day edit go to Anthropic. | Configured credentials and model mode. The [agent loop](../backend/waypoint/claude_agent.py) limits calls and checks tool names. Rules mode skips model calls. |
| Read through MCP | Places, guides, transport, weather and events | A connected local client invokes named tools through [three servers](../mcp/README.md). Calls may use provider credentials. No trip mutation tool is exposed. |
| Write local state | Initial draft, trip history, pending proposals and session cookie. Cache entries and quota counters go to disk. | The app creates version 1 without approval. A signed session cookie restricts later access. The optional shared password protects API routes except health. |
| Propose one day | Build a candidate and compare it with the saved version. | The creating session requests the edit. Either editor must pass [edit checks](../backend/waypoint/edit.py) before a drawer opens. |
| Decide and log | Approval can replace the in-memory plan. Refusal closes the gate. Deferral keeps it open. Decisions and rejected checks can append to the local log. | The creating session supplies a name, decision and proposal hash. [Approval](../backend/waypoint/trips.py) also checks version and reruns validation. |
| Load images and maps | The browser requests photos and optional map tiles from external hosts. | Rendering the page initiates requests. Mapbox uses a public token. External hosts can receive ordinary browser metadata. |
| Book, pay, contact someone or delete a trip through a model tool | No such action is available. | The tool allow-list denies unsupported calls. Removing local files requires separate operating-system access. |

[Data retention](data-boundary.md) · [Decision rules](gates.md) · [API routes](../backend/waypoint/api.py)

---

Chapter 15 · 3 of 10 · Next → [Plan](plan.md)
