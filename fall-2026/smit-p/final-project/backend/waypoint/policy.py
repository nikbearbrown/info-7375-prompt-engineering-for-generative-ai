"""Tool permission policy, enforced in code (docs/CONTRACT.md, "Tool permission policy")."""

ALLOWED_TOOLS = frozenset({
    "nearest_airports", "flight_fares", "search_flights", "route_drive", "search_places", "place_hours",
    "weather_forecast", "search_events", "search_guides",
})
# Propose-only tools: they hand a draft back to plain-code checks and the human gate; they write nothing.
PROPOSE_TOOLS = frozenset({"submit_plan", "submit_day"})


class PermissionDenied(Exception):
    pass


def authorize(tool_name: str) -> None:
    """Return None if the tool may run; raise PermissionDenied otherwise.

    Deny by default: book/pay/send/delete tools do not exist and are refused
    even if a model asks for them.
    """
    if tool_name not in ALLOWED_TOOLS and tool_name not in PROPOSE_TOOLS:
        raise PermissionDenied(f"tool not allowed: {tool_name!r}")


def authorize_provider(host, params):
    """Check the actual destination and search engine, including direct provider calls."""
    if host != "serpapi.com":
        return "public_read"
    engine = (params or {}).get("engine")
    if engine not in ("google_events", "google_flights", "google_hotels"):
        raise PermissionDenied("unsupported paid search")
    return "serpapi"
