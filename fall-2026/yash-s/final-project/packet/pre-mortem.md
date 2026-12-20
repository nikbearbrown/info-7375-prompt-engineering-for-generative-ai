# Pre-mortem: the controlled failure

*Packet document 6 of 10 (Chapter 15). **Triggered on 2026-12-19 (05:16 UTC); see [Results](#results). My recovery decision was recorded at 05:30 UTC.** The failure and my prediction are mine, committed in [FRICTIONAL.md 5a](../FRICTIONAL.md) on 2026-12-16 (`7c1e2cd2`) and quoted unchanged below. Claude Code drafted the trigger and check procedure on 2026-12-18 from that prediction and [CONTRACT.md §3](../CONTRACT.md). This file must be committed **before** the trigger, and the independent check is written after it.*

## My prediction (FRICTIONAL.md 5a, quoted unchanged)

> I plan to change one character of a posting after its review card is displayed but before an approval is submitted. I expect the independent check to detect a mismatch between the original and recomputed SHA-256 fingerprints.
>
> The gate should refuse the decision with `card_changed`, record the failed attempt and leave the shortlist unchanged. I will document the exact trigger and independent-check procedure before running this experiment.

## Why it matters

If a card could change between what I saw and what is added, an approval would no longer be bound to what I saw. That is the whole claim of this project ([CONTRACT.md C3.4](../CONTRACT.md): the gate never trusts a hash it is given).

## The procedure

It runs in offline mode, so every record is SIMULATED and written under `simulated/` ([C10.4](../CONTRACT.md)). No network is used.

1. **Run the agent:** `python3 -B agent.py --offline --run-id cf-1`. It writes a proposal from the saved listings.
2. **Show the card:** `python3 -B server.py --offline`, then open one proposed Anthropic card from batch 1 in the browser (cards beyond the first 10 are deferred with `attention_budget`, [C4.4](../CONTRACT.md)). The page saves the card shown as `simulated/cards/<proposal>/<card-hash>.json`.
3. **Before the trigger:** copy the posting's raw listing file (`simulated/runs/cf-1/anthropic/raw-greenhouse-anthropic-attempt1-http200.json`) into `local-only/` (git-ignored), and record its SHA-256 and the SHA-256 of every shortlist file.
4. **The trigger:** change one visible character inside that posting's title or text in the raw listing file. Leave every other file unchanged.
5. **Submit:** on the same card page, choose `approve`, write my reason and submit.
6. **The independent check:** `independent_check.py`, a separate script that uses the standard library only and imports none of this project's modules. Reading files only, it reports:
   - whether the saved card file still hashes to the name it was saved under (the card I saw is intact);
   - the raw file's SHA-256 now, against the `raw_sha256` recorded in the card I saw (the mismatch the trigger creates);
   - the gate log's entry for this submission (expected: `refused`, `card_changed`);
   - whether every shortlist file is byte-identical to step 3.
7. **Recovery, with my review:**
   - Restore the raw file from the copy in step 3, and run the check again. It must show the raw SHA-256 matching the card again.
   - Open the card again. Its hash must equal the card I saw in step 2. Decide with my reason.
   - The refused attempt stays in the gate log; nothing is erased ([N10](../CONTRACT.md)).
8. **Record:** the commands, the check's output and my observations go in [evidence.md](evidence.md); my comparison with the prediction goes in [FRICTIONAL.md](../FRICTIONAL.md).

## Notes for the trigger (Claude Code's, not predictions)

- **One byte is enough.** The card records the raw file's SHA-256 (accepted on 2026-12-18 as T4, [CONTRACT-ISSUES.md](../CONTRACT-ISSUES.md)). Any change to that file therefore changes the card hash, even one the text conversion would hide. Changing a visible character tests the text binding as well.
- **Already covered by tests:** G01 (`card_changed`) and the T4 regressions check this on synthetic data. The controlled failure differs because it runs the real agent, the real page and a real browser, and because a check that shares no code with the gate confirms the result.

## Results

*Drafted by Claude Code on 2026-12-19 from the transcript. The comparison with my prediction is mine, in [FRICTIONAL.md](../FRICTIONAL.md).*

Claude Code ran the procedure above at my instruction, in this folder, SIMULATED (offline) only. The agent, the review server and `independent_check.py` ran in a sandbox that denies outbound network. The browser was headless Chrome 159, driven by a scratch script: it opened the card page and submitted the form the way a person would. Since 2026-12-19 the script is in the repository, byte for byte as it ran ([verification/scripts/cf_run.py](../verification/scripts/cf_run.py)). The full transcript is [transcript.txt](../simulated/controlled-failure/transcript.txt).

| Step | What happened |
|---|---|
| 1 | `python3 -B agent.py --offline --run-id cf-1`: 76 evaluated, 36 proposed (10 in batch 1, 26 deferred), 39 skipped, 1 escalated; proposal fingerprint `88a66a7ae7c0` |
| 2 | The card shown: the first Anthropic item in batch 1, `anthropic:4613568008`, "Research Engineer, Machine Learning (Reinforcement Learning)". The page showed hash `d40f5261ea29` and saved the card as `simulated/cards/prop-cf-1/d40f5261ea29….json` |
| 3 | `independent_check.py snapshot`: raw file SHA-256 `1c0d4af07e1b…`; the raw file copied into `local-only/` (git-ignored) |
| 4 | **The trigger:** byte 317641 of the Anthropic raw listing file, the first letter of this posting's title, changed from `R` to `X`. Parsing the file before and after confirmed that nothing else changed |
| 5 | `approve`, submitted on the same page without reloading it, with a written reason saying that Claude Code submitted it at my instruction: **refused, `card_changed`** ("the card rebuilt from the files on disk now differs from the card shown"). Nothing was added. No shortlist exists, and the refused approval wrote no decision file: decisions are numbered in order, and the only one in `decisions/prop-cf-1/`, `1.json`, is my later recovery decision (corrected 2026-12-19: this comes from the records, not from the independent check, which does not look at `decisions/`; audit F4) |
| 6 | **The independent check, exit 1** ([report](../simulated/controlled-failure/check-after-trigger.json)): the saved card is intact (its bytes hash to its name); the raw file's SHA-256 recorded in the card, `1c0d4af07e1b…`, against the SHA-256 now, `6b78d6e12ce9…`: **MISMATCH**; the posting changed since the snapshot: yes; the gate log holds the refusal for this card hash (read from the gate's own log, so not an independent confirmation of the refusal); shortlist files unchanged: yes, trivially, because there were none before or after |
| 7 | **Recovery:** the raw file restored from the snapshot copy. The check again, **exit 0** ([report](../simulated/controlled-failure/check-after-restore.json)): the raw SHA-256 matches the card again, and the refusal stays in the gate log. The card page, opened again, shows the same hash `d40f5261ea29`, and no new card file was saved |

**My recovery decision** (2026-12-19 05:30 UTC, on the review page, step 7): **`needs_advice`**, with my reason: "This role matches Priya's AI/ML interests, but it involves advanced reinforcement learning research, distributed training infrastructure, and industry ML research experience. The posting does not specify a minimum number of years, so I cannot confirm whether her experience is sufficient. I am requesting further review before proceeding."

- It is recorded as [decisions/prop-cf-1/1.json](../simulated/decisions/prop-cf-1/1.json). Its SHA-256, `fb92c03771ed…`, equals the `decision_sha256` in the [gate log](../simulated/logs/gate-log.jsonl). It is bound to the same card hash, `d40f5261ea29`, and to the proposal fingerprint `88a66a7ae7c0`, and it passed the host, origin and token checks.
- `needs_advice` adds nothing, so no shortlist file exists.
- The independent check, run again afterwards (printed only): the card is intact, the raw SHA-256 matches, and the gate log holds the refusal and then my decision for this card.
- **A display defect seen while deciding:** the card's "Authorization wording found" row showed one character per bullet when no wording was found. It was fixed on 2026-12-19 in [pages.py](../pages.py), with a regression test in [tests/test_pages.py](../tests/test_pages.py). Only the page's HTML changed; the card, its hash and the records did not.

**What the independent check shows, and what it does not** (added 2026-12-19 after the audit, finding F4). `independent_check.py` shares no code with the gate. Its exit code depends only on whether the raw file's SHA-256 still matches the one recorded in the card shown: it confirmed the trigger (exit 1) and the restore (exit 0) independently. It did **not** independently confirm the refusal: it reads that from the gate's own log, and the page showed it. Its "shortlist unchanged" was trivially true, and it does not check `decisions/`. The approval was sent by Claude Code through headless Chrome under my approver name, and the gate log cannot tell that from a person (audit F5). The records of the experiment are unchanged.
