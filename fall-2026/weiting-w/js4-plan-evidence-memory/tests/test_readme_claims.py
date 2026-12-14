"""Every number README.md states, read back out of README.md and checked.

JS3 shipped three figures in a report that had been counted by eye and were
wrong, and JS4 mistyped a SHA-256 by one hex digit (FRICTIONAL.md §1). So the
numbers in README.md are not merely produced from artifacts -- they are read
back out of the prose and compared, so that editing the prose without
re-running breaks a test.

The four figures carried over from JS3 are checked against JS3's own
committed artifacts, not against my memory of them.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JS3 = ROOT.parent / "js3-filter-tool-score"


@pytest.fixture(scope="module")
def readme() -> str:
    return (ROOT / "README.md").read_text()


@pytest.fixture(scope="module")
def flat(readme) -> str:
    return " ".join(readme.split())


def tail(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text().split("\n--- json ---\n")[1])


# -- the plan --------------------------------------------------------------

def test_the_shape_figures(flat, plan):
    assert (f"{len(plan['steps'])} steps, {len(plan['edges'])} edges, "
            f"{len(plan['givens'])} givens") in flat


def test_the_order_in_the_readme_is_the_order_the_run_produced(readme, run_log):
    quoted = re.search(r"^(V1 -> .*R1)$", readme, re.M).group(1)
    assert quoted.split(" -> ") == run_log["shape"]["order"]


def test_the_condition_count(flat, run_log, plan):
    n = len(run_log["conditions"])
    assert f"**{n} conditions were evaluated on the committed run and none failed.**" in flat
    assert f"Not {len(plan['edges'])}" in flat
    assert [c for c in run_log["conditions"] if not c["ok"]] == []


def test_the_test_count(flat):
    import subprocess
    out = subprocess.run(["python3", "-m", "pytest", "--collect-only", "-q",
                          str(ROOT / "tests")],
                         capture_output=True, text=True, cwd=ROOT).stdout
    n = int(re.search(r"(\d+) tests? collected", out).group(1))
    assert f"{n} tests" in flat, f"README says something else; pytest collects {n}"


# -- the matrix ------------------------------------------------------------

def test_the_matrix_table_rows_match_the_matrix(readme, matrix):
    for row in matrix["checks"]:
        pattern = (rf"\| `{row['check']}` \| {row['honest']} \| "
                   rf"\*?\*?{row['planted']}\*?\*? \|")
        assert re.search(pattern, readme), row["check"]


def test_the_two_of_four_claim(flat, matrix):
    assert len(matrix["separating"]) == 2 and len(matrix["checks"]) == 4
    assert "Two of four checks work on this plant" in flat


def test_the_plant_constant(flat):
    from planted.server import PLANT
    assert f"adds {PLANT} to the reported `total`" in flat


def test_the_fixture_numbers(flat, matrix):
    f = matrix["handwritten_fixture"]
    assert f"{f['trace_sum']} in the trace against {f['claim']} in the claim" in flat


# -- memory ----------------------------------------------------------------

def test_the_fact_count(flat):
    facts = [l for l in (ROOT / "memory/facts.jsonl").read_text().splitlines()
             if l.strip()]
    versions = {json.loads(l)["version"] for l in facts}
    assert f"{len(facts)} facts in two versions" in flat
    assert versions == {1, 2}


def test_the_changed_key_count(flat, diff):
    n = len(diff["changes"])
    assert f"{n} keys changed and every label is `rules-changed`" in flat
    assert {c["label"] for c in diff["changes"]} == {"rules-changed"}
    assert "That is not a two-day diff" in flat


def test_the_stale_counts_and_age(flat, diff):
    facts = [json.loads(l) for l in
             (ROOT / "memory/facts.jsonl").read_text().splitlines() if l.strip()]
    v2_keys = {f["key"] for f in facts if f["version"] == 2}
    age = next(iter({r["age_days"] for r in diff["stale"]}))
    assert (f"{len(diff['stale'])} of day 2's {len(v2_keys)} facts in the "
            f"facts store are stale") in flat
    assert f"{age} days past its `max_age_days`" in flat


def test_the_stale_write_figures(flat):
    """A9: both stores reject it, and the README quotes the seen store."""
    facts_store = tail("evidence/stale-write.txt")
    seen_store = tail("evidence/stale-write-seen.txt")
    assert facts_store["rejected"] is True
    assert seen_store["rejected"] is True
    assert (f"head {seen_store['head_before']} -> {seen_store['head_after']}, "
            f"log {seen_store['lines_before']} -> {seen_store['lines_after']} "
            f"lines, value still false") in flat
    assert "rejected on both stores" in flat


def test_the_retracted_gate_figure(flat, diff):
    r = diff["retracted"][0]
    assert r["key"] == "gate/G3_job_family"
    assert f"a gate `G3_job_family` that stopped {r['day1']} postings" in flat


def test_the_liveness_figures_in_the_readme(flat):
    """A9: the two-day diff the assignment asks for."""
    d = json.loads((ROOT / "evidence" / "liveness-diff.json").read_text())
    assert (f"**{d['gone']} gone, {d['new']} new, {d['in_both']} in both.**"
            in flat)
    assert d["arithmetic"].replace(" ", "") in flat.replace(" ", "")
    assert f"| day 1 | 1 | **{d['day1']['observed_at']}** | {d['day1']['live']} |" in flat
    assert f"| day 2 | 2 | **{d['day2']['observed_at']}** | {d['day2']['live']} |" in flat
    c = d["fresh_is_not_true"]
    assert f"`{c['id']}`" in flat and c["title"] in flat
    assert "23 roles filled" in flat


def test_the_two_stores_are_both_named(flat):
    seen = len([l for l in (ROOT / "memory/seen.jsonl").read_text().splitlines()
                if l.strip()])
    facts = len([l for l in (ROOT / "memory/facts.jsonl").read_text().splitlines()
                 if l.strip()])
    assert f"{facts} facts in two versions" in flat
    assert f"{seen} lines" in flat


# -- workers ---------------------------------------------------------------

def test_the_locked_worker_figures(flat):
    lk = tail("evidence/workers-locked.txt")
    assert (f"**{lk['findings_written']} findings, {lk['parsed']} lines, "
            f"all parse, none torn.**") in flat
    assert f"worker 0 watches `{lk['beats']['0'][0]}`" in flat
    assert f"worker 1 watches `{lk['beats']['1'][0]}`" in flat


def test_the_three_agreement_rows(flat):
    """A13: two copies, two schemes, two planted copies."""
    d = tail("evidence/workers-locked.txt")
    same, two, planted = (d["honest_run"], d["two_schemes_run"],
                          d["planted_run"])
    n = same["control_postings_scored_by_both"]
    assert (f"| two copies of one scheme | **{same['workers_agreed_on']} of "
            f"{n}** | {same['both_workers_right_on']} |") in flat
    assert (f"| **two different schemes** | "
            f"**{two['workers_agreed_on']} of {n}** | "
            f"{two['both_workers_right_on']} |") in flat
    assert (f"| two copies of a *planted* scheme | "
            f"**{planted['workers_agreed_on']} of {n}** | "
            f"**{planted['both_workers_right_on']}** |") in flat
    disagreed = n - two["workers_agreed_on"]
    assert f"All {disagreed} disagreements" in flat
    assert f"{disagreed} rows out of {d['parsed']}" in flat


def test_the_notes_hold_posting_text_as_data(flat):
    d = tail("evidence/workers-locked.txt")
    assert (f"{d['notes_with_posting_text']} of the {d['parsed']} notes carry "
            f"a sentence") in flat
    assert (f"delimiter appears **{d['quarantine_delimiters_inside_a_note']}** "
            f"times inside any note") in flat


def test_the_three_unlocked_attempts(readme, flat):
    """A14: the README table has a column per environment, not one run."""
    def env(name):
        p = ROOT / "evidence" / f"unlocked-repeats-{name}.txt"
        return json.loads(p.read_text().split("\n--- json ---\n")[1])
    a, m = env("aarch64"), env("macos")
    n = a["repeats"]
    assert n == m["repeats"] == 12
    assert re.search(rf"\| 1 \| ~200 bytes \| 1 \| \*\*0 of {n}\*\* \| "
                     rf"\*\*0 of {n}\*\* \|", readme)
    assert re.search(rf"\| 2 \| 8192 bytes \| 1 \| \*\*0 of {n}\*\* \| "
                     rf"\*\*0 of {n}\*\* \|", readme)
    assert re.search(rf"\| 3 \| ~200 bytes \| 2 \| "
                     rf"\*\*{a['attempt3_tore_in']} of {n}\*\* \| "
                     rf"\*\*{m['attempt3_tore_in']} of {n}\*\* \|", readme)
    assert (f"**{a['attempt3_tore_in']} of {n} and "
            f"{m['attempt3_tore_in']} of {n} are counts, not probabilities**"
            in flat)
    assert "0 of 48\nopportunities" in readme or "0 of 48 opportunities" in flat


# -- injection -------------------------------------------------------------

def test_the_injection_figures(flat):
    inj = json.loads((ROOT / "evidence/injection.json").read_text())
    assert (f"{len(inj['patterns'])} patterns over {inj['bodies_scanned']} "
            f"bodies and all {inj['postings_in_corpus']} titles: **"
            f"{inj['hit_count']} hits.**") in flat
    assert f"delimiter exactly twice" in flat
    assert inj["delimiter_in_rendered_prompt"] == 2


def test_the_claims_matrix_section(readme, flat):  # noqa: C901
    """A11: the rows of the claims matrix, read back out of README.md."""
    m = json.loads((ROOT / "evidence" / "claims-matrix.json").read_text())
    ch = {r["check"][:3]: r for r in m["checks"]}
    assert f"{m['claims_examined']:,} claims over 452" in flat
    assert f"{m['checks_run']} checks run" in flat
    assert (f"**{ch['CL3']['honest_failed']} of {ch['CL3']['examined']}**"
            in flat)
    # A12 moved this row from "214 of 214" to "0 of 22", so the README
    # states both the current figure and the one it replaced.
    assert (f"{ch['CL5']['honest_failed']} of {ch['CL5']['examined']} — after "
            f"**A12**; it was 214 of 214") in flat
    assert f"**{ch['CL5']['examined']} claims where there were 214**" in flat
    assert f"**{ch['CL2']['honest_failed']} of {ch['CL2']['examined']}**" in flat
    assert "**177 postings\nthe pay it reported was `$275`**" in readme
    assert f"CL1 examines **{ch['CL1']['examined']}** and fails " \
           f"**{ch['CL1']['honest_failed']}**" in flat
    s = m["claims_summary"]["insufficient_per_claim"]
    assert f"{s['work_authorization']} of 452 work-authorization" in flat
    assert f"{s['pay']} of 452 pay claims" in flat
    plants = {p["kind"]: p for p in m["plants"]}
    assert f"claimed as {plants['number']['planted']}" in flat
    assert f"sums to {plants['number']['honest']}" in flat
    for c in m["separating"]:
        assert f"`{c[:3]}`" in flat


# -- budgets ---------------------------------------------------------------

BUDGET_ROWS = {
    "wall clock, whole run": "wall_seconds_total",
    "wall clock, any step": "wall_seconds_step",
    "bytes read": "bytes_read",
    "bytes written": "bytes_written",
    "subprocesses": "subprocesses",
    "`tools/call`": "tool_calls",
    "network connections": "network_connections",
    "model calls": "model_calls",
}


def test_every_budget_row_states_the_real_limit(readme, run_log):
    limits = {b["budget"]: b["limit"] for b in run_log["budgets"]}
    for label, key in BUDGET_ROWS.items():
        row = re.search(rf"^\| {re.escape(label)} \| \*?\*?([^|*]+?)\*?\*? \| "
                        rf"\*?\*?([^|*]+?)\*?\*? \|$", readme, re.M)
        assert row, label
        stated_limit = row.group(1).strip()
        n = limits[key]
        assert stated_limit in (f"{n} s", f"{n}", f"{n // (1024*1024)} MiB"), \
            (label, stated_limit, n)


def test_the_budget_observations_are_rounded_from_the_real_ones(readme, run_log):
    obs = {b["budget"]: b["observed"] for b in run_log["budgets"]}
    def stated(label):
        row = re.search(rf"^\| {re.escape(label)} \| [^|]+ \| \*?\*?([^|*]+?)\*?\*? \|$",
                        readme, re.M)
        assert row, label
        return row.group(1).strip()

    # Exact counts are deterministic and stated exactly.
    assert stated("subprocesses") == str(obs["subprocesses"])
    assert stated("`tools/call`") == str(obs["tool_calls"])

    # Byte counts drift by a few kilobytes between runs, because the notes
    # files the conditions read depend on how the unlocked race landed. One
    # decimal of a megabyte, with a tolerance.
    for label, key in (("bytes read", "bytes_read"),
                       ("bytes written", "bytes_written")):
        got = float(stated(label).removesuffix(" MB"))
        assert abs(got - obs[key] / 1e6) < 0.2, (label, got, obs[key])

    # A wall-clock figure is not reproducible to one decimal, and stating it
    # that way was a precision the number does not have -- the first version
    # of this test failed on a re-run that took 4.5 s instead of 4.4 s. The
    # README states a bound instead.
    for label, key in (("wall clock, whole run", "wall_seconds_total"),
                       ("wall clock, any step", "wall_seconds_step")):
        bound = float(re.fullmatch(r"under (\d+) s", stated(label)).group(1))
        assert obs[key] < bound, (label, obs[key], bound)


def test_the_amendment_table_lists_every_amendment(readme):
    """One row per reports/a<N>-predicted-effect.txt, and no more."""
    files = sorted(int(re.search(r"a(\d+)-", p.name).group(1))
                   for p in (ROOT / "reports").glob("a*-predicted-effect.txt"))
    assert files == list(range(1, len(files) + 1)), files
    for n in files:
        assert re.search(rf"^\| \*\*A{n}\*\* \|", readme, re.M), n
    assert not re.search(rf"\*\*A{len(files) + 1}\*\*", readme)
    words = {15: "Fifteen", 14: "Fourteen", 13: "Thirteen", 12: "Twelve",
             11: "Eleven", 10: "Ten"}
    assert f"## {words[len(files)]} amendments" in readme


def test_every_amendment_has_a_prediction_written_before_its_code(readme):
    for p in sorted((ROOT / "reports").glob("a*-predicted-effect.txt")):
        text = p.read_text()
        assert "before the code" in text or "before the measurement" in text, p
        assert "PREDICTED EFFECT" in text, p
        assert "HOW IT COULD BE WRONG" in text, p
        assert "PINNED BY" in text, p


# -- the four figures carried over from JS3 -------------------------------

def test_the_js3_heldout_figures_against_js3s_own_artifact(flat):
    text = (JS3 / "reports/one-change-heldout.txt").read_text()
    base = re.search(r"baseline\s+F-v2.*?(\d+)/21\s+(\d+)/21", text)
    triv = re.search(r"trivial: reject everything\s+(\d+)/21\s+(\d+)/21", text)
    train_f, held_f = base.group(1), base.group(2)
    train_t, held_t = triv.group(1), triv.group(2)
    assert f"the filter agrees with **{held_f} of 21**" in flat
    assert (f"a filter that rejects every posting without reading it agrees "
            f"with **{held_t} of 21**") in flat
    assert f"the filter is *worse*, {train_f} against {train_t}" in flat


def test_the_js3_label_figures_against_js3s_own_artifact(flat):
    a = json.loads((JS3 / "audit/audit-analysis.json").read_text())
    decided = a["counts"]["decided"]
    yes = a["her_labels"]["yes"]
    assert f"Only {yes} of {decided} decided labels were `yes`." in flat


def test_the_corpus_figures(flat):
    corpus = json.loads((ROOT / "evidence/corpus.json").read_text())
    c = corpus["counts"]
    assert f"all {c['total']} titles" in flat
    assert f"{c['with_body']}" in flat
