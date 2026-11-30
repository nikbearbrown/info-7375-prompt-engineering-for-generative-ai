"""PLAN.md section 1: JS2's permission model, reused.

Hosts: JS2's ALLOWED_HOSTS (boards-api.greenhouse.io, api.lever.co) plus
api.anthropic.com, which JS2's GATE.md said is added back "in the same change
that adds judgment code". check_url applies JS2's exact rules (https, default
port, no userinfo) to the extended set.

Writes: JS2's WritePolicy, unchanged, except that state/ may also hold JS4's
two versioned stores and their lock files. Everything else in state/ is still
only <board>_seen.json, still subject to JS2's new-board approval gate.
"""
from urllib.parse import urlparse

from js4 import deps

STORE_FILES = frozenset({"memory.json", "notes.json"})
LOCK_FILES = frozenset(f".{n}.lock" for n in STORE_FILES)


def js2_permissions():
    deps._ensure_path()
    from agent import permissions
    return permissions


_js2 = js2_permissions()
ALLOWED_HOSTS = _js2.ALLOWED_HOSTS | {"api.anthropic.com"}
PermissionDenied = _js2.PermissionDenied
HostNotAllowed = _js2.HostNotAllowed
WriteOutsideAllowedDirs = _js2.WriteOutsideAllowedDirs
NewBoardNotApproved = _js2.NewBoardNotApproved


def check_url(url):
    """JS2's check_url, line for line, over ALLOWED_HOSTS."""
    u = urlparse(url)
    try:
        port = u.port
    except ValueError:
        port = "invalid"
    if (u.scheme != "https" or u.hostname not in ALLOWED_HOSTS
            or u.username is not None or u.password is not None or port not in (None, 443)):
        raise HostNotAllowed(f"refusing to call {url!r}: not https on an allow-listed host {sorted(ALLOWED_HOSTS)}")
    return url


class WritePolicy(_js2.WritePolicy):
    def _check_state_write(self, real):
        if real.parent == self.allowed_dirs()["state"] and real.name in STORE_FILES | LOCK_FILES:
            return
        super()._check_state_write(real)
