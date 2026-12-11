"""P7 verify: the independent checks of the tool evidence matrix (PLAN.md section 9, EVIDENCE.md).

Each check reads the saved source bytes with js4/sourcetext.py, a lookup answer, or a notes version
file. It imports nothing from the code that produced the claim (js4/claims.py, js3/, jsagent's
posting and providers). The one shared import is jsagent/check.py's raw_ids, JS2's independent
recount, which was written to share nothing with the loop either.

A result is "verified" only when the check's route is not the claim's producing route, and it says
what the check establishes. That is often less than the claim's words: a 200 shows the board served
the posting at that moment, not that the employer is still hiring."""
import datetime
import json
import re

from jsagent import check as js2check
from js4 import sourcetext

RESTRICT_RE = re.compile(r"(?i)\b(?:resid(?:e|es|ing|ency|ent)|must (?:live|be located|be based)|live within|"
                         r"commut\w*|hybrid|on-?site|in[- ]office|in[- ]person|based in|located in|relocat\w*)\b")
OK_PLACES_RE = re.compile(r"(?i)\b(?:boston|massachusetts|, ?MA\b|cambridge, ma|united states|u\.s\.|\bus\b|usa|"
                          r"north america|anywhere|remote)")
BOSTON_RE = re.compile(r"(?i)\bboston\b|massachusetts|, ?MA\b")
EEO_RE = re.compile(r"(?i)discriminat|equal (?:employment )?opportunity|protected (?:class|characteristic|veteran)|"
                    r"without regard to")
PAY_QUOTE_RE = re.compile(r"\$\s?\d|(?i:\b(?:compensation|salary|base pay|pay range)\b)")
OTHER_PLACES_RE = re.compile(r"(?i)\b(?:new york|nyc|san francisco|bay area|seattle|chicago|austin|denver|los angeles|"
                             r"washington|d\.c\.|palo alto|mountain view|london|toronto|singapore|tokyo|sydney|dublin|"
                             r"berlin|paris|tel aviv|bangalore|bengaluru|mumbai|atlanta|miami|dallas|houston|phoenix|"
                             r"portland|philadelphia|pittsburgh|san diego|salt lake|minneapolis|detroit|nashville|"
                             r"raleigh|charlotte|columbus|virginia|california|texas|florida|illinois|colorado|"
                             r"georgia|arizona|oregon|ohio|michigan|minnesota|tennessee|utah|nevada|new jersey|"
                             r"connecticut|maryland|pennsylvania|north carolina|europe|emea|apac|canada|mexico|"
                             r"brazil|india|japan|germany|france|uk|united kingdom|australia)\b")
WIDE_SPONSOR_RE = re.compile(r"(?i)\b(?:sponsor\w*|visas?|h-?1b|work authori[sz]ation|authori[sz]ed to work|"
                             r"employment authori[sz]ation|eligib\w* to work|legally (?:authori[sz]ed|eligible)|"
                             r"right to work|work permits?|immigration|green card|\bopt\b|\bcpt\b|e-verify|"
                             r"u\.?s\.? citizen\w*|citizenship|security clearance)")
MONEY_RE = re.compile(r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*([kK])?\b")
PAY_WORDS_RE = re.compile(r"(?i)\b(?:pay|salary|compensation|base|range|hourly|per hour|annual)\b")


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text) if s.strip()]


def result(claim, outcome, check, establishes, reason="", **evidence):
    return {"claim": claim["id"], "posting": claim["posting"], "type": claim["type"], "result": outcome,
            "check": check, "establishes": establishes, "reason": reason, "evidence": evidence}


def quote_found(ats, job, q):
    f = sourcetext.fields(ats, job)
    if q["field"] == "location":
        return sourcetext.contains(f["location"] or "", q["quote"])
    if q["field"] == "offices":
        return any(sourcetext.contains(x or "", q["quote"]) for x in [f["location"]] + f["other_locations"]) or (
            q["quote"] == "Remote" and ((f["workplace"] or "").lower() == "remote" or f["is_remote"] is True))
    if q["field"] == "title":
        return sourcetext.contains(f["title"] or "", q["quote"])
    if q["field"] == "id":
        return str(job.get("id")) == q["quote"]
    if q["field"] == "employment_type":
        return sourcetext.contains(f["employment"] or "", q["quote"])
    return sourcetext.contains(sourcetext.text(ats, job), q["quote"])


def check_still_listed(claim, ctx):
    name = "lookup: the posting's own endpoint, asked again (P6)"
    if ctx["mode"] == "SEEDED":
        return result(claim, "not-checked", name, "nothing", "seeded: no lookup can be made as that day")
    if ctx["ats"] == "ashby":
        return result(claim, "not-checked", name, "nothing", "list only: Ashby's public API has no single-posting endpoint")
    lk = ctx.get("lookup")
    if lk is None:
        return result(claim, "not-checked", name, "nothing", ctx.get("no_lookup_reason") or "no lookup was made")
    if lk.get("status") == 404:
        return result(claim, "failed", name, "the board no longer serves the posting",
                      f"its own endpoint answered 404 at {lk['asked_at']}: gone", lookup=lk["n"], url=lk["url"])
    if lk.get("status") == 200:
        try:
            body_id = str(json.loads(ctx["lookup_body"]).get("id"))
        except (ValueError, AttributeError):
            body_id = None
        if body_id == str(ctx["id"]):
            return result(claim, "verified", name, f"the board served this posting at {lk['asked_at']} "
                          "(not that the employer is still hiring)", lookup=lk["n"], url=lk["url"])
        return result(claim, "failed", name, "nothing", f"the lookup answered 200 for another id ({body_id})", lookup=lk["n"])
    return result(claim, "not-checked", name, "nothing", f"the lookup answered {lk.get('status') or lk.get('error')}",
                  lookup=lk["n"])


def check_new(claim, ctx):
    name = "recount: jsagent/check.py raw_ids on the saved list bytes, minus the ids in the notes version read"
    ids_today = js2check.raw_ids(ctx["ats"], json.loads(ctx["raw"])) or set()
    before = {r["id"] for r in ctx["notes_read"].get("postings", {}).values() if r.get("board") == ctx["token"]}
    recomputed = str(ctx["id"]) in ids_today and str(ctx["id"]) not in before
    dates = sourcetext.fields(ctx["ats"], ctx["job"])["dates"]
    posted = dates.get("first_published") or dates.get("createdAt") or dates.get("publishedAt")
    prev = ctx.get("board_prev_observed_at")
    # Compared as times, not as text: the two clocks carry different UTC offsets (fixed 2026-11-30).
    try:
        after = None if not (posted and prev) else (datetime.datetime.fromisoformat(posted.replace("Z", "+00:00"))
                                                    > datetime.datetime.fromisoformat(prev.replace("Z", "+00:00")))
    except ValueError:
        after = None
    ev = {"notes_version": ctx["notes_version"], "in_today_ids": str(ctx["id"]) in ids_today,
          "in_notes_before": str(ctx["id"]) in before, "board_date": posted, "previous_check": prev,
          "posted_after_previous_check": after}
    if recomputed != claim["value"]:
        return result(claim, "failed", name, "nothing", f"the recount says new={recomputed}, the claim says {claim['value']}", **ev)
    v = f"v{ctx['notes_version']:04d}"
    if recomputed:
        when = ("the board's own date is after the previous check: newly posted" if after else
                "the board's own date is before the previous check: new to the notes, not newly posted" if after is False
                else "no previous check of this board, so 'newly posted' is not established")
        return result(claim, "verified", name, f"new to notes {v}; {when}", **ev)
    # Fixed after Day 2 (2026-11-30): the first wording said "new to the notes, not newly posted" here too.
    return result(claim, "verified", name, f"already in notes {v}, as the claim says", **ev)


def check_location(claim, ctx):
    name = "quotes in the decoded posting, and a restriction search over the whole posting"
    job, ats = ctx["job"], ctx["ats"]
    missing = [q["quote"][:80] for q in claim.get("quotes", []) if not quote_found(ats, job, q)]
    if missing:
        return result(claim, "failed", name, "nothing", f"quotes not in the posting: {missing}")
    if claim["value"]["label"] != "supported":
        return result(claim, "failed", name, "nothing", f"the filter's own label is {claim['value']['label']}")
    about_pay = [q["quote"][:160] for q in claim.get("supporting", []) if q["field"] == "content" and PAY_QUOTE_RE.search(q["quote"])]
    if about_pay:
        return result(claim, "failed", name, "nothing", "a supporting quote is about pay, not where the job is "
                      "(JS3's false friend 4)", pay_quotes=about_pay)
    f = sourcetext.fields(ats, job)
    home = bool(re.search(r"(?i)\bboston\b|massachusetts", " ".join([f["location"] or ""] + f["other_locations"])))
    elsewhere, unclear = [], []
    for s in sentences(sourcetext.everything(ats, job)):
        if not RESTRICT_RE.search(s):
            continue
        if OTHER_PLACES_RE.search(s) and not BOSTON_RE.search(s):
            # A place other than Boston fails the claim whatever else the sentence says: "remote" or "US" in
            # the same sentence no longer excuses it (review of ee1ce0b, finding 4).
            elsewhere.append(s[:240])
        elif not OK_PLACES_RE.search(s) and not home:
            unclear.append(s[:240])
    if elsewhere:
        return result(claim, "failed", name, "nothing", "the posting ties the work to a place that is not Boston: cannot tell",
                      restrictions=list(dict.fromkeys(elsewhere))[:3])
    if unclear:
        return result(claim, "not-checked", name, "nothing", "sentences about where or how the work is done name no "
                      "place; a person must read them", sentences=list(dict.fromkeys(unclear))[:3])
    return result(claim, "verified", name, "every quote is in the posting and no sentence in it ties the work to "
                  "somewhere other than Boston (the posting's words, not where the job really is)")


def check_sponsorship(claim, ctx):
    name = "the whole posting (every field and section) searched with a wider term list"
    job, ats = ctx["job"], ctx["ats"]
    if claim["value"]["stated"]:
        missing = [q["quote"][:80] for q in claim["quotes"] if not quote_found(ats, job, q)]
        if missing:
            return result(claim, "failed", name, "nothing", f"quotes not in the posting: {missing}")
        return result(claim, "verified", name, "the posting contains these sentences; what they mean for Alex "
                      "is the agent's reading and is not verified")
    hits = [s[:240] for s in sentences(sourcetext.everything(ats, job)) if WIDE_SPONSOR_RE.search(s) and not EEO_RE.search(s)]
    if hits:
        return result(claim, "failed", name, "nothing", "the posting does say something about work authorization",
                      sentences=hits[:3])
    return result(claim, "verified", name, "no sentence anywhere in the posting's saved JSON mentions sponsorship, "
                  "visas, work authorization, citizenship or clearance, apart from non-discrimination text")


def numbers(sentence):
    out = []
    for m in MONEY_RE.finditer(sentence):
        out.append(float(m.group(1).replace(",", "")) * (1000 if m.group(2) else 1))
    return out


def check_pay(claim, ctx):
    name = "the pay sentence found in the decoded posting and its numbers recomputed"
    job, ats = ctx["job"], ctx["ats"]
    text = sourcetext.text(ats, job)
    if claim["value"] is None:
        hits = [s[:200] for s in sentences(text) if MONEY_RE.search(s) and PAY_WORDS_RE.search(s)]
        if hits:
            return result(claim, "failed", name, "nothing", "the posting does state pay", sentences=hits[:2])
        return result(claim, "verified", name, "no sentence in the ad pairs a dollar amount with a pay word")
    q = claim["quotes"][0]["quote"]
    if not sourcetext.contains(text, q):
        return result(claim, "failed", name, "nothing", "the pay sentence is not in the posting")
    nums = numbers(q)
    if len(nums) < 1:
        return result(claim, "failed", name, "nothing", "no dollar amount in the quoted sentence")
    lo, hi = nums[0], (nums[1] if len(nums) > 1 else nums[0])
    v = claim["value"]
    if abs(v["min"] - lo) > 0.5 or abs(v["max"] - hi) > 0.5:
        return result(claim, "failed", name, "nothing", f"the sentence says {lo:g}-{hi:g}, the claim says {v['min']:g}-{v['max']:g}")
    if lo > hi:
        return result(claim, "failed", name, "nothing", f"minimum {lo:g} is above maximum {hi:g}")
    return result(claim, "verified", name, f"the posting states {lo:,.0f}-{hi:,.0f} in this sentence", min=lo, max=hi)


CHECKS = {"still_listed": check_still_listed, "new": check_new, "location": check_location,
          "sponsorship": check_sponsorship, "pay": check_pay}


def verify(claim, ctx):
    r = CHECKS[claim["type"]](claim, ctx)
    if r["check"] == claim["route"]:  # E8: never verified by its own producing route
        r = dict(r, result="failed", reason="the check is the claim's own producing route")
    return r
