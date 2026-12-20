"""Read the first stated price out of free text. Returns None when nothing is stated: never a guess."""
import re

SYMBOLS = {"$": "USD", "US$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "₹": "INR", "C$": "CAD", "A$": "AUD"}
CODES = {"usd", "eur", "gbp", "jpy", "inr", "cad", "aud", "chf", "mxn", "cny", "krw", "thb", "sgd", "nzd"}
FREE = re.compile(r"^\s*(free|no charge|no admission|free admission|free entry)\b", re.I)
SYM = re.compile(r"(US\$|C\$|A\$|\$|€|£|¥|₹)\s?(\d[\d,]*(?:\.\d+)?)")
CODE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?([A-Za-z]{3})\b|\b([A-Za-z]{3})\s?(\d[\d,]*(?:\.\d+)?)")
YEN = re.compile(r"(\d[\d,]*)\s?(?:yen|円)", re.I)


CONDITIONAL_FREE = re.compile(r"\bfree\b[^.;]{0,60}\b(except|unless|outside|but)\b", re.I)
PER_ITEM = re.compile(r"^\s*(?:/|per|a|each)\s*(dish|plate|item|piece|skewer|drink|beer|glass|cup|bowl)\b|^\s*each\b", re.I)


def parse_price(text, default_currency=None):
    r = _parse_price(text, default_currency)
    if r and r["amount"] > 0 and CONDITIONAL_FREE.search(text or ""):
        return None  # "free, except during cherry blossom season ... ¥500": which applies depends on the date
    if r and r.get("_end") is not None and PER_ITEM.search(text[r["_end"]:r["_end"] + 20]):
        return None  # a per-dish/per-item price is not the price of the visit; not guessed
    if r:
        r.pop("_end", None)
    return r


def _parse_price(text, default_currency=None):
    """-> {"amount": float, "currency": "USD", "basis": "..."} or None."""
    if not text or not text.strip():
        return None
    if FREE.search(text) and (re.search(r"\d", text) or re.search(r"\b(for|except|unless|before|after|with|on|if)\b", text, re.I)):
        return None
    if FREE.search(text):
        return {"amount": 0.0, "currency": default_currency or "USD", "basis": "listed as free"}
    m = SYM.search(text)
    if m:
        if m.group(1) == "$" and default_currency and default_currency.upper() != "USD":
            return None
        return {"amount": float(m.group(2).replace(",", "")), "currency": SYMBOLS[m.group(1)],
                "basis": f"first price in listing text: {m.group(0)}", "_end": m.end()}
    m = YEN.search(text)
    if m:
        return {"amount": float(m.group(1).replace(",", "")), "currency": "JPY", "basis": f"first price in listing text: {m.group(0)}", "_end": m.end()}
    for m in CODE.finditer(text):
        num, code = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        if code and code.lower() in CODES:
            return {"amount": float(num.replace(",", "")), "currency": code.upper(), "basis": f"first price in listing text: {m.group(0)}", "_end": m.end()}
    m = re.fullmatch(r"\s*(\d[\d,]*(?:\.\d+)?)\+?\s*", text)
    if m and default_currency:
        return {"amount": float(m.group(1).replace(",", "")), "currency": default_currency,
                "basis": f"bare number in listing, read as {default_currency}"}
    return None
