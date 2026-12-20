"""The dated price table and the calculator (plan.md, S4 and S5).

Days are counted from meter read to meter read: days = end - start (the start day counts,
the end day does not). Usage is spread evenly over the days. The calculator works in price
segments; the bill generator's answer keys use a day-by-day loop instead, so the two methods
check each other (design rule 2).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from . import ROOT

TABLE = ROOT / "data" / "rate_table.csv"
CENT = Decimal("0.01")

ZONES = {  # words that identify each zone on a bill -> zone id. Checked in this order: most specific first,
    # because "Western Massachusetts Electric" (Eversource West) contains "Massachusetts Electric" (National Grid).
    "eversource_west": ("western massachusetts electric", "wmeco"),
    "eversource_east": ("nstar",),
    "unitil": ("unitil", "fitchburg gas"),
    "national_grid": ("national grid", "massachusetts electric"),
}


def cents(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Row:
    zone: str
    first_day: date
    last_day: date
    price: Decimal
    source: str


def load(path: Path = TABLE) -> list[Row]:
    with open(path, newline="") as f:
        return [Row(r["zone"], date.fromisoformat(r["first_day"]), date.fromisoformat(r["last_day"]),
                    Decimal(r["price_per_kwh"]), r["source"]) for r in csv.DictReader(f)]


def zone_of(utility_text: str) -> str | None:
    """Which zone a utility name belongs to. Eversource needs its company name (East/West)."""
    t = utility_text.lower()
    for zone, words in ZONES.items():
        if any(w in t for w in words):
            return zone
    return None


class NoPrice(Exception):
    """Some billing days have no price row: the answer is "can't verify", naming the dates."""

    def __init__(self, days: list[date]):
        self.days = days
        super().__init__(f"no basic service price for {days[0]}..{days[-1]} ({len(days)} days)")


def covering_rows(rows: list[Row], zone: str, start: date, end: date) -> list[Row]:
    """The rows that price every day in [start, end). Raises NoPrice for uncovered days."""
    mine = [r for r in rows if r.zone == zone]
    from datetime import timedelta
    missing, d = [], start
    while d < end:
        if not any(r.first_day <= d <= r.last_day for r in mine):
            missing.append(d)
        d += timedelta(days=1)
    if missing:
        raise NoPrice(missing)
    return [r for r in mine if r.first_day < end and r.last_day >= start]


def basic_cost(rows: list[Row], zone: str, start: date, end: date, kwh: Decimal) -> tuple[Decimal, list[dict]]:
    """What the same kWh would have cost on basic service, split at price changes."""
    if end <= start:
        raise ValueError("billing end must be after start")
    days = (end - start).days
    weighted, lines = Decimal(0), []   # sum of (days in segment x price): exact in Decimal
    from datetime import timedelta
    for r in covering_rows(rows, zone, start, end):
        seg_start = max(start, r.first_day)
        seg_end = min(end, r.last_day + timedelta(days=1))
        n = (seg_end - seg_start).days
        weighted += n * r.price
        lines.append({"from": seg_start.isoformat(), "to_exclusive": seg_end.isoformat(), "days": n,
                      "price": str(r.price), "source": r.source})
    # one division, at the end, then one rounding to cents (half-up)
    from fractions import Fraction
    exact = Fraction(str(kwh)) * Fraction(str(weighted)) / days
    return (Decimal((exact * 100 + Fraction(1, 2)).__floor__()) / 100).quantize(CENT), lines
