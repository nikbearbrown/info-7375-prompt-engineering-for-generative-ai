"""What rule MS-1 actually keeps, measured over every scenario bundle.

Run it; it prints a table and, with --json, writes the file that
eval/SELECTION-RULE.md §4c cites.

    python3 scripts/ms1_coverage.py
    python3 scripts/ms1_coverage.py --json evidence/context/ms1-coverage-corrected-ceiling.json

WHY THIS FILE EXISTS. §4a and §4b of eval/SELECTION-RULE.md report coverage
percentages that were produced by a measurement nobody wrote down. §4b's
retention band does not reproduce (§4c says so), and the reason it cannot be
adjudicated is that there is no script to re-run. One is not supposed to have
to take a number on faith in a project whose whole argument is that numbers
need provenance. So the measurement lives here, in the repository, and the
numbers in §4c are whatever this prints.

It reads only ``faults/scenarios/*/`` and calls ``eval.baseline.select_subset``
directly -- the same function both experiment-B arms use. It writes nothing
except the file named by --json, and it never touches evidence/runs/.

RETENTION IS THREE DIFFERENT NUMBERS and this script reports all three, named,
because reporting one of them as "retention" is how §4b became unreproducible:

  by_line        kept log LINES / total log lines
  by_log_char    kept log CHARACTERS / total log characters
  by_bundle_char kept characters / all bundle characters, deploys and traces
                 included -- the denominator MS-1's budget is actually spent against
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from eval import baseline  # noqa: E402

SCENARIO_DIR = os.path.join("faults", "scenarios")

#: The configurations §4c reports. The first two are not real configurations: they
#: are the budgets §4a and §4b were measured at, kept so that those sections can be
#: checked against this script line for line rather than taken on assertion.
CONFIGS = [
    ("65000-as-measured-in-4a", None, 65000),
    ("8192-old-ceiling-4096", None, 5460),
    ("8192", 8192, None),
    ("16384", 16384, None),
    ("32768", 32768, None),
    ("65536", 65536, None),
    ("98304", 98304, None),
]


def scenario_dirs(root=ROOT):
    base = os.path.join(root, SCENARIO_DIR)
    return [
        (name, os.path.join(base, name))
        for name in sorted(os.listdir(base))
        if os.path.isdir(os.path.join(base, name))
    ]


def _bundle_chars(bundle):
    """Every character MS-1's budget is spent against, logs and traces and deploys."""
    total = sum(len(line) + 1 for entry in bundle["logs"] for line in entry["lines"])
    total += sum(len(item["text"]) for item in bundle["traces"])
    if bundle["deploys"]:
        total += len(bundle["deploys"]["text"])
    return total


def measure_one(bundle_dir, budget_chars):
    bundle, problems = baseline.read_bundle(bundle_dir)
    if problems:
        raise SystemExit("cannot measure %s: %s" % (bundle_dir, "; ".join(problems)))
    subset, manifest = baseline.select_subset(bundle, budget_chars)

    lines_total = sum(len(e["lines"]) for e in bundle["logs"])
    lines_kept = sum(v["lines_kept"] for v in manifest["logs"].values())
    log_chars_total = manifest["log_chars_original"]
    log_chars_kept = manifest["log_chars_kept"]

    kept_chars = log_chars_kept
    kept_chars += sum(len(t["text"]) for t in subset["traces"])
    if subset["deploys"]:
        kept_chars += len(subset["deploys"]["text"])
    bundle_chars = _bundle_chars(bundle)

    tiers = manifest["tier_counts"]
    return {
        "lines": lines_total,
        "kept": lines_kept,
        "log_chars": log_chars_total,
        "log_chars_kept": log_chars_kept,
        "bundle_chars": bundle_chars,
        "bundle_chars_kept": kept_chars,
        "tier1": tiers["tier1_error_total"],
        "tier1_kept": tiers["tier1_error_kept"],
        "tier2": tiers["tier2_warn_total"],
        "tier2_kept": tiers["tier2_warn_kept"],
        "traces_included": len(manifest["traces_included"]),
        "traces_skipped": len(manifest["traces_skipped"]),
        "deploys_included": manifest["deploys_included"],
        "budget_exceeded": manifest["budget_exceeded"],
        "by_line_pct": _pct(lines_kept, lines_total),
        "by_log_char_pct": _pct(log_chars_kept, log_chars_total),
        "by_bundle_char_pct": _pct(kept_chars, bundle_chars),
    }


def _pct(part, whole):
    return None if not whole else round(100.0 * part / float(whole), 1)


def measure_config(name, num_ctx, budget_chars, root=ROOT):
    if budget_chars is None:
        budget_chars = baseline.derive_budget_chars(num_ctx)
    per_scenario = {}
    for scenario, path in scenario_dirs(root):
        per_scenario[scenario] = measure_one(path, budget_chars)

    def span(key):
        values = [v[key] for v in per_scenario.values() if v[key] is not None]
        return (min(values), max(values)) if values else (None, None)

    losing = sorted(s for s, v in per_scenario.items()
                    if v["tier1"] > 0 and v["tier1_kept"] < v["tier1"])
    zero_tier1 = sorted(s for s, v in per_scenario.items() if v["tier1"] == 0)
    line_lo, line_hi = span("by_line_pct")
    char_lo, char_hi = span("by_log_char_pct")
    bun_lo, bun_hi = span("by_bundle_char_pct")
    return {
        "num_ctx": num_ctx,
        "budget_chars": budget_chars,
        "context_ceiling_tokens": (None if num_ctx is None
                                   else baseline.context_ceiling_tokens(num_ctx)),
        "prompt_char_budget": (None if num_ctx is None
                               else baseline.prompt_char_budget(num_ctx)),
        "scenarios": len(per_scenario),
        "log_lines_total": sum(v["lines"] for v in per_scenario.values()),
        "log_lines_kept": sum(v["kept"] for v in per_scenario.values()),
        "retention_by_line_pct": [line_lo, line_hi],
        "retention_by_log_char_pct": [char_lo, char_hi],
        "retention_by_bundle_char_pct": [bun_lo, bun_hi],
        "tier1_total": sum(v["tier1"] for v in per_scenario.values()),
        "tier1_kept": sum(v["tier1_kept"] for v in per_scenario.values()),
        "tier2_total": sum(v["tier2"] for v in per_scenario.values()),
        "tier2_kept": sum(v["tier2_kept"] for v in per_scenario.values()),
        "scenarios_losing_tier1": losing,
        "zero_tier1_scenarios": zero_tier1,
        "per_scenario": per_scenario,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", dest="out", help="write the full measurement here")
    parser.add_argument("--root", default=ROOT)
    args = parser.parse_args(argv)

    report = {
        "measured_by": "scripts/ms1_coverage.py",
        "rule": baseline.SELECTION_RULE_ID,
        "render_overhead": baseline.PROMPT_RENDER_OVERHEAD,
        "note": (
            "Budgets derive from agent.model.input_token_ceiling (num_ctx - num_predict), "
            "not num_ctx/2. Retention is reported three ways because it is three numbers."
        ),
        "configs": {},
    }
    header = ("config", "budget", "by line", "by log char", "tier-1", "losing t1")
    print("%-22s %9s %13s %13s %9s %10s" % header)
    for name, num_ctx, budget in CONFIGS:
        result = measure_config(name, num_ctx, budget, root=args.root)
        report["configs"][name] = result
        print("%-22s %9d %6.1f-%-6.1f %6.1f-%-6.1f %4d/%-4d %10d" % (
            name, result["budget_chars"],
            result["retention_by_line_pct"][0], result["retention_by_line_pct"][1],
            result["retention_by_log_char_pct"][0], result["retention_by_log_char_pct"][1],
            result["tier1_kept"], result["tier1_total"],
            len(result["scenarios_losing_tier1"]),
        ))

    if args.out:
        path = args.out if os.path.isabs(args.out) else os.path.join(args.root, args.out)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, sort_keys=True)
            handle.write("\n")
        print("\nwrote %s" % path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
