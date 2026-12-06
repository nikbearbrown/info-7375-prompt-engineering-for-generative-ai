# Run report: 20261206T214729Z-day2-live

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 860 |
| added | 232 |
| removed | 233 |
| live_checked | 8 |
| gone | 8 |
| claims_total | 6 |
| claims_supported | 6 |

Mode: **live**. Status: finished. Exit code: 0.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| gh-stripe | ok | api | 200 | 750 | 2026-12-06T21:47:29.715Z | bdfd475ca3a6 |
| lv-spotify | ok | api | 200 | 110 | 2026-12-06T21:47:30.282Z | 1cde996ea2bb |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 183 | 209 | 567 |
| lv-spotify | 49 | 24 | 61 |

## Liveness (single-posting endpoint)

| Posting | Status | HTTP | Reason |
|---|---|---|---|
| gh-stripe:8172510 | gone | 404 |  |
| gh-stripe:8172487 | gone | 404 |  |
| gh-stripe:8172508 | gone | 404 |  |
| gh-stripe:8258078 | gone | 404 |  |
| lv-spotify:92375b47-968c-4bad-83ee-c89b26b24e1d | gone | 404 |  |
| lv-spotify:c152d042-642d-4a48-862b-8be8d6cdc819 | gone | 404 |  |
| lv-spotify:abcc8b41-7553-4054-b5eb-8d3e49e00e25 | gone | 404 |  |
| lv-spotify:64ef2493-3b1e-407a-ac07-9e95a57f6d7c | gone | 404 |  |

## Claims and verdicts

claude calls: 6 (gh-stripe:7586413 error: Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs; gh-stripe:7983856 error: Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs; gh-stripe:7984866 error: Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs; gh-stripe:8186541 error: Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs; gh-stripe:8204227 error: Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs; gh-stripe:8435342 error: Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` and set CLAUDE_CODE_OAUTH_TOKEN for unattended jobs)

| Claim | Method | Verdict | Check |
|---|---|---|---|
| gh-stripe:7586413:location | rule | supported | location-structured |
| gh-stripe:7983856:location | rule | supported | location-structured |
| gh-stripe:7984866:location | rule | supported | location-structured |
| gh-stripe:8186541:location | rule | supported | location-structured |
| gh-stripe:8204227:location | rule | supported | location-structured |
| gh-stripe:8435342:location | rule | supported | location-structured |

## instruction_like_text

None found.

## Edges

14 edge checks, 0 failed.

