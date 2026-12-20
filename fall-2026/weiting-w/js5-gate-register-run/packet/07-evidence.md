# 07 — Evidence

What was run, where its output is, and what each piece does and does not establish.
Numbers that come from SEEDED inputs say so.

## Runs in this folder

| run | command | output | what it establishes |
|---|---|---|---|
| tests | `python3 -m pytest -q` | 68 tests, passing in all three environments captured in [`../reports/environments.txt`](../reports/environments.txt) | that each check behaves on something it should pass and something it should fail |
| proposal | `python3 -m proposal.build` | `proposal/proposal.json`, 4 items, fingerprint `4ad61340` (v1.1) | what is being proposed, and a digest that binds it |
| narrowed proposal | `python3 -m proposal.build --narrow-to-locations-ok` | 2 items, fingerprint `2012eec1` (v1.1), 2 dropped | that narrowing is a different proposal, not an edit |
| evaluation set | `python3 -m eval.run_evalset` | [`../reports/evalset.md`](../reports/evalset.md), [`../reports/evalset.json`](../reports/evalset.json) | 7 cases, 4 skipped, skip rate 57%; `G4_location` never evaluated for any of the 7 |
| fool the agent | `python3 -m tools.fool_agent` | [`../reports/fool.md`](../reports/fool.md) | 2 of 3 SEEDED attempts got through; one scored 10 with Berlin never examined |
| review sheet | `python3 -m tools.review_sheet` | `out/review_sheet.md` | what the reviewer actually read |
| the gate | `python3 -m approval.gate --check` | console, and `approval/spent.jsonl` on `--run` | which predicates passed, including the ones that passed |
| controlled failure | `python3 -m tools.controlled_failure` | [`../reports/controlled-failure.md`](../reports/controlled-failure.md) | **only once that file exists.** Until then the behaviour is pinned by a unit test over a constructed proposal, which is not the run. APPROVAL.md §10 |
| claim graph | `python3 -m graph.check_claims` | [`../graph/graph.md`](../graph/graph.md) | 18 claims, 1 orphan, 1 claim removed. What "supported" means there is narrower than it looks: see `../graph/graph.md`'s own note |
| link check | `python3 -m packet.linkcheck` | [`../reports/linkcheck.md`](../reports/linkcheck.md) | every cross-document link opened and its target's text confirmed |

## Evidence inherited, not re-derived

The proposal is read out of JS4's committed decisions rather than recomputed, so there is
one filter in this repository. The figures below are JS4's, cited because JS5's argument
rests on them, each recheckable from that folder:

- 452 postings in the 2026-11-11 corpus; 163 in the 2026-10-31 capture.
- **23 gone, 17 new, 140 in both** between the two days.
- Gate breakdown: `G1_title_block` 302, `G2_discipline` 113, **`G4_location` 2**.
- 3,210 claims over 6 checks. `CL3_remote_against_the_other_fields` failed 140 of 210.
  `CL5_pay` failed 214 of 214 before amendment A12 — 177 of them reporting `$275` from
  "$275B in annualized spend" truncated before the B — and 0 of 22 after.
- 434 of 452 work-authorization claims and 430 of 452 pay claims are `insufficient`.
- All four shortlisted postings report `pay: insufficient` and
  `still_live: insufficient`.

`G4_location` stopping only 2 postings out of 452 is the number that should have been
read as a symptom in JS4 and was read as a statistic.

The 2026-11-11 corpus is 452 postings across four boards: `ashby:ramp` 177,
`greenhouse:reddit` 157, `lever:spotify` 85, `ashby:linear` 33. Only the first and third
are in the proposal's scope. Across both capture days the distinct count is **475**, not
615: 163 and 452 overlap by 140. A review on 2026-12-13 (finding 12) caught 615 in
`../REGISTER.md` §4.1, where an inflated count is least defensible because that section
is about people whose words are here without their agreement.

## What none of this establishes

- **That the shortlist is any good.** Every run above tests the machinery. The one test
  of the output is the evaluation set, and it found two of four proposals defective.
- **That the postings are live.** Nothing in JS5 touched a network. Every liveness
  statement is about 2026-11-11.
- **That the gate catches failures.** It caught the failure I designed, predicted and
  triggered.
- **That 57% is a property of the agent.** It is a property of seven cases I chose.

## Links out of this document

- `../reports/evalset.md` — contains `G4 location evaluated?`
- `../reports/fool.md` — contains `attempts that got through`
- `../graph/graph.md` — contains `Claim-to-evidence graph`
- `../../js4-plan-evidence-memory/README.md` — JS4's own report of the figures cited above
