"""Network guard for tests (loaded by Python at startup from PYTHONPATH, and by tests/helpers.py).

Every socket connection, DNS lookup and `create_connection` in this process raises OSError instead
of reaching the network, and each attempt is appended to $JS5_NETGUARD_LOG if that is set. Child
Python processes inherit it through PYTHONPATH, so a worker started by a deliberately broken copy
(wrong_versions.py) is blocked too. Tests only: the real agent never loads this file.
"""
import os
import socket

MESSAGE = "network blocked by the JS5 test guard"


def _record(what, args):
    log = os.environ.get("JS5_NETGUARD_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"pid {os.getpid()} blocked {what} {args[:2]!r}\n")


def _block(what):
    def blocked(*args, **kwargs):
        _record(what, args[1:] if what.startswith("socket.") else args)
        raise OSError(MESSAGE)
    return blocked


if not getattr(socket, "_js5_netguard", False):
    socket.socket.connect = _block("socket.connect")
    socket.socket.connect_ex = _block("socket.connect_ex")
    socket.create_connection = _block("create_connection")
    socket.getaddrinfo = _block("getaddrinfo")
    socket._js5_netguard = True
