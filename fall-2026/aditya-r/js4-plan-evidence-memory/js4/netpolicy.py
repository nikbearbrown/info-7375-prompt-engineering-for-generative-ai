"""Network allow-list (PLAN §6), checked before any dispatch.

Adapted from JS2 agent/policy.py check_request (a87097d): same method/scheme/host/port/credential rules.
Changes: one endpoint added (Greenhouse per-job, no query), and the board must be one in config/boards.json.
"""
import re
from urllib.parse import urlsplit


class PolicyError(Exception):
    """A prohibited request: a run-level error (exit 2)."""


ENDPOINTS = {
    "boards-api.greenhouse.io": [
        (re.compile(r"/v1/boards/(?P<board>[a-z0-9][a-z0-9-]{0,63})/jobs"), {"content=true"}, "greenhouse"),
        (re.compile(r"/v1/boards/(?P<board>[a-z0-9][a-z0-9-]{0,63})/jobs/\d{1,20}"), {""}, "greenhouse"),
    ],
    "api.ashbyhq.com": [
        (re.compile(r"/posting-api/job-board/(?P<board>[A-Za-z0-9][A-Za-z0-9._-]{0,63})"), {""}, "ashby"),
    ],
}


def check_request(method, url, boards):
    """`boards` is a set of (provider, board) pairs from config/boards.json."""
    if method != "GET":
        raise PolicyError(f"refused: method {method!r} (only GET)")
    parts = urlsplit(url)
    if parts.scheme != "https":
        raise PolicyError(f"refused: scheme {parts.scheme!r} (HTTPS only)")
    if parts.username is not None or parts.password is not None:
        raise PolicyError("refused: credentials in URL")
    host = (parts.hostname or "").lower()
    if host not in ENDPOINTS:
        raise PolicyError(f"refused: host {host!r} is not on the allow-list")
    try:
        port = parts.port
    except ValueError:
        raise PolicyError("refused: malformed port") from None
    if port not in (None, 443):
        raise PolicyError(f"refused: port {port}")
    if parts.fragment:
        raise PolicyError("refused: fragment")
    for path_re, queries, provider in ENDPOINTS[host]:
        m = path_re.fullmatch(parts.path)
        if m and parts.query in queries:
            if (provider, m.group("board")) not in boards:
                raise PolicyError(f"refused: board {provider}:{m.group('board')} is not in config/boards.json")
            return parts
    raise PolicyError(f"refused: {parts.path!r}?{parts.query!r} is not a selected public board endpoint")
