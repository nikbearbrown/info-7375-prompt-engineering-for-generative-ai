"""Errors the loop knows how to stop on."""


class StringwatchError(Exception):
    """Base class."""


class PolicyRefused(StringwatchError):
    """The permission policy refused an action. The run stops."""


class BudgetExhausted(StringwatchError):
    """A limit in config/budget.json was reached. The run stops with a partial report."""


class GateBlocked(StringwatchError):
    """A person refused or deferred, or what is about to happen differs from what they saw."""
