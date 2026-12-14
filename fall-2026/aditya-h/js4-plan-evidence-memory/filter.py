"""The filter of FILTER.md, version filter-v1.1, as code. Every number here is declared in FILTER.md §1/§5."""
import json
import pathlib
import re
import sys

FILTER_VERSION = "filter-v1.2"  # v1.1: keep requires a role word; v1.2: 3 role words from the audit
ROLE_WORDS = ("product manager", "product analyst", "product operations", "product strategy", "product owner",
              "growth manager", "business analyst", "ai product",
              "product management", "product program", "product engineer")  # v1.2, from the reject audit
ROLE_POINTS = 3          # hand-set (Aditya, 2026-11-30)
TOPIC_POINT = 1          # hand-set (Aditya)
TOPIC_CAP = 4            # hand-set (Aditya)
THRESHOLD = 4            # hand-set (Aditya)
TOPIC_GROUPS = {
    "ai": ("AI", "artificial intelligence", "machine learning", "LLM", "generative", "GenAI"),
    "payments": ("payments", "payment", "fintech", "billing", "checkout"),
    "platform_api": ("API", "APIs", "developer platform", "integrations"),
    "analytics": ("SQL", "analytics", "funnel", "experimentation", "A/B"),
    "health_science": ("healthcare", "life sciences", "scientific", "biotech"),
}
US_MARKERS = ("US", "USA", "United States", "Remote-US", "US-Remote", "US Remote", "San Francisco", "SF",
              "New York", "New-York", "NYC", "NY", "Seattle", "SEA", "Chicago", "Atlanta", "Boston")  # inherited (JS1)


def phrase(word, text):
    """Case-insensitive phrase match, not touching another letter (JS1 rule, inherited)."""
    return re.search(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", text, re.IGNORECASE) is not None


def us_evidence(p):
    if p.get("us_office"):
        return "office/country field is US"
    loc = (p.get("location_name") or "").strip()
    if loc.upper() != "N/A":
        m = next((m for m in US_MARKERS if phrase(m, loc)), None)
        if m:
            return f"location text contains US marker {m!r}"
    return None


def score(p, groups=TOPIC_GROUPS, role_words=ROLE_WORDS, threshold=THRESHOLD):
    title = " ".join((p.get("title") or "").lower().split())
    text = p.get("text") or ""
    role = next((w for w in role_words if phrase(w, title)), None)
    matched = {}
    for g, words in groups.items():
        hits = [w for w in words if phrase(w, text)]
        if hits:
            matched[g] = hits
    role_points = ROLE_POINTS if role else 0
    topic_points = min(TOPIC_CAP, TOPIC_POINT * len(matched))
    total = role_points + topic_points
    us = us_evidence(p)
    out = {"key": p.get("key"), "id": p.get("id"), "title": p.get("title"), "url": p.get("url"),
           "published": p.get("published") or "", "filter_version": FILTER_VERSION, "role_word": role,
           "role_points": role_points, "groups": matched, "topic_points": topic_points, "score": total,
           "us": us is not None, "us_evidence": us}
    if not text.strip():
        out.update(decision="cannot-tell", reason="no posting text: topics and requirements cannot be checked")
    elif us is None:
        out.update(decision="reject", reason="location not US / unknown")
    elif role and total >= threshold:
        out.update(decision="keep", reason=f"score {total} >= {threshold} and US")
    else:
        out.update(decision="reject", reason="no role word in title" if not role else f"score {total} < {threshold}")
    return out


def rank(kept):
    """score desc, then published desc, then id asc (FILTER.md §1). Two stable sorts, last key first."""
    by_id = sorted(kept, key=lambda s: s["id"])
    by_date = sorted(by_id, key=lambda s: s["published"], reverse=True)
    return sorted(by_date, key=lambda s: s["score"], reverse=True)


def run_filter(postings, **kw):
    scored = [score(p, **kw) for p in postings]
    return {"filter_version": FILTER_VERSION,
            "kept": rank([s for s in scored if s["decision"] == "keep"]),
            "rejected": [s for s in scored if s["decision"] == "reject"],
            "cannot_tell": [s for s in scored if s["decision"] == "cannot-tell"]}


def load_collection(run_dir):
    """Every posting from one saved JS3 collection run, normalized, with its board key."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from jobwatch2 import ats
    run_dir = pathlib.Path(run_dir)
    rec = json.loads((run_dir / "record.json").read_text())
    out, missing = [], []
    for b in rec["boards"]:
        if b["status"] != "ok":
            missing.append({"board": b["key"], "reason": b.get("reason")})
            continue
        for p in ats.parse(b["ats"], (run_dir / b["raw_path"]).read_bytes()):
            out.append({**p, "key": b["key"], "id": f"{b['key']}:{p['id']}"})
    return out, missing


if __name__ == "__main__":
    run = sys.argv[1]
    posts, missing = load_collection(run)
    res = run_filter(posts)
    out = pathlib.Path(run) / f"{FILTER_VERSION}.json"
    out.write_text(json.dumps({**res, "not_collected": missing, "n": len(posts)}, indent=1, ensure_ascii=False))
    print(f"{len(posts)} postings: kept {len(res['kept'])}, rejected {len(res['rejected'])}, "
          f"cannot-tell {len(res['cannot_tell'])}, boards not collected {len(missing)} -> {out}")
