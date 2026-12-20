"""Decision rules (CONTRACT.md C1, C2). Pure functions: no I/O, no network, no model.

Ported from opt-countdown v0.2 (lib.mjs, 2026-10-21) with two changes for v1.0:
  * the engine's shared scorer is replaced by explicit rules R9/R10, so every answer has one
    reason code a person can read;
  * R7, the experience rule, is new: it closes break attempt B6 (the scorer said Apply to a role
    the persona could not do). `experience_rule: false` reproduces B6 on purpose.
"""
from __future__ import annotations

from . import common, tools

DECISIONS = ("apply", "network first", "skip", "blocked")


def runway(persona: dict, as_of: str) -> dict:
    v = persona.get("visa") or {}
    try:
        to_end = common.days_between(as_of, v["opt_end_date"])
        left = int(v["unemployment_ceiling"]) - int(v["unemployment_days_used"]) - int(v["buffer_target"])
    except (KeyError, ValueError, TypeError) as e:
        return {"status": "halt", "reason": f"bad-persona-visa ({e})"}
    if to_end <= 0:
        return {"status": "halt", "reason": "opt-end-date-past", "days_to_opt_end": to_end}
    if left <= 0:
        return {"status": "halt", "reason": "unemployment-clock-exhausted-after-buffer", "unemployment_left": left}
    return {"status": "ok", "days": min(to_end, left), "days_to_opt_end": to_end, "unemployment_left": left,
            "binding": "unemployment-clock" if left <= to_end else "opt-end-date", "source": common.SRC_INPUT}


def _num(s):
    try:
        return float(s) if s not in ("", None) else None
    except ValueError:
        return None


def sponsor_strength(row: dict | None, rules: dict) -> dict:
    if not row:
        return {"row": False, "reason": "no-company-row"}
    approvals, rate = _num(row.get("Total Approvals")), _num(row.get("Approval_Rate"))
    if approvals is None or rate is None:
        return {"row": False, "reason": "blank-h1b-fields", "company_name": row.get("company_name")}
    p = round((rate / 100) * min(1.0, approvals / rules["volume_saturation"]), 3)
    return {"row": True, "company_name": row.get("company_name"), "approvals": int(approvals),
            "denials": int(_num(row.get("Total Denials")) or 0), "approval_rate_pct": round(rate, 2), "p": p,
            "tier": "Proven" if p >= rules["proven_p"] else ("Likely" if p >= 0.35 else "Possible"),
            "derivation": f"({rate:.2f}/100) x min(1, {int(approvals)}/{rules['volume_saturation']})"}


def senior_title(title: str, words) -> str | None:
    t = f" {(title or '').lower()} "
    for w in words:
        if f" {w} " in t or t.startswith(f" {w}") or f" {w}," in t or f"/{w}" in t or f"{w}/" in t:
            return w
    return None


def _core(e, persona, employer, sponsor, rules, as_of, lag_shift=0) -> tuple[str, str, dict]:
    info: dict = {}
    if e is None:
        return "blocked", "evidence-missing", info
    age = common.days_between(e["checked_at"], as_of)
    info["evidence_age_days"] = age
    if age > rules["freshness_days"] or age < 0:
        return "blocked", "evidence-stale", info
    status = e.get("http_status")
    if status == 404:
        return "skip", "closed", info
    if status != 200:
        return "blocked", "api-unexpected", info
    if rules.get("page_check"):                 # v1.2: second liveness source
        why = tools.page_conflict(e.get("page_check"))
        info["liveness_sources"] = 2 if e.get("page_check") else 1
        if why:
            info["liveness_conflict"] = why
            return "blocked", "liveness-conflict", info
    facts = e.get("facts") or {}
    excl = facts.get("sponsorship_exclusion") or {}
    if excl.get("matched"):
        info["refusal_phrase"] = excl.get("phrase")
        return "skip", "refuses-sponsorship", info
    s = sponsor_strength(sponsor, rules)
    info["sponsor"] = s
    if not s["row"]:
        return "blocked", "no-sponsor-record", info
    if rules.get("experience_rule", True):
        yrs = (facts.get("years_required") or {}).get("min")
        gap = None if yrs is None else yrs - persona.get("experience_years", 0)
        word = senior_title(e.get("title", ""), rules["senior_title_words"])
        info["experience"] = {"years_required": yrs, "gap": gap, "senior_word": word}
        if (gap is not None and gap > rules["max_years_gap"]) or word:
            return "skip", "too-senior", info
    rw = runway(persona, as_of)
    lag = employer["hiring_lag_days"] + lag_shift
    slack = rw["days"] - lag
    info.update({"runway_days": rw["days"], "hiring_lag_days": lag, "slack": slack})
    if slack < 0:
        return "skip", "timeline", info
    if s["tier"] == "Proven" and slack >= rules["apply_min_slack"]:
        return "apply", "strong-sponsor-room", info
    return "network first", "weak-or-tight", info


def decide(e: dict | None, *, persona: dict, employer: dict, sponsor: dict | None, rules: dict, as_of: str) -> dict:
    decision, reason, info = _core(e, persona, employer, sponsor, rules, as_of)
    k = rules["flip_days"]
    minus = _core(e, persona, employer, sponsor, rules, as_of, -k)[0]
    plus = _core(e, persona, employer, sponsor, rules, as_of, +k)[0]
    return {
        "decision": decision, "reason": reason,
        "fragile": minus != decision or plus != decision,
        f"if_lag_minus_{k}": minus, f"if_lag_plus_{k}": plus,
        "slack": info.get("slack"), "sponsor": info.get("sponsor"), "experience": info.get("experience"),
        "refusal_phrase": info.get("refusal_phrase"), "liveness_conflict": info.get("liveness_conflict"),
        "liveness_sources": info.get("liveness_sources"), "evidence_age_days": info.get("evidence_age_days"),
        "rules_version": rules.get("version"),
        "sources": {"posting": common.SRC_RECORD, "sponsor": common.SRC_RECORD,
                    "hiring_lag": common.SRC_INPUT, "runway": common.SRC_INPUT, "experience_years": common.SRC_INPUT},
    }
