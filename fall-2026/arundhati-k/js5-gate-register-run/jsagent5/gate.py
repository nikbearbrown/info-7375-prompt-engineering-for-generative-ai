"""The gate. Every rule here comes from APPROVAL.md (Arundhati's answers, commit 3f6c3e4e, 2026-12-11).

  §1 expiry 24 h            -> TTL
  §2 only me                -> OWNER; the yes must also type the first 8 characters of the fingerprint
  §3 everything shown       -> fingerprint() over every field of the proposal + a hash of each posting's text
  §4 refuse/defer/escalate  -> triage()
  §6 10 per sitting         -> BUDGET; the rest go to next_batch
  CONTROLLED-FAILURE        -> authorize() runs C-LIVE (a new GET) on every item at act time; one gone = blocked
  review F1, F2, F8b (12-11) -> G7 posting text re-hashed at act time; G6 official https host per board; acronyms
                                case-sensitive (evidence/review/01, reproduced by Arundhati in evidence/review/02)

"Allowed" means only: these URLs may be opened by Arundhati herself. The gate never applies, emails, messages or
logs in, and it never opens a URL.
"""
import hashlib
import json
import re
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

OWNER = "arundhati-k"
TTL = timedelta(hours=24)
BUDGET = 10
DECISIONS = ("approve", "refuse", "defer", "escalate")
MARKERS = ("[ARUNDHATI —", "___", "__%")

REFUSE = re.compile(r"(?i)(security clearance|secret clearance|\bTS/SCI\b|clearance (is )?required|"
                    r"U\.?S\.? citizenship (is )?required|must be a U\.?S\.? citizen|\bU\.?S\.? persons? only\b)")
# Real work-authorization language (not the word 'sponsor' alone: JS4 C-MENTIONS found 'executive sponsor' false hits)
AUTH_WORDS = re.compile(r"(?i)(sponsor(ship)? (a |for )?(visa|work|employment|immigration)|(unable|not able|cannot|do not|"
                        r"don't|will not|won't)\s+(to\s+)?sponsor|visa sponsorship|work authori[sz]ation|"
                        r"authori[sz]ed to work|right to work)")
# Acronyms are case-SENSITIVE (review F8b, 2026-12-11: case-insensitive \bOPT\b escalated "opt in").
AUTH_ACRONYMS = re.compile(r"\b(F-1|F1 (visa|status|student)|CPT|OPT|H-?1B)\b")


class _AuthMatch:
    @staticmethod
    def search(text):
        return AUTH_WORDS.search(text) or AUTH_ACRONYMS.search(text)


AUTH = _AuthMatch
VISA = re.compile(r"(?i)\bvisas?\b")
CARD_CUES = ("mastercard", "card", "amex", "american express", "issuer", "network", "discover", "payments")
PAY = re.compile(r"\$\s?\d[\d,]*(\.\d+)?\s?[kK]?\s*(-|–|—|to)\s*\$?\s?\d")


# Review F2 (2026-12-11): only these job-page hosts may be released, per board, over https.
OFFICIAL_HOSTS = {"stripe": {"stripe.com"}, "figma": {"boards.greenhouse.io", "job-boards.greenhouse.io"},
                  "notion": {"jobs.ashbyhq.com"}}


def official_url(posting_id, url):
    u = urllib.parse.urlparse(url or "")
    return u.scheme == "https" and (u.hostname or "") in OFFICIAL_HOSTS.get(posting_id.split(":", 1)[0], set())


class GateError(Exception):
    pass


def _canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _visa_as_immigration(text):
    """'visa' counts only when its own sentence has no card-network cue (Visa the company is not a visa)."""
    for m in VISA.finditer(text):
        s = text[max(text.rfind(".", 0, m.start()), 0): (text.find(".", m.end()) + 1) or len(text)].lower()
        if not any(c in s for c in CARD_CUES):
            return m
    return None


def triage(item, text):
    """APPROVAL §4, first match wins: refuse > escalate > defer > ready."""
    text = text or ""
    m = REFUSE.search(text)
    if m:
        return "refuse", f"requires {m.group(0)!r}: eligibility I cannot meet"
    m = AUTH.search(text) or _visa_as_immigration(text)
    if m:
        return "escalate", f"work-authorization language {m.group(0)!r}: F-1/CPT fit is for Northeastern OGS to clarify"
    if not PAY.search(text):
        return "defer", "no pay range in the posting: hold until I review whether it is worth pursuing"
    return "ready", "no refuse/escalate/defer rule matched"


def fingerprint(proposal):
    """sha256 of everything in the proposal except the fingerprint field itself (APPROVAL §3: everything shown)."""
    return _sha(_canon({k: v for k, v in proposal.items() if k != "fingerprint"}))


def make_proposal(build, texts, now, ttl=TTL, budget=BUDGET, planted=()):
    """build: proposal.build() output. texts: {posting id: plain text}. now: aware datetime.
    planted: items placed on the shortlist on purpose, past filter and triage (controlled failure only; labelled in
    scope so the fingerprint and the review sheet both show it)."""
    routed = {"ready": [], "refuse": [], "escalate": [], "defer": []}
    for it in build["items"]:
        t = texts.get(it["id"], "")
        d, why = triage(it, t)
        routed[d].append(dict(it, text_sha256=_sha(t), gate_reason=why))
    ready = sorted(routed["ready"], key=lambda x: (-x["rank"], x["id"]))
    ready = [dict(it, text_sha256=_sha(texts.get(it["id"], "")), gate_reason="PLANTED on purpose: bypasses filter and "
                  "triage") for it in planted] + ready
    scope = dict(build["scope"], planted=[it["id"] for it in planted]) if planted else build["scope"]
    p = {
        "kind": "js5-proposal",
        "owner": OWNER,
        "scope": scope,
        "created_at": now.isoformat(),
        "expires_at": (now + ttl).isoformat(),
        "attention_budget": budget,
        "items": ready[:budget],
        "next_batch": ready[budget:],
        "refused": routed["refuse"],
        "escalated": routed["escalate"],
        "deferred": routed["defer"],
        "filter_counts": build["counts"],
    }
    p["fingerprint"] = fingerprint(p)
    return p


def _check_contents(proposal):
    if fingerprint(proposal) != proposal.get("fingerprint"):
        return "fingerprint does not match contents (proposal edited after it was made)"
    return None


def record_decision(proposal, decision, approver, typed, now, log_path, note=""):
    """Append one decision to the approvals log. Raises GateError and writes nothing if the predicate fails."""
    if decision not in DECISIONS:
        raise GateError(f"unknown decision {decision!r}")
    if approver != OWNER:
        raise GateError(f"{approver!r} may not decide: only {OWNER} (APPROVAL §2)")
    bad = _check_contents(proposal)
    if bad:
        raise GateError(bad)
    if typed != proposal["fingerprint"][:8]:
        raise GateError(f"typed fingerprint prefix {typed!r} does not match: look at the proposal you are deciding on")
    if now >= datetime.fromisoformat(proposal["expires_at"]):
        raise GateError(f"proposal expired at {proposal['expires_at']}: build a new one")
    rec = {"fingerprint": proposal["fingerprint"], "decision": decision, "approver": approver,
           "at": now.isoformat(), "expires_at": proposal["expires_at"], "scope": proposal["scope"], "note": note}
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(_canon(rec) + "\n")
    return rec


def read_log(log_path):
    p = Path(log_path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def authorize(proposal, log_path, now, live):
    """The act step. live(posting_id) -> C-LIVE result dict. Returns status allowed|blocked, reasons, open list.
    G1-G4 are checked first; C-LIVE (network) runs only if they all pass."""
    reasons, checks = [], []
    bad = _check_contents(proposal)
    if bad:
        reasons.append("G1 " + bad)
    fp = fingerprint(proposal)
    mine = [r for r in read_log(log_path) if r.get("fingerprint") == fp]
    last = mine[-1] if mine else None
    if last is None:
        reasons.append(f"G1 no approval for this fingerprint {fp[:8]}: the proposal changed or was never approved")
    elif last["decision"] != "approve":
        reasons.append(f"G1 latest decision for {fp[:8]} is {last['decision']!r} ({last['at']})")
    else:
        if last.get("approver") != OWNER:
            reasons.append(f"G2 approver {last.get('approver')!r} is not {OWNER}")
        if now >= datetime.fromisoformat(last["expires_at"]):
            reasons.append(f"G3 approval expired at {last['expires_at']}")
        if last.get("scope") != proposal["scope"]:
            reasons.append("G4 approval scope differs from proposal scope")
    if not reasons:
        for it in proposal["items"]:
            if not official_url(it["id"], it["url"]):  # G6, review F2
                reasons.append(f"G6 {it['id']}: {it['url']!r} is not an official job-page host for its board")
        for it in proposal["items"]:
            c = dict(live(it["id"]))
            text = c.pop("text", None)
            c["text_sha256_now"] = _sha(text) if text is not None else None
            checks.append(c)
            if c["verdict"] != "pass":
                reasons.append(f"G5 C-LIVE {c['verdict']} for {it['id']}: {c['detail']}")
            elif text is None:  # G7, review F1: fail closed
                reasons.append(f"G7 {it['id']}: live check returned no text, cannot confirm text unchanged since approval")
            elif c["text_sha256_now"] != it.get("text_sha256"):
                reasons.append(f"G7 {it['id']}: posting text changed since approval "
                               f"({str(it.get('text_sha256'))[:12]} -> {c['text_sha256_now'][:12]}); needs a fresh proposal and yes")
    status = "blocked" if reasons else "allowed"
    return {"status": status, "fingerprint": fp, "at": now.isoformat(), "reasons": reasons, "live_checks": checks,
            "open": [] if reasons else [i["url"] for i in proposal["items"]]}


def open_markers(paths):
    """Lines in Arundhati's files that are still unanswered. The CLI refuses to build or approve while any remain."""
    out = []
    for p in paths:
        for n, line in enumerate(Path(p).read_text(encoding="utf-8").splitlines(), 1):
            if any(m in line for m in MARKERS):
                out.append(f"{Path(p).name}:{n}: {line.strip()[:80]}")
    return out
