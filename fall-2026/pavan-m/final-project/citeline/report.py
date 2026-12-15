"""Scoring a loop run. The three checks the professor asked for are scored SEPARATELY:
cause correctness, citation support, and appropriate abstention."""


def score(summary: dict, keys: dict) -> dict:
    runs = [(iid, r) for iid, rs in summary["incidents"].items() for r in rs]
    answerable = [(i, r) for i, r in runs if keys[i]["cause"] != "insufficient_evidence"]
    ablated = [(i, r) for i, r in runs if keys[i]["cause"] == "insufficient_evidence"]

    def frac(pairs, test):
        hits = sum(1 for _, r in pairs if test(r))
        return {"hits": hits, "of": len(pairs)}

    ok = lambda r, k: bool(r.get("check") and r["check"][k])     # noqa: E731
    per_incident = {}
    for iid, rs in summary["incidents"].items():
        passed = sum(1 for r in rs if r.get("check") and r["check"]["passed"])
        per_incident[iid] = {"cause": keys[iid]["cause"], "kind": keys[iid]["kind"], "runs": len(rs),
                             "passed": passed, "answers": [r["answer"]["cause"] if r["answer"] else "CONTRACT BROKEN" for r in rs],
                             "review": summary["review"].get(iid, [])}
    return {
        "stop_reason": summary["stop_reason"], "calls": summary["calls"],
        "cause_correct": frac(answerable, lambda r: ok(r, "cause")),
        "citation_support": frac(answerable, lambda r: ok(r, "support")),
        "support_when_cause_right": frac([(i, r) for i, r in answerable if ok(r, "cause")], lambda r: ok(r, "support")),
        "grounding": frac(runs, lambda r: ok(r, "grounding")),
        "abstention": frac(ablated, lambda r: ok(r, "abstention")),
        "contract_broken": frac(runs, lambda r: r["contract_broken"]),
        "runs_passed": frac(runs, lambda r: bool(r.get("check") and r["check"]["passed"])),
        "per_incident": per_incident,
    }


def render(sc: dict, title: str) -> str:
    f = lambda d: f"{d['hits']}/{d['of']}" if d["of"] else "n/a"   # noqa: E731
    out = [f"# {title}", "",
           f"stop reason: **{sc['stop_reason']}** · model calls: {sc['calls']}", "",
           "| check (scored separately, per run) | result |", "|---|---|",
           f"| cause correct (answerable incidents) | {f(sc['cause_correct'])} |",
           f"| citation support: cites a decisive line, not only symptoms | {f(sc['citation_support'])} |",
           f"| citation support, counting only runs whose cause is right | {f(sc['support_when_cause_right'])} |",
           f"| appropriate abstention (ablated twins) | {f(sc['abstention'])} |",
           f"| grounding: every cited line exists | {f(sc['grounding'])} |",
           f"| contract broken after retry | {f(sc['contract_broken'])} |",
           f"| runs passing every check | {f(sc['runs_passed'])} |", "",
           "| incident | key | kind | answers (per run) | passed | to human gate |", "|---|---|---|---|---|---|"]
    for iid, p in sc["per_incident"].items():
        out.append(f"| {iid} | {p['cause']} | {p['kind']} | {', '.join(p['answers'])} | {p['passed']}/{p['runs']} | "
                   f"{'; '.join(p['review']) or 'no'} |")
    return "\n".join(out) + "\n"
