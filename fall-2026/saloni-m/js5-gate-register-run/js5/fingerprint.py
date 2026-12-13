"""APPROVAL.md section 3: the fingerprint an approval is bound to (new in JS5).

fingerprint(proposal) = sha256 of the canonical JSON of {scope, items, expires_utc, eval_ref}, items
sorted by uid and reduced to the fields that say WHAT is being approved. How an item was found
(score, liveness time) is not in it.
"""
from js5.common import canonical, sha256_bytes

ITEM_FIELDS = ("uid", "title", "location", "url", "text_sha256")


def material(proposal):
    items = sorted(({k: it.get(k) for k in ITEM_FIELDS} for it in proposal["items"]), key=lambda i: i["uid"])
    return {"scope": proposal["scope"], "items": items, "expires_utc": proposal["expires_utc"],
            "eval_ref": proposal.get("eval_ref")}


def fingerprint(proposal):
    return sha256_bytes(canonical(material(proposal)))
