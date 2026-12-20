"""Planted-ambiguity evaluation (CONTRACT.md §11).

Five vague variants (one per clause) and five meaning-preserving controls, frozen before any
judge run. Each variant is the v0 rubric with one clause cell replaced. Every variant runs the
loop's survey (all unresolved clauses probed; cards drafted, none awaiting a decision) in its
own run folder. A hit is a WORDING card on the seeded clause; a false flag is a WORDING card on
a control's clause that the v0 baseline did not produce. Pass: 5/5 hits AND 0/5 false flags on
a complete set. Unchanged clauses reuse cached verdicts (same prompt hash), so each variant
mostly costs the changed clause. Vague cases run before controls, so if the budget bites the
controls are the ones left incomplete, and the output says exactly what ran.
"""
import json
import sys
from pathlib import Path

from .canon import sha256_hex
from .inputs import InputError, Rubric, load_dataset, project_relative
from .ledger import Ledger, LedgerError
from .loop import BUDGET, BudgetExhausted, Engine, Refused, default_live_cap, survey
from .policy import GuardedReader, GuardedWriter, PolicyDenied
from .providers import FixtureProvider, make_provider

PASS_BAR = {"hits": 5, "false_flags": 0, "of": 5}


def load_cases(path, rubric):
    raw = Path(path).read_bytes()
    spec = json.loads(raw.decode("utf-8"))
    if spec.get("pass_bar") != PASS_BAR:
        raise Refused("pass_bar must be %s (frozen in CONTRACT.md §11)" % json.dumps(PASS_BAR))
    cases = spec.get("cases")
    if not isinstance(cases, list) or len(cases) != 10:
        raise Refused("cases must list exactly 10 cases")
    for kind in ("vague", "control"):
        got = sorted(c.get("clause") for c in cases if c.get("kind") == kind)
        if got != sorted(rubric.ids):
            raise Refused("need exactly one %s case per clause %s, got %s" % (kind, rubric.ids, got))
    ids = [c.get("id") for c in cases]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and i.replace("-", "").isalnum() for i in ids):
        raise Refused("case ids must be unique and alphanumeric (hyphens allowed)")
    for c in cases:
        if c["text"] == rubric.clause(c["clause"]).text:
            raise Refused("case %s is identical to v0" % c["id"])
        rubric.with_clause_text(c["clause"], c["text"])  # raises on '|' or line breaks
    ordered = [c for c in cases if c["kind"] == "vague"] + [c for c in cases if c["kind"] == "control"]
    return spec, ordered, sha256_hex(raw)


def run_planted(data, cases_path, split, provider, out_root, budget=BUDGET, approve_sha=None, out=None):
    out = out or sys.stdout
    try:
        if split != "dev":
            raise Refused("planted evaluation runs on dev only (CONTRACT.md §13); held-out planted is not in the contract")
        ds = load_dataset(data)
        spec, cases, cases_sha = load_cases(cases_path, ds.rubric)
        if approve_sha is not None and approve_sha != cases_sha:
            raise Refused("--approve-sha does not match the cases file (%s)" % cases_sha)
        if provider != "fixture" and spec.get("status") != "FROZEN":
            raise Refused("live planted runs need a FROZEN cases file; this one is %r" % spec.get("status"))
        items = ds.split_ids(split)
        if provider == "fixture":
            prov = FixtureProvider("planted", split_terms=spec.get("fixture_split_terms", []), split_item=items[0])
        else:
            prov = make_provider(provider)
        writer = GuardedWriter(out_root)
        root = writer.path("planted-%s" % split)
        if root.exists():
            raise Refused("%s exists; use a fresh --out-root" % root)
    except (Refused, InputError, ValueError, PolicyDenied, OSError) as e:
        out.write("refused: %s\n" % e)
        return 2

    label = "FIXTURE" if provider == "fixture" else "LIVE"
    out.write("Planted evaluation · %s · split %s (%d items) · cases %s (%s)\n" % (
        label, split, len(items), cases_sha[:12], spec.get("status")))
    if label == "FIXTURE":
        out.write("FIXTURE: judges split by a term list in the cases file, so this checks the plumbing and the "
                  "scoring rule, not Readback's ability to detect ambiguity.\n")
    remaining = budget
    runs = [("v0", None)] + [(c["id"], c) for c in cases]
    outcome = {}
    for run_id, case in runs:
        run_dir = root / run_id
        rubric = ds.rubric if case is None else Rubric(ds.rubric.with_clause_text(case["clause"], case["text"]),
                                                       name="%s.md" % run_id)
        try:
            ledger = Ledger(run_dir / "ledger.jsonl", run_id)
        except LedgerError as e:
            out.write("integrity error: %s\n" % e)
            return 1
        writer.record = ledger.record
        if case is not None:
            writer.write(run_dir / "rubric-variant.md", rubric.raw)
        ledger.append("run.start", {"data_root": project_relative(ds.root), "seeded": case is not None, "split": split, "items": items, "provider": provider,
                                    "label": label, "planted_case": case, "cases_sha256": cases_sha,
                                    "rubric_sha256": rubric.sha256})
        reader = GuardedReader(ds.root, ledger.record, items=ds.items, policy=ds.policy)
        engine = Engine(ds, prov, ledger, reader, max(remaining, 0), writer.root / "cache", None,
                        default_live_cap() if provider != "fixture" else None)
        try:
            reason, cards = survey(engine, writer, run_dir, run_id, rubric, items, 0, stop_at_card=False,
                                   seeded=case is not None)
        except BudgetExhausted:
            reason, cards = "budget_exhausted", []
        except (LedgerError, OSError, InputError, PolicyDenied) as e:
            reason, cards = "run_error", []
            out.write("run error in %s: %s\n" % (run_id, e))
        ledger.append("stop", {"reason": reason, "round": 0, "calls_used": engine.calls, "budget": remaining})
        remaining -= engine.calls
        flagged = sorted({c["clause_id"] for c in cards})
        complete = reason in ("awaiting_human", "nothing_to_ask", "all_clauses_agree")
        card_list = [{"card_id": c["card_id"], "clause": c["clause_id"], "card_sha256": c["card_sha256"],
                      "path": project_relative(run_dir / "cards" / ("%s.json" % c["card_id"])),
                      "label": c.get("label", "SEEDED" if case is not None else "BASELINE")} for c in cards]
        outcome[run_id] = {"stop": reason, "complete": complete, "wording_cards": flagged, "calls": engine.calls,
                           "cards": card_list}

    base = outcome["v0"]
    rows = []
    hits = false_flags = 0
    for c in cases:
        o = outcome[c["id"]]
        complete = o["complete"] and base["complete"]
        if c["kind"] == "vague":
            res = "hit" if complete and c["clause"] in o["wording_cards"] else ("incomplete" if not complete else "miss")
            hits += res == "hit"
        else:
            new = c["clause"] in o["wording_cards"] and c["clause"] not in base["wording_cards"]
            res = "incomplete" if not complete else ("false_flag" if new else "clean")
            false_flags += res == "false_flag"
        rows.append({"id": c["id"], "kind": c["kind"], "clause": c["clause"], "result": res,
                     "wording_cards": o["wording_cards"], "stop": o["stop"], "calls": o["calls"],
                     "cards": o["cards"]})
    complete_set = all(r["result"] != "incomplete" for r in rows)
    passed = complete_set and hits == PASS_BAR["hits"] and false_flags == PASS_BAR["false_flags"]
    result = {"label": label, "split": split, "items": items, "cases_sha256": cases_sha,
              "cases_status": spec.get("status"), "pass_bar": PASS_BAR, "baseline_v0": base, "cases": rows,
              "hits": hits, "false_flags": false_flags, "complete_set": complete_set, "pass": passed,
              "calls_used": budget - remaining, "budget": budget}
    writer.write_json(root / "result.json", result)
    out.write("  %-12s %-8s %-6s %-11s %s\n" % ("case", "kind", "clause", "result", "wording cards"))
    out.write("  %-12s %-8s %-6s %-11s %s\n" % ("v0", "baseline", "-", base["stop"], ",".join(base["wording_cards"]) or "-"))
    for r in rows:
        out.write("  %-12s %-8s %-6s %-11s %s\n" % (r["id"], r["kind"], r["clause"], r["result"],
                                                  ",".join(r["wording_cards"]) or "-"))
    for r in [dict(base, id="v0")] + rows:
        for c in r["cards"]:
            out.write("  card %-12s %s %s %s · card_sha256 %s\n" % (r["id"], c["label"], c["card_id"], c["path"],
                                                                  c["card_sha256"]))
    out.write("Cards on variants are SEEDED: the rubric was made vague on purpose. Nothing here was gated.\n")
    out.write("hits %d/5 · false flags %d/5 · complete set: %s · %s (%s) · calls used %d of %d\n" % (
        hits, false_flags, "yes" if complete_set else "no", "PASS" if passed else "FAIL", label,
        budget - remaining, budget))
    return 0
