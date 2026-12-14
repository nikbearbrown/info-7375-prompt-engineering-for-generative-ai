"""WRONG VERSION 1 (on purpose): pay numbers matched by substring of the raw text, as review point 7b warned."""
from js4 import verify as v
def check_pay(claim, text, sentence_check=False):
    val, q = claim.get("value"), claim.get("quote")
    if not val: return v.R("not-stated", "wv1", "")
    want = [str(val.get(k)) for k in ("min", "max") if val.get(k) is not None]
    t = text.replace(",", "").replace("K", "000")
    return v.R("supported" if all(w in t for w in want) else "unsupported", "wv1", "")
