# Data boundary

## Executive summary

A public map can still reveal a private trip. I treat a traveler’s search, dates and edits as personal, even when every place in the response is public. Restarting Waypoint clears the itinerary from memory. It leaves the cache and decision log on disk.

## What crosses the boundary

These labels describe handling in this project. I couldn’t verify a separate institutional retention policy or the providers’ deletion schedules. Those are **unknown**. Public access alone doesn’t grant permission to redistribute an API response. See [Sources](../SOURCES.md) for licenses.

| Source or file group | Label | What stays and how to remove it |
|---|---|---|
| Trip form, autocomplete, day edits, model messages, proposed plans and history | Personal | The browser and backend hold the active trip. Close the page and restart the backend to clear active state. Requests can leave copies below. |
| Signed browser cookie and session quota identifiers | Personal | Clear site data to remove the cookie. Restart invalidates it. Daily counters remain in SQLite until removed. |
| Wikivoyage guide and district pages, Wikipedia titles, Wikimedia Commons photos | Public | Cached text retains source and date. Clear the local cache and browser data separately. Photo licenses vary. |
| Open-Meteo geocoding and weather, OSRM routes, Frankfurter exchange rates, GSA per diem | Public | Responses can remain in SQLite after their reuse period. Locations and dates in queries are personal. |
| OurAirports in `backend/data/airports.csv` | Public | Bundled with the code. Remove from the distribution and replace the lookup before running without it. |
| SerpApi flights, hotels and events, Ticketmaster events, Mapbox tiles and hotel images | Unknown | Provider terms govern reuse. City, airports, map area, dates or party size may leave the device. Clear applicable browser and server caches. Remote deletion is unverified. |
| Anthropic prompts, tool results and model replies, when enabled | Personal | Includes travel preferences, budget and free text. Run details stay with the in-memory trip. Local cleanup cannot erase provider copies. |
| `backend/var/cache.sqlite` or `WAYPOINT_CACHE`, including quota rows | Personal | Contains request URLs and responses. Stop the backend and MCP before deleting the cache and SQLite sidecars. This also resets usage counters. Docker stores these in the backend volume. |
| `backend/var/decisions.jsonl`, terminal and server logs | Personal | May contain typed names, edit text, query strings, timestamps and trip IDs. No automatic purge. Remove affected records and retained log copies separately. |
| Backend and frontend environment files, provider keys, optional password, CLI credentials | Internal | Keep secrets outside the submission. Revoke credentials at the provider and remove local copies. A public Mapbox token is visible to browsers. The tracked example files are templates. |
| `fixtures/boston-lax/`, test samples and `eval/*/cases.json` | Synthetic | Versioned test inputs. Remove from future releases through Git. |
| `eval/*/snapshots/` | Unknown | Local provider snapshots are excluded from Git. Delete the saved snapshots when no longer needed. |
| `eval/*/results/`, failure notes, review reports, fixture replay and frictional reports | Internal | Saved project evidence includes measured outputs and synthetic scenarios. Remove copies from the repository and any shared archives separately. |
| Browser receipts in `evidence/*.jsonl`, named tester notes, credits, screenshots and demo media | Personal | The packet includes selected evidence and links. Restrict access to intended reviewers. Redact or remove shared copies and revoke hosted links separately. |
| Source, docs, setup files, dependency manifests, CI, MCP and scripts | Internal | Versioned project files. Published code is covered by the [license](../LICENSE). Generated virtual environments, build folders and dependency caches can be deleted locally and rebuilt. |

A Git deletion affects future checkouts. Existing clones, history and downloads can still hold the old data. I’d use invented travel details for a demo and keep private information out of the edit box.

[Cache implementation](../backend/waypoint/net.py) · [Request handling](../backend/waypoint/api.py) · [Ignored files](../.gitignore)

---

Chapter 15 · 2 of 10 · Next → [Action-surface map](action-surface-map.md)
