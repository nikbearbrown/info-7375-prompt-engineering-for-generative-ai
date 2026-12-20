"""Signal lists and matching.

The lists are Lavanya R's (notes/2026-12-14-signals-and-cases-v1.md). The matching rule is
Lavanya R's decision 2 (notes/2026-12-15-cases-v2-and-decisions.md): case-insensitive, whole
signals only, so "Warning:" matches but "0 warnings" does not. Additions found in fixture
output are made only after Lavanya R approves them; each addition is listed in ADDITIONS below.
"""
import re
from typing import Optional

WARNING_SIGNALS = ["WARNING", "npm WARN", "deprecated", "EBADENGINE"]
NETWORK_SIGNALS = ["ENOTFOUND", "EAI_AGAIN", "ETIMEDOUT", "ECONNREFUSED", "HTTP 503"]

# (signal, "network" or "warning", date approved, reason with the receipt that showed the need)
ADDITIONS: list = [
    ("Temporary failure in name resolution", "network", "2026-12-19",
     "pip's DNS failure text in the real f16 outage receipt (out/dev-2026-12-19-b/f16-greeter-a); "
     "the original list matched nothing in it (controlled failure, notes/2026-12-19-recovery-and-d04-decisions.md)"),
    ("Failed to establish a new connection", "network", "2026-12-19",
     "pip/urllib3 connection failure text in the same f16 receipt"),
    ("DeprecationWarning", "warning", "2026-12-19",
     "Python's joined-word warning in the d05 output (out/dev-2026-12-19-b/d05-formatter); "
     "the whole-signal rule does not match it with 'deprecated' or 'WARNING'"),
]


def _pattern(signal: str) -> re.Pattern:
    words = r"\s+".join(re.escape(w) for w in signal.split())
    return re.compile(rf"(?<![A-Za-z0-9_]){words}(?![A-Za-z0-9_])", re.IGNORECASE)


def _find(text: str, signals: list) -> Optional[str]:
    for s in signals:  # list order decides which signal is reported when several match
        if _pattern(s).search(text or ""):
            return s
    return None


def warning_signals() -> list:
    return WARNING_SIGNALS + [a[0] for a in ADDITIONS if a[1] == "warning"]


def network_signals() -> list:
    return NETWORK_SIGNALS + [a[0] for a in ADDITIONS if a[1] == "network"]


def find_warning_signal(text: str) -> Optional[str]:
    return _find(text, warning_signals())


def find_network_signal(text: str) -> Optional[str]:
    return _find(text, network_signals())
