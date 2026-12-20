"""S6-S8: word the answer, verify every number against the calculator, fall back to a template,
and the switch-back steps (verified sources only; packet/brief.md).
"""
from __future__ import annotations

import re
from decimal import Decimal

UTILITY_PHONE = {"national_grid": "1-800-322-3223"}  # verified (nationalgridus.com); others: the number on the bill


def money(x: Decimal) -> str:
    return f"${abs(x):,.2f}"


def allowed_numbers(claims: dict) -> dict:
    return {
        "dollars": {money(Decimal(claims[k])) for k in ("supplier_cost", "basic_cost", "difference")},
        "kwh": {str(claims["kwh"]).rstrip("0").rstrip(".") if "." in str(claims["kwh"]) else str(claims["kwh"])},
        "days": {str(claims["days"])},
    }


def verify_numbers(text: str, claims: dict) -> list[str]:
    """Every dollar amount, kWh figure and day count in the text must come from the calculator."""
    ok = allowed_numbers(claims)
    bad = []
    for m in re.finditer(r"\$\s?\d[\d,]*(?:\.\d+)?", text):
        tok = m.group(0).replace(" ", "")
        if "." not in tok:
            tok += ".00"
        tok = f"${Decimal(tok[1:].replace(',', '')):,.2f}"
        if tok not in ok["dollars"]:
            bad.append(m.group(0))
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*kWh", text):
        if m.group(1).replace(",", "") not in ok["kwh"]:
            bad.append(m.group(0))
    for m in re.finditer(r"(\d+)\s*days?\b", text):
        if m.group(1) not in ok["days"]:
            bad.append(m.group(0))
    for m in re.finditer(r"\d+(?:\.\d+)?\s*%", text):
        bad.append(m.group(0))
    return bad


def template(claims: dict) -> str:
    diff = Decimal(claims["difference"])
    word = "more" if diff > 0 else "less" if diff < 0 else "the same as"
    tail = f"You paid {money(diff)} {word} than basic service." if diff else "You paid the same as basic service."
    return (f"On this bill ({claims['start']} to {claims['end']}, {claims['kwh']} kWh), your supplier charged "
            f"{money(Decimal(claims['supplier_cost']))}. Basic service from your utility would have cost "
            f"{money(Decimal(claims['basic_cost']))} for the same electricity and dates. {tail}")


def switch_back(zone: str, supplier: str, supplier_phone: str) -> list[str]:
    util_phone = UTILITY_PHONE.get(zone)
    reach = f"call your utility at {util_phone}" if util_phone else "call your utility at the customer-service number on your bill"
    return [
        f"Call your supplier{f' ({supplier}' + (f', {supplier_phone}' if supplier_phone else '') + ')' if supplier else ''} "
        "and ask to cancel and return to basic service.",
        "Ask about a cancellation fee. It is listed in your contract summary.",
        f"If you can't reach the supplier, {reach} and ask to return to basic service.",
        "The switch starts at your next meter reading if you ask at least 2 business days before it.",
        "If you were switched without saying yes, you can file a complaint with the Massachusetts "
        "Department of Public Utilities (DPU).",
    ]
