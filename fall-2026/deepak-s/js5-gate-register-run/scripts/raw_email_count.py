"""JS5: count email-shaped strings in the day-3 raw board bodies, the day-3 dataset and the committed
fresh-lookup bodies. Prints domains and local parts of role mailboxes only as counts, never a full address.
Run: .venv/bin/python -B scripts/raw_email_count.py > evidence/phase4/raw_email_count_day3.txt
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import collections
import glob
import sys

sys.path.insert(0, ".")
from jobwatch.persona import _EMAIL  # noqa: E402

files = (sorted(glob.glob("runs/20261213T205808Z/raw/*.body")) + sorted(glob.glob("data/postings-20261213T205808Z.jsonl"))
         + sorted(glob.glob("proposals/**/lookup-bodies/*.body", recursive=True))
         + sorted(glob.glob("evaluation/**/lookup-bodies/*.body", recursive=True)))
print("# Email-shaped strings in the day-3 raw board bodies, the day-3 dataset and the committed fresh-lookup bodies "
      "(domains only; no full address is printed)")
total = collections.Counter()
for f in files:
    found = [m.group(0) for m in _EMAIL.finditer(open(f, encoding="utf-8", errors="replace").read())]
    total.update((x.split("@")[0].lower(), x.split("@")[-1].lower()) for x in found)
    if found:
        print(f"{f}: {len(found)} matches; domains: {dict(collections.Counter(x.split('@')[-1].lower() for x in found))}")
print(f"files scanned: {len(files)}; files with no match are not listed")
print(f"Distinct addresses across all of the above: {len(total)}.")
for (local, dom), c in sorted(total.items()):
    print(f'local part "{local}" at {dom} ({c} occurrences)')
print("Regex: jobwatch.persona._EMAIL. Not checked by this count: personal names (without an email) inside posting text.")
