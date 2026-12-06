"""Field survey for CAPTURE.md (JS4 Phase 0e). Stdlib only, offline, reads committed files.

Usage (from the js4-plan-evidence-memory folder):
    python3 evidence/manual-capture/20261206T174236Z/field_survey.py

Prints, for the captured per-posting and list bodies and for the day-1 run, which fields hold
location, remote status, pay and work-authorization text, and how often a naive regex matches.
The regexes are deliberately naive: the point is to record how noisy keyword matching is.
"""
import html
import json
import re
from pathlib import Path

CAP = Path("evidence/manual-capture/20261206T174236Z")
DAY1 = Path("runs/20261125T200226Z/raw")
PAY = re.compile(r"\$\s?[0-9][0-9,]{2,}")
AUTH = re.compile(r"(?i)visa|sponsor\w*|authori[sz]ed to work|work authori[sz]\w*")


def text(s):
    return re.sub(r"<[^>]+>", " ", html.unescape(s or ""))


def snippet(t, m, before=70, after=50):
    return repr(t[max(0, m.start() - before):m.end() + after])


def load(p):
    return json.loads(p.read_bytes())


print("== per-posting captures")
for name in sorted(p.stem for p in CAP.glob("*.body")):
    if name.startswith("05-"):
        continue
    body = load(CAP / f"{name}.body")
    if "error" in body:
        print(f"{name}: error body {json.dumps(body)}")
        continue
    if "categories" in body:  # Lever
        print(f"{name}: categories.location={body['categories'].get('location')!r} "
              f"categories.allLocations={body['categories'].get('allLocations')!r} "
              f"workplaceType={body.get('workplaceType')!r} country={body.get('country')!r}")
        for field in ("descriptionPlain", "descriptionBodyPlain", "openingPlain", "additionalPlain"):
            t = body.get(field) or ""
            for rx, label in ((PAY, "pay"), (AUTH, "auth")):
                m = rx.search(t)
                if m:
                    print(f"   {label} regex in {field}: {snippet(t, m)}")
        for i, lst in enumerate(body.get("lists") or []):
            t = text(lst.get("content"))
            for rx, label in ((PAY, "pay"), (AUTH, "auth")):
                m = rx.search(t)
                if m:
                    print(f"   {label} regex in lists[{i}].content: {snippet(t, m)}")
    else:  # Greenhouse
        t = text(body.get("content"))
        print(f"{name}: location.name={body['location'].get('name')!r} "
              f"offices[].name={[o.get('name') for o in body.get('offices') or []]!r} "
              f"metadata={body.get('metadata')!r} pay regex in content={bool(PAY.search(t))} "
              f"auth regex in content={bool(AUTH.search(t))}")

print("== Ashby list with includeCompensation=true (05-ashby-linear-list-comp)")
jobs = load(CAP / "05-ashby-linear-list-comp.body")["jobs"]
day1_keys = set(load(DAY1 / "ashby_linear_attempt1.body")["jobs"][0])
print(f"jobs={len(jobs)}; keys present only with includeCompensation: {sorted(set(jobs[0]) - day1_keys)}")
print(f"compensation keys: {sorted(jobs[0]['compensation'])}")
summ = [j for j in jobs if j["compensation"]["compensationTierSummary"]]
print(f"compensation.compensationTierSummary non-null: {len(summ)} of {len(jobs)}; "
      f"shouldDisplayCompensationOnJobPostings true: {sum(1 for j in jobs if j['shouldDisplayCompensationOnJobPostings'])}")
if summ:
    j = summ[0]
    print(f"   e.g. {j['id']} compensationTierSummary={j['compensation']['compensationTierSummary']!r} "
          f"summaryComponents[Salary]={[c for c in j['compensation']['summaryComponents'] if c['compensationType'] == 'Salary']}")
print(f"isRemote true: {sum(1 for j in jobs if j['isRemote'] is True)}; workplaceType values: "
      f"{sorted({str(j['workplaceType']) for j in jobs})}; isRemote true and workplaceType 'Hybrid': "
      f"{sum(1 for j in jobs if j['isRemote'] is True and j['workplaceType'] == 'Hybrid')}")
hits = [(j["id"], m, j["descriptionPlain"]) for j in jobs for m in AUTH.finditer(j["descriptionPlain"] or "")]
print(f"auth regex matches in descriptionPlain: {len(hits)} in {len({h[0] for h in hits})} jobs")
for jid, m, t in hits:
    print(f"   {jid}: {snippet(t, m)}")

print("== day-1 run (runs/20261125T200226Z), naive regex counts")
gh = load(DAY1 / "greenhouse_stripe_attempt1.body")["jobs"]
pay = [j for j in gh if PAY.search(text(j["content"]))]
auth = [j for j in gh if AUTH.search(text(j["content"]))]
print(f"greenhouse stripe: jobs={len(gh)}; pay regex in content: {len(pay)}; auth regex in content: {len(auth)}; "
      f"metadata non-null: {sum(1 for j in gh if j.get('metadata'))}")
for j in pay[:1]:
    t = text(j["content"])
    print(f"   pay e.g. {j['id']}: {snippet(t, PAY.search(t), 120)}")
for j in auth[:3]:
    t = text(j["content"])
    print(f"   auth e.g. {j['id']}: {snippet(t, AUTH.search(t))}")
lv = load(DAY1 / "lever_palantir_attempt1.body")
print(f"lever palantir: postings={len(lv)}; salaryRange key present: {sum(1 for p in lv if 'salaryRange' in p)}; "
      f"workplaceType values: {sorted({str(p.get('workplaceType')) for p in lv})}")
