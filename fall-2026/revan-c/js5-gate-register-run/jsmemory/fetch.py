"""The one network tool for JS4: one GET to an allow-listed URL, no redirects (same behavior as JS2's)."""
import http.client
import socket
import urllib.parse

from jsloop.fetch import FetchResult

from .policy import check_request

USER_AGENT = "js4-plan-evidence-memory/1.0 (INFO7375 course project; read-only)"


def http_get(url, timeout):
    check_request("GET", url)                       # checked again at the tool
    parts = urllib.parse.urlsplit(url)
    conn = http.client.HTTPSConnection(parts.hostname, timeout=timeout)
    try:
        conn.request("GET", f"{parts.path}?{parts.query}",
                     headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        response = conn.getresponse()
        body, status = response.read(), response.status
        if 300 <= status < 400:
            return FetchResult(status, body, f"HTTP {status} redirect to {response.getheader('Location')!r} "
                                             "refused, not followed")
        if status != 200:
            return FetchResult(status, body, f"HTTP {status}")
        return FetchResult(200, body, None)
    except (socket.timeout, TimeoutError):
        return FetchResult(None, None, f"timed out after {timeout:.1f} s")
    except (OSError, http.client.HTTPException) as exc:
        return FetchResult(None, None, f"network error: {exc.__class__.__name__}: {exc}")
    finally:
        conn.close()
