"""S3: the six checks, and C1: Hemanth's fixed rules (plan.md).

The checks are code; the rules decide the next step. The model never decides what happens next.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from . import rates
from .reader import normalize

COVER_FROM, COVER_TO = date(2026, 2, 1), date(2027, 1, 31)
DATE_FORMATS = ("%b %d, %Y", "%B %d, %Y", "%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%b %d %Y")
DATE_FIELDS = ("billing_start", "billing_end")
# Practice run, Dec 19: on photos, tesseract often puts a space after a "1" inside a date ("12/1 4/2026").
SPLIT_DIGITS = re.compile(r"(?<=\d)\s+(?=\d)")
# A name this close to one of the four Massachusetts utility lines is a bad read, not another state (P140:
# "Matora Grd (Messactunets Sucre Company)" scores 0.71; real out-of-state utilities tested score 0.56 or less).
GARBLED_AT = 0.65
MA_UTILITY_LINES = ("national grid (massachusetts electric company)", "eversource (nstar electric company)",
                    "eversource (western massachusetts electric company)",
                    "unitil (fitchburg gas and electric light company)")
CANT_READ_UTILITY = "can't read the utility, please check it"   # Hemanth's words, Dec 19


@dataclass
class Parsed:
    zone: str | None = None
    start: date | None = None
    end: date | None = None
    kwh: Decimal | None = None
    price: Decimal | None = None      # dollars per kWh
    charge: Decimal | None = None     # dollars
    on_basic: bool = False
    problems: dict = field(default_factory=dict)


def join_digits(s: str) -> str:
    """Only for dates: '12/1 4/2026' -> '12/14/2026'."""
    return SPLIT_DIGITS.sub("", s)


def looks_like_ma_utility(name: str) -> bool:
    n = name.lower().strip()
    return any(difflib.SequenceMatcher(None, n, line).ratio() >= GARBLED_AT for line in MA_UTILITY_LINES)


def parse_date(s: str) -> date | None:
    s = s.strip().rstrip(".")
    for text in dict.fromkeys((s, join_digits(s))):   # as printed first, so "Jul 17 2026" still reads
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                pass
    return None


def parse_money(s: str) -> Decimal | None:
    m = re.search(r"-?\d[\d,]*\.?\d*", s.replace("$", ""))
    if not m:
        return None
    try:
        return Decimal(m.group(0).replace(",", ""))
    except InvalidOperation:
        return None


def parse_price(s: str) -> Decimal | None:
    """Dollars per kWh. '21.000 cents/kWh' or '21.0¢' -> 0.21; '$0.21000' -> 0.21."""
    v = parse_money(s)
    if v is None:
        return None
    if "cent" in s.lower() or "¢" in s or v > 1:
        v = v / 100
    return v


def is_blank(fields: dict, name: str) -> bool:
    return not fields.get(name, {}).get("value", "").strip()


def run_checks(fields: dict, ocr_text: str) -> tuple[Parsed, list[str]]:
    """Returns the parsed values and the failed checks, in the order the rules use them."""
    p = Parsed()
    failed: list[str] = []
    util = fields.get("utility", {}).get("value", "")
    if not util.strip():                                                 # check 5: "the field is missing"
        p.problems["missing"] = ["utility"]
        failed.append("5_required_field_missing")
        return p, failed
    p.zone = rates.zone_of(util)
    if p.zone is None:                                                   # check 4
        if looks_like_ma_utility(util):
            p.problems["utility"] = CANT_READ_UTILITY
            failed.append("4_utility_unreadable")
        else:
            failed.append("4_utility_not_massachusetts")
        return p, failed
    said_basic = fields.get("on_basic_service", {}).get("value", "").strip().lower() == "yes"
    # review #3 (Dec 20): "yes" on a bill that names a supplier is a conflict for the person, not "already on basic".
    # Keyed on the name only: on basic bills the model often puts the utility's basic price in supplier_price.
    conflict = said_basic and not is_blank(fields, "supplier_name")
    p.on_basic = (said_basic and not conflict) or (
        is_blank(fields, "supplier_name") and is_blank(fields, "supplier_price"))
    required = ["billing_start", "billing_end", "kwh", "supply_charge"] + ([] if p.on_basic else ["supplier_price"])
    missing = [f for f in required if is_blank(fields, f)]
    if missing:                                                          # check 5
        p.problems["missing"] = missing
        failed.append("5_required_field_missing")
        return p, failed
    if p.on_basic:                                                       # check 6
        failed.append("6_no_supplier")
        return p, failed
    if conflict:                                                         # check 6, the conflict (review #3)
        p.problems["basic_service"] = "the model said basic service, but the bill names a supplier"
        failed.append("6_basic_service_conflict")

    text = normalize(ocr_text)
    text_dates = join_digits(text)
    bad_quotes = []
    for name, f in fields.items():                                       # check 1
        v, q = f.get("value", "").strip(), f.get("quote", "").strip()
        if not v or name == "on_basic_service":   # a yes/no judgment, not printed text
            continue
        if name in DATE_FIELDS:   # a split date counts as the same date; other fields stay exact (C declined)
            v, q, hay = join_digits(normalize(v)), join_digits(normalize(q)), text_dates
        else:
            v, q, hay = normalize(v), normalize(q), text
        if not q or q not in hay or v not in q:
            bad_quotes.append(name)
    if bad_quotes:
        p.problems["quotes"] = bad_quotes
        failed.append("1_quote_not_in_text")

    p.start, p.end = parse_date(fields["billing_start"]["value"]), parse_date(fields["billing_end"]["value"])
    if p.start is None or p.end is None or p.end <= p.start or not 20 <= (p.end - p.start).days <= 40:
        p.problems["dates"] = "unreadable or impossible"
        failed.append("3_date_problem")
    elif p.start < COVER_FROM or p.end > COVER_TO + __import__("datetime").timedelta(days=1):
        p.problems["dates"] = "outside the price table"
        failed.append("3_date_problem")

    p.kwh = parse_money(fields["kwh"]["value"])
    p.price = parse_price(fields["supplier_price"]["value"])
    p.charge = parse_money(fields["supply_charge"]["value"])
    if None in (p.kwh, p.price, p.charge):                               # check 2
        p.problems["arithmetic"] = "a number could not be read"
        failed.append("2_kwh_times_price_not_charge")
    elif abs(p.kwh * p.price - p.charge) > Decimal("0.01"):
        p.problems["arithmetic"] = f"{p.kwh} kWh x ${p.price} = ${(p.kwh * p.price):.2f}, bill says ${p.charge}"
        failed.append("2_kwh_times_price_not_charge")
    return p, failed


def decide(failed: list[str], rereads_used: int, reread_cap: int = 1,
           quote_fields: list[str] | None = None) -> tuple[str, list[str]]:
    """C1, Hemanth's rules (Dec 17). Returns (action, fields_to_flag).

    quote_fields: the fields whose quote failed, so Gate 2 marks only those (CF1 finding, Dec 19).

    1 quote not in text -> "re-read once and if it repeats, flag it"
    2 kWh x price != charge -> "flag it for me"
    3 date problem -> "re-read once and flag it" (confirmed outside the table -> can't verify, at Gate 2)
    4 not Massachusetts -> "out of scope" (mover estimate cut on Dec 19)
    4 garbled Massachusetts name -> "fair rate say cant read the utility, please check it" (Dec 19)
    5 required field missing -> "tell the user the field is missing and cannot do it"
    6 no supplier -> "already on basic service"
    6 "yes, basic" but a supplier is named -> flag it at Gate 2 (review #3, Dec 20)
    """
    if not failed:
        return "gate2", []
    if "4_utility_not_massachusetts" in failed:
        return "out_of_scope", []
    if "4_utility_unreadable" in failed:
        return "cant_verify", []
    if "5_required_field_missing" in failed:
        return "cant_verify", []
    if "6_no_supplier" in failed:
        return "already_basic", []
    wants_reread = any(f in failed for f in ("1_quote_not_in_text", "3_date_problem"))
    if wants_reread and rereads_used < reread_cap:
        return "reread", []
    flags = []
    if "1_quote_not_in_text" in failed:
        flags += list(quote_fields) if quote_fields else ["quotes"]   # "quotes" = no field known: mark all
    if "2_kwh_times_price_not_charge" in failed:
        flags += ["kwh", "supplier_price", "supply_charge"]
    if "3_date_problem" in failed:
        flags += ["billing_start", "billing_end"]
    if "6_basic_service_conflict" in failed:   # review #3: no re-read of its own; the person decides at Gate 2
        flags += ["on_basic_service", "supplier_name", "supplier_price"]
    return "gate2", list(dict.fromkeys(flags))
