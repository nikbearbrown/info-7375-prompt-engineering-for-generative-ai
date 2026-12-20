# Read-only review — Claude Opus 5.5 (claude-opus-5-5), 2026-12-11, ~20:05 UTC

Run by Claude Code as a fresh subagent with no memory of the build conversation. Told: read-only, offline, do not open
`packet/audit-note.md` (the predictions), report 5–8 findings with location, evidence, confidence. It ran the tests
(57 OK) and `check_links` (63/63); it did not run any live command. Report below as received (bullets reflowed only).

**F1 (high) — a posting whose text changes after approval still gets through.** `gate.authorize` (gate.py:140-169) vs
APPROVAL.md:49 and CLAIM-GRAPH C8. `act` re-hashes only the saved proposal file; G5 checks that each posting exists, not
what it says. `test_old_yes_does_not_cover_changed_proposal` passes only because it rebuilds the proposal with
`make_proposal`. If a posting changes on the board but stays live, the old yes still releases it — breaks §3, and C8
claims more than the code does.

**F2 (high) — the URL handed out is not the URL that was checked.** gate.py:169 releases `i["url"]`; `check_live` builds
`job_url(board, pid)`. Eval run 2: url-1 (look-alike host) came out keep with live pass. An "allowed" result can tell the
owner to open an unofficial link; `url_official` is reported but not enforced, and the README does not say so.

**F3 (high) — C-WORKPLACE is not independent, and C9 (216 → 1) overstates the fix.** `workplace._source_value` 63-72 vs
collect.py:96. For Notion, claim and check read the same `workplaceType` (the 105 Notion passes); for Stripe both read the
location field. The check returns unknown whenever both are unknown (602 Stripe, 124 Figma): old fails became unknowns,
not passes. Most of the drop is self-agreement plus reclassifying fails.

**F4 (medium-high) — the controlled failure is not the predicted one.** CONTROLLED-FAILURE.md:13, 33. The prediction says a
posting "becomes unavailable after approval"; eval run 1 (19:24:57) had already shown stripe:8421434 404 before
7e13f1dd was built (19:25:37) and approved (19:34:01). It was dead when approved. `record_decision` does no liveness or
snapshot-age check, so a proposal known to contain a dead posting can still be approved.

**F5 (medium) — the skip rate is inflated and partly credited to the wrong stage.** evaluate.py:46; gate.py:66 PAY regex.
"No $ range → defer" fired on 14/20; non-$ currency also defers; loc-1 dropped only for no pay; defer ("not yet") counts
as skip; a C-LIVE unknown from a network error would count as skip; dead-1..5 are sales/analyst roles the filter already
drops, so none tests a dead posting that could reach the shortlist. "85%" mostly measures the pay-defer rule.

**F6 (medium; partly disclosed) — "only me, typed at her terminal" is trust, not enforcement.** run.py:105-111,
gate.py:117, `claim_graph.c5`. Owner = `--as arundhati-k` string compare + isatty; approvals.jsonl is a plain append-only
file with no authentication; c5 "recomputes" C5 by checking that string. Claude Code ran commands in the same session, and
the Claude-drafted script pre-fills the owner column with "Arundhati". C5's "supported" is not backed by anything that
shows a person typed the yes.

**F7 (medium) — privacy: the student's real details are in the public folder.** APPROVAL.md:56, gate.py:65,
approvals.jsonl line 2 note, evidence/workplace/REVIEW-arundhati-2026-12-11.md:11 record her real F-1/CPT immigration
context and Boston co-op search, while the scope names the fictional persona Rohan. The brief requires a fictional persona
on GitHub; immigration status is sensitive.

**F8 (low) — smaller issues.** (a) collect.fetch checks only the first host; urlopen follows redirects to other hosts.
(b) `AUTH` uses case-insensitive `\bOPT\b`: "opt in / opt out" would wrongly escalate. (c) Several link phrases ("OK",
"defer", "SEEDED", "C11") are trivially present, so "phrase-checked ok" proves little. (d) G4 adds nothing — scope is
already inside the fingerprint.

## Claude (main session) spot-checks before relaying, 2026-12-11
- F4 confirmed: `eval-2026-12-11-run1.json` ran_at 19:24:57 shows ctl-1 stripe:8421434 404; proposal 7e13f1dd created 19:25:37.
  (CONTROLLED-FAILURE field 2 already said "Known before the trigger"; the prediction's "after approval" wording was not met.)
- F8(b) confirmed: `gate.triage({}, "You can opt in to our newsletter. Pay: $100,000 - $120,000")` → `escalate`.
- F1 consistent with the code: `authorize` recomputes the fingerprint of the saved file and calls C-LIVE only.
- Not checked by me: F2, F3, F5, F6, F7, F8(a,c,d).
