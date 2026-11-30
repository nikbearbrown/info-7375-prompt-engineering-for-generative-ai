"""S6, claims for kept postings. OPTIONAL (PLAN v1.1, #9).

The prompt is JS3's `no-field-names` variant, which v1.2 adopted. The template is copied from JS3 commit
6c2dde8's claims.py, so a prompt built here for an unchanged posting is byte-identical to the one JS3 saved.

For each kept posting, in order:
1. REUSE a saved JS3 claim record only when its saved prompt exactly equals the prompt built now for the
   same posting and variant (PLAN v1.1, #8). Existing records carry no source hash, so the prompt is the
   only match.
2. Otherwise, if live calls are allowed and the budget has room, CALL `claude -p` (tools disabled), with a
   timeout equal to the claims stage's remaining time, never more.
3. Otherwise, record a PLANNED SKIP ("skipped: live calls off" or "skipped: budget"). It makes no claim.

Each claim is then labeled by the quote checker against the posting's parsed text:
- supported / contradicted: Claude said so AND the quote is found;
- insufficient: Claude made no claim (it said the posting is silent);
- unverified: Claude said supported or contradicted, but the quote is not found. Never published as supported.
A reply that fails the fixed schema makes every claim of that posting unverified.
"""
import hashlib
import json
import os
import re
import subprocess
import time

CLAUDE = os.environ.get("CLAUDE_BIN", os.path.expanduser(
    "~/Library/Application Support/Claude/claude-code/2.1.331/5cdc5c10ac5c/claude.app/Contents/MacOS/claude"))
VARIANT = "no-field-names"
NO_FIELDS = ('Never include the field names "Title:", "Locations:", or "Description:" in a quote; they are not '
             'part of the posting. ')
CLAIMS = {
    "role": "The job is data, BI, or business analyst work.",
    "seniority": "The job is entry level or junior.",
    "years": "The job requires 2 years of experience or fewer.",
    "location": "The job can be done from the US.",
    "sponsorship": "The employer will sponsor a work visa.",
    "skills": "The job asks for SQL, Python, Tableau, or Excel.",
}
STATUSES = {"supported", "contradicted", "insufficient"}
EXACT = ("The quote must be copied exactly, character for character, from the posting text below: "
         "do not paraphrase, shorten inside, or fix typos. ")
PROMPT = """You check job postings for evidence. Below is one job posting. For each of these six claims, decide:
- "supported": the posting says what the claim says;
- "contradicted": the posting says the opposite;
- "insufficient": the posting is silent or ambiguous on it.

Claims:
{claims}

For "supported" or "contradicted", give one short quote from the posting that shows it. {exact}For \
"insufficient", give an empty quote. Do not decide whether anyone should apply.

Answer with JSON only, no other text, in exactly this shape:
{{"claims": [{{"property": "role", "status": "...", "quote": "..."}}, ...]}}
with one entry for each of: role, seniority, years, location, sponsorship, skills.

POSTING
Title: {title}
Locations: {locations}
{body}"""


def prompt(p):
    return PROMPT.format(claims="\n".join(f"- {k}: {v}" for k, v in CLAIMS.items()), exact=EXACT + NO_FIELDS,
                         title=p["title"], locations="; ".join(dict.fromkeys(p["locations"])) or "not given",
                         body=f"Description:\n{p['text'] or '(none)'}")


def h(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def collapse(s):
    return re.sub(r"\s+", " ", s or "").strip()


def haystack(p):
    return collapse(" \n ".join([p["title"] or "", "; ".join(dict.fromkeys(p["locations"] or [])), p["text"] or ""]))


def found(quote, p):
    q = collapse(quote)
    return bool(q) and q in haystack(p)


def validate(result_text):
    """The reply's claims if it fits the fixed schema exactly, else None."""
    m = re.search(r"\{.*\}", result_text or "", re.S)
    try:
        data = json.loads(m.group(0)) if m else None
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        return None
    out = {}
    for c in data["claims"]:
        if (not isinstance(c, dict) or set(c) != {"property", "status", "quote"} or c["property"] not in CLAIMS
                or c["status"] not in STATUSES or not isinstance(c["quote"], str) or c["property"] in out):
            return None
        out[c["property"]] = c
    return out if set(out) == set(CLAIMS) else None


def label(claims, p):
    if claims is None:
        return {k: {"status": "unverified", "quote": "", "why": "reply failed the schema"} for k in CLAIMS}
    labels = {}
    for k, c in claims.items():
        if c["status"] == "insufficient":
            labels[k] = {"status": "insufficient", "quote": ""}
        elif found(c["quote"], p):
            labels[k] = {"status": c["status"], "quote": c["quote"]}
        else:
            labels[k] = {"status": "unverified", "quote": c["quote"], "why": "quote not found in the posting"}
    return labels


def ask(text, timeout):
    done = subprocess.run([CLAUDE, "-p", text, "--output-format", "json", "--max-turns", "1", "--tools", ""],
                          capture_output=True, text=True, timeout=timeout)
    return json.loads(done.stdout)


def saved_records(tools, folder="baseline/js3_claims/no-field-names"):
    out = {}
    for name in tools.list_dir(folder):
        rec = json.loads(tools.read_text(f"{folder}/{name}"))
        out[rec["key"]] = rec
    return out


def run_claims(tools, trace, run_dir, kept, budgets, live=True, ask=ask, clock=time.monotonic):
    saved = saved_records(tools)
    start, calls, records = clock(), 0, {}
    for p in kept:
        text = prompt(p)
        rec = {"key": p["key"], "variant": VARIANT, "prompt_sha256": h(text), "source_sha256": h(haystack(p))}
        old = saved.get(p["key"])
        remaining = budgets["claims_seconds"] - (clock() - start)
        if old and old["prompt"] == text:
            rec.update(origin="reused: saved JS3 claim, exact prompt match", model=old.get("model"), result=old["result"])
        elif not live:
            rec.update(origin="skipped: live calls off (planned)")
        elif calls >= budgets["claude_calls"]:
            rec.update(origin="skipped: budget (call cap)")
        elif remaining <= 1:
            rec.update(origin="skipped: budget (time cap)")
        else:
            calls += 1
            trace.event("claude call", key=p["key"], timeout=round(remaining, 1), call=calls)
            try:
                out = ask(text, timeout=remaining)
                rec.update(origin="live call", model=sorted(out.get("modelUsage", {})), result=out.get("result"),
                           is_error=out.get("is_error"))
            except subprocess.TimeoutExpired:
                rec.update(origin="live call: timed out", result=None)
            except (ValueError, OSError) as e:
                rec.update(origin=f"live call: failed ({type(e).__name__})", result=None)
        if "result" in rec:
            rec["labels"] = label(validate(rec["result"]), p)
        records[p["key"]] = rec
        status = "skipped" if "labels" not in rec else (
            "unverified" if any(v["status"] == "unverified" for v in rec["labels"].values()) else "checked")
        trace.event("claims", key=p["key"], origin=rec["origin"], result=status)
    tools.write_text(f"{run_dir}/claims.json", json.dumps(records, indent=1) + "\n")
    return records, {"calls": calls, "seconds": round(clock() - start, 1)}
