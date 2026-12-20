"""CONTRACT §6 (EDGAR use) and G7: SEC Form D, looked up only in stage 3, only for NETWORK companies, only when
SEC_USER_AGENT is set. Funding only orders the NETWORK list; it never changes a verdict.

Search: efts.sec.gov full-text search for Form D filings under the company's name; the filer's display name must
match the company exactly after the same cleaning as the LCA rule. Amount: the filing's primary_doc.xml under
www.sec.gov/Archives/edgar/. Raw responses are saved byte for byte.
"""
import json
import re
import urllib.parse

from sponsorscout import names, util

SEARCH = "https://efts.sec.gov/LATEST/search-index?q={q}&forms=D"
DOC = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/primary_doc.xml"


def _display_name(s: str) -> str:
    return re.sub(r"\s*\(CIK\s*\d+\)\s*$", "", s or "").strip()


def best_hit(company: str, body: bytes):
    """The newest Form D hit whose filer name matches the company exactly (after cleaning), or None."""
    try:
        data = json.loads(body.decode("utf-8", errors="replace"))
        hits = data["hits"]["hits"]
    except (ValueError, KeyError, TypeError):
        return None
    best = None
    for h in hits:
        src = h.get("_source") or {}
        if src.get("form") not in (None, "D", "D/A"):
            continue
        for i, dn in enumerate(src.get("display_names") or []):
            if names.same_company(company, _display_name(dn)):
                ciks = src.get("ciks") or []
                cand = {"file_date": src.get("file_date"), "adsh": src.get("adsh") or (h.get("_id") or "").split(":")[0],
                        "cik": ciks[i] if i < len(ciks) else (ciks[0] if ciks else None), "display_name": dn}
                if best is None or (cand["file_date"] or "") > (best["file_date"] or ""):
                    best = cand
    return best


def amount(body: bytes):
    t = body.decode("utf-8", errors="replace")
    for tag in ("totalAmountSold", "totalOfferingAmount"):
        m = re.search(rf"<{tag}>\s*([^<]+?)\s*</{tag}>", t)
        if m:
            return {"field": tag, "value": m.group(1)}
    return None


def lookup(http, run, company: str) -> dict:
    """Saves raw responses under raw/sec/<key>/ and returns the record stored in formd/<key>.json."""
    key = util.company_key(company)
    url = SEARCH.format(q=urllib.parse.quote(f'"{names.norm_name(company).title()}"'))
    r = http.get(url)
    run.write_bytes(f"raw/sec/{key}/search.body", r.body)
    rec = {"company": company, "search_url": url, "search_status": r.status, "search_file": f"raw/sec/{key}/search.body",
           "found": False, "file_date": None, "amount": None}
    if r.status != 200:
        rec["note"] = f"search answered {r.status}"
        return rec
    hit = best_hit(company, r.body)
    if not hit:
        rec["note"] = "no Form D filing under this exact name"
        return rec
    rec.update(found=True, file_date=hit["file_date"], cik=hit["cik"], adsh=hit["adsh"], display_name=hit["display_name"])
    if hit["cik"] and hit["adsh"]:
        doc_url = DOC.format(cik=int(str(hit["cik"]).lstrip("0") or "0"), acc=hit["adsh"].replace("-", ""))
        d = http.get(doc_url)
        run.write_bytes(f"raw/sec/{key}/primary_doc.body", d.body)
        rec.update(doc_url=doc_url, doc_status=d.status, doc_file=f"raw/sec/{key}/primary_doc.body",
                   amount=amount(d.body) if d.status == 200 else None)
    return rec


def network_order(network: list, formd: dict) -> list:
    """NETWORK companies, newest Form D first; companies with none (or not checked) last (TC-48)."""
    def k(c):
        d = (formd.get(c) or {}).get("file_date")
        return (0 if d else 1, "" if not d else "".join(chr(255 - ord(x)) for x in d), c)
    return sorted(network, key=k)
