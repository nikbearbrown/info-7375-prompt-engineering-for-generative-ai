"""The JS4 claim checks (docs/js4/EVIDENCE_MATRIX.md), standard library only.

Nothing here imports the code that produced a claim (the filter, the claim labeller,
the provider parsers, the summary prompt). Each check looks the claim up against the
source bytes or a structured source field with its own small reader, so a bug or a
misreading in the generator does not repeat itself here. ``tests/js4/test_checks.py``
enforces the import rule.

Every check returns ``(result, detail)`` with result ``pass``, ``fail`` or
``cannot_check``.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Any

PASS, FAIL, CANNOT = "pass", "fail", "cannot_check"
Result = tuple[str, str]

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")
_INT = re.compile(r"(?<![\w.])\d[\d,]*(?![\w])")


def plain(text: str) -> str:
    """Source text as a reader sees it.

    Entities decoded (twice: Greenhouse escapes its HTML), tags dropped, whitespace
    collapsed, case folded.
    """
    once = html.unescape(html.unescape(text or ""))
    return _WS.sub(" ", _TAG.sub(" ", once)).strip().casefold()


def k4_quote_in_source(quote: str | None, source_fields: Iterable[str]) -> Result:
    """K4: every quoted fragment occurs in the posting's own saved text.

    Catches a quote that was invented, altered, or taken from another posting. Does not
    catch a true quote read the wrong way (that stays a human check).
    """
    if not quote:
        return CANNOT, "no quote to check"
    haystack = " \n ".join(plain(f) for f in source_fields)
    for part in quote.split(" | "):
        frag = plain(part.strip().strip("…").strip())
        if frag and frag not in haystack:
            return FAIL, f"not in source: {frag[:80]!r}"
    return PASS, "every fragment found in the saved source text"


def _when(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def k2_new_vs_employer_date(
    employer_published: object, previous_look: object
) -> Result:
    """K2: a posting we call new should not be older than our previous complete look.

    Catches memory loss or a gap (a reset state, a board added late, a failed earlier
    fetch): the posting is new to us but the employer published it before we last
    looked.
    """
    pub, prev = _when(employer_published), _when(previous_look)
    if pub is None:
        return CANNOT, "no employer publish date in the source"
    if prev is None:
        return CANNOT, "no previous complete look at this board"
    if pub <= prev:
        return (
            FAIL,
            f"employer published {pub.date()} before our previous look {prev.date()}",
        )
    return (
        PASS,
        f"employer published {pub.date()}, after our previous look {prev.date()}",
    )


def k3_remote(claimed_remote: bool, raw_job: Mapping[str, Any]) -> Result:
    """K3: the remote claim (read from the location string) against Ashby's own fields.

    The fields are ``isRemote``/``workplaceType``. Greenhouse has no such field.
    """
    flag, place = raw_job.get("isRemote"), raw_job.get("workplaceType")
    if not isinstance(flag, bool) and not isinstance(place, str):
        return CANNOT, "no structured remote field"
    structured = flag is True or place == "Remote"
    detail = f"isRemote={flag!r}, workplaceType={place!r}"
    return (PASS if structured == claimed_remote else FAIL), detail


def _salary_ranges(node: object) -> list[tuple[float, float, str]]:
    """Every (min, max, currency) pay range in a structured compensation field."""
    out: list[tuple[float, float, str]] = []
    if isinstance(node, dict):
        lo, hi = (
            node.get("minValue", node.get("min_cents")),
            node.get("maxValue", node.get("max_cents")),
        )
        kind = str(node.get("compensationType", "Salary"))
        if (
            isinstance(lo, (int, float))
            and isinstance(hi, (int, float))
            and kind == "Salary"
        ):
            div = 100 if "min_cents" in node else 1
            cur = str(node.get("currencyCode", node.get("currency_type", "")))
            out.append((lo / div, hi / div, cur))
        for v in node.values():
            out.extend(_salary_ranges(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(_salary_ranges(v))
    return out


def k5_pay(claimed: tuple[float, float] | None, raw_job: Mapping[str, Any]) -> Result:
    """K5: the pay range read from the text against the employer's structured pay field.

    The field is Ashby ``compensation`` or Greenhouse ``pay_input_ranges``.
    """
    ranges = _salary_ranges(raw_job.get("compensation")) + _salary_ranges(
        raw_job.get("pay_input_ranges")
    )
    if not ranges:
        return CANNOT, "no structured pay field"
    if claimed is None:
        return FAIL, f"text gave no range but the employer lists {ranges[0][:2]}"
    for lo, hi, cur in ranges:
        if abs(lo - claimed[0]) < 1 and abs(hi - claimed[1]) < 1:
            return PASS, f"matches structured {lo:,.0f}-{hi:,.0f} {cur}".strip()
    return FAIL, f"claimed {claimed[0]:,.0f}-{claimed[1]:,.0f}; structured {ranges[:3]}"


def numbers_in(text: str) -> list[int]:
    """Every integer written in ``text`` (thousands commas allowed)."""
    return [
        int(n.replace(",", ""))
        for n in _INT.findall(text or "")
        if n.replace(",", "").isdigit()
    ]


def k6_summary(summary: Mapping[str, Any], trace: Mapping[str, int]) -> list[Result]:
    """K6: every claim in the model's summary against the trace's recomputed numbers.

    A claim's ``value`` must equal the trace metric it names; every number written in a
    claim's text must equal that value; every number in the headline must equal some
    trace metric. Catches a miscounted or invented number ("42 in the trace, 99 in the
    claim"), which a model re-reading its own summary would not.
    """
    results: list[Result] = []
    for c in summary.get("claims", []):
        metric, value = c.get("metric"), c.get("value")
        if metric not in trace:
            results.append((FAIL, f"unknown metric {metric!r}"))
            continue
        bad = [n for n in numbers_in(str(c.get("text", ""))) if n != trace[metric]]
        if value != trace[metric] or bad:
            results.append(
                (
                    FAIL,
                    f"{metric}: claim {value!r} / text {bad or value!r}, "
                    f"trace {trace[metric]}",
                )
            )
        else:
            results.append((PASS, f"{metric}: {value} = trace"))
    allowed = set(trace.values())
    stray = [
        n for n in numbers_in(str(summary.get("headline", ""))) if n not in allowed
    ]
    results.append(
        (FAIL, f"headline numbers not in trace: {stray}")
        if stray
        else (PASS, "every headline number is a trace value")
    )
    return results
