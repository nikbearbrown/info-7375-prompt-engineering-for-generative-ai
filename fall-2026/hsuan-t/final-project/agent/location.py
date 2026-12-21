"""Rule step 2 (LABELING_RULE, GATE §4): is a posting's board location in the US?

Why not the JS1-JS5 check (profile.locations words): boards write "New York, New York",
"NYC, Sea, SF" or "San Francisco, CA" with no "US" in them, and that check cut those US jobs.
Isaac's rule is about the country, so this module recognises US places by country words, state
names, ", XX" state codes and the US cities the watched boards use.

Known limit: a US city not in CITIES, written with no state or country, is read as not US. The
evaluation's failed cases show whether that happens on real postings.
"""

import re

from .words import has_phrase, words

# Isaac (JS1 rule step 2): no location written, or only "Remote" with no country, counts as a pass.
NO_LOCATION = ([], ["n", "a"], ["na"], ["remote"])
COUNTRY = ["us", "usa", "u s", "u s a", "united states", "united states of america"]  # not bare "america": "Latin America"
STATES = ["alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut", "delaware",
          "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa", "kansas", "kentucky",
          "louisiana", "maine", "maryland", "massachusetts", "michigan", "minnesota", "mississippi",
          "missouri", "montana", "nebraska", "nevada", "new hampshire", "new jersey", "new mexico",
          "new york", "north carolina", "north dakota", "ohio", "oklahoma", "oregon", "pennsylvania",
          "rhode island", "south carolina", "south dakota", "tennessee", "texas", "utah", "vermont",
          "virginia", "washington", "west virginia", "wisconsin", "wyoming", "district of columbia"]
CODES = {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS",
         "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY",
         "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
         "WI", "WY", "DC"}
CITIES = ["nyc", "sf", "sea", "boston", "seattle", "chicago", "austin", "denver", "atlanta",
          "los angeles", "san francisco", "south san francisco", "san jose", "san diego", "palo alto",
          "mountain view", "menlo park", "sunnyvale", "bellevue", "redmond", "miami", "dallas",
          "houston", "portland", "phoenix", "pittsburgh", "philadelphia", "washington dc", "ann arbor"]
# A two-letter state code only counts after a comma ("Austin, TX"), so "IN" in a sentence or
# "Bengaluru, India" is never read as Indiana.
_CODE = re.compile(r",\s*([A-Z]{2})\b")


def is_us_or_unknown(location: str) -> bool:
    w = words(location or "")
    if w in NO_LOCATION:
        return True
    if any(has_phrase(p, w) for p in COUNTRY + STATES + CITIES):
        return True
    return any(code in CODES for code in _CODE.findall(location))
