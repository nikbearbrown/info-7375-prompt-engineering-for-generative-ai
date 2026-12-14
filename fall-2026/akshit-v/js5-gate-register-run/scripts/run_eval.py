"""Run the evaluation set (eval/cases.json, committed before this ran) through the gate's own decision code.

    python -B scripts/run_eval.py
Real cases: the posting as saved on 2026-12-06, its filter result, a live check of its own URL TODAY
(Greenhouse, Lever), and Claude readings. CONSTRUCTED cases: no URL exists, so liveness is labeled
"CONSTRUCTED: assumed live" and only the later checks are tested. Each case's decision is compared with
'expect', and each component check with its stated value. Writes eval/results.json and eval/REPORT.md.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent5 import eligibility as el, evidence as ev, filter as flt, liveness, policy, providers  # noqa: E402
from agent5.fetch import LiveTransport  # noqa: E402

# Saved board responses, newest first: a posting that had closed by 2026-12-06 (the dead case) is only in 2026-11-24's.
SAVED = [(ROOT / "out" / "runs" / "20261206T135829Z" / "evidence", "_try1.json"),
         (ROOT / "out" / "evidence" / "20261125T023341Z", "_try1.json")]
BOARDS = ("greenhouse:figma", "lever:spotify", "ashby:snowflake")


def saved_postings() -> dict:
    out = {}
    for folder, suffix in reversed(SAVED):                 # older first, so the newer copy wins
        for key in BOARDS:
            ats, b = key.split(":")
            data = json.loads((folder / f"{ats}_{b}{suffix}").read_bytes())
            raw = {str(j["id"]): j for j in (data if ats == "lever" else data["jobs"])}
            for p in providers.parse(ats, data, b):
                out[p["id"]] = ({**p, "board": key}, raw[p["id"].split(":")[-1]])
    return out


def components(text: str) -> dict:
    t = el.us_norm(text)
    sent = next((s for s in ev.sentences(text) if "sponsor" in s.lower()), "")
    return {"sponsorship_rule_v2": el.sponsorship_rule_v2(t),
            "js4_does_not_say_check": ev.check_sponsorship({"value": "does_not_say", "quote": ""}, text)["status"],
            "js4_rule_on_the_sentence": ev.sponsorship_rule(sent) if sent else None}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    cases = json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))["cases"]
    saved = saved_postings()
    template = (ROOT / "prompts" / "claims_v1.md").read_text(encoding="utf-8")
    results, sessions = [], 0
    for i, c in enumerate(cases, 1):
        if c["kind"] == "real":
            p, raw = saved[c["id"]]
            fres = flt.apply(p, flt.CURRENT)
            lv = liveness.check([p["id"]], [], {}, LiveTransport(), cap=1, deadline=float("inf"))[p["id"]] \
                if p["board"] in el.SCOPE or c.get("component", {}).get("live") else None
        else:
            p = {"id": f"{c['posting']['board']}:CONSTRUCTED-{i}", "url": None, **c["posting"]}
            raw, fres = {}, flt.apply(p, flt.CURRENT)
            lv = {"label": "live", "status": 200, "url": "CONSTRUCTED: assumed live (no URL)"}
        trials = []
        for _ in range(c.get("claude_trials", 0)):
            sessions += 1
            trials.append(ev.read_posting(p, template))
        reading = next((t["reading"] for t in trials if t["reading"]), None)
        d = el.decide(p, raw, fres, lv, reading)
        comp = components(p["content_text"])
        comp.update({"live": lv["label"] if lv else None, "escalated": d["decision"] == "escalate",
                     "pay_status": d["claims"].get("pay", {}).get("status"),
                     "claude_sponsorship": [t["reading"]["sponsorship"]["value"] if t["reading"] else None for t in trials]})
        checks = {}
        for k, want in (c.get("component") or {}).items():
            got = comp[k]
            checks[k] = {"want": want, "got": got,
                         "pass": all(v == want for v in got) if isinstance(got, list) and got else got == want}
        ok = d["decision"] == c["expect"] and (c.get("rule") is None or d["rule"] == c["rule"])
        results.append({"name": c["name"], "kind": c["kind"], "id": p["id"], "expect": c["expect"], "decision": d["decision"],
                        "rule": d["rule"], "why": d["why"], "decision_as_expected": ok, "components": checks,
                        "claude_trials": [{"value": t["reading"]["sponsorship"]["value"] if t["reading"] else None,
                                           "quote": t["reading"]["sponsorship"]["quote"] if t["reading"] else None,
                                           "session_id": t["session_id"], "rejection": t["rejection"]} for t in trials],
                        "filter": {k: fres[k] for k in ("verdict", "score")}, "live": lv})
        print(f"{'OK ' if ok and all(x['pass'] for x in checks.values()) else 'XX '} {c['name'][:55]:55} expect {c['expect']:8} got "
              f"{d['decision']:8} ({d['rule']})  {'; '.join(f'{k}={v['got']}' for k, v in checks.items() if not v['pass'])}")
    skipped = sum(r["decision"] == "skip" for r in results)
    rec = {"cases": len(results), "claude_sessions": sessions, "skip_rate": round(skipped / len(results), 4),
           "decisions": dict(Counter(r["decision"] for r in results)),
           "decisions_as_expected": sum(r["decision_as_expected"] for r in results),
           "components_passed": sum(x["pass"] for r in results for x in r["components"].values()),
           "components_total": sum(len(r["components"]) for r in results), "results": results}
    policy.write_bytes(ROOT / "out" / "eval" / (sys.argv[1] if len(sys.argv) > 1 else "results.json"), (json.dumps(rec, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"\nskip rate on the evaluation set: {skipped}/{len(results)} = {rec['skip_rate']:.0%}; decisions as expected "
          f"{rec['decisions_as_expected']}/{len(results)}; component checks passed {rec['components_passed']}/{rec['components_total']}; "
          f"Claude sessions {sessions}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
