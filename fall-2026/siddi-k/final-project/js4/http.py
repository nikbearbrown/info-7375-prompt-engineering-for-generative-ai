"""The agent's only network call: an allow-listed GET that never follows a redirect (copied from JS2 agent2/http.py)."""
from __future__ import annotations

import socket
import urllib.error
import urllib.request

from . import policy


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        policy.refuse_redirect(code, newurl)     # logged, then raised (D8: redirect to an unauthorized domain)


def fetch(url: str, timeout: float) -> tuple[int, bytes]:
    """Returns (HTTP status, body). Raises TimeoutError on a timeout and policy.Refused on anything off-policy."""
    policy.check_url(url)
    opener = urllib.request.build_opener(_NoRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "js3-job-search-agent (INFO 7375 course project)"})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise TimeoutError(str(e.reason)) from None
        raise
    except socket.timeout as e:
        raise TimeoutError(str(e)) from None
