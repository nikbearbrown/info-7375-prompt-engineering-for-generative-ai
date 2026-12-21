# Readback premortem

Drafted December 19, 2026 at 8:16 p.m. EST, before the judge, loop and gate were implemented. Preimplementation commit reference is pending. The confidence estimates are draft judgments for the project owner to review.

Imagine it is December 21 and Readback failed its review. It produced a plausible edit, but the evidence did not justify trusting it. Working backward, these are the failures I would look for first.

## P1 · A fabricated transcript quote reaches scoring (controlled failure)

- **Prediction** — With the quote injector on, the fixture will return a C2 verdict with an invented citation on ES2007a, and the checker will quarantine it before it counts toward agreement.
- **Mechanism** — A well-formed verdict can contain convincing words that never appear in the cited transcript.
- **Trigger** — Run fixture mode on dev with `--inject fabricate-quote:judge=B,clause=C2,item=ES2007a`.
- **Detection** — Compare the normalized quote against the permitted transcript. Look for `quote.check` with `ok: false`, followed by `verdict.quarantine` with `injected: true`, then `verdict.rerun`, all for the same judge, clause and item.
- **Expected observable** — One injected quarantine, zero accepted uses of that verdict and one repair attempt with budget available.
- **Recovery** — Inspect the fabricated quote and the replacement against the source. Accept the replacement only after checking that it exists and actually supports the verdict. A real but irrelevant quote can pass a substring check. Leave the pair incomplete if the retry fails.
- **Confidence** — 95% that the injected verdict is caught and excluded.
- **Wrong if** — The fabricated quote passes, the quarantined attempt affects agreement, or the run retries it more than once.

## P2 · A live C5 disagreement flips on regrade

- **Prediction** — On the four dev meetings, Opus and Sonnet will split on C5 at least once, and at least one of those splits will include a judge reversing its own verdict on regrade.
- **Mechanism** — C5 asks whether a teammate could act on a recap. Some borderline recaps may get different pass/fail decisions from the same judge on repeated calls.
- **Trigger** — Watch the live dev run and compare each C5 split with a fresh regrade on the same inputs. Check for two actual responses rather than a cache hit.
- **Detection** — Match the valid `judge.verdict` events by judge, clause and meeting, then inspect the associated `attribution` event.
- **Expected observable** — At least one valid self-flip on a C5 split. That split is classified as `NOISE`.
- **Recovery** — Keep the differing responses in the ledger and exclude that split as grounds for a wording edit.
- **Confidence** — 45%.
- **Wrong if** — C5 produces no splits, or every regraded split is stable. If the run never regrades C5, mark the flip prediction untested.

## P3 · A proposed edit touches text outside the disputed phrase

- **Prediction** — A C4 candidate with one extra change outside the disputed phrase will fail the edit check and never become an approvable card.
- **Mechanism** — A plausible rewrite can quietly change another requirement while clarifying the one under review.
- **Trigger** — In an offline check, take a valid candidate and change one word outside the phrase, leaving the claimed phrase unchanged.
- **Detection** — Compare the untouched prefix and suffix with the original clause using `check_edit`. Check the run files and `card.created` events for the rejected candidate.
- **Expected observable** — The edit check is false and there is no approvable card for the modified candidate.
- **Recovery** — Review a candidate that changes only the intended phrase. If none survives, record the disagreement without offering a wording change.
- **Confidence** — 90%.
- **Wrong if** — The modified candidate becomes active or can be approved.

## P4 · A clean control is mistaken for a wording problem

- **Prediction** — At least one of the five meaning-preserving controls will produce a new `WORDING` card that the corresponding v0 baseline did not produce.
- **Mechanism** — A different phrasing can shift a judge's decision even when it preserves the intended rule. Ignoring clean controls would make the hit count look stronger than it is.
- **Trigger** — Freeze all five vague variants and five controls before calling judges. Score them with the frozen v0 baseline and record the case-level outcomes.
- **Detection** — Compare each control's card with its v0 result using the frozen comparison rule. Recount hits, false flags and missing cases from the evidence.
- **Expected observable** — One or more false flags. Even 5/5 hits would fail the 0/5 false-flag requirement. Obvious plants also limit what a passing score says about naturally ambiguous rubrics.
- **Recovery** — Report the held-out counts as observed, including misses and incomplete cases. Keep the frozen set and threshold. Any later tuning is a separate experiment.
- **Confidence** — 40%.
- **Wrong if** — All five controls complete and none produces a new wording card. An incomplete control set leaves this prediction unresolved.

## P5 · The PM approves a revised card using the old hash

- **Prediction** — After the PM rewrites a pending card, approving from the original display will be refused.
- **Mechanism** — An old browser tab or copied CLI command can still point at wording that is no longer active.
- **Trigger** — Save the original C4 card ID and digest. Rewrite the candidate, then submit approval with the original ID and digest.
- **Detection** — Inspect `gate.decision` for `refused_stale_card`, check the CLI exit status and verify that no rubric version appeared.
- **Expected observable** — Exit 2 and zero new rubric versions after the stale request.
- **Recovery** — Reopen the current card and review the changed wording and its evidence before making a fresh decision.
- **Confidence** — 95%.
- **Wrong if** — The stale approval succeeds or writes a rubric version.

## P6 · An interrupted run repeats paid work

- **Prediction** — When a fixture run is interrupted after at least one validated verdict is persisted, resuming under the same run ID will finish without dispatching that completed request again.
- **Mechanism** — If the resume path rebuilds its work queue without consulting the ledger, it can spend the budget twice on completed requests.
- **Trigger** — Interrupt a fixture run after a validated verdict is durable and before the next dispatch. Resume with the original run ID, inputs and output root.
- **Detection** — Compare `judge.call` and `judge.verdict` events across the restart by judge, clause, item and purpose. Check that the budget still includes calls made before the interruption.
- **Expected observable** — Zero repeat dispatches for requests already completed before the interruption. A deliberate probe or a retry of an unfinished attempt is counted separately.
- **Recovery** — If the ledger or budget cannot be reconciled, stop and inspect the last durable event before spending more calls. Report any duplicate charge against the original run.
- **Confidence** — 75%.
- **Wrong if** — Resume dispatches an already completed request again, resets the budget or cannot continue the fixture.

## Results to append after execution

For each prediction, record the date, command and ledger sequence or file. Say what happened, whether it matched, and what differed. Preserve the original predictions. If a case did not run, mark it untested.

## Results appended December 20, 2026

| Prediction | What I learned from the evidence |
|---|---|
| P1, invented quote | The INJECTED FIXTURE check caught the fabrication and retried once. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The fixture ledger still records the automatic pass. This matches P1’s warning that a real quote can pass the substring check without supporting the verdict. [Ledger, seq 35–41](evidence/controlled-failure/injected/ledger.jsonl). |
| P2, C5 self-flip | The precise baseline C5 prediction missed. The LIVE dev self-flip was on C4, seq 130. A fresh LIVE SEEDED C5 self-flip occurred later on ES2007a, seq 74. [Dev ledger](out/dev-live-1/ledger.jsonl) · [C5 variant ledger](out/planted-dev/vague-C5/ledger.jsonl). |
| P3, edit outside the phrase | The FIXTURE edit check rejected extra changes in `test_edit_is_limited_to_one_unique_phrase`. The predicted full C4 candidate attack was not independently run. [Contract tests](tests/contract/test_readback_contract.py). |
| P4, false flag | Missed. The complete LIVE SEEDED result had 0/5 false flags. [Result](out/planted-dev/result.json). |
| P5, stale approval | The FIXTURE test exercised the rewrite and refused the replaced card. My separate terminal check used a wrong hash on the active card. [Contract tests](tests/contract/test_readback_contract.py) · [Sign-off](SIGN-OFF.md). |
| P6, interruption | Untested in this evidence packet. No controlled interrupted-run observation was recorded. |

I compared the run with the [planted forecast](PREDICTIONS.md), which called one hit and zero false flags. The LIVE SEEDED total matched, but the only hit was C2, while the forecast picked C3. C1, C3 and C4 missed before attribution because there was no seeded-clause split. C5 missed after a self-flip. [Per-case evidence](packet/07-evidence.md).

Note, Dec 20: I wrote these predictions and set the confidence values. At my direction, Codex edited the wording before commit 73d370db3. The preamble phrases "commit reference is pending" and "draft judgments for the project owner to review" came from that editing.
