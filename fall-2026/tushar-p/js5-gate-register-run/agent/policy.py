"""Network read policy (GATE.md "Network reads", F2). Every outbound request goes through
check_request() before the transport is called.

Allowed: unauthenticated HTTPS GET to the configured board's exact host, on the default
HTTPS port, at its exact listing route, with no query string. Everything else is refused,
which also blocks applications, logins, and any ATS write request.

JS3 gate change (FILTER.md "Expected sources", dated 2026-11-21): on the Greenhouse listing
route only, the single exact query `content=true` is also allowed. Any other query, any
extra parameter, and any query on Ashby stay denied.
"""

from urllib.parse import urlsplit

from . import providers
from .errors import ConfigError, RequestDenied

ALLOWED_METHOD = "GET"


def check_request(method, url, board) -> str:
    """Return url unchanged if the request is allowed for this board; otherwise raise RequestDenied."""

    def deny(reason: str):
        label = board.key if isinstance(board, providers.Board) else repr(board)
        raise RequestDenied(f"refused {method!r} {url!r} for board {label}: {reason}")

    if not isinstance(board, providers.Board):
        deny("no configured board")
    try:
        provider = providers.check_board(board.provider, board.token)
    except ConfigError as err:
        deny(str(err))  # F7: a denial while checking a request is a board failure
    if method != ALLOWED_METHOD:
        deny(f"only {ALLOWED_METHOD} is allowed")
    if not isinstance(url, str):
        deny("URL is not a string")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as err:
        deny(f"unparseable URL: {err}")
    if parts.scheme != "https":
        deny("only https is allowed")
    # "https://allowed.host@evil.com" has hostname evil.com; refuse any userinfo, even empty.
    if "@" in parts.netloc:
        deny("user info in the URL")
    if parts.hostname != provider.host:
        deny(f"host {parts.hostname!r} is not {provider.host!r}")
    if port not in (None, 443):
        deny(f"port {port} is not the default HTTPS port")
    expected_route = providers.listing_route(board)
    if parts.path != expected_route:
        deny(f"path {parts.path!r} is not the configured route {expected_route!r}")
    content_query_allowed = provider.name in providers.CONTENT_PROVIDERS
    if "?" in url or parts.query:
        if not (content_query_allowed and parts.query == providers.CONTENT_QUERY):
            deny(f"only the exact query {providers.CONTENT_QUERY!r} on a Greenhouse listing route is allowed")
    if "#" in url or parts.fragment:
        deny("fragments are not allowed")
    # Last line of defense: only the canonical spellings pass. This also refuses whitespace,
    # control characters, and case variants that urlsplit would quietly normalize.
    host_forms = (provider.host, f"{provider.host}:443")
    queries = ("", f"?{providers.CONTENT_QUERY}") if content_query_allowed else ("",)
    if url not in {f"https://{host}{expected_route}{query}" for host in host_forms for query in queries}:
        deny("URL is not the canonical listing URL")
    return url


# ---------- JS4: the one Greenhouse Stripe single-job route (PLAN.md v0.2 section 3) ----------
#
# Allowed: GET https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{id}, exactly, where {id}
# is a decimal posting ID with no sign or leading zero AND a member of the retained Stripe
# evidence the caller passes in (the frozen pre-run memory's Stripe IDs). Everything else is
# refused before any transport call: other hosts, boards, methods, ports, any query string,
# fragments, user info, and any spelling other than the canonical one. Redirects are never
# followed (transport.py). Posting text cannot add to `retained_ids`; only the controller
# builds that set, from memory.

import re as _re

LOOKUP_HOST = "boards-api.greenhouse.io"
LOOKUP_BOARD = "stripe"
LOOKUP_PREFIX = f"https://{LOOKUP_HOST}/v1/boards/{LOOKUP_BOARD}/jobs/"
_LOOKUP_ID = _re.compile(r"[1-9][0-9]*")


def lookup_url(posting_id: int) -> str:
    if not isinstance(posting_id, int) or isinstance(posting_id, bool) or posting_id <= 0:
        raise RequestDenied(f"lookup ID {posting_id!r} is not a positive integer")
    return f"{LOOKUP_PREFIX}{posting_id}"


def check_lookup(method, url, retained_ids) -> int:
    """Return the posting ID if this single-job lookup is allowed; otherwise raise RequestDenied."""

    def deny(reason: str):
        raise RequestDenied(f"refused lookup {method!r} {url!r}: {reason}")

    if method != ALLOWED_METHOD:
        deny(f"only {ALLOWED_METHOD} is allowed")
    if not isinstance(url, str):
        deny("URL is not a string")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as err:
        deny(f"unparseable URL: {err}")
    if parts.scheme != "https":
        deny("only https is allowed")
    if "@" in parts.netloc:
        deny("user info in the URL")
    if parts.hostname != LOOKUP_HOST:
        deny(f"host {parts.hostname!r} is not {LOOKUP_HOST!r}")
    if port is not None:
        deny("an explicit port is not allowed on the lookup route")
    if "?" in url or parts.query:
        deny("no query string is allowed on the single-job route")
    if "#" in url or parts.fragment:
        deny("fragments are not allowed")
    if not url.startswith(LOOKUP_PREFIX):
        deny(f"path {parts.path!r} is not the Stripe single-job route")
    tail = url[len(LOOKUP_PREFIX):]
    if _LOOKUP_ID.fullmatch(tail) is None:
        deny(f"posting ID {tail!r} is not a canonical decimal ID")
    posting_id = int(tail)
    if url != lookup_url(posting_id):
        deny("URL is not the canonical lookup URL")
    if posting_id not in retained_ids:
        deny(f"posting ID {posting_id} is not in the retained Stripe evidence")
    return posting_id
