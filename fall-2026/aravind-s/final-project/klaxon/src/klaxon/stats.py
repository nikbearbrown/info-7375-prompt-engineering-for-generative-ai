"""Statistics on the saved runs (week 9, item 3): how far the evaluation's counts can be trusted.

Worked out offline from the rows klaxon.evaluation reads (evaluation.report): no model is called and nothing runs.

    agreement    each grader (the rule, the judge) against Aravind's labels on the cause: how often they agree,
                 with a 95% Wilson interval, and Cohen's kappa: agreement beyond what the two raters' own mixes of
                 verdicts would give by chance (1 is perfect, 0 is chance, below 0 is worse than chance). First on
                 the labels drawn at random, then on all of them. A 95% interval for kappa by bootstrap: the labeled
                 runs drawn again with replacement, BOOTSTRAP_RESAMPLES times from a fixed seed. Kappa has no value
                 when chance alone would agree every time (both raters gave one and the same verdict throughout);
                 then it says so, and the draws with no value are counted.
    rates        for each model, mode and loop: the runs that named the cause, by their settled verdicts
                 (evaluation.settled), with a 95% Wilson interval. A run not settled is counted apart.
    pass^3       for each case and loop, whether every seed named the cause. A case with a run not settled is
                 counted neither way.
    calibration  each diagnosis's stated confidence against being right (named the cause, by its settled verdict;
                 "partly" counts as not right): the Brier score, the mean of (confidence - right)^2, 0 at best;
                 and the runs by band of confidence, with how many were right in each.

Which labels were drawn at random is not saved with them. It is worked out again from week 8's pick
(evaluation.pick): a run the rule and the judge disagree on, or of a case always picked (the false alarm, missing
deploys), was picked for that; any other labeled run was drawn at random. That holds for the runs of week 8's picks.
Earlier weeks picked by other rules (week 5's and week 6's had no case always picked), so on their runs it is only an
estimate.

Run: python -m klaxon.stats FOLDER... [--show-judge]     (make eval-stats RUNS=... SHOW_JUDGE=1)
"""

from __future__ import annotations

import argparse
import bisect
import math
import random
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

from klaxon import evaluation, judge
from klaxon.agent import loop
from klaxon.agent.tools import clean_text

NAMED = judge.VERDICTS[0]  # "names the cause"
Z95 = 1.959963984540054  # the standard normal quantile for a two-sided 95% interval
BOOTSTRAP_RESAMPLES = 10_000  # DECISIONS, 2026-11-26, default (e)
BOOTSTRAP_SEED = 11
CONFIDENCE_EDGES = (0.6, 0.7, 0.8, 0.9)  # the bands: below 0.6, 0.6 up to 0.7, ..., 0.9 and above
GRADERS = (("rule", "verdict"), ("judge", "judge"))  # each grader, and its verdict's key in a report's row
SUBSETS = ("drawn at random", "all labeled")


def wilson(successes: int, n: int, z: float = Z95) -> tuple[float, float] | None:
    """The Wilson score interval for successes out of n: (low, high). None when there were no trials."""
    if n <= 0:
        return None
    if not 0 <= successes <= n:
        raise ValueError(f"{successes} successes out of {n} trials")
    share = successes / n
    z2 = z * z
    middle = share + z2 / (2 * n)
    spread = z * math.sqrt(share * (1 - share) / n + z2 / (4 * n * n))
    scale = 1 + z2 / n
    return max(0.0, (middle - spread) / scale), min(1.0, (middle + spread) / scale)


def kappa(pairs: Sequence[tuple[str, str]]) -> float | None:
    """Cohen's kappa for two raters' verdicts on the same items: (observed - chance) / (1 - chance), where chance is
    the agreement the raters' own mixes of verdicts would give at random. Worked out in whole numbers, so it is exact.
    None with no items, or when chance is 1: both raters gave one and the same verdict throughout."""
    n = len(pairs)
    if n == 0:
        return None
    agree = sum(1 for first, second in pairs if first == second)
    firsts = Counter(first for first, _ in pairs)
    seconds = Counter(second for _, second in pairs)
    chance = sum(count * seconds[verdict] for verdict, count in firsts.items())  # chance agreement, times n * n
    if chance == n * n:
        return None
    return (agree * n - chance) / (n * n - chance)


def percentile(ordered: Sequence[float], share: float) -> float:
    """The value at share (0 to 1) of an ordered list, by straight-line interpolation between its two nearest ranks."""
    if not ordered:
        raise ValueError("no values")
    place = share * (len(ordered) - 1)
    below = math.floor(place)
    above = math.ceil(place)
    return ordered[below] + (ordered[above] - ordered[below]) * (place - below)


def bootstrap_kappa(
    pairs: Sequence[tuple[str, str]], resamples: int = BOOTSTRAP_RESAMPLES, seed: int = BOOTSTRAP_SEED
) -> dict:
    """A 95% interval for kappa: the items drawn again with replacement, resamples times from a fixed seed, and kappa
    worked out on each draw. The 2.5th and 97.5th percentiles of the draws where kappa has a value, and how many had
    none. With no items, no interval."""
    out: dict = {"low": None, "high": None, "resamples": resamples, "without_value": 0}
    if not pairs:
        return out
    rng = random.Random(seed)
    values = []
    for _ in range(resamples):
        value = kappa(rng.choices(pairs, k=len(pairs)))
        if value is None:
            out["without_value"] += 1
        else:
            values.append(value)
    if values:
        values.sort()
        out["low"], out["high"] = percentile(values, 0.025), percentile(values, 0.975)
    return out


def brier(points: Sequence[tuple[float, bool]]) -> float | None:
    """The Brier score: the mean of (confidence - right)^2, right being 1 or 0. 0 at best. None with no points."""
    if not points:
        return None
    return sum((confidence - (1.0 if right else 0.0)) ** 2 for confidence, right in points) / len(points)


def band_name(index: int, edges: Sequence[float] = CONFIDENCE_EDGES) -> str:
    if index == 0:
        return f"below {edges[0]:g}"
    if index == len(edges):
        return f"{edges[-1]:g} and above"
    return f"{edges[index - 1]:g} up to {edges[index]:g}"


def bands(points: Sequence[tuple[float, bool]], edges: Sequence[float] = CONFIDENCE_EDGES) -> list[dict]:
    """The points by band of stated confidence: in each, how many, their mean confidence, and how many were right."""
    grouped: list[list[tuple[float, bool]]] = [[] for _ in range(len(edges) + 1)]
    for confidence, right in points:
        grouped[bisect.bisect_right(edges, confidence)].append((confidence, right))
    return [
        {
            "band": band_name(index, edges),
            "runs": len(members),
            "mean_confidence": sum(c for c, _ in members) / len(members) if members else None,
            "right": sum(1 for _, right in members if right),
        }
        for index, members in enumerate(grouped)
    ]


def drawn_at_random(row: Mapping) -> bool:
    """Whether week 8's pick (evaluation.pick) drew this labeled run at random: neither a run the rule and the judge
    disagree on, nor one of a case it always picks."""
    return not row["graders_disagree"] and row["case"] not in evaluation.ALWAYS_PICKED


def _confidence(row: Mapping) -> float | None:
    value = row.get("confidence")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        return None
    return float(value)


def agreement(rows: Sequence[Mapping]) -> list[dict]:
    """Each grader against Aravind's labels on the cause, on the labels drawn at random and then on all of them."""
    labeled = [row for row in rows if row["not_run"] is None and row["aravind"] is not None]
    subsets = {SUBSETS[0]: [row for row in labeled if drawn_at_random(row)], SUBSETS[1]: labeled}
    out = []
    for grader, key in GRADERS:
        for name, subset in subsets.items():
            pairs = [(row[key], row["aravind"]) for row in subset if row[key] in judge.VERDICTS]
            agree = sum(1 for theirs, his in pairs if theirs == his)
            out.append(
                {
                    "grader": grader,
                    "labels": name,
                    "labeled": len(subset),
                    "compared": len(pairs),
                    "no_verdict": len(subset) - len(pairs),
                    "agree": agree,
                    "agree_interval": wilson(agree, len(pairs)),
                    "kappa": kappa(pairs),
                    "kappa_interval": bootstrap_kappa(pairs),
                }
            )
    return out


def loops(rows: Sequence[Mapping]) -> list[dict]:
    """For each model, mode and loop: the runs that named the cause, pass^3 by case, and calibration."""
    groups: dict[tuple, list[Mapping]] = {}
    for row in rows:
        groups.setdefault((row["model"] or "unknown", row["mode"], row["loop_kind"]), []).append(row)
    out = []
    for (model, mode, kind), members in sorted(groups.items(), key=lambda item: _order(item[0])):
        ran = [row for row in members if row["not_run"] is None]
        verdicts = [(row, evaluation.settled(row)) for row in ran]
        settled = [(row, verdict) for row, verdict in verdicts if verdict is not None]
        named = sum(1 for _, verdict in settled if verdict == NAMED)
        by_case: dict[str, list[str | None]] = {}
        for row, verdict in verdicts:
            by_case.setdefault(row["case"], []).append(verdict)
        cases = {name: _passed_all(found) for name, found in by_case.items()}
        points = [(c, verdict == NAMED) for row, verdict in settled if (c := _confidence(row)) is not None]
        out.append(
            {
                "model": model,
                "mode": mode,
                "loop_kind": kind,
                "runs": len(members),
                "ran": len(ran),
                "settled": len(settled),
                "unsettled": len(ran) - len(settled),
                "named": named,
                "named_interval": wilson(named, len(settled)),
                "cases": cases,
                "passed_all": sum(1 for passed in cases.values() if passed is True),
                "cases_settled": sum(1 for passed in cases.values() if passed is not None),
                "seeds_per_case": sorted({len(found) for found in by_case.values()}),
                "with_confidence": len(points),
                "brier": brier(points),
                "bands": bands(points),
            }
        )
    return out


def _passed_all(verdicts: Sequence[str | None]) -> bool | None:
    """True when every run of the case named the cause; None when one is not settled and none failed; else False."""
    if any(verdict is not None and verdict != NAMED for verdict in verdicts):
        return False
    if any(verdict is None for verdict in verdicts):
        return None
    return bool(verdicts)


def _order(key: tuple) -> tuple:
    model, mode, kind = key
    return (model, str(mode), loop.LOOPS.index(kind) if kind in loop.LOOPS else len(loop.LOOPS), str(kind))


def report(paths: Sequence[Path], show_judge: bool = False) -> dict:
    """The statistics on these saved runs. Like evaluation.report, the judge's verdict on a run Aravind has not
    labeled is held back unless show_judge, so such a run is not settled."""
    found = evaluation.report(paths, show_judge)
    rows = found["runs"]
    return {
        "label": (
            "Worked out offline from saved runs by klaxon.stats, from the rows klaxon.evaluation reads: no model was"
            " called and nothing was run. Which labels were drawn at random is worked out again from week 8's pick."
        ),
        "from": found["from"],
        "made_at_utc": found["made_at_utc"],
        "judge_held_back": found["judge_held_back"],
        "runs": len(rows),
        "bootstrap": {"resamples": BOOTSTRAP_RESAMPLES, "seed": BOOTSTRAP_SEED},
        "agreement": agreement(rows),
        "loops": loops(rows),
    }


def _share(value: float | None) -> str:
    return "-" if value is None else f"{100 * value:.1f}%"


def _interval(found: tuple[float, float] | None) -> str:
    return "-" if found is None else f"{_share(found[0])} to {_share(found[1])}"


def _kappa(value: float | None) -> str:
    return "no value" if value is None else f"{value:.3f}"


def _cell(text: object) -> str:
    return clean_text(str(text), 300).replace("|", "/")


def markdown(found: Mapping) -> str:
    lines = [
        "# Statistics on saved runs",
        "",
        found["label"],
        "",
        f"From {', '.join(found['from'])}: {found['runs']} runs. Made {found['made_at_utc']}.",
    ]
    if found["judge_held_back"]:
        lines.append(
            f"The judge's verdict is held back on {found['judge_held_back']} runs Aravind has not labeled, so they are"
            " not settled (SHOW_JUDGE=1 counts them)."
        )
    boot = found["bootstrap"]
    lines += [
        "",
        "## Each grader against Aravind's labels, on the cause",
        "",
        f"Kappa's interval: {boot['resamples']:,} bootstrap draws, seed {boot['seed']}. A verdict the grader did not"
        ' give (the judge\'s "no verdict") is left out of its pairs.',
        "",
        "| Grader | Labels | Compared | Agree | 95% interval | Kappa | Kappa's 95% interval | Draws with no kappa |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in found["agreement"]:
        span = item["kappa_interval"]
        kappa_span = "-" if span["low"] is None else f"{span['low']:.3f} to {span['high']:.3f}"
        drawn = "-" if not item["compared"] else f"{span['without_value']:,} of {span['resamples']:,}"
        lines.append(
            f"| {item['grader']} | {item['labels']} ({item['labeled']}) | {item['compared']} |"
            f" {item['agree']} | {_interval(item['agree_interval'])} | {_kappa(item['kappa'])} | {kappa_span} |"
            f" {drawn} |"
        )
    lines += [
        "",
        "## Each loop, by its settled verdicts",
        "",
        "Named: runs that named the cause, of the runs settled. pass^3: cases where every seed named the cause, of"
        " the cases settled. Brier: stated confidence against naming the cause (0 at best).",
        "",
        "| Model | Mode | Loop | Ran | Not settled | Named | 95% interval | pass^3 | Brier |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for item in found["loops"]:
        seeds = "/".join(str(n) for n in item["seeds_per_case"])
        lines.append(
            f"| {_cell(item['model'])} | {_cell(item['mode'])} | {_cell(item['loop_kind'])} | {item['ran']} |"
            f" {item['unsettled']} | {item['named']} of {item['settled']} | {_interval(item['named_interval'])} |"
            f" {item['passed_all']} of {item['cases_settled']} (runs per case: {seeds}) |"
            f" {'-' if item['brier'] is None else format(item['brier'], '.3f')} |"
        )
    lines += ["", "Cases where a seed did not name the cause, or is not settled:", ""]
    missed = [
        f"- {_cell(item['loop_kind'])} ({_cell(item['mode'])}): {_cell(name)}, "
        + ("not settled" if passed is None else "not every seed named it")
        for item in found["loops"]
        for name, passed in item["cases"].items()
        if passed is not True
    ]
    lines += missed or ["- none"]
    lines += [
        "",
        "## Stated confidence, by band",
        "",
        "| Model | Mode | Loop | Band | Runs | Mean confidence | Named the cause |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in found["loops"]:
        for band in item["bands"]:
            if not band["runs"]:
                continue
            lines.append(
                f"| {_cell(item['model'])} | {_cell(item['mode'])} | {_cell(item['loop_kind'])} | {band['band']} |"
                f" {band['runs']} | {band['mean_confidence']:.3f} | {band['right']} of {band['runs']} |"
            )
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m klaxon.stats", description=__doc__.splitlines()[0])
    parser.add_argument("folders", nargs="+", type=Path, help="saved runs: a run's folder, a suite's, or a week's")
    parser.add_argument("--show-judge", action="store_true", help="count the judge on runs Aravind has not labeled")
    args = parser.parse_args(argv)
    try:
        found = report(args.folders, args.show_judge)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Cannot work out the statistics: {type(exc).__name__}: {clean_text(str(exc), 300)}", file=sys.stderr)
        return 2
    print(markdown(found), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
