# Sign-off — Job-Search Agent 5

> **DRAFT for Ethan to read, edit and then sign or withhold.** Claude drafted it from the records.

**Checked:** which properties, by which of my own tests

| Property | Test(s) or evidence |
|---|---|
| An approval is bound to the exact proposal: a changed shortlist can't ride an old yes | `TestFingerprint`, `test_changed_proposal_cannot_ride_an_old_yes`; the real demo in `out/seeded/fingerprint/` (one score +1, refused) |
| Expiry, approval window, scope (including the rules and filter versions), revocation, a newer approval | `TestPredicate` (`tests/test_js5_gate.py`); on real proposals, each earlier approval was refused on the new proposal (`old_approval_check/`) |
| Every posting is re-checked at release; a gone posting refuses the whole release; "can't tell" defers | `test_stale_approval_a_posting_gone_at_release_is_refused`, `test_cannot_tell_defers`; the controlled failure (`FAILURE.md`) |
| Refuse, defer and escalate; an escalation answered "yes" is released after a liveness check, "no" stays out | `TestPredicate`, `TestEscalationAnswers` |
| Sponsorship never blocks; a required clearance or US citizenship blocks; a preferred one escalates | `test_sponsorship_never_blocks_it_is_information`, `test_required_clearance_or_citizenship_blocks_preferred_escalates` |
| The attention budget: at most 10 per review, the rest wait unapproved | `test_attention_budget_10` |
| A lookup that times out makes the gate defer, not release or refuse, and is recorded as "timeout" | `test_cannot_tell_defers`, `tests/test_js5_timeout_label.py`; the second controlled failure (`FAILURE.md` §4–§5) |
| Approvals are entered only in an interactive terminal | `test_refuses_without_an_interactive_terminal` |
| The pause switch stops every network request and every acting script | `TestPauseStopsTheNetworkItself`, `test_paused_file_stops_the_agent` |
| FILTER v1.4 (Lever country and remote fields, empty descriptions) and v1.5 (non-US country beats a US word) | `tests/test_js5_filter.py`; measured on the real snapshots (FILTER.md change log) |
| Every claim in the final report traces to a record | `scripts/js5_claim_graph.py`: `out/claims/graph_v7.json`, 20 of 20 supported |
| Every packet link opens and says what it claims | `scripts/js5_check_links.py`, `tests/test_js5_claims_links.py` |
| The inherited JS2–JS4 behavior still holds | the 216 inherited tests; `scripts/js3_sabotage_check.py`, 9 of 9 |

**How:**
- **By hand (me):**
  - my decisions:
    - the expiry (48 h)
    - the attention budget (10)
    - Evan needs sponsorship
    - stale approval as the controlled failure
    - reporting the seeded attacks as known limits
    - fixing s2 only
    - the data and people choices in REGISTER.md
  - **catching that the first rules broke my own sponsorship rule** (v1.0 held back the two Samsara postings), which led to v1.1
  - **four approvals, each entered by me in my own terminal:** v1.0, the SEEDED recovery, v1.1 and v1.5
  - reading REGISTER.md and agreeing with it
  - checking all 20 of the review's findings myself against the files, in my own terminal: four on 2026-12-10 and the other 16 on
    2026-12-11, with my verdict on each (AUDIT.md §3; the output is in `out/audit/ethan_checks_2026-12-11.txt`)
  - ⟨ETHAN: add anything else you checked by hand⟩
- **By a test written before Claude's code:** each JS5 change has a "Test first" commit before the code it tests, for example
  `5902044` before the gate, `8cef175` before the v1.1 rules, `472c7a9` before FILTER v1.5, and `cac21ef` before the review fixes.
  The reviewer confirmed that each pair fails first and passes after. *Claude wrote these tests too: what makes them "before" is the
  commit order, and the gaps of seconds to minutes show they were written together.*
- **By recomputation:**
  - every claim in REPORT.md is recomputed from its record by the claim graph
  - every link is reopened by the link checker
  - the named-person scan is re-run from the snapshots
- **With Claude's help:**
  - all the code and the first drafts of every document
  - running the snapshot, proposals, gate, seeded tests, claim graph and link checks
  - one check per review finding for me to run, and explaining the output when I asked
  - the Spotify web search

  Every commit carries Claude as co-author, even the ones that record my approvals. Claude made those commits; the approvals
  themselves are the records I entered.

**Cleared by:** who cleared which gate

| Gate | Cleared by | Record |
|---|---|---|
| The network gate (allow-list, GET only, budgets) | the code (JS2's policy). The rules are mine, set in JS2 | `jsagent/policy.py`, `config/` |
| The filter (FILTER v1.5) | the code. The rules and every version change are mine | `FILTER.md` change log |
| **The approval gate, final proposal (`ded878e9`)** | **me**, 89 seconds after it was built | `out/2026-12-10-v1.5/approvals.jsonl` |
| The approval gate, the earlier proposals | me: v1.0 (about 6 minutes), the SEEDED recovery (86 seconds), v1.1 (88 seconds) | each run's `approvals.jsonl` |
| The approval gate, the second controlled failure's proposal (`68b1cf50`) | me, 95 seconds after it was built | `out/2026-12-12/approvals.jsonl` |
| Release (liveness at release time) | the gate. It refused once, in the SEEDED stale trigger, and deferred once, in the SEEDED timeout trigger | each `gate_log.jsonl` |
| Escalations | **nobody yet.** None came up in the final proposal, and the answer path was fixed after it | — |
| The register | me | `REGISTER.md` |
| The review's findings | the reviewer raised them; I judged them | `AUDIT.md` |

**Not checked:**
1. **Who approved.** The records hold my typed name and a fixed "interactive" flag. Anyone at my terminal, or a pseudo-terminal, could
   produce the same record.
2. **How carefully I read.** My approvals took about 6 minutes, 86 seconds, 88 seconds, 89 seconds and, on 2026-12-12, 95 seconds. The records show the time, not
   whether I read each posting.
3. **The parts of the gate the final run never exercised:**
   - escalation (none came up)
   - the attention budget (8 postings, under the limit of 10)
   - an authorization skip (none)

   The escalation and pause fixes came after the final release.
4. **Coverage.** 3 of 10 boards returned nothing (Spotify empty, Kraken 404, the deliberate test board). Spotify's jobs moved
   somewhere the agent may not look. Every skip came from the filter, which has known misses.
5. **What can still fool it.** Keyword stuffing (s1), and citizenship in unusual words (s8). The student Data Analyst role still
   passes the filter.
6. **Whether "live" means open for applications.** A 200 comes from the same board that lists the posting.
7. **What GitHub actually serves.** The link checker reads my local copy of the course repository.
8. **People named in postings.** The scan is a lower bound (two phrasings only), and nobody named was asked.

**Not claiming:**
- that the shortlist is complete, or that its 8 postings are right for Evan
- that an approval record proves who approved, or how carefully
- that the agent can't be fooled: 2 of 6 attempts got through, and the 6 were written alongside the rules
- that the escalation and pause fixes were part of the final release
- that the controlled failure was a posting closing on its own: it was SEEDED, by a substituted URL

**Signed or withheld:** ⟨ETHAN: "Signed, Ethan Gomes, <date>" or "Withheld, Ethan Gomes, <date>: <why>". Withholding is an honest
result if the record doesn't support signing.⟩
