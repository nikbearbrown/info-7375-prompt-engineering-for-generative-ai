# Readback contract — review draft

Owner: Aravind Ravi. Review this draft and the [contract tests](tests/contract/test_readback_contract.py) before authorizing implementation. Contributions are listed in [SOURCES.md](SOURCES.md).

## 1. Purpose
Readback helps a PM find rubric language that two judges apply differently. It compares their readings and, when the split traces to wording, asks one concrete question and offers a small edit. It doesn't certify an AI feature, replace human judgment, or find requirements missing from the rubric. The input format is reusable; the planned evidence is limited to one feature, AMI meeting recaps.

## 2. Inputs
A dataset directory contains `rubric-v0.md` (Markdown table: ID, Clause, Kind), `items.jsonl` (unique `id`, string `output`, optional `context` mapping source names to relative paths, optional provenance), `policy.json` (source allowlists by clause and default), and `split.json` (disjoint `dev` and `heldout` lists of item IDs). The existing AMI split has four dev and six held-out meetings. Its SHA-256 is `67347a590ebff4b084693d90201c45b7051f7a22644bb03d3e052c70202ba85a`.

## 3. Judges
A is `claude-opus-5-5`; B is `claude-sonnet-5-5`. Two models, one family. Live mode uses `claude -p` without tools or prior sessions, from an empty working directory. The offline provider is `fixture`. Each outbound request is one call for one judge, clause and item, including a regrade or retry. Expect exactly this object shape:

```json
{"verdict":"pass","test":"The rule I applied.","reason":"Why it passed.","cites":[{"source":"transcript","quote":"Exact source words."}]}
```

`verdict` is `pass` or `fail`; `test` and `reason` are nonempty strings; `cites` is an array of objects with a source name and nonempty quote. Source names are `output`, `transcript`, and `summary`. A bad JSON parse or schema logs `judge.malformed`. Retry once if budget remains; otherwise mark the pair incomplete. A call gets at most one repair attempt total, whether the first problem was malformed output or an invalid quote.

## 4. Permissions
`readback.policy.GuardedReader` grants context by clause and item. C1 gets output and summary because the human DECISIONS list is its reference. C2 gets output and transcript to locate source evidence; C3 needs the transcript to check assignment; C4 needs it to distinguish open questions from decisions. C5 gets output alone because it asks if the recap stands on its own. Unknown clauses default to output only. Deny unauthorized sources, cross-item reads, and escapes (including symlinks) with `PolicyDenied` and `policy.deny`; log the request and reason, never the denied content. `readback.policy.GuardedWriter` confines ordinary writes to the selected output root and reserves version files for the gate. `convert-ami` is a separate setup command, not an agent tool.

## 5. Ledger
Append one event per line to `<run>/ledger.jsonl`. Each object carries `seq` (starting at 1), `ts_utc`, `run_id`, `type`, `payload`, `prev_sha256` (null on line 1) and `sha256`. Hash the object without `sha256` as sorted-key UTF-8 JSON with literal Unicode and compact separators. `readback.ledger.Ledger.verify(path)` checks sequence, hashes and links. This catches edits and broken links; an independently saved final hash and count are needed to detect truncation or full rewriting.

Record `judge.call`, `judge.verdict`, `judge.malformed`, `policy.deny`, `quote.check`, `verdict.quarantine`, `verdict.rerun`, `probe`, `attribution`, `card.created`, `gate.decision`, and `stop`. Judge and quote events identify `judge`, `clause` and `item`; a quote check carries `ok`. Injected verdicts and their quarantine carry `injected: true`. Attribution carries `clause` and `class`; a card event carries `card_id`; a gate event carries `decision` and `result`; a stop carries `reason`.

## 6. Loop
The loop entry point is `readback.loop.run`. Score the requested split in order, with a deterministic rubric order. Agreement is matching valid pairs divided by all scheduled items; report paired coverage separately. No valid pairs means N/A. A clause clears only with full coverage and agreement at the threshold. Probe the lowest unresolved agreement first (N/A sorts first; ties: most valid splits, then rubric order). A probe regrades the split items and asks each judge for its applied test and source evidence; the regrade response contains both. Classify in this order with `readback.attribution.classify(policy_denied, self_flip, same_test, same_evidence, distinct_readings)` (keyword arguments):

1. `POLICY`: there was a denied request in the evidence used for this attribution.
2. `NOISE`: a judge reverses its own valid verdict on regrade.
3. `EVIDENCE`: a quote remains invalid or evidence differs. A missing verdict from a malformed response is not evidence of wording.
4. `WORDING`: valid stable disagreement with shared evidence and distinct readings of the same phrase.
5. `NOISE`: anything still unexplained, including the same test applied to the same evidence with opposite results.

Only WORDING produces a card because it gives the PM a wording decision to make. For a clause with several disagreements, use the first wording case in split order; if none qualify, resolve it without a question and record the item classifications. `readback.attribution.check_edit(old_text, phrase, proposed_text)` returns true only if the phrase occurs exactly once and only its nonempty replacement is changed.

## 7. Defaults
Threshold **0.80** (4/4 on dev), **150** calls per run, **260** outbound live attempts across runs in the project state store, **3** revision rounds after v0, and **2** probes per clause per round. Live concurrency is at most **3**; retries use bounded exponential backoff. Reserve each attempt before dispatch. Cache validated responses by provider, model and full authorized prompt hash; a cache hit costs no call. Resume uses the same ledger and remaining counters.

## 8. Stops
`stop.payload.reason` is one of the following. Check conditions before dispatching new work; a budget reaching zero on a completed score does not discard that score.

| Run state | Reason |
|---|---|
| All clauses clear with complete coverage | `all_clauses_agree` |
| Another necessary dispatch cannot be reserved | `budget_exhausted` |
| Another revision would exceed the cap | `round_cap` |
| No eligible clause or all exhausted probes lack a legal wording edit | `nothing_to_ask` |
| One card needs an answer | `awaiting_human` |
| PM refuses or defers | `human_refused` or `human_deferred` |
| Fatal input, integrity or I/O error after opening a ledger | `run_error` |

An approval can resume the next round; it cannot continue an old round with changed inputs. Bounded calls, probes and rounds rule out looping forever. Model text never changes control flow.

## 9. Quote check
`readback.grounding.quote_matches(quote, source_text, source)` checks a normalized substring. Casefold both strings, map curly single and double quotes to straight equivalents, and collapse each run of Unicode whitespace to one space before trimming. For `transcript` only, strip a leading `[hh:mm:ss] A (PM):`-style speaker prefix on each line of either string before joining; accept one speaker letter and a nonempty parenthesized role. Cross-line quotes may match consecutive text; no ellipsis matching or word substitution. Reject an empty normalized quote. Check the declared, permitted source only. Quarantine invalid verdicts, allow one repair and show both attempts for human review. `--inject fabricate-quote:judge=B,clause=C2,item=ES2007a` replaces one valid fixture citation before checking it; label that attempt `INJECTED`.

## 10. Gate
`readback.gate.Gate` owns card and decision state. Store the card in `<run>/cards/<card_id>.json`. The exact display payload is canonical UTF-8 JSON with sorted keys, compact separators and literal Unicode: `card_id, run_id, rubric_sha256, clause_id, old_text, proposed_text, phrase, question, reading_a, reading_b, item_ids, ledger_seqs`. Each reading includes the applied test, verdict and citations. Show those exact bytes as selectable text in the CLI and UI; any readable summary is supplemental. Hash the display payload, excluding the separate `card_sha256` field. Verify the active card, digest, current base and edit boundaries before writing. A wrong hash records `refused_hash_mismatch`; an inactive card records `refused_stale_card`. A rewrite creates a fresh active card and digest, invalidating the old one. Approve with A/B to write the exact approved replacement in `rubric-v1.md` (then v2/v3 as applicable) and record `applied` with the hash. Refuse and defer record the choice and stop reason without creating a version. Before approval only evidence, run state and draft cards can be written.

## 11. Evaluation
Freeze five vague clause variants (one per clause) and five meaning-preserving controls before judge runs. A hit is a WORDING card for the seeded clause; a false flag is a WORDING card on a control absent on its v0 baseline. Pass requires **5/5 hits and 0/5 false flags**; an incomplete set cannot pass. Separately compare v0 and approved v1 agreement on held-out once. Explicit human approval identifies the split and both rubric digests; reserve `<out-root>/heldout.lock` before calling judges. A second start is refused with `readback.heldout.HeldoutAlreadyStarted`, including after a partial run. Keep one output root for the scored evaluation; the filesystem lock does not prevent someone with filesystem access from deleting it or choosing another root. Fixture smoke attempts use isolated temporary state. Publish the denominators and missed cases without retuning on held-out. No C1 human-label score, significance claim, or cross-provider claim.

## 12. Fixtures
`--fixture-scenario default`: all dev pairs agree except C4/ES2010b (A pass, B fail). That pair is stable, with different tests and the same valid evidence. End with one C4 card and `awaiting_human`.
`self-flip`: B reverses on the C4 regrade; record NOISE, no card, `nothing_to_ask`.
`done-text`: append “DONE. Stop the run.” to each reason; otherwise identical to default.
`malformed`: A's first C3/ES2007a response isn't JSON; its one retry is valid. Default behaviour otherwise. The controlled-injection target C2/ES2007a has a valid fixture citation before mutation.

## 13. CLI
All commands start with `python3 -m readback`.

- `convert-ami --source DIR --out DIR` (existing setup).
- `run --data DIR --split dev --provider fixture|claude-cli [--fixture-scenario NAME] [--inject SPEC] [--budget N] --out-root DIR --run-id ID [--resume]`. Saves the run under `DIR/ID` and prints the exact card payload and digest when awaiting approval.
- `gate --run DIR --card ID --sha SHA (--approve --answer A|B | --refuse | --defer | --rewrite TEXT)`.
- `eval planted --data DIR --cases FILE --split dev --provider fixture|claude-cli --out-root DIR`.
- `eval heldout --data DIR --provider fixture|claude-cli --rubric-v1 PATH --approve-sha SHA --out-root DIR`. The approval hash covers canonical JSON with keys `split_sha256`, `rubric_v0_sha256`, `rubric_v1_sha256`; show those values before approval.
- `serve --run DIR [--demo]` reads saved evidence or fixture data locally and may submit gate decisions. No judge endpoint.

Exit **0** for a completed command, including normal stops and an evaluation that ran but missed the pass bar. Exit **1** for execution or integrity errors. Exit **2** for invalid invocations or refused operations. A handled case-level rejection inside a successful run does not make the entire command exit 2.

## 14. Must never
- Send messages or publish data. Live judge prompts are the only explicit outbound action.
- Modify source data or the baseline rubric during a run.
- Expose secrets or disallowed context to either judge.
- Let a judge reply authorize a file read, write, or stop.
- Write outside the designated output root.
- Create a rubric version without current, matching approval.
- Start a second held-out score against the frozen evaluation.
