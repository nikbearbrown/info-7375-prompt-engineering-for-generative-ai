"""S8, the tool evidence matrix (EVIDENCE-MATRIX.md): one check per claim type. Each check reads something other
than what produced the claim: the source's structured fields, the source's own text by exact lookup, a fresh
per-posting request, or a recount from raw files. None of them asks a model."""
from __future__ import annotations

import gzip
import json
import re

from .sheet import readable_text
from .textprep import normalize_quotes

SPONSOR_WORDS = re.compile(r"sponsor|visa|work authori[sz]ation|authori[sz]ed to work|immigration|right to work",
                           re.I)
MONEY = re.compile(r"(?:\$|usd\s?|£|€|a\$|aud\s?)\s?(\d[\d,]*(?:\.\d+)?)\s?(k)?", re.I)


def norm(s: str) -> str:
    s = normalize_quotes(s or "").replace("\xa0", " ").lower()
    return re.sub(r"\s+", " ", s).strip()


def quote_in_text(quote: str, posting: dict) -> bool:
    q = norm(quote)
    return bool(q) and q in norm(posting["title"] + "\n" + readable_text(posting))


def result(claim: str, check: str, passed: bool | None, evidence: dict) -> dict:
    return {"claim": claim, "check": check, "result": {True: "pass", False: "FAIL", None: "not applicable"}[passed],
            "evidence": evidence}


def check_live(key: str, liveness: dict) -> dict:
    v = liveness.get(key)
    if v is None:
        return result("live", "per-posting lookup at the source", None, {"why": "not looked up"})
    return result("live", "per-posting lookup at the source", v["verdict"] == "live",
                  {k: v.get(k) for k in ("verdict", "on_today_list", "url", "http_status", "lookup", "raw")})


def check_new(key: str, raw_list_path, memory_version_path) -> dict:
    """Recount from the raw board-list response and the frozen memory version, not from diff.json."""
    board, pid = key.split(":", 1)
    body = gzip.decompress(open(raw_list_path, "rb").read()).decode("utf-8")
    d = json.loads(body)
    ids = {str(j["id"]) for j in (d.get("jobs") or d.get("content") or [])}
    mem = json.loads(open(memory_version_path, encoding="utf-8").read())
    in_list, in_mem = pid in ids, key in mem["postings"]
    return result("new", "recount: in today's raw list and absent from the memory version the diff read",
                  in_list and not in_mem, {"in_raw_list": in_list, "in_memory": in_mem,
                                            "memory_version": mem["version"]})


def _places(posting: dict) -> list[str]:
    loc = posting["location"]
    return [norm(loc.get("name") or "")] + [norm(o.get("name") or "") for o in loc.get("other") or []]


def check_location(claimed: dict, posting: dict) -> dict:
    value = claimed.get("value") or ""
    if norm(value) in ("", "not stated"):
        return result("location", "structured location field", None, {"claimed": value})
    fields = _places(posting)
    tokens = [t for t in (norm(x) for x in re.split(r"[,;/]| or ", value)) if len(t) > 1]
    hit = [t for t in tokens if any(t in f or (f and f in t) for f in fields)]
    return result("location", "claimed place vs the source's structured location field(s)", bool(hit),
                  {"claimed": value, "source_fields": fields, "matched": hit,
                   "quote_in_text": quote_in_text(claimed.get("quote", ""), posting)})


def check_remote(claimed: dict, posting: dict) -> dict:
    value = (claimed.get("value") or "").lower()
    loc = posting["location"]
    names = " ".join(_places(posting))
    source = {"isRemote_or_remote_flag": loc.get("remote"), "workplace_type": loc.get("workplace_type"),
              "remote_in_location_name": "remote" in names}
    if value == "not stated":
        return result("remote", "structured remote/workplace fields", None, {"claimed": value, **source})
    says_remote = bool(loc.get("remote")) or (loc.get("workplace_type") or "").lower() == "remote" \
        or source["remote_in_location_name"]
    if value == "remote":
        ok = says_remote
    elif value == "hybrid":
        ok = (loc.get("workplace_type") or "").lower() == "hybrid" or None
    else:
        ok = not says_remote
    return result("remote", "claimed work arrangement vs the source's structured fields", ok,
                  {"claimed": value, **source})


def check_sponsorship(claimed: dict, posting: dict) -> dict:
    value = claimed.get("value")
    text = readable_text(posting)
    words = sorted({m.group(0).lower() for m in SPONSOR_WORDS.finditer(text)})
    if value == "not stated":
        return result("sponsorship", "exact lookup: no sponsorship/authorization words anywhere in the text",
                      not words, {"claimed": value, "words_found": words})
    q = claimed.get("quote", "")
    ok = quote_in_text(q, posting) and bool(SPONSOR_WORDS.search(q))
    return result("sponsorship", "exact lookup: the quote is in the text and names sponsorship/authorization",
                  ok, {"claimed": value, "quote": q, "quote_in_text": quote_in_text(q, posting),
                       "words_in_quote": sorted({m.group(0).lower() for m in SPONSOR_WORDS.finditer(q)})})


def _amounts(s: str) -> set[float]:
    out = set()
    for m in MONEY.finditer(s or ""):
        n = float(m.group(1).replace(",", ""))
        out.add(n * 1000 if m.group(2) else n)
    return out


def check_pay(claimed: dict, posting: dict) -> dict:
    lo, hi = claimed.get("min"), claimed.get("max")
    text_amounts = _amounts(readable_text(posting))
    if lo is None and hi is None:
        return result("pay", "exact lookup: no money amounts anywhere in the text", not text_amounts,
                      {"claimed": "not stated", "amounts_in_text": sorted(text_amounts)[:6]})
    q = claimed.get("quote", "")
    in_quote = _amounts(q)
    ok = quote_in_text(q, posting) and all(float(x) in in_quote for x in (lo, hi) if x is not None)
    return result("pay", "exact lookup: the quote is in the text and contains the claimed numbers", ok,
                  {"claimed": [lo, hi, claimed.get("currency"), claimed.get("period")], "quote": q,
                   "quote_in_text": quote_in_text(q, posting), "amounts_in_quote": sorted(in_quote)})


def check_summary(summary: dict, recomputed: dict) -> list[dict]:
    """Every number in the report summary against the same number recomputed from the trace and diff."""
    out = []
    for k, v in summary.items():
        r = recomputed.get(k)
        out.append(result(f"summary.{k}", "recount from the raw files, diff and notes", v == r,
                          {"in_summary": v, "recomputed": r}))
    return out
