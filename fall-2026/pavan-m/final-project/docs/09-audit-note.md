# 09 · Audit note

**Previous:** [08 artifact](08-artifact.md) · **Next:** [10 transfer-reflection](10-transfer-reflection.md)

## Predictions before critique
Every prediction was committed before the run it predicts ([PREDICTIONS.md](../PREDICTIONS.md)):
held-out set 1 (`28e10a90`): too pessimistic on both counts (predicted 11–12/15 and fewer than 4/15
abstentions; observed 15/15 and 11/15). Held-out set 2 (`e53315af`): all five predictions within range.
Controlled failure D (`30f6c5ab`): every part held, including "seen passes while support fails."

## Findings, and my verdict on each
The reviewers here are the independent checker (no AI) and the gate cards it produced, plus Claude's review of
the build. A finding is **genuine** if it shows a real failure of the system or its test data, and a **false
positive** if the flag was wrong.

| # | Finding | Source | My verdict |
|---|---|---|---|
| 1 | v1 named `db_slow` on dev-07 (key: `resource_exhaustion`), 3/3 | checker | **Genuine**; key kept (DECISIONS 10). The service's timer counted pool-wait time as query time, producing misleading "slow query" lines. Unresolved: the flaw is still in the service (DECISIONS 18) |
| 2 | abl-04: v1 guessed `db_slow` 3/3 on an ablated twin | checker → gate | **Genuine**: the checker rightly flagged all three runs for guessing `db_slow` from API-side slow-query warnings after the pool-exhaustion lines were stripped. *(My gate reason: "claiming db_slow from API-side ~990 ms slow-query warnings alone, which do not explain the 502/503 failures.")* Test-data caveat: the ablation removed the pool lines but left the misleading slow-query lines (finding 1) |
| 3 | abl-02 and abl-07: a run guessed `bad_config` on each bad_config twin | checker → gate | **Genuine**: the checker rightly flagged the runs that inferred `bad_config` from leftover startup/config lines without explicit failure evidence in the log. *(My gate reasons cite pg_hba DETAIL lines and the `postgres-replica:5432` startup line.)* Test-data caveat: ablation cannot remove the configured value itself, so "no evidence" is arguable for this cause family |
| 4 | The baseline's "citation support 6/7" on dev, while naming the wrong cause | Claude's review | **False positive** in the report: support counted by accident. Fixed by adding "support, counting only runs whose cause is right"; the checker was not changed |
| 5 | v2 fixed dev-07 by avoiding the misleading lines | Claude's hypothesis | **Wrong**: the seen records show v2 read all 70 lines. Its answers reason about event order; why, 3 runs cannot show |
| 6 | Budget-cut runs: unrun incidents are absent from the report table instead of listed as "not run" | Claude's review | Genuine reporting gap. **Unresolved** (promised fix not made) |
| 7 | A real v2 run never cited an unseen line (30/30 + 21/21 + 3/3) | seen check | Not a failure; it also means the seen check never fired on a real answer. It is proven only by tests and controlled failure D |

## Failed cases
- dev-07 (v1, 3/3 wrong), abl-04 (v1, 3/3 guessed), abl-02 (v1, 1/3 guessed), abl-07 (v1 3/3 guessed; v2 1/3 guessed).
- The baseline failed 4/5 normal and 5/5 ablated incidents on both held-out sets.
- No held-out normal incident failed for any Claude version.

## Gap Account
What a reviewer of this kind, an automated checker plus my review of evidence cards, could never reach:
- **Agreeing wrong answers in real use.** The checker knows the cause only because I wrote answer keys. On a real
  incident there is no key: three runs agreeing on the wrong cause (v1 on dev-07) pass format, grounding and
  seen checks and are **not** sent to a person.
- **Whether a seen line was understood.** The seen check proves a line was returned, not that it was read or
  reasoned about correctly.
- **The seen check on short logs.** When the tools return the whole log (the stranger run: dev-02, lines 1–40 in
  one call), the seen check passes whatever is cited. It only constrains citations when the model reads part of a
  log, which these short logs rarely required. Pointed out by the stranger run ([STRANGER-RUN.md](../STRANGER-RUN.md)).
- **Real logs.** One synthetic service, fixed message formats, four cause families, logs of 24–108 lines. v2
  cannot read past 400 lines; longer logs depend on `grep_log`, which was never tested on a log that needed it.
- **My own competence as reviewer.** The gate records what I decided, not whether I was right; nobody reviewed
  my 12 decisions.
- **Tampering by someone with write access** to both the run and its decisions (the hash is tamper-evident only
  against a card that changes after it is shown).
- **The model provider's side:** what is retained from the prompts, and model changes between runs.
