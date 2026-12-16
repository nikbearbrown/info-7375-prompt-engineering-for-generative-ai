"""The firewall's decisions. STUB: no logic yet; the contract tests were written against this
interface before it was implemented."""


class Decision:
    def __init__(self, outcome, rule, reason, tool=None, fingerprint=None):
        self.outcome, self.rule, self.reason, self.tool, self.fingerprint = \
            outcome, rule, reason, tool, fingerprint


class Engine:
    def __init__(self, policy, state_dir, *, clock=None, scripted_approvals=False, session_id=None):
        raise NotImplementedError("engine: not implemented yet")
