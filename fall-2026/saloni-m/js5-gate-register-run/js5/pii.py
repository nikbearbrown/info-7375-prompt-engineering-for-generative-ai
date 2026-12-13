"""REGISTER.md 'Never: store another person's data'. Every string the agent writes into a proposal,
a decision log or the tracker passes through scrub(): e-mail addresses and phone numbers that appear
in posting text (recruiters, hiring managers) are replaced. Posting body text itself is never written
into a proposal; only its sha256 (new in JS5)."""
import re

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")


def scrub(s):
    if not isinstance(s, str):
        return s
    return PHONE.sub("[phone removed]", EMAIL.sub("[email removed]", s))


def scrub_obj(o):
    if isinstance(o, dict):
        return {k: scrub_obj(v) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub_obj(v) for v in o]
    return scrub(o)
