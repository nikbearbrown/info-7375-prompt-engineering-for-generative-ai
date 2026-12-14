> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# JS5 live review run, 2026-12-09

This folder is a copy of the git-ignored live records under `out/`, made on 2026-12-09 at 18:17:22Z by Claude Code. Each copy matches its source byte for byte. No home-folder prefix was found, so the `[LOCAL_PATH]` redaction made 0 replacements. The hashes are in [MANIFEST.json](MANIFEST.json).

| Copy | Source in `out/` | sha256 |
|---|---|---|
| [packets/js5-live-amend1-r1.json](packets/js5-live-amend1-r1.json) | `out/packets/js5-live-amend1-r1.json` | `379a3c23…8c8e` |
| [decisions/da676ddd…-bc2bf8.json](decisions/da676ddd5876fc0b068d60e6601aa6e555fabdff5756cc89368619a5d9781c9c-2026-12-09T175053.148370Z-bc2bf8.json) | `out/decisions/` (the only file there) | `f48d4e8c…3199` |
| [review-sessions/review-2026-12-09.json](review-sessions/review-2026-12-09.json) | `out/review-sessions/` (the only file there) | `5d0da67d…ef79` |

**Searched for and not found.** `out/approved/`, `out/approvals/` and `out/executions/` do not exist in live mode. No live approval record exists, no execute record exists, and no shortlist file was written. There are no separate transcript files: the displayed packet and the terminal transcript are the `displayed_packet` and `transcript` fields of the decision record. The console output of `propose` was not saved.

## The packet

- Proposal `js5-live-amend1`, revision 1, run `run-20261209T174306Z-c12108`, mode `live`. The packet was prepared at `2026-12-09T17:43:06.540712Z`.
- Fingerprint `da676ddd5876fc0b068d60e6601aa6e555fabdff5756cc89368619a5d9781c9c`. Claude Code recomputed it from the copied `body` on 2026-12-09, and it matched. The output sha256 `d4494760…78b9` also matched `output_text`.
- Build `e1b5834d…6ed9`, which is the recovery build accepted in [RECOVERY-REVIEW.md](../../RECOVERY-REVIEW.md). The git commit was `280514f9`, with a clean working tree in the project.
- The machine decision was `allow` with no reasons. The five postings match [APPROVAL-AMENDMENT-1 §5](../../APPROVAL-AMENDMENT-1.md#5-use-these-five-candidates-for-the-live-proposal). All five read `unknown/silent` with the label "Sponsorship unknown—verify manually before applying." All text and status observations are dated 2026-12-04 17:51:13Z.
- Destination: `out/approved/shortlist-js5-live-amend1-r1.json` (not created).

## Commands

*Added 2026-12-09 after review F17.* Tushar states that he pasted `propose` and `review` together into his own Terminal. That fits the record: the packet was prepared at `17:43:06.540712Z` and shown at `17:43:06.737237Z`, 0.2 s later. The terminal lines themselves were not saved. The lines below are **reconstructed** from the packet's recorded `request`: proposal ID, revision, mode, the postings in request order, and the session ID. The run ID `run-20261209T174306Z-c12108` has the format `propose` generates when `--run-id` is not given. The interpreter path (`.venv/bin/python` or another) is not recorded.

```bash
.venv/bin/python -m agent.gate propose --mode live --proposal-id js5-live-amend1 --revision 1 \
  --postings greenhouse/stripe/6042172,greenhouse/stripe/8128744,ashby/notion/297b4ece-765f-4eea-b1b8-46057cb6501f,ashby/notion/ca74504a-9b91-4ce3-b0df-97919b46e749,ashby/notion/e32799d2-8ef8-4803-8189-c72514afa816
.venv/bin/python -m agent.gate review --packet out/packets/js5-live-amend1-r1.json --session review-2026-12-09
```

`--mode live` is the default, so the original line may have omitted it. `execute` was not run.

## Sessions

Only one review session record exists: `review-2026-12-09`. No second session was found under `out/review-sessions/` or anywhere else in `out/`.

| Session | Shown at (UTC) | Decision time (UTC) | Decision | Text entered |
|---|---|---|---|---|
| `review-2026-12-09` (the first and only one) | `2026-12-09T17:43:06.737237Z` | `2026-12-09T17:50:53.148370Z` | `later` (`executable: false`) | `APPROVE f724adebaa7d54df7cc682ea1b98eda65b1f7fedf3100485fe1fc35abf6ee20e` |

- Input mode: `interactive-terminal`. Review time: 466.409 s, which is 7 min 46 s of the 20-minute session budget. One packet and five distinct postings were shown, with no escalations.
- The entered fingerprint did not match the packet fingerprint `da676ddd…`. Under [APPROVAL.md §2](../../APPROVAL.md#how-i-give-approval) ("Anything other than that exact command is not a yes"), and as `agent/gate/prompt.py` implements it, the gate recorded the input as **later**. It created no approval, so the 30-minute lifetime never started.
- The session lists `da676ddd…` under `declined_fingerprints`. This unchanged packet cannot be shown again in session `review-2026-12-09`.
- The record shows what was typed at the prompt. As APPROVAL.md §2 says, it cannot prove who typed it.

## What `f724adeb…` is

**Identified.** `f724adebaa7d54df7cc682ea1b98eda65b1f7fedf3100485fe1fc35abf6ee20e` is the SHA-256 of the saved JS4 day-2 Greenhouse Stripe listing response:

`../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b/raw/greenhouse/stripe/attempt-1.raw` (5,896,347 bytes)

- Claude Code recomputed it with `shasum -a 256` on 2026-12-09. JS4's [live-day2 MANIFEST.json](../../../js4-plan-evidence-memory/evidence/runs/live-day2/MANIFEST.json) records the same value as `sha256` and `copy_sha256` for that file.
- **In this packet:** it is the `text_source.sha256` and the `status.evidence_sha256` for the two Stripe postings, `6042172` (`body.postings[3]`) and `8128744` (`body.postings[4]`). It also appears twice in `output_text` as `text_source_sha256`.
- **In the displayed packet** it appears 4 times: two `Text … sha256` lines and two in the output bytes. The last of those is the `text_source_sha256` of `8128744`, the final 64-character value printed before the `Fingerprint :` line. That is a description of the screen, not a finding about why that value was typed.
- **Not a fingerprint.** No packet under `out/` has a fingerprint starting `f724adeb`. That covers this packet, the 46 files under `out/synthetic-test/` and `out/archive/` that contain the hash, and every earlier packet.
- **Other places it appears:** `build-inputs.json` (0 occurrences); `evaluation/manifest.json` (as a fixture/source `sha256`); `evaluation/results.json`; `evidence/recovery/results.json`; `labels/sponsorship-evidence-sheet.md` (as the source hash of Stripe rows, e.g. rows 2.1, 3.1, 3.2); and earlier synthetic packets in `out/archive/first-attempt-7983e94b-synthetic-test/packets/`. Every occurrence is the same Stripe source-file hash.
- **Propose output:** not saved. Per `cmd_propose` in `agent/gate/__main__.py`, it prints only the packet path, fingerprint, destination and machine decision, so it would not have shown `f724adeb…`.

## Outcome

**Live approval not completed; the gate did not accept APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER.** No second attempt was made (Tushar's decision, 2026-12-09).

The live run produced a valid, machine-allowed packet and one human review. Nothing was approved, executed or written. See [DECISION.md](../../DECISION.md).
