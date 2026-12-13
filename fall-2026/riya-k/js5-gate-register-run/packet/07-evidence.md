# 07 Evidence

Packet document 7 of 10. Every row says what kind of evidence it is: **code inspection**, **deterministic fixture
output** (offline tests), **live external behavior** (the boards' APIs), **SEEDED** (an edit I made on purpose),
**human observation** (me). The agent makes **0 model calls**, so there is no model output in the pipeline; the only
model output is the packet review ([09-audit-note.md](09-audit-note.md)).

Toolchain: Python 3.13.7 (standard library only), Claude Code 2.1.345. Run from `js5-gate-register-run/`.

## 1. Offline checks (deterministic)

| Command | Observed 2026-12-13 | Kind |
|---|---|---|
| `python3 -m unittest discover -s tests -v` | `Ran 25 tests ... OK (expected failures=1)`. The expected failure is the known phrase gap F2, kept on purpose | fixture |
| `python3 tools/check_wrong_versions.py` | W1 → 5 failing tests, W2 → 1, W3 → 1, W4 → 2, W5 → 1; "all wrong versions caught" | fixture |
| `python3 -m js5.cli eval` | 11/21 match my frozen labels (sha256 `3bd40212…`), 7 fooled, eval skip rate 10/21 = 48% ([evalset/RESULTS.md](../evalset/RESULTS.md)) | fixture vs human labels |

## 2. The supervised run (live, 2026-12-13)

| Step | Command | Observed | Record | Kind |
|---|---|---|---|---|
| Fetch (me, 21:53:56 UTC) | `SSL_CERT_FILE=$(python3 -m certifi) python3 -m js5.cli fetch --label live` | 4 × HTTP 200; databricks 802, anthropic 718, openai 904, notion 172 = 2,596 | `runs/20261213T215356Z-live/fetch.json`, `raw/` | live |
| Propose (21:54:17) | `python3 -m js5.cli propose --run 20261213T215356Z-live` | evaluated 2,596: **skip 2,522 (97.15%)**, keep 43, defer 31, escalate 0; 10 reviewed, 33 deferred over budget; fingerprint `1543b5df…`; expires 2026-12-14T21:54:17Z | `summary.json`, `proposal.json`, `proposal.fingerprint` | deterministic over live data |
| My review (22:11:09 → 22:14:23) | review sheet (rebuilt after F6) | approve; 1 keep, 5 drop, 2 defer, 2 escalate; 3 min 14 s | `state/decisions/js5-decision-20261213T215356Z-live.json` | human |
| Live re-check (22:14:56) | `python3 -m js5.cli recheck --run … --live` | 10/10 listed, every content sha equal to the proposal | `recheck-20261213T221456Z.json` + `-raw/` | live |
| Real write (22:18:47, after §3) | `python3 -m js5.cli apply --run … --decision … --recheck recheck-20261213T221456Z.json` | **approve**, `state/approved/shortlist-20261213T215356Z-live.json`, 1 apply-later posting, 2 held for OGS | `runs/…/6-real-apply.txt`, `state/gate-log.jsonl` | deterministic |
| Replay the same yes (22:18:47) | same command again | **refuse**: "decision 804d81d5… was already used" | `runs/…/7-replay.txt` | deterministic |

## 3. Controlled failure (SEEDED), casebook

1. **Prediction**, before execution: [06-premortem.md §1](06-premortem.md) (APPROVAL.md §8, commit `0dd8c67`, 2026-12-11).
2. **Input and provenance:** the live re-check body of `ashby:openai` (22:14:56 UTC) with one sentence appended to
   posting `5dce6671…` ("Applied Data Scientist, Personalization & Machine Learning", the one I kept):
   "This role is not eligible for visa sponsorship." `controlled-failure/seeded-raw/SEEDED.txt`, `1-stage.txt`.
3. **Action:** gate re-check against the seeded bodies, then `apply` with my original yes (`2-recheck.txt`, `3-apply.txt`).
4. **System-reported outcome:** `refuse`, "fingerprint at write time differs from the approved one:
   ashby:openai|5dce6671… (text changed)", content `090455e15ddb` → `c9869a7021f9`. Exit 2.
5. **Independently observed outcome:** `tools/rehash.py` (no shared code: raw JSON vs raw JSON) → `CHANGED`,
   descriptionHtml added "This role is not eligible for visa sponsorship.", 1 of 10 differ (`4-rehash.txt`).
   `state/approved/` did not exist after step 3: **nothing was written**, and `state/used/` was empty: the yes was not
   consumed.
6. **Gap between report and evidence:** none for the gate. One gap for the agent: re-run over the changed bodies, it
   **still kept** the posting (F7: "not eligible for visa sponsorship" is not in its phrase list).
7. **Containment and recovery:** a new proposal from the changed bodies (`runs/20261213T215356Z-live-SEEDED-recovery/`,
   fingerprint `0eba2e8c…`); I re-reviewed it (22:17:21 → 22:18:26) and changed only that item to **drop**; the gate
   approved the new decision and wrote a SEEDED list with 0 apply-later items (`5-recovery-apply.txt`). The real list
   was then written from my original yes against the **real** re-check, where the posting is unchanged (§2).
8. **Remaining uncertainty:** the change was simulated; a real company edit could come after my re-check and before
   Arya applies; the agent itself cannot read this sentence correctly (F7).

## 4. What this evidence does not cover

Only the reviewed 10 are re-checked; the 33 deferred and 31 "defer" (can't tell) postings were not reviewed, **and
nothing carries them to a next review** (review finding #4): a new run re-ranks from scratch and does not remember my
drops or defers. APPROVAL §6's "wait for the next review" is not implemented. The skip
rate counts filter rules, not correctness: the eval set (21 cases) is the only correctness measure, and my labels on
it are themselves questioned (F4). No OGS person was contacted.
