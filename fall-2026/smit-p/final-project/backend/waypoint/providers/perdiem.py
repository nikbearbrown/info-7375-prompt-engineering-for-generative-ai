"""US federal (GSA) per diem rates: a public lodging + meals ceiling for a US city. Used only as a
labeled ESTIMATE when the guide has no priced lodging. DEMO_KEY unless GSA_API_KEY is set."""
import os
import urllib.parse

from ..net import ToolError, fetch_json


def us_rates(city: str, state_code: str, year: int, month: int):
    key = os.environ.get("GSA_API_KEY") or "DEMO_KEY"  # an empty line in .env must not mean "no key"
    f = fetch_json(f"https://api.gsa.gov/travel/perdiem/v2/rates/city/{urllib.parse.quote(city, safe='')}/state/{state_code}/year/{year}",
                   {"api_key": key}, ttl_hours=24 * 30, redact=("api_key",))
    rates = (f.data.get("rates") or [{}])[0].get("rate") or []
    if not rates:
        raise ToolError("not_found", f"no GSA rate for {city}, {state_code}", "GSA per diem")
    r = rates[0]
    lodging = next((m["value"] for m in r["months"]["month"] if m["number"] == month), None)
    return {"lodging_per_night": lodging, "meals_per_day": r.get("meals"), "area": r.get("city"),
            "year": year, "source": f"GSA per diem FY{year} (federal travel ceiling, used as an estimate)",
            "url": f.url, "retrieved_on": f.retrieved_on}
