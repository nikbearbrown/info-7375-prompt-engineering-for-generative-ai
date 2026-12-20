# Waypoint MCP servers

Three stdio MCP servers that expose Waypoint's existing **read-only** data tools to any MCP client
(Claude Desktop, Claude Code, ...). They are thin wrappers over the backend in `backend/waypoint/`: the same
providers, parsers and notability rule the trip planner uses. Built with the official Python SDK
(`mcp==2.3.0`, `MCPServer`, which is what FastMCP is called in mcp 2.x).

Every tool call is checked by `waypoint.policy.authorize` before it runs (deny by default). There are no
booking, paying, sending or deleting tools, and every tool is annotated `readOnlyHint: true`. Source
failures come back as tool errors (`is_error: true`) with the reason; nothing is invented.

| Server | Tool | Policy name | Source |
|---|---|---|---|
| `places` | `search_places(city, area?, kind?, interest?, date?, limit=25)` | `search_places` | Wikivoyage listings (main + district pages) |
| | `get_place_hours(city, place_id, date)` | `place_hours` | listing hours text, parsed by `waypoint.hours` |
| | `search_guides(city, query, k=3)` | `search_guides` | Wikivoyage guide sections (BM25) |
| `transport` | `nearest_airports(city)` | `search_flights` | OurAirports CSV in `backend/data/` (no network) |
| | `flight_fares(origin, destination, depart, return_date, adults=1)` | `search_flights` | Google Flights via SerpApi (`SERPAPI_KEY`) |
| | `drive_estimate(origin, destination)` | `route_drive` | OSRM demo server |
| `context` | `weather(city, start, end)` | `weather_forecast` | Open-Meteo forecast, or last year's observations (labeled) |
| | `events(city, start, end)` | `search_events` | Google Events via SerpApi, else Ticketmaster; `notable` flag from `waypoint.notable` |

Notes
- Places keep `source.page`, `source.revid`, `source.page_url` and `source.retrieved_on`; ids match the
  planner's (`tripdata._pid`). Prices are the listed text plus the parsed amount in the listed currency
  (not converted). Hours are `open` / `closed` / `unknown`, never guessed.
- `flight_fares` without `SERPAPI_KEY` (or with no quota) returns
  `price: {"status": "unavailable", ...}` plus the error, the same shape the planner shows. Each live call
  can spend a SerpApi search (cached 12 h); `events` can spend up to 2.
- Network access goes through `waypoint.net` (host allow-list, SQLite cache in `backend/var/`).
  `WAYPOINT_NET=0` serves only cached responses.
- Keys are read from `backend/.env` (`waypoint.config.load_env`); real environment variables win.

## Run

From the repo root:

```sh
backend/.venv/bin/pip install -r backend/requirements.txt   # once
backend/.venv/bin/python mcp/places/server.py
backend/.venv/bin/python mcp/transport/server.py
backend/.venv/bin/python mcp/context/server.py
```

Each server speaks MCP on stdin/stdout (logs go to stderr), so run it from a client rather than by hand.
Each puts `backend/` on `sys.path` itself; no install of the backend is needed.

## Client config

Claude Desktop (`claude_desktop_config.json`) or a project `.mcp.json` for Claude Code; use absolute paths:

```json
{
  "mcpServers": {
    "waypoint-places": {
      "command": "/ABSOLUTE/PATH/waypoint/backend/.venv/bin/python",
      "args": ["/ABSOLUTE/PATH/waypoint/mcp/places/server.py"]
    },
    "waypoint-transport": {
      "command": "/ABSOLUTE/PATH/waypoint/backend/.venv/bin/python",
      "args": ["/ABSOLUTE/PATH/waypoint/mcp/transport/server.py"]
    },
    "waypoint-context": {
      "command": "/ABSOLUTE/PATH/waypoint/backend/.venv/bin/python",
      "args": ["/ABSOLUTE/PATH/waypoint/mcp/context/server.py"]
    }
  }
}
```

Claude Code CLI equivalent:

```sh
claude mcp add waypoint-places -- "$PWD/backend/.venv/bin/python" "$PWD/mcp/places/server.py"
claude mcp add waypoint-transport -- "$PWD/backend/.venv/bin/python" "$PWD/mcp/transport/server.py"
claude mcp add waypoint-context -- "$PWD/backend/.venv/bin/python" "$PWD/mcp/context/server.py"
```

## Tests

```sh
cd backend && .venv/bin/python -m unittest -q tests.test_mcp
```

`tests/test_mcp.py` starts each server over stdio with the MCP client SDK through `tests/mcp_stubs.py`,
which replaces the network providers with SYNTHETIC data (`fixtures/boston-lax/places.json`) and blanks the
API keys; `WAYPOINT_NET=0` makes any missed network call fail.
