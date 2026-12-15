"""Signal lists and matching.

The lists are Lavanya R's (notes/2026-12-14-signals-and-cases-v1.md). The matching rule is
her decision 2 (notes/2026-12-15-cases-v2-and-decisions.md): case-insensitive, whole
signals only, so "Warning:" matches but "0 warnings" does not. Additions found in fixture
output are made only after she approves them; each addition is listed in ADDITIONS below.
"""
import re
from typing import Optional

WARNING_SIGNALS = ["WARNING", "npm WARN", "deprecated", "EBADENGINE"]
NETWORK_SIGNALS = ["ENOTFOUND", "EAI_AGAIN", "ETIMEDOUT", "ECONNREFUSED", "HTTP 503"]

# (signal, list, date approved, fixture output that showed the need)
ADDITIONS: list = []


def _pattern(signal: str) -> re.Pattern:
    words = r"\s+".join(re.escape(w) for w in signal.split())
    return re.compile(rf"(?<![A-Za-z0-9_]){words}(?![A-Za-z0-9_])", re.IGNORECASE)


def _find(text: str, signals: list) -> Optional[str]:
    for s in signals:  # list order decides which signal is reported when several match
        if _pattern(s).search(text or ""):
            return s
    return None


def find_warning_signal(text: str) -> Optional[str]:
    return _find(text, WARNING_SIGNALS)


def find_network_signal(text: str) -> Optional[str]:
    return _find(text, NETWORK_SIGNALS)
