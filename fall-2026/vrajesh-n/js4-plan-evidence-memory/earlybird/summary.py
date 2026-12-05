"""S8: the summary is a list of structured claims, each with a pointer to the file that backs it, plus one sentence per claim.

Sentences are generated from the claims only (PLAN.md v2 row 7): they carry counts and fixed words, never text from a
posting. Posting-derived text lives only in a claim's `quote`. The checker (verify.py) re-derives every claim from the raw
files, so this module is the thing being checked, not the thing doing the checking.
"""
import re

from . import workers

# A dollar range such as "$120,000 - $150,000" or "$95k to $120k".
PAY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?\s?[kK]?)\s*(?:-|–|—|to)\s*\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?\s?[kK]?)")

WORDS = {"supported": "supported by the posting", "contradicted": "contradicted by the posting",
         "insufficient": "not stated in the posting", True: "yes", False: "no",
         "lookup-404": "the posting endpoint says not found", "lookup-200": "the posting endpoint says it still exists"}


def _num(token):
    t = token.replace(",", "").replace(" ", "")
    mult = 1000 if t[-1] in "kK" else 1
    return int(float(t.rstrip("kK")) * mult)


def pay_of(text):
    m = PAY.search(text or "")
    if not m:
        return None, ""
    return {"low": _num(m.group(1)), "high": _num(m.group(2))}, m.group(0)


def remote_of(p):
    return bool(p.get("isRemote")) or p.get("workplaceType") == "remote" or "remote" in (p.get("location") or "").lower()


def make_claims(d, evidence, board_states, mem_version, relevant, labels):
    claims = []
    ev = {(e["board"], e["id"]): e for e in evidence}

    def add(kind, board, value, evid, posting=None, label=None, quote=""):
        claims.append({"id": f"c{len(claims) + 1}", "kind": kind, "board": board, "posting": posting, "value": value,
                       "label": label, "quote": quote, "evidence": evid})

    for key in sorted(d):
        info, st = d[key], board_states[key]
        if info["status"] == "error":
            add("board_error", key, None, {"file": st.get("raw_path")}, label=st.get("error"))
            continue
        raw = {"file": st["raw_path"]}
        add("board_count", key, info["count"], raw)
        if info["status"] == "suspect":
            add("board_suspect", key, None, raw, label=info["suspect_reason"])
        if info["baseline"]:
            continue
        add("new_count", key, len(info["new"]), {**raw, "memory_version": mem_version})
        add("absent_count", key, len(info["missing"]) + len(info["lookup_live"]), raw)
        for pid in info["lookup_live"]:
            add("kept_live", key, None, {"file": ev[(key, pid)]["raw_path"]}, posting=pid, label="lookup-200")
        if info["status"] == "suspect":
            continue
        for pid in info["missing"]:
            e = ev.get((key, pid))
            if e and e["evidence"] == "lookup-404":
                add("gone", key, None, {"file": e["raw_path"]}, posting=pid, label="lookup-404")
            else:
                add("gone", key, None, raw, posting=pid, label=f"weak:{e['evidence'] if e else 'skipped-replay'}")

    for key, p in relevant:
        raw = {"file": board_states[key]["raw_path"]}
        mine = {c["claim"]: c for c in labels.get(f"{key}|{p['id']}", [])}
        add("new", key, True, {**raw, "memory_version": mem_version}, posting=p["id"], label="new")
        add("live", key, True, raw, posting=p["id"], label="live")
        loc = mine.get("us_location", {})
        add("location", key, loc.get("label"), raw, posting=p["id"], label=loc.get("label"),
            quote=workers.clean_quote(p.get("location") or ""))
        add("remote", key, remote_of(p), raw, posting=p["id"], label=remote_of(p))
        sp = mine.get("sponsorship", {})
        add("sponsorship", key, sp.get("label"), raw, posting=p["id"], label=sp.get("label"),
            quote=workers.clean_quote(sp.get("quote") or ""))
        value, quote = pay_of(p.get("descriptionPlain"))
        add("pay", key, value, raw, posting=p["id"], label="stated" if value else "none_stated",
            quote=workers.clean_quote(quote))
    return claims


def sentence(c):
    k, b = c["kind"], c["board"]
    if k == "board_count":
        return f"{b}: {c['value']} postings in the listing"
    if k == "new_count":
        return f"{b}: {c['value']} new postings"
    if k == "absent_count":
        return f"{b}: {c['value']} remembered live postings absent from the listing"
    if k == "board_error":
        return f"{b}: fetch failed, no count reported"
    if k == "board_suspect":
        return f"{b}: board marked suspect, its memory was left unchanged"
    if k == "gone":
        why = WORDS.get(c["label"], "absent from the listing only, weaker evidence")
        return f"{b} claim {c['id']}: marked gone, {why}"
    if k == "kept_live":
        return f"{b} claim {c['id']}: kept live, {WORDS['lookup-200']}"
    if k in ("new", "live"):
        return f"{b} claim {c['id']}: posting is {k}"
    if k == "pay":
        return f"{b} claim {c['id']}: pay {'stated, see quote' if c['value'] else 'not stated'}"
    return f"{b} claim {c['id']}: {k} {WORDS.get(c['label'], 'unknown')}"


def render(claims, day, label):
    return {"day": day, "label": label, "claims": claims, "text": [{"claim": c["id"], "sentence": sentence(c)} for c in claims]}


def latest_claims_from_trace(events):
    """S8r: rebuild from what the trace recorded, not from the objects the first summary was built from."""
    for e in reversed(events):
        if e["action"] == "claims":
            return e["claims"]
    raise ValueError("the trace holds no claims event")
