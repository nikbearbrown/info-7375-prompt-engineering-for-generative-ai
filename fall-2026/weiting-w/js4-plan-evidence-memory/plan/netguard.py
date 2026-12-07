"""Block AF_INET and AF_INET6 connections for the whole run.

PLAN.md section 3: no step may declare `net`, and the runner installs this
before the first step starts. Premortem P2 is about this file: nothing in JS4
wants a socket, so a guard that works and a guard that is a no-op produce
identical runs. The only thing that makes the guard evidence is
`tests/test_netguard.py`, where it is made to refuse something.

The guard blocks internet address families only. Unix-domain sockets are left
alone: the claim in PLAN.md is "no network", and a pipe between two local
processes is not the network. Saying that here is cheaper than letting a
reader infer a stronger claim than the code makes.
"""

from __future__ import annotations

import socket

_INET = (socket.AF_INET, socket.AF_INET6)

_installed = False
_attempts: list[str] = []


class NetworkAttempt(Exception):
    """Something tried to open a network connection. Refusal code R-NET."""


def install() -> None:
    """Idempotent. Patches connect, connect_ex and create_connection."""
    global _installed
    if _installed:
        return

    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_create = socket.create_connection

    def _refuse(where: str, address) -> None:
        note = f"{where} -> {address!r}"
        _attempts.append(note)
        raise NetworkAttempt(
            f"R-NET: a network connection was attempted ({note}). "
            "PLAN.md section 3: no step in this plan may declare `net`."
        )

    def connect(self, address, *a, **k):
        if self.family in _INET:
            _refuse("socket.connect", address)
        return real_connect(self, address, *a, **k)

    def connect_ex(self, address, *a, **k):
        if self.family in _INET:
            _refuse("socket.connect_ex", address)
        return real_connect_ex(self, address, *a, **k)

    def create_connection(address, *a, **k):
        _refuse("socket.create_connection", address)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
    socket.create_connection = create_connection
    _installed = True


def attempts() -> list[str]:
    return list(_attempts)


def is_installed() -> bool:
    return _installed
