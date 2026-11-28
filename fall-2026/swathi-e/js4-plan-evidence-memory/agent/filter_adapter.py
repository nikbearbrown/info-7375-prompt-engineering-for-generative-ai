"""Thin interface to the JS3 filter v1.1 (copied in C4; nothing copied yet)."""


def evaluate(posting, provider):
    """Return {"verdict", "score", "claims"} for one posting."""
    raise NotImplementedError
