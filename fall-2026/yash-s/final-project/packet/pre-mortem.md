# Pre-mortem: the controlled failure

*Packet document 6 of 10 (Chapter 15). **Nothing here has been triggered.** The failure and my prediction are mine, committed in [FRICTIONAL.md 5a](../FRICTIONAL.md) on 2026-12-16 (`7c1e2cd2`) and quoted unchanged below. Claude Code drafted the trigger and check procedure on 2026-12-18 from that prediction and [CONTRACT.md §3](../CONTRACT.md). This file must be committed **before** the trigger, and the independent check is written after it.*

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
