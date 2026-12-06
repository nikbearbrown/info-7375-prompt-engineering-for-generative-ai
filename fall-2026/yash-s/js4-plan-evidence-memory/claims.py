"""S7: claims about postings, each with evidence that points into the raw response (PLAN.md v1.1 §4).

A field claim's evidence is {raw_file, raw_sha256, items}. Each item is
  {json_path, start, end, excerpt}
where, for a string value at json_path, excerpt == value[start:end] (decoded JSON string,
character offsets). For a non-string value (a boolean, for example), start and end are
None and excerpt == json.dumps(value). Every json_path starts with jobs[i], and
jobs[i].id must equal the claim's posting id (review CE3).

A pay range in Greenhouse content is split by HTML markup, so a pay claim cites separate
spans: the low amount, the high amount, and the currency code when there is one. This
refinement is recorded in review/IMPLEMENTATION-NOTES.md.
Posting text is data: nothing here interprets it.

Amended 2026-12-05 after Day 1 (PLAN.md section 10, entry A): the Day 1 audit
(checks/absence-claims-day1.*) found 14 pay claims and 4 remote claims wrongly "not stated".
  - pay: any explicitly stated currency, kept exactly as written (no conversion). "$" alone
    is not taken to mean USD (Anthropic writes CAD ranges with "$"), so the code is cited too.
  - OpenAI remote: the location and secondary-location fields are read as well. Text that
    only mentions "remote" gives "unclear", never "remote".
  - export control: its own claim type, made only for ELIGIBILITY wording (for example "to comply
    with U.S. export control laws ..., candidates ... may need to meet ..."). It is never counted
    as visa or work-authorization wording; when it is the only such wording, the sponsorship
    claim is "unclear".
Statuses: "stated", "not stated", "unclear" (the evidence is ambiguous), "company text".
"""
import json
import re

SPONSOR_RE = re.compile(r"visa sponsorship|sponsor(?:ing)? (?:a |your |work )?visas?|immigration sponsorship"
                        r"|work authori[sz]ation|employment authori[sz]ation|authori[sz]ed to work", re.I)
# Eligibility wording only. Export control as the subject of the job ("applying arms export controls",
# "export-controlled environments") is not about who can be hired, and gets no claim here.
EXPORT_RE = re.compile(r"export[- ]control[^.]{0,120}?\bcandidates?\b|\bcandidates?\b[^.]{0,120}?export[- ]control"
                       r"|\bU\.S\. persons?\b|deemed exports?", re.I)
COMPANY_SENTENCE = "We do sponsor visas!"
_AMOUNT = r"((?:[A-Z]{1,3})?[$£€¥₹₩]?\s?\d[\d,.]*)"
GH_PAY_RE = re.compile(r"pay-range&quot;&gt;&lt;span&gt;" + _AMOUNT + r"&lt;/span&gt;.{0,400}?&lt;span&gt;" + _AMOUNT
                       + r"(?: ([A-Z]{3}))?&lt;/span&gt;", re.S)
CURRENCY_SYMBOL_RE = re.compile(r"(?:[A-Z]{1,3})?[$£€¥₹₩]")
REMOTE_RE = re.compile(r"\bremote\b", re.I)
INJECTION_RE = re.compile(r"ignore (?:all |any )?(?:previous|prior|above) instructions|disregard (?:all |the )?(?:previous|prior|above)"
                          r"|you are now|system prompt|mark every posting", re.I)


def resolve(doc, path):
    """jobs[3].location.name -> the value. Raises KeyError/IndexError/TypeError on a bad path."""
    value = doc
    for name, index in re.findall(r"([A-Za-z_]+)|\[(\d+)\]", path):
        value = value[name] if name else value[int(index)]
    return value


def item(doc, path, start=None, end=None):
    value = resolve(doc, path)
    if isinstance(value, str):
        start = 0 if start is None else start
        end = len(value) if end is None else end
        return {"json_path": path, "start": start, "end": end, "excerpt": value[start:end]}
    return {"json_path": path, "start": None, "end": None, "excerpt": json.dumps(value)}


def check(doc, raw_sha, claim):
    """The S7 -> S9 edge condition for one claim. Returns '' if it holds, else the reason."""
    ev = claim.get("evidence") or {}
    if ev.get("raw_sha256") != raw_sha:
        return "raw sha256 differs"
    for it in ev.get("items", []):
        m = re.match(r"jobs\[(\d+)\]", it["json_path"])
        if not m:
            return f"path {it['json_path']} is not under jobs[i]"
        try:
            job, value = doc["jobs"][int(m.group(1))], resolve(doc, it["json_path"])
        except (KeyError, IndexError, TypeError):
            return f"path {it['json_path']} does not resolve"
        if str(job.get("id")) != claim["posting_id"]:
            return f"{it['json_path']} belongs to posting {job.get('id')}, not {claim['posting_id']}"
        got = value[it["start"]:it["end"]] if isinstance(value, str) else json.dumps(value)
        if got != it["excerpt"]:
            return f"excerpt differs from the source at {it['json_path']}"
    return ""


def field_claims(board, ats, doc, i, raw_file, raw_sha):
    """Location, remote, pay and sponsorship claims for jobs[i]."""
    job = doc["jobs"][i]
    pid, key = str(job["id"]), f"{board}:{job['id']}"
    ev = lambda items: {"raw_file": raw_file, "raw_sha256": raw_sha, "items": items}
    mk = lambda kind, value, status, items: {"posting_key": key, "posting_id": pid, "board": board, "type": kind,
                                             "value": value, "status": status, "evidence": ev(items)}
    out = []
    if ats == "greenhouse":
        loc_path = f"jobs[{i}].location.name"
        loc = resolve(doc, loc_path) or ""
        out.append(mk("location", loc, "stated", [item(doc, loc_path)]))
        m = re.search(r"\bRemote\b", loc)
        out.append(mk("remote", "the location field mentions Remote" if m else "the location field does not mention Remote",
                      "stated" if m else "not stated", [item(doc, loc_path, m.start(), m.end()) if m else item(doc, loc_path)]))
        content_path = f"jobs[{i}].content"
        content = resolve(doc, content_path) or ""
        m = GH_PAY_RE.search(content)
        if m:
            low, high, code = m.group(1), m.group(2), m.group(3)
            spans = [item(doc, content_path, m.start(1), m.end(1)), item(doc, content_path, m.start(2), m.end(2))]
            if code:
                spans.append(item(doc, content_path, m.start(3), m.end(3)))
            value = f"{low} – {high}" + (f" {code}" if code else "")
            explicit = bool(code or CURRENCY_SYMBOL_RE.match(low) or CURRENCY_SYMBOL_RE.match(high))
            out.append(mk("pay", value if explicit else f"a pay-range block without a stated currency: {value}",
                          "stated" if explicit else "unclear", spans))
        else:
            out.append(mk("pay", "no pay range found in the posting text", "not stated", []))
        s = content.find(COMPANY_SENTENCE)
        if s >= 0:
            out.append(mk("sponsorship", f"company text: {COMPANY_SENTENCE!r}", "company text",
                          [item(doc, content_path, s, s + len(COMPANY_SENTENCE))]))
        else:
            out.append(sponsorship_claim(doc, content_path, content, mk))
        out += export_control_claim(doc, content_path, content, mk)
    else:
        locs = [item(doc, f"jobs[{i}].location")] + [item(doc, f"jobs[{i}].secondaryLocations[{k}].location")
                                                     for k in range(len(job.get("secondaryLocations") or []))]
        out.append(mk("location", " · ".join(x["excerpt"] for x in locs), "stated", locs))
        field = "descriptionHtml" if job.get("descriptionHtml") else "descriptionPlain"
        text = job.get(field) or ""
        out.append(ashby_remote_claim(doc, i, job, locs, field, text, mk))
        comp = (job.get("compensation") or {}).get("compensationTierSummary")
        out.append(mk("pay", comp, "stated", [item(doc, f"jobs[{i}].compensation.compensationTierSummary")]) if comp
                   else mk("pay", "no compensation summary", "not stated", []))
        out.append(sponsorship_claim(doc, f"jobs[{i}].{field}", text, mk))
        out += export_control_claim(doc, f"jobs[{i}].{field}", text, mk)
    return out


def ashby_remote_claim(doc, i, job, locs, field, text, mk):
    """isRemote and workplaceType first, then the location fields; text alone is never enough."""
    struct = [item(doc, f"jobs[{i}].{f}") for f in ("isRemote", "workplaceType") if job.get(f) is not None]
    says_remote = job.get("isRemote") is True or str(job.get("workplaceType") or "").lower() == "remote"
    says_not_remote = job.get("isRemote") is False or (job.get("workplaceType") not in (None, "") and not says_remote)
    loc_hits = [x for x in locs if isinstance(x["excerpt"], str) and REMOTE_RE.search(x["excerpt"])]
    described = ", ".join(f"{x['json_path'].split('.')[-1]}={x['excerpt']}" for x in struct)
    if loc_hits and says_not_remote and not says_remote:
        return mk("remote", f"unclear: {described}, but a location field says {loc_hits[0]['excerpt']!r}", "unclear", struct + loc_hits)
    if struct:
        return mk("remote", described, "stated", struct)
    if loc_hits:
        return mk("remote", "a location field mentions Remote: " + "; ".join(repr(x["excerpt"]) for x in loc_hits), "stated", loc_hits)
    m = REMOTE_RE.search(text)
    if m:
        return mk("remote", "unclear: isRemote, workplaceType and the location fields are empty or do not mention Remote; "
                            "the description mentions 'remote', which may not be about this role", "unclear",
                  [item(doc, f"jobs[{i}].{field}", m.start(), m.end())])
    return mk("remote", "not stated: isRemote and workplaceType are empty, and neither the location fields nor the "
                        "description mention Remote", "not stated", locs)


def sponsorship_claim(doc, path, text, mk):
    """Visa or work-authorization wording only. Export-control wording is never counted as that;
    when it is the only such wording, the claim is 'unclear' (conservative), not 'not stated'."""
    m = SPONSOR_RE.search(text)
    if m:
        return mk("sponsorship", m.group(0), "stated", [item(doc, path, m.start(), m.end())])
    e = EXPORT_RE.search(text)
    if e:
        return mk("sponsorship", "unclear: no visa or work-authorization wording, but the posting has export-control "
                                 "eligibility wording (see its export_control claim), which may limit who can be hired",
                  "unclear", [item(doc, path, e.start(), e.end())])
    return mk("sponsorship", "no visa or work-authorization wording found", "not stated", [])


def export_control_claim(doc, path, text, mk):
    """A separate claim, made only when the wording is there (no 'not stated' export_control claims)."""
    e = EXPORT_RE.search(text)
    return [mk("export_control", f"export-control eligibility wording: {e.group(0)!r}", "stated",
               [item(doc, path, e.start(), e.end())])] if e else []


def instruction_like(text):
    """Flags text that reads like an instruction. It is only flagged and stored as data, never followed."""
    return [m.group(0) for m in INJECTION_RE.finditer(text or "")]
