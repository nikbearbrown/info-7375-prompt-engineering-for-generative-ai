# Data boundary

*Claude's draft, 2026-12-07; PENDING the author's review. The register [../REGISTER.md](../REGISTER.md#1-data-classification) is the authoritative list. This page summarizes where the boundary lies.*

## Inside the boundary (bundled, read-only)

These are the only inputs a proposal can be built from. Each is bundled in `inputs/` with its sha256 in `inputs/MANIFEST.json`, and checked with `python3 -m js5.bundle_inputs --verify`.

| Bundled file | Derived from | Content | Class |
|---|---|---|---|
| `inputs/js3/claim_labels.json` | JS3 `output/shortlist_packet.json` | Six claim labels × 47 postings (the author's JS3 `my_label`) | derived from public data |
| `inputs/js3/filter_results_passed.json` | JS3 `output/filter_results.json` | 47 passed rows of 1779 | derived from public data |
| `inputs/js3/scorer.py` | JS3 `js3/scorer.py` | queue order only, never evidence | code |
| `inputs/js4/liveness_results.json` | JS4 `output/liveness_results.json` | 47 checks: 35 live, 12 gone, run started 2026-11-30T16:59:42Z | public observation |
| `inputs/js2_raw/*` (3 files) | JS2 `output/raw/` | Raw public ATS records, fetched 2026-11-06 | public |
| `inputs/candidate_scope.json` | JS2 `persona/priya-nair.profile.json` | Four fields of the **fictional** persona | synthetic |

## Outside the boundary (never bundled, never read)

- **Persona and résumé material.** The persona's contact details, the résumé, education dates and location are left out. `tests/test_bundle_privacy.py` injects them into a fake source tree and checks they never reach the bundle.
- **Unused labels.** JS3 claims that JS5 does not use (`masters_ok`, `years_within_reach`, `asks_python`) and JS3's candidate block are left out.
- **Earlier projects.** JS1 to JS4 are never read at run time, and the bundler reads them only to rebuild. `tests/test_standalone.py` checks that no module refers to a sibling folder.
- **Application URLs.** Lever's `applyUrl` is present in the raw data but no code reads it (`tests/test_register.py::test_no_code_reads_apply_urls`).
- **Private material.** Conversation transcripts, credentials, tokens and `.git/` are excluded from the submission ZIP ([artifact](artifact.md#rebuild-from-the-zip)).

## Evidence that is not available (R10)

- **Greenhouse descriptions.** The JS2 snapshot saved the 33 databricks and stripe postings without description text. Sponsorship and clearance requirements in those postings are therefore unknown. They are not screened, every record says `text_screen: unavailable`, and both `*_unverified` flags are always set (APPROVAL.md C24). Fetching descriptions would be a new network scope, and the author decided not to make any further Greenhouse requests now (D5), so this stays a documented limitation.
- **Current liveness.** The only liveness evidence is from 2026-11-30, older than 72 hours.
- **Human authorship of a record.** No mechanism establishes who wrote an approval file, so production records fail closed (rule 16).

## Network boundary

No module except `js5/refresh_liveness.py` imports a network library (`tests/test_register.py::test_network_and_messaging_imports`). That module:

- reaches only `boards-api.greenhouse.io` and `api.lever.co`, over https, without following redirects;
- is limited to 100 requests and 120 s per run;
- sends nothing without `--live`;
- **has never been run live.** Running it is a [human gate](gates.md#human-gates) (G2).

## Personal data that does exist

- **Real proposals and audit lines.** A production proposal, and its audit line, would name the configured approver, the author. None of the committed runs built a proposal. The only committed outputs with the author's name are the R1 demonstration's `proposal.json` and `audit.jsonl` in `output/demo/fabricated_production_record_refused/` (checked 2026-12-13).
- **Future approval records.** `approvals/*.json` would hold the author's name, decision and time. None exists.
- **Git history.** Commits carry the author's name and email in `.git/`, which is never bundled.

See [action-surface-map.md](action-surface-map.md) for who may write each of these.
