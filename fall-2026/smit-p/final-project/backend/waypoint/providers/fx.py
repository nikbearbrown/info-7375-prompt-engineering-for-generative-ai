"""Currency conversion with European Central Bank reference rates via Frankfurter. Keyless."""
from ..net import fetch_json


def rate(frm: str, to: str = "USD"):
    if frm == to:
        return {"rate": 1.0, "date": None, "source": None}
    f = fetch_json("https://api.frankfurter.dev/v1/latest", {"base": frm, "symbols": to}, ttl_hours=24)
    return {"rate": f.data["rates"][to], "date": f.data["date"],
            "source": "ECB reference rate via Frankfurter", "url": f.url, "retrieved_on": f.retrieved_on}
