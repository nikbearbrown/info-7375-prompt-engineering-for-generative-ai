"""S7: claims about postings, each with evidence that points into the raw response (PLAN.md v1.1 §4).

A field claim's evidence is {raw_file, raw_sha256, items}. Each item is
  {json_path, start, end, excerpt}
where, for a string value at json_path, excerpt == value[start:end] (decoded JSON string,
character offsets). For a non-string value (a boolean, for example), start and end are
None and excerpt == json.dumps(value). Every json_path starts with jobs[i], and
jobs[i].id must equal the claim's posting id (review CE3).

A pay range in Greenhouse content is split by HTML markup, so a pay claim can cite two
spans (the low and high amounts). This refinement is recorded in review/IMPLEMENTATION-NOTES.md.
Posting text is data: nothing here interprets it.
"""
import json
import re

SPONSOR_RE = re.compile(r"visa sponsorship|sponsor(?:ing)? (?:a |your |work )?visas?|immigration sponsorship"
                        r"|work authori[sz]ation|employment authori[sz]ation|authori[sz]ed to work", re.I)
COMPANY_SENTENCE = "We do sponsor visas!"
GH_PAY_RE = re.compile(r"pay-range&quot;&gt;&lt;span&gt;(\$[\d,]+(?:\.\d+)?)&lt;/span&gt;.*?&lt;span&gt;(\$[\d,]+(?:\.\d+)?)", re.S)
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
            out.append(mk("pay", f"{m.group(1)} – {m.group(2)}", "stated",
                          [item(doc, content_path, m.start(1), m.end(1)), item(doc, content_path, m.start(2), m.end(2))]))
        else:
            out.append(mk("pay", "no pay range found in the posting text", "not stated", []))
        s = content.find(COMPANY_SENTENCE)
        if s >= 0:
            out.append(mk("sponsorship", f"company text: {COMPANY_SENTENCE!r}", "company text",
                          [item(doc, content_path, s, s + len(COMPANY_SENTENCE))]))
        else:
            m = SPONSOR_RE.search(content)
            out.append(mk("sponsorship", m.group(0) if m else "no visa or work-authorization wording found",
                          "stated" if m else "not stated", [item(doc, content_path, m.start(), m.end())] if m else []))
    else:
        locs = [item(doc, f"jobs[{i}].location")] + [item(doc, f"jobs[{i}].secondaryLocations[{k}].location")
                                                     for k in range(len(job.get("secondaryLocations") or []))]
        out.append(mk("location", " · ".join(x["excerpt"] for x in locs), "stated", locs))
        rem = [item(doc, f"jobs[{i}].{f}") for f in ("isRemote", "workplaceType") if job.get(f) is not None]
        out.append(mk("remote", ", ".join(f"{x['json_path'].split('.')[-1]}={x['excerpt']}" for x in rem) or "not stated",
                      "stated" if rem else "not stated", rem))
        comp = (job.get("compensation") or {}).get("compensationTierSummary")
        out.append(mk("pay", comp, "stated", [item(doc, f"jobs[{i}].compensation.compensationTierSummary")]) if comp
                   else mk("pay", "no compensation summary", "not stated", []))
        field = "descriptionHtml" if job.get("descriptionHtml") else "descriptionPlain"
        text = job.get(field) or ""
        m = SPONSOR_RE.search(text)
        out.append(mk("sponsorship", m.group(0) if m else "no visa or work-authorization wording found",
                      "stated" if m else "not stated", [item(doc, f"jobs[{i}].{field}", m.start(), m.end())] if m else []))
    return out


def instruction_like(text):
    """Flags text that reads like an instruction. It is only flagged and stored as data, never followed."""
    return [m.group(0) for m in INJECTION_RE.finditer(text or "")]
