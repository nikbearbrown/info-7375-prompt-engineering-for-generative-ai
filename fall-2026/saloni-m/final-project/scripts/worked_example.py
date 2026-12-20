"""One full worked example: a dated posting, its exact words, the decision, and the ±15-day shift.

    python3 scripts/worked_example.py greenhouse:pathai:8696764002

Offline, from the v3 snapshot. Prints Markdown for packet/artifact.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from optc import common, rules as R, tools  # noqa: E402

uid = sys.argv[1] if len(sys.argv) > 1 else "greenhouse:pathai:8696764002"
snap = tools.read_json(common.EVAL / "evidence-snapshot-2026-12-20-v3.json")
e = tools.refresh_facts(snap[uid])
persona = tools.read_json(common.CONFIG / "persona.json")
rules = tools.read_json(common.CONFIG / "rules.json")
emp = tools.read_json(common.CONFIG / "employers.json")["employers"][e["board"]]
row = tools.lookup_sponsor(emp["csv_name"])
as_of = e["checked_at"][:10]
d = R.decide(e, persona=persona, employer=emp, sponsor=row, rules=rules, as_of=as_of)
rw = R.runway(persona, as_of)
s = d["sponsor"] or {}
print(f"**Posting:** {e.get('title')} at {e['board']} ({uid}), {e.get('location')}  ")
print(f"**Checked:** Greenhouse API {e['http_status']} at {e['checked_at']}; first published {e.get('first_published')} [record]  ")
print(f"**Exact words kept** (sentences mentioning sponsorship, citizenship or years): "
      + ("; ".join(f'"{x}"' for x in e.get("key_sentences", [])) or "none: the posting does not mention sponsorship") + "  ")
print(f"**Refusal phrase:** {d['refusal_phrase'] or 'none found (not a promise to sponsor)'}  ")
print(f"**Years asked:** {(e['facts']['years_required'] or {}).get('min')} (persona {persona['experience_years']}) [record vs your-input]  ")
print(f"**H-1B record:** {s.get('company_name')}: {s.get('approvals')} approvals, {s.get('approval_rate_pct')}%, p = {s.get('derivation')} = {s.get('p')} → {s.get('tier')} [record]  ")
print(f"**Runway:** min({rw['days_to_opt_end']} days to OPT end, 90 − {persona['visa']['unemployment_days_used']} − {persona['visa']['buffer_target']} = {rw['unemployment_left']}) = **{rw['days']} days** [your-input]  ")
print(f"**Hiring lag guess:** {emp['hiring_lag_days']} days ({emp['band']} band) [your-input] → slack {d['slack']} days  ")
print(f"**Decision:** **{d['decision']}** ({d['reason']}), rules {rules['version']}  ")
print()
print("| hiring-lag guess | slack | decision |\n|---|---|---|")
for k in (-15, 0, 15):
    alt = R._core(e, persona, emp, row, rules, as_of, k)
    print(f"| {emp['hiring_lag_days'] + k} days ({k:+d}) | {rw['days'] - emp['hiring_lag_days'] - k} | {alt[0]} ({alt[1]}) |")
print(f"\nFRAGILE: {d['fragile']}. The answer depends on a guess, not on a record.")
