"""A fake ssh-keygen for tests. It never runs the real binary.

A fake key is a short id. A fake signature is an armored block holding "<key id>|<namespace>|sha256(payload)".
`-Y verify` passes only when the signature's key is listed for the principal in the allowed-signers file,
the namespace matches, and the hash matches the bytes given on stdin, like the real tool.
"""
from __future__ import annotations

import hashlib
import subprocess
import types
from pathlib import Path

BEGIN, END = "-----BEGIN SSH SIGNATURE-----", "-----END SSH SIGNATURE-----"


def sign(payload: bytes, key_id: str, namespace: str = "final-project-approval") -> str:
    return f"{BEGIN}\n{key_id}|{namespace}|{hashlib.sha256(payload).hexdigest()}\n{END}\n"


def allowed_line(key_id: str, principal: str = "author") -> str:
    return f'{principal} namespaces="final-project-approval" ssh-ed25519 {key_id}\n'


class FakeSshKeygen:
    def __init__(self):
        self.calls = []

    def __call__(self, argv, input=None, **kw):
        self.calls.append({"argv": list(argv), "input": input, **kw})
        if argv[:3] != ["/usr/bin/ssh-keygen", "-Y", "verify"]:
            return types.SimpleNamespace(returncode=99, stdout=b"", stderr=b"fake: unexpected command")
        opt = {argv[i]: argv[i + 1] for i in range(3, len(argv) - 1, 2)}
        lines = Path(opt["-s"]).read_text().strip().splitlines()
        try:
            key_id, ns, digest = lines[1].split("|")
        except (IndexError, ValueError):
            return self._fail("Could not parse signature")
        allowed = [ln.split() for ln in Path(opt["-f"]).read_text().splitlines() if ln.strip()]
        if not any(f[0] == opt["-I"] and f[-1] == key_id for f in allowed):
            return self._fail("Could not verify signature: key not in allowed signers")
        if ns != opt["-n"]:
            return self._fail("Signature namespace mismatch")
        if hashlib.sha256(input).hexdigest() != digest:
            return self._fail("Signature verification failed: incorrect signature")
        return types.SimpleNamespace(returncode=0, stdout=f'Good "{ns}" signature for {opt["-I"]} with fake key {key_id}'.encode(),
                                     stderr=b"")

    @staticmethod
    def _fail(msg):
        return types.SimpleNamespace(returncode=255, stdout=b"", stderr=msg.encode())


def install(monkeypatch) -> FakeSshKeygen:
    fake = FakeSshKeygen()
    monkeypatch.setattr(subprocess, "run", fake)
    return fake
