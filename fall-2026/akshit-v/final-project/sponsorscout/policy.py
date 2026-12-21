"""CONTRACT §6: each stage has its own allow-list, enforced here, before anything happens.

Nothing in SponsorScout reaches the network, calls the LLM, opens a gate or writes a file without passing
through one of these checks first.
"""
import os
import urllib.parse
from pathlib import Path

JOB_HOSTS = frozenset({"boards-api.greenhouse.io", "api.lever.co", "api.ashbyhq.com"})
SEC_SEARCH = "efts.sec.gov"
SEC_WWW = "www.sec.gov"
SEC_HOSTS = frozenset({SEC_SEARCH, SEC_WWW})
SEC_WWW_PREFIX = "/Archives/edgar/"

STAGES = {
    "g0":      {"hosts": frozenset(),  "llm": frozenset(),                   "gate": "G0"},
    "fetch":   {"hosts": JOB_HOSTS,    "llm": frozenset({"alias"}),          "gate": None},
    "decide":  {"hosts": frozenset(),  "llm": frozenset(),                   "gate": "G1"},
    "verdict": {"hosts": SEC_HOSTS,    "llm": frozenset({"second_opinion"}), "gate": None},
    "replay":  {"hosts": frozenset(),  "llm": frozenset(),                   "gate": None},
}


class PermissionDenied(Exception):
    """Refused by the stage's allow-list (CONTRACT §6). The caller logs it and stops the stage."""


def check_request(stage: str, method: str, url: str) -> None:
    allow = STAGES[stage]
    parts = urllib.parse.urlsplit(url)
    if method != "GET":
        raise PermissionDenied(f"{stage}: method {method} is not allowed (GET only): {url}")
    if parts.scheme != "https":
        raise PermissionDenied(f"{stage}: only https is allowed: {url}")
    host = (parts.hostname or "").lower()
    if host not in allow["hosts"]:
        raise PermissionDenied(f"{stage}: host {host!r} is not on this stage's allow-list: {url}")
    if host == SEC_WWW and not parts.path.startswith(SEC_WWW_PREFIX):
        raise PermissionDenied(f"{stage}: on {SEC_WWW} only paths under {SEC_WWW_PREFIX} are allowed: {url}")


def check_llm(stage: str, job: str) -> None:
    if job not in STAGES[stage]["llm"]:
        raise PermissionDenied(f"{stage}: LLM job {job!r} is not on this stage's allow-list")


def check_gate(stage: str, gate: str) -> None:
    if STAGES[stage]["gate"] != gate:
        raise PermissionDenied(f"{stage}: gate {gate} cannot be opened in this stage")


def check_write(path, out_root) -> Path:
    """Writes go only under out/ (CONTRACT §6). Returns the resolved path."""
    real, root = os.path.realpath(path), os.path.realpath(out_root)
    if real == root or os.path.commonpath([real, root]) != root:
        raise PermissionDenied(f"write outside {out_root} refused: {path}")
    return Path(real)
