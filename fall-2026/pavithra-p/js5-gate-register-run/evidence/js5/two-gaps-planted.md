# Two gaps, shown with PLANTED inputs in memory

Run by Claude Code on 2026-12-13 at about 23:57 UTC, after a ChatGPT grading pass of the finished folder reported both. PLANTED, offline, in memory: no file in approvals/, proposals/ or out/ was written or changed, and no network was used. approvals/decisions.jsonl had 6 lines before and after.

## What was run, from this folder

```python
import copy, json, sys
from pathlib import Path
sys.path.insert(0, ".")
from agent5 import gate, paths
from independent.recheck_live import Checker

# 1. An edited decision line (PLANTED, in memory only; nothing is written)
d = [json.loads(l) for l in open("approvals/decisions.jsonl") if "d-e13bd4fbe3bf-" in l][0]
data = (Path("proposals") / f"{d['fingerprint']}.json").read_bytes()
appr = gate.load_approvers(Path("config/approvers.json"))
now = paths.parse_iso(d["at"])
args = (now, appr, gate.revoked_ids("."), gate.used(d["decision_id"], "."))
print("as recorded:", gate.check(data, d, *args)[0])
f = copy.deepcopy(d)
f["items"]["greenhouse:figma:5552530004"] = "approve"
out = gate.check(data, f, *args)
print("one choice edited to approve:", out[0], out[2])

# 2. A country change with the same city (PLANTED, no network)
c = Checker([])
print("ashby, approved 'New York, NY (US)', board now 'New York, NY' with country Canada:",
      c.compare("ashby", {"title": "X", "location": "New York, NY",
                          "address": {"postalAddress": {"addressCountry": "Canada"}}},
                {"title": "X", "location": "New York, NY (US)"}))
print("greenhouse, approved 'New York, NY, US', board now 'New York, NY, CA':",
      c.compare("greenhouse", {"title": "X", "location": {"name": "New York, NY, CA"}},
                {"title": "X", "location": "New York, NY, US"}))
```

## Output

```text
as recorded: REFUSED
one choice edited to approve: APPROVED ['greenhouse:figma:5552530004']
ashby, approved 'New York, NY (US)', board now 'New York, NY' with country Canada: []
greenhouse, approved 'New York, NY, US', board now 'New York, NY, CA': ["location now 'New York, NY, CA', approved 'New York, NY, US'"]
```

## What it shows

1. The predicate checks what a decision line says, not who wrote it. The real L2 batch 2 decision refuses all three postings. The same line with one choice changed to "approve" passes the predicate for that posting. Anything that can write to approvals/decisions.jsonl could do this. This is the gap already named in APPROVAL.md section 14 ("It does not authenticate me") and SIGNOFF.md, Not checked 1; this file shows it with a real record. Nothing in this folder can show that no recorded line was edited.
2. On Ashby and Lever, the independent check compares the city parts of the location and drops the country tag, and it does not read the board's country field. A change from US to Canada with the same city names gives no difference, so it would not block a release. On Greenhouse the whole location text is compared, so the same change is caught. Pay and requirements are not compared on any board.

## Run again after the fixes (PLAN.md A8), 2026-12-14 00:34 UTC

The same script, after the code changes of PLAN.md A8:

```text
as recorded: REFUSED
one choice edited to approve: APPROVED ['greenhouse:figma:5552530004']
ashby, approved 'New York, NY (US)', board now 'New York, NY' with country Canada: ['country now CA, approved US']
greenhouse, approved 'New York, NY, US', board now 'New York, NY, CA': ["location now 'New York, NY, CA', approved 'New York, NY, US'"]
```

The country change is now caught on Ashby (and on Lever, test_a8_a_country_change_with_the_same_cities_is_changed). The edited decision line still passes: that gap is not fixed, and it is listed in APPROVAL.md section 14 and SIGNOFF.md under Not checked. L1 and L2 ran the earlier code (evidence/js5/l2-code/).
