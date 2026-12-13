# CLAIMS.md: the claim-to-evidence graph

Every claim my final report makes, traced to the record that supports it. Claude drafted the first version as an
index; I decide whether each edge is real (an edge is itself a claim). **Unsupported** = no record; those are removed
or narrowed, not kept.

```mermaid
flowchart LR
  R[Recommendation: NARROW] --> C1 & C2 & C3 & C4 & C5 & C6 & C7 & C8
  C1[C1 skipped 97% of 2,596] --> E1[summary.json + evaluated.jsonl.gz]
  C2[C2 every reviewed posting was live at write time] --> E2[recheck-20261213T221456Z.json]
  C3[C3 a changed posting cannot ride on an old yes] --> E3[controlled-failure/3-apply.txt] & E3b[4-rehash.txt, independent]
  C4[C4 a yes is used once] --> E4[7-replay.txt + test_concurrent_use_only_one_wins]
  C5[C5 only Riya's exact record approves] --> E5[tests: test_only_riya_approves, test_decision_must_be_exact_string]
  C6[C6 the agent can be fooled by keywords and sponsorship wording] --> E6[evalset/RESULTS.md: 7 fooled] & E6b[F7]
  C7[C7 my review was a skim] --> E7[decision record times: 3 min 14 s]
  C8[C8 nothing external happened] --> E8[policy.py allow-list + no code path] & E8b[fetch.json: 4 GETs]
```

| # | Claim in the report | Producing mechanism | Evidence (open it) | Decision owner | Residual gap |
|---|---|---|---|---|---|
| C1 | The agent skipped 2,522 of 2,596 postings it evaluated (97.15%) | JS3 filter v1.1 + JS5 authorization rules | `runs/20261213T215356Z-live/summary.json`, per-posting reasons in `evaluated.jsonl.gz` | me (I chose the filter) | the rate counts rules applied, **not** that each skip was right; only 21 eval cases measure correctness |
| C2 | Every **reviewed** posting (10) was still listed, with unchanged text, at the re-check 3 min 51 s before the write | `js5.cli recheck --live` | `runs/20261213T215356Z-live/recheck-20261213T221456Z.json` (10/10 listed, shas equal) | me | the 33 deferred were not re-checked; a posting can change after 22:14:56 UTC |
| C3 | A changed posting cannot ride on an old yes **when the gate is given a current re-check** | `gate.check` (fingerprint against the re-check) | `controlled-failure/3-apply.txt` (refuse, names the item); `4-rehash.txt` (separate code, same staged files: CHANGED, sentence shown) | code + me | the change was SEEDED; `rehash.py` compares saved folders and does **not** re-fetch (review #6); under gate v1.0 the caller chose which re-check to pass, and the real write used the 22:14:56 live one after the 22:15:08 SEEDED refusal (review #1). v1.1 requires live, after the decision, ≤ 10 min old (F9) |
| C4 | One yes writes once | O_EXCL consume in `gate.apply_decision` | `runs/…/7-replay.txt` (refuse: already used); `test_concurrent_use_only_one_wins` (8 threads, 1 wins) | code | someone deleting `state/used/` by hand |
| C5 | Only a record with `decision` exactly "approve" and `approver` exactly "Riya Kapadnis" approves | `gate.check` | `tests/test_gate.py` (`test_only_riya_approves`, `test_decision_must_be_exact_string`, `test_silence_is_not_approval`); W2 caught | me | **a typed name is not authentication**: anyone with the folder can type it |
| C6 | The agent can be fooled: keyword-scored architects, "H-1B ... will not be considered", "five years" in words, "not eligible for visa sponsorship" | the eval set; the controlled failure | `evalset/RESULTS.md` (E02, E03, E06, E07, S1, S2, S5 fooled), FINDINGS F2, F7 | me | my labels themselves are questioned (F4) |
| C7 | My review was a skim, not a JD read | decision record timestamps | `state/decisions/js5-decision-20261213T215356Z-live.json` (`review_opened_at` 22:11:09, `decided_at` 22:14:23), FINDINGS F8 | me | time on the page is all the record shows; reading the postings in another tab would not be captured |
| C8 | Nothing external happened: no apply, email, message, login, POST | absent capability + allow-list | `../js4-plan-evidence-memory/js4/policy.py`; `fetch.json` (4 GETs), re-check (2 GETs: the two boards with reviewed items) | me | systems outside this code (my browser) are not traced |
| C9 | The two "held for OGS" postings were routed to OGS | — | **none for "routed"**: escalate only lists them | — | **narrowed** to "listed for OGS; not contacted" |

## Orphans removed

| Draft claim | Why removed or narrowed |
|---|---|
| "**Every shortlisted job is live.**" | No record: only the 10 reviewed were re-checked; the shortlist had 43 kept. **Narrowed** to C2 ("every reviewed posting"). |
| "**The agent skips postings that refuse sponsorship.**" | Contradicted by the record: S2 ("H-1B ... will not be considered") and the controlled failure (F7) were kept. **Removed**; replaced by C6. |
| "**OGS reviewed the escalated postings.**" | No record of any contact. **Narrowed** to C9. |

## Circular-support check

C3's two edges do not share code (`js5/gate.py` vs `tools/rehash.py`). C1 and C6 both depend on the same filter
(`../js3-filter-tool-score/filters/filter-v1.1.json`): one defect there moves both, so C6 is checked against my
**human** labels, not against the filter. No claim cites only `09-audit-note.md` or only this file.
