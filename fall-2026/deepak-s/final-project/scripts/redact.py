"""Redaction for the raw evidence logs that make final-verify and make preflight write.

The home path becomes ~, this machine's host names become <host name> (so its .local name reads
<host name>.local), and its network addresses and any private (LAN) IPv4 address become
<LAN address>. Loopback addresses (127.0.0.1, ::1) and localhost stay: they name no machine.

Standard library only, like the other scripts here."""

from __future__ import annotations

import functools
import re
import socket
import subprocess
from dataclasses import dataclass
from pathlib import Path

HOST = "<host name>"
ADDRESS = "<LAN address>"
# RFC 1918 ranges and IPv4 link-local, as whole addresses (not inside a longer dotted number).
PRIVATE_V4 = re.compile(
    r"(?<![\d.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}"
    r"|169\.254(?:\.\d{1,3}){2})(?!\d|\.\d)"
)
NOT_A_HOST = {"", "localhost", "localhost.localdomain"}
LOOPBACK = re.compile(r"^(?:127\.|::1$|fe80::1$)")


@dataclass(frozen=True)
class Machine:
    home: str
    hosts: tuple[str, ...]  # bare names, without .local
    addresses: tuple[str, ...]  # without a %scope or /prefix


def header(day: str) -> str:
    """The first line of every redacted raw log."""
    return (
        f"Raw output; local home path replaced with ~, host name with {HOST} and LAN addresses"
        f" with {ADDRESS} on {day}."
    )


def _out(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def host_names() -> tuple[str, ...]:
    """socket.gethostname(), and on macOS the LocalHostName, ComputerName and HostName."""
    names = {socket.gethostname()}
    names |= {_out(["scutil", "--get", key]).strip() for key in ("LocalHostName", "ComputerName", "HostName")}
    bare = {n.removesuffix(".local") for n in names}
    return tuple(sorted(n for n in bare if n.lower() not in NOT_A_HOST))


def addresses() -> tuple[str, ...]:
    """This machine's IPv4 and IPv6 addresses (ifconfig, else ip addr), loopback apart."""
    text = _out(["ifconfig"]) or _out(["ip", "-o", "addr", "show"])
    found = set()
    for raw in re.findall(r"\binet6?\s+(?:addr:)?([0-9A-Fa-f:.%/a-z]+)", text):
        addr = raw.split("%")[0].split("/")[0]
        if addr and not LOOPBACK.match(addr):
            found.add(addr)
    return tuple(sorted(found))


@functools.lru_cache(maxsize=1)
def machine() -> Machine:
    return Machine(str(Path.home()), host_names(), addresses())


def redact(text: str, m: Machine | None = None) -> str:
    m = m or machine()
    if m.home and m.home != "/":
        text = text.replace(m.home, "~")
    for name in sorted(m.hosts, key=len, reverse=True):
        text = re.sub(rf"(?<![\w-]){re.escape(name)}(?![\w-])", HOST, text, flags=re.IGNORECASE)
    for addr in sorted(m.addresses, key=len, reverse=True):
        edge = r"[0-9A-Fa-f:]" if ":" in addr else r"[\d.]"
        after = r"[0-9A-Fa-f:]" if ":" in addr else r"\d|\.\d"
        text = re.sub(rf"(?<!{edge}){re.escape(addr)}(?!{after})", ADDRESS, text, flags=re.IGNORECASE)
    return PRIVATE_V4.sub(ADDRESS, text)
