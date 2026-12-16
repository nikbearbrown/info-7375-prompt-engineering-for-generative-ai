"""Approved tool definitions, by fingerprint. STUB: no logic yet."""


class PinError(Exception):
    pass


def seed(state_dir, server, definitions, *, by, method):
    raise NotImplementedError("pins: not implemented yet")


class PinStore:
    def __init__(self, state_dir):
        raise NotImplementedError("pins: not implemented yet")
