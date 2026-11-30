# JS4 progress (resume file, kept by Claude Code)

Due **Tue 2026-12-01 23:59 ET**. Folder: `fall-2026/mayank-b/js4-plan-evidence-memory/`. Local commits only; nothing is pushed until Mayank says so.

## Done (2026-11-30, ET)
- 04:25: **CP1 `4c430e24`**, PLAN.md v0.1, before any code or run. ★ marks the choices left for Mayank.
- 04:25–04:29: **the review.** Claude Opus 5.5 via `claude -p`, read-only tools. The prompt is in `review/review-prompt.md`. The response is saved verbatim in `review/claude-review-v0.1.md` and `.raw.json`. It reported 14 counterexamples, C1–C14.
- **My check of the criticisms against the files:**
  - C1 confirmed: "We do sponsor visas" is in 635/635 Anthropic postings, so a quote lookup would wrongly support "will sponsor".
  - C3 confirmed: v0.2 keeps 77 Anthropic postings against a Claude cap of 30.
  - C5 partly confirmed: `html_to_text` already decodes `aren't`; the em-dash remains.
  - C6 confirmed: the JS2 policy refuses `state/` writes and the read of `../js3`.
  - C9 confirmed: `jobs.ashbyhq.com` is not allow-listed.
  - C10 confirmed: Notion has 100 postings with isRemote=True and Hybrid, 73 with neither field, 1 with Remote.
  - C13 partly confirmed: the date is right in ET (02:20Z on 11-26 = 21:20 ET on 11-25), but the trace has no wall-clock field.
  - C2, C4, C7, C8, C11, C12, C14: confirmed by reading PLAN v0.1 and the JS2 code.

## Next, in order
1. `review/VERIFY.md`: one row per criticism with my evidence, and a blank column for Mayank's own verdict.
2. PLAN.md v0.2: fix C1–C14. ★ The counterexample that changed the plan is C1: sponsorship needs a phrase-rule check, not a substring check. Commit as CP2.
3. Code, Python stdlib, offline tests:
   - `src/js4/`: plan (DAG + runnability), memory (versioned, expected-version, per-fact provenance, stale-write log), notes, liveness (Greenhouse `/jobs/{id}`; Notion a second list fetch, labelled not independent), claims (`claude -p` Haiku 5.5, schema), checks (norm text, sponsorship phrase rules, numbers, structured fields), summary + summary-check (with the planted 42→99), edges, watcher, cli;
   - `js4.py`.
4. **WAIT for Mayank:** approve PLAN v0.2 (`config/plan-approval.json`) and give his verdicts in VERIFY.md. Then:
   - day 1 = REPLAY of the JS3 2026-11-25 raw (SHA-checked);
   - day 2 = live 2026-11-30;
   - both watchers;
   - premortem P1 triggered;
   - injection fixture;
   - checks run.
5. Docs: EVIDENCE-MATRIX, MEMORY-STATE, PREMORTEM result, README, SOURCES, SIGNOFF/FRICTIONAL options for Mayank.
6. Mayank: hand-check a claim sample, decide which checks are independent, sign-off, FRICTIONAL; then push, zip `Bhadrasen_Mayank_INFO7375_JS4.zip`, Canvas.

## Key facts
- Priya: fictional, from RE `search/examples/priya-nair/profile.yml`: needs_sponsorship true, F-1 OPT year 1, OPT end 2027-01-31.
- Notion: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- HubSpot: "executive sponsors", a false friend for a `sponsor` regex.
- Greenhouse fields: first_published, updated_at, metadata "Location Type". Ashby: publishedAt, isRemote, workplaceType.
