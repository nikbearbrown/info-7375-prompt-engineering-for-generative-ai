"""The human gate: requests, the view a person sees, answers. STUB: no logic yet."""


class GateError(Exception):
    pass


def render_action(server, tool, definition_sha256, arguments):
    raise NotImplementedError("gate: not implemented yet")


def fingerprint(view):
    raise NotImplementedError("gate: not implemented yet")


def answer(state_dir, fingerprint, what, *, by, method, now=None):
    raise NotImplementedError("gate: not implemented yet")
