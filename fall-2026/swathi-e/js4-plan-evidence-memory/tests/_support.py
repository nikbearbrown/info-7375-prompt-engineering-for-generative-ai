# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
"""Shared test support: network guard and fixture loading (not a test module)."""

import json
import pathlib
import socket
from unittest import mock

JS4_ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES = JS4_ROOT / "fixtures"


class NetworkBlocked(AssertionError):
    """Raised (and so fails the test) on any attempt to open a network connection."""


def _blocked(*args, **kwargs):
    raise NetworkBlocked(f"network access attempted: {args!r}")


_patchers = []


def block_network():
    for target in (
        "socket.socket.connect",
        "socket.socket.connect_ex",
        "socket.socket.sendto",
        "socket.create_connection",
        "socket.getaddrinfo",
    ):
        patcher = mock.patch(target, _blocked)
        patcher.start()
        _patchers.append(patcher)


def unblock_network():
    while _patchers:
        _patchers.pop().stop()


def load_fixture(name):
    with open(FIXTURES / name, encoding="utf-8") as f:
        return json.load(f)


def raw_bytes(obj):
    return json.dumps(obj).encode("utf-8")
