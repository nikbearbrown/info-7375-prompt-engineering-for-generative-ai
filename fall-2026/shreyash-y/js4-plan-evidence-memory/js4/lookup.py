"""P6: one posting's own endpoint, asked again at report time (PLAN.md section 9, "still listed").

The allow-list here covers only two paths. jsagent/policy.py stays unchanged and still guards every
list request. Ashby's public API has no single-posting endpoint, so an Ashby posting gets no lookup,
and the report says "list only"."""
import http.client
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

from jsagent import policy

USER_AGENT = "INFO7375-JS4-student-agent (read-only)"
ALLOWED = {
    "boards-api.greenhouse.io": re.compile(r"^/v1/boards/[a-z0-9-]{1,64}/jobs/\d{1,20}$"),
    "api.lever.co": re.compile(r"^/v0/postings/[A-Za-z0-9-]{1,64}/[0-9a-f-]{36}$"),
}


def url_for(ats, token, posting_id):
    if ats == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{token.lower()}/jobs/{posting_id}"
    if ats == "lever":
        return f"https://api.lever.co/v0/postings/{token}/{posting_id}"
    return None


def check(method, url):
    if method != "GET":
        raise policy.PolicyViolation("method", f"{method} refused; lookups only read (GET)")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.username or parts.password or parts.port:
        raise policy.PolicyViolation("scheme", f"{url} is not a plain https URL")
    rx = ALLOWED.get(parts.hostname)
    if rx is None or not rx.match(parts.path) or parts.query or parts.fragment:
        raise policy.PolicyViolation("lookup-path", f"{url} is not a single-posting endpoint on the lookup allow-list")


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check("GET", urllib.parse.urljoin(req.full_url, newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Live:
    def get(self, url, timeout=10):
        check("GET", url)
        opener = urllib.request.build_opener(_Redirects())
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with opener.open(req, timeout=timeout) as resp:
                check("GET", resp.geturl())
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except (socket.timeout, TimeoutError):
            raise TimeoutError(f"no answer from {url} in {timeout}s")
        except urllib.error.URLError as e:
            if isinstance(e.reason, (socket.timeout, TimeoutError)):
                raise TimeoutError(f"no answer from {url} in {timeout}s")
            raise ConnectionError(str(e.reason))
        except (http.client.HTTPException, OSError) as e:
            raise ConnectionError(f"{type(e).__name__}: {e}")
