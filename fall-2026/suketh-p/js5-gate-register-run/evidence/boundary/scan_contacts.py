"""One-off: look for email addresses and phone numbers in every answer JS5 saved (R3 to R6).
It finds only those two patterns: a person named without an address or number is not found.
Claude Code wrote it on 2026-12-11. It has no tests. Run it from the JS5 folder."""
import gzip
import html
import re
from collections import Counter
from pathlib import Path

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)")
emails, phones, bodies = Counter(), Counter(), 0
for run in sorted(Path("runs").glob("2026-12-11-*")):
    for body in sorted(run.glob("raw/*.body.gz")):
        bodies += 1
        text = html.unescape(html.unescape(gzip.decompress(body.read_bytes()).decode("utf-8", "replace")))
        emails.update((found.lower(), run.name) for found in EMAIL.findall(text))
        phones.update((found, run.name) for found in PHONE.findall(text))
print("answers scanned:", bodies)
for (found, run), count in sorted(emails.items()):
    print(f"email {found} in {run}: {count} times")
for (found, run), count in sorted(phones.items()):
    print(f"phone {found} in {run}: {count} times")
print("email addresses:", len(emails), "| phone numbers:", len(phones))
