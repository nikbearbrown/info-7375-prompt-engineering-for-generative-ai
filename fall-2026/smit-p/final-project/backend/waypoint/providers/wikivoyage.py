"""Wikivoyage (CC BY-SA 4.0): city listings (see/do/eat/drink/sleep/buy) with coordinates,
free-text hours and prices, plus guide sections for retrieval. Each item records the page,
its revision id, and the retrieval date. Keyless; MediaWiki API with a User-Agent.
"""
import html
import re

from ..net import ToolError, fetch_json

API = "https://en.wikivoyage.org/w/api.php"
TYPES = {"see", "do", "eat", "drink", "sleep", "buy", "go"}
MAX_DISTRICTS = 6


def _exists(name):
    f = fetch_json(API, {"action": "query", "titles": name, "redirects": 1, "prop": "pageprops", "format": "json",
                         "formatversion": 2}, ttl_hours=24 * 7)
    pages = f.data.get("query", {}).get("pages", [])
    if pages and not pages[0].get("missing") and "disambiguation" not in (pages[0].get("pageprops") or {}):
        return pages[0]["title"]
    return None


def resolve_title(name: str):
    t = _exists(name)
    if t:
        return t
    s = fetch_json(API, {"action": "query", "list": "search", "srsearch": name, "srlimit": 1, "format": "json",
                         "formatversion": 2}, ttl_hours=24 * 7)
    hits = s.data.get("query", {}).get("search", [])
    if not hits or not _exists(hits[0]["title"]):
        raise ToolError("not_found", f"no Wikivoyage guide for {name!r}", "Wikivoyage")
    return _exists(hits[0]["title"])


def page(title: str):
    f = fetch_json(API, {"action": "parse", "page": title, "prop": "wikitext|revid", "redirects": 1,
                         "format": "json", "formatversion": 2}, ttl_hours=24 * 3)
    if "error" in f.data:
        raise ToolError("not_found", f"Wikivoyage: {f.data['error'].get('info')}", "Wikivoyage")
    p = f.data["parse"]
    return {"title": p["title"], "revid": p["revid"], "wikitext": p["wikitext"],
            "url": "https://en.wikivoyage.org/wiki/" + p["title"].replace(" ", "_") + f"?oldid={p['revid']}",
            "retrieved_on": f.retrieved_on}


# ---------- wikitext helpers ----------

def _templates(text):
    """Yield (start, end, body) for each top-level {{...}} template."""
    i, n = 0, len(text)
    while i < n:
        j = text.find("{{", i)
        if j < 0:
            return
        depth, k = 0, j
        while k < n - 1:
            if text.startswith("{{", k):
                depth += 1; k += 2; continue
            if text.startswith("}}", k):
                depth -= 1; k += 2
                if depth == 0:
                    break
                continue
            k += 1
        yield j, k, text[j + 2:k - 2]
        i = k


def _split_params(body):
    parts, depth_b, depth_l, cur = [], 0, 0, []
    i = 0
    while i < len(body):
        c2 = body[i:i + 2]
        if c2 == "{{": depth_b += 1; cur.append(c2); i += 2; continue
        if c2 == "}}": depth_b -= 1; cur.append(c2); i += 2; continue
        if c2 == "[[": depth_l += 1; cur.append(c2); i += 2; continue
        if c2 == "]]": depth_l -= 1; cur.append(c2); i += 2; continue
        if body[i] == "|" and depth_b == 0 and depth_l == 0:
            parts.append("".join(cur)); cur = []; i += 1; continue
        cur.append(body[i]); i += 1
    parts.append("".join(cur))
    return parts


def clean(s: str) -> str:
    s = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^/]*/>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    for _ in range(3):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s([^\]]+)\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\]", "", s)
    s = re.sub(r"'{2,}", "", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def listings(pg):
    """Parse every listing template on a page."""
    text = pg["wikitext"]
    heads = [(m.start(), m.group(2).strip()) for m in re.finditer(r"^(={2,3})\s*([^=]+?)\s*\1\s*$", text, re.M)]
    out = []
    for start, _, body in _templates(text):
        parts = _split_params(body)
        name = parts[0].strip().lower()
        params = {}
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                params[k.strip().lower()] = v.strip()
        kind = name if name in TYPES else (params.get("type", "").lower() if name in {"listing", "marker"} else None)
        if kind not in TYPES or not params.get("name"):
            continue
        section = next((h for pos, h in reversed(heads) if pos < start), "")
        out.append({
            "kind": kind,
            "name": clean(params.get("name", "")),
            "lat": _num(params.get("lat")), "lon": _num(params.get("long")),
            "hours_raw": clean(params.get("hours", "")),
            "price_raw": clean(params.get("price", "")),
            "content": clean(params.get("content", ""))[:600],
            "address": clean(params.get("address", "")),
            "url": params.get("url", "").strip() or None,
            "section": section,
            "page": pg["title"], "revid": pg["revid"], "page_url": pg["url"], "retrieved_on": pg["retrieved_on"],
        })
    return out


def district_titles(pg):
    """District pages: links prefixed with this page's title, plus links in its Districts section."""
    text = pg["wikitext"]
    base = re.escape(pg["title"])
    seen = []
    for m in re.finditer(r"\[\[(" + base + r"/[^\]|#]+)", text):
        t = m.group(1).strip()
        if t not in seen:
            seen.append(t)
    sec = re.search(r"^==\s*(?:Districts|Boroughs|Regions|Neighbou?rhoods|Wards|Areas)\s*==\s*$(.*?)(?=^==[^=])", text, re.M | re.S)
    if sec:
        body = sec.group(1)
        # Prefer the regionlist's own entries; prose in the section links to unrelated pages
        # (Kyoto's links "UNESCO World Heritage List").
        named = re.findall(r"region\d+name\s*=\s*\[\[([^\]|#:]+)", body)
        links = named or [m.group(1) for m in re.finditer(r"\[\[([^\]|#:]+)(?:\|[^\]]*)?\]\]", body)]
        for t in links:
            t = t.strip()
            if t.lower().startswith("list of") or " list" in t.lower():
                continue
            if t not in seen and t != pg["title"]:
                seen.append(t)
    return seen


def sections(pg):
    """Guide text by section, for retrieval (Get in / Get around / Stay safe / Climate...)."""
    text = pg["wikitext"]
    hs = list(re.finditer(r"^(={2,4})\s*([^=]+?)\s*\1\s*$", text, re.M))
    out = []
    for i, m in enumerate(hs):
        body = text[m.end(): hs[i + 1].start() if i + 1 < len(hs) else len(text)]
        # drop listing templates from prose; keep the narrative
        stripped, last = [], 0
        for s, e, _ in _templates(body):
            stripped.append(body[last:s]); last = e
        stripped.append(body[last:])
        prose = clean("".join(stripped))
        if len(prose) > 80:
            out.append({"heading": m.group(2).strip(), "text": prose[:2500], "page": pg["title"],
                        "revid": pg["revid"], "url": pg["url"] + "#" + m.group(2).strip().replace(" ", "_"),
                        "retrieved_on": pg["retrieved_on"]})
    return out


def _thin(ls):
    return sum(1 for l in ls if l["kind"] == "see") < 12 or sum(1 for l in ls if l["kind"] == "eat") < 6


def city_guide(name: str, alt_names=(), max_pages=10):
    """Main page, then district pages breadth-first (two levels) while pages are thin on listings."""
    title, errors = None, []
    for n in [*alt_names[:2], name, *alt_names[2:]]:
        try:
            title = _exists(n)
            if title:
                break
        except ToolError as e:
            errors.append(e.as_dict())
    if title is None:
        try:
            title = resolve_title(name)
        except ToolError as e:
            errors.append(e.as_dict())
    if title is None:
        raise ToolError("not_found", f"no Wikivoyage guide for {name!r}", "Wikivoyage")
    main = page(title)
    pages = [main]
    queue = [(t, 1) for t in district_titles(main)] if _thin(listings(main)) else []
    while queue and len(pages) < max_pages:
        t, depth = queue.pop(0)
        if any(p["title"] == t for p in pages):
            continue
        try:
            pg = page(t)
        except ToolError as e:
            errors.append(e.as_dict()); continue
        pages.append(pg)
        if depth < 2 and _thin(listings(pg)):
            queue.extend((x, depth + 1) for x in district_titles(pg)[:6])
    all_l = [l for p in pages for l in listings(p)]
    return {"title": title, "pages": [{"title": p["title"], "revid": p["revid"], "url": p["url"],
                                       "retrieved_on": p["retrieved_on"]} for p in pages],
            "listings": all_l, "sections": sections(main), "errors": errors,
            "license": "Wikivoyage, CC BY-SA 4.0"}


def banner(title: str, width=2000):
    """The page's {{pagebanner}} image (Wikimedia Commons) with author and licence, for the trip header."""
    pg = page(title)
    m = re.search(r"\{\{\s*pagebanner\s*\|\s*([^|}\n]+)", pg["wikitext"], re.I)
    if not m:
        raise ToolError("not_found", "the guide page has no banner image", "Wikivoyage")
    fname = m.group(1).strip()
    if not fname.lower().startswith(("file:", "image:")):
        fname = "File:" + fname
    f = fetch_json(API, {"action": "query", "titles": fname, "prop": "imageinfo", "iiprop": "url|extmetadata",
                         "iiurlwidth": width, "format": "json", "formatversion": 2}, ttl_hours=24 * 30)
    pages = (f.data.get("query") or {}).get("pages") or []
    info = (pages[0].get("imageinfo") or [None])[0] if pages else None
    if not info:
        raise ToolError("not_found", f"no image info for {fname}", "Wikivoyage")
    md = info.get("extmetadata") or {}
    val = lambda k: clean(re.sub(r"<[^>]+>", "", (md.get(k) or {}).get("value", "")))[:120]
    return {"url": info.get("thumburl") or info.get("url"), "page": info.get("descriptionurl"),
            "artist": val("Artist") or "unknown author", "license": val("LicenseShortName") or "see file page",
            "file": fname}
