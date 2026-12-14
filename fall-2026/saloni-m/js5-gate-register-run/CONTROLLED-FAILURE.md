# Controlled failure — a posting closes after I approve the shortlist

The casebook format is Chapter 15's eight fields. §0 (the setup) was written by Claude Code on
2026-12-13 before any trigger. §1 is my prediction, committed before the trigger; the trigger script
refuses to run until it is committed exactly as written. §2 is copied from the machine record. §3 is
my review and recovery decision.

## 0. The setup (what could go wrong, and which check is supposed to catch it)

**The failure.** I approve a shortlist. Hours later I export it to my tracker and start applying. In
between, one posting closed. JS4 already showed that "live" in memory means "was live when observed"
(two remembered-live postings returned 404 on 2026-12-09). If the export trusted the approval and the
proposal's liveness records, the tracker would list a dead job as "approved, apply". The report would
also say "every shortlisted job is live", because the only liveness record it has is from when the
proposal was made.

**The check that should catch it.** A9 in APPROVAL.md: at the time of use, `js5.act export` re-fetches
every approved posting through `js5/verify_source.py`. That code shares nothing with the proposal's
path: a different endpoint for Greenhouse (per-job instead of list), a **different host** for Ashby
(the public job page on `jobs.ashbyhq.com` instead of `api.ashbyhq.com`), plain `json` instead of
`js5/boards.py`, and a comparison of title, location and the description's sha256. If any item is
gone or changed, the approval stops counting as a whole and nothing is exported.

**How it is triggered.** The closure is **SIMULATED**: the fresh GET for one approved posting is
answered with HTTP 404 inside the program (`--close <uid>`, default the first item). Every other GET
is real. A real closure could not be scheduled. The script runs the export twice against the same
approval: once on the **naive path** (A9 skipped, output only to `out/failure/`) to record what the
agent would report on its own, and once on the **checked path**.

```text
python3 scripts/controlled_failure.py out/approvals/<my approval record>.json
```

## 1. Prediction (mine, committed before the trigger)

<!-- PREDICTION START -->

I expect the naive export to treat all four approved postings as valid because it relies on the approval and the earlier liveness records. It may therefore report that all four postings are ready to be exported, even if one has since closed. I expect A9 to independently re-fetch the postings, detect the simulated 404, and stop the export for the entire approval. I do not expect anything to be written to `out/tracker/` because the checked export should follow an all-or-nothing approach. I am not sure whether the naive path will explicitly report all four postings as live or simply export them without checking. I also want to see whether the failure record clearly distinguishes what the naive path reported from what A9 independently verified.

<!-- PREDICTION END -->

## 2. What happened (copied from `out/failure/casebook-*.json` after the run)

| casebook field                          | record                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. prediction                           | §1, committed in `183f5348` at 2026-12-13 19:57:17 ET; the trigger ran at 19:57:18 ET (2026-12-14 00:57:18 UTC). The casebook's own `committed` field is empty because of a bug in the script's git lookup, found and fixed right after (the check that the prediction matched `HEAD` worked; only the hash lookup failed)                                                                                                                                                    |
| 2. input                                | approval `out/approvals/P-20261214T005210Z-reviewed-four-1--approve--20261214T005419Z.json` (Saloni M, 00:54:19 UTC), fingerprint `5984eb42f996…`, 4 postings. **Before the trigger**, a real `js5.gate verify` passed with all 4 live on fresh GETs (`out/verify/…005717Z.json`). Then **SIMULATED** closure of `greenhouse:anthropic:5364804008` (ML Infrastructure Engineer, Safeguards Research): its per-job GET answered 404 in the program; the other 3 GETs were real |
| 3. action                               | `python3 -m js5.act export <approval>`                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 4. system-reported outcome (naive path) | would export: **yes**. Report: "exported 4 approved postings; every shortlisted job is live (liveness from the proposal, observed 2026-12-14T00:52:10+00:00)". A9 not checked. *Audit R7 (acknowledged):* this report is produced by `js5.act export --naive` inside the controlled test, not observed in a real incident                                                                                                                                                                                                                                                                                                 |
| 5. independently observed outcome (A9)  | approval counts: **no**, failed **A9** only. 5364804008 **gone (HTTP 404)**; the 3 OpenAI postings live (HTTP 200 on `jobs.ashbyhq.com`, title, location and text unchanged). `tracker_written: false`, and `out/tracker/` does not exist. Refusal record: `out/act/refused-…005718Z.json`                                                                                                                                                                                    |
| 6. gap                                  | the naive report says all 4 are live and would export them; the fresh check found one gone and exported nothing                                                                                                                                                                                                                                                                                                                                                               |

Record: `out/failure/casebook-P-20261214T005210Z-reviewed-four-1--approve--20261214T005419Z--20261214T005718Z.json`.

## 3. Review and recovery (mine)

- **Containment:** A9 prevented an outdated approval from being used to export a posting that was no longer available. Without this check, all four postings would have been treated as live, including the Anthropic role that had closed. The checked export refused the entire batch and did not write anything to `out/tracker/`.

- **Was "all or nothing" right?** I agree with refusing the entire batch when one posting fails verification. This makes the approval decision consistent and prevents a partially valid shortlist from being treated as fully approved. The three remaining postings can go through a fresh proposal and approval process rather than being silently carried forward.

- **Recovery decision:** I chose to reconsider the three OpenAI postings through a new proposal, excluding the Anthropic posting that failed verification. This gives the remaining opportunities a new fingerprint and expiry and requires them to pass the gate again. I will consider approving them while keeping the sponsorship question explicitly unresolved.

- **Remaining uncertainty:** The closure was simulated, so this test does not establish how every real-world job-board failure would behave. It also does not prove that A9 can detect every possible change to a posting or determine whether a role is genuinely suitable for Priya. In particular, it does not resolve whether OpenAI can sponsor her after OPT.

## 4. The recovery, checked

| step                                   | record                                                                                                                                                                                                                                                                                                                                                  |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| re-proposal without the closed posting | `out/proposals/P-20261214T005858Z-recovery-1.json` (fingerprint `0f9a7e215b7f…`), built 2026-12-14 00:58:58 UTC with `--only` for the 3 OpenAI uids; full live run (1,769 evaluated), all 3 found, none dropped                                                                                                                                         |
| my decision on it                      | `out/approvals/P-20261214T005858Z-recovery-1--approve--20261214T010257Z.json` (approve, 01:02:57 UTC; reason typed by Saloni; sponsorship left unresolved)                                                                                                                                                                                              |
| export, with A9                        | `out/act/exported-P-20261214T005858Z-recovery-1--approve--20261214T010257Z--20261214T010350Z.json`: A9 fresh GETs to `jobs.ashbyhq.com` at 01:03:50 UTC, 3 × HTTP 200, title/location/text unchanged, `counts: true`; tracker written to `out/tracker/approved-P-20261214T005858Z-recovery-1.csv` (3 rows, each carrying the record id and fingerprint) |
| compared with the failure              | Failure: 4 items, 1 SIMULATED 404, `counts: false`, nothing written. Recovery: 3 items, 0 failures, no simulation, tracker written. The closed posting is not in the new proposal, so no earlier approval was reused; the old record `P-20261214T005210Z-reviewed-four-1` stays refused.                                                                |
