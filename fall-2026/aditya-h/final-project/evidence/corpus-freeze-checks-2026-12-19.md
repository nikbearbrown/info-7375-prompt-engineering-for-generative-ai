# Pre-freeze checks (run by Claude Code, 2026-12-19)

**Frozen files are unchanged.** Last commit touching each:
- `eval/split.json`: bc8232c (2026-12-15)
- `packet/plan.md` (thresholds) and `packet/pre-mortem.md`: b18f001 (2026-12-17)
- `CONTRACT.md`: a484362 (2026-12-17, Aditya's sign-off)

None has uncommitted changes.

**Caveats reach both A and C** (one-off check; a temporary caveat was set in memory on one S01 source and never saved):

| Check | Result |
|---|---|
| A: baseline task carries the caveat | True |
| A: baseline prompt has the caveat rule | True |
| C: agent prompt has the caveat rule | True |
| C: `read_source` returns the caveat | tested in `tests/test_caveats.py` |
| Evaluator prompt flags `caveat_ignored` | True |

**Mutation check after the caveat change:** 10/10 wrong versions still caught.

## Terms review and source replacement (2026-12-19, later the same day)

Run by Claude Code and two subagents, applying Aditya's rule: "replace where quotation is prohibited or permission unclear". Nothing here was checked by Aditya yet.

- **Terms:** every non-federal publisher's terms page was fetched as text and the deciding clause quoted. 18 sources were removed (PROHIBITED: Baymard, Microsoft, FIDO Alliance, IIE, NAFSA; UNCLEAR: Google blog, Champions 12.3, ITU, Spiegel/Northwestern, HEPI; S03-M1 removed as a secondary citation). 19 were added. The corpus went from 43 to 44 sources. Details are in `corpus/REMOVED-SOURCES.md`.
- **Verifier:** `python3 corpus/verify_corpus.py` passed: 10 scenarios, 44 sources, 0 failures, all raw-verified.
- **Excerpt length:** every excerpt is 25 words or fewer (longest 25).
- **Caveats:** 25 sources carry one. Owner-specified caveats were kept where the source survived (S05-F1, S08-U1). The S02 vendor-bias disclosure moved to the replacement sources.
- **Tests:** 56 run, OK. **Mutation check:** 10/10 caught.
- **Mock suite** (offline, mock model): code catches F1–F4, F7 and F8 at 4/4. F5, F6 and F9 are caught at 0/4, which is expected because they are evaluator-only. Clean drafts gave 0 false alarms, the same as before the corpus change.
- **Planted claims on S01:** F9 now uses S01-E1's "12%" and passes the code checks ('supported', no flags), as the pre-mortem predicts. F3 uses "35%" and is downgraded with `number_not_in_quote:35%`.
- **Frozen files** (`eval/split.json`, `packet/*`, `CONTRACT.md`) have no changes.
- **Found:** the number check reads digits only. S05-F1 and S09-F1 state their figures in words, so a correct claim citing them as "63%" or "14%" would be downgraded. This is not fixed; it is open decision 2 in `corpus/CORPUS-REVIEW.md`.

## Final verification before the freeze (after Aditya's approval with corrections)

Run by Claude Code on 2026-12-19 (ET). Aditya has not re-run these himself.

| Check | Result |
|---|---|
| `python3 corpus/verify_corpus.py` | 10 scenarios, 44 sources, 0 failures; all 44 raw-verified; licences, terms verdicts and blocked hosts checked |
| `python3 -m unittest discover -s tests -t .` | 67 tests, OK: 50 contract (T01–T50), 3 scoring regression, 3 caveat, 8 number-check, 3 attribution |
| `python3 tools/mutation_check.py` | Unmutated control passes; 12/12 wrong versions caught, each by its own relevant tests |
| Mock planted-fault suite (offline) | Code catches F1–F4, F7, F8 at 4/4; F5, F6, F9 left to the evaluator (0/4 in mock, expected); clean drafts 0 false alarms. Unchanged by the number-check change |
| F9 fixture (S01-E1, "12%") | Quote and number checks pass: `('supported', [])`. This is the mechanism the pre-mortem predicts |
| F3 fixture (S01-E1, "35%") | Downgraded: `('hypothesis', ['number_not_in_quote:35%'])` |
| Offline mock S01 runs (plain, F9, F3) | All three succeeded with scripted gate answers (operator "Claude Code (offline mock check, not Aditya)"; not a human decision). Exports verified; each `brief.md` carries 4 credit and 4 licence lines. In the F9 run, the mock evaluator missed K9, as expected for mock |
| Frozen earlier | `eval/split.json` = bc8232c, `packet/plan.md` and `packet/pre-mortem.md` = b18f001, `CONTRACT.md` = a484362, byte-identical |
| No code reads `corpus_raw/` | `grep -rn corpus_raw productlens/` finds nothing |
| Removed-source copies | None left locally (searched the repo, `corpus_raw/` and Claude Code's scratch area) |

**Counts at freeze:** 10 scenarios, 44 sources, 44 reference facts, 67 tests, 12 mutations. The corpus went from 43 sources (12-17) to 44: 18 removed, 19 added.

**Freeze:** `corpus/FREEZE.json`, `frozen_at` 2026-12-20T03:44:32+00:00 (10:44 pm ET, 2026-12-19). It holds the SHA-256 of 15 files: the 10 `sources.json` files, `REFERENCE-FACTS.md`, the split, the plan, the pre-mortem and the contract. The verifier fails if any of them changes.

**Freeze commit:** `2771a2dcd07408c68c73a74fd50656229a2c77b2` (tag `corpus-freeze-2026-12-19`). It was `2913ebf` until the 2026-12-19 history remediation, which left its files byte-identical; see `evidence/history-remediation-record.md`.

## Checks after the history remediation (2026-12-19, ET)

Run by Claude Code after the rewrite and force-push (`evidence/history-remediation-record.md`).

| Check | Result |
|---|---|
| Fresh clone from GitHub (HEAD 4b89445, tag → 2771a2d) | None of the 17 removed strings appears in any of the clone's 15 commits |
| Gate commits in the fresh clone | bc8232c, b18f001 and a484362 present, same hashes, ancestors of `main` |
| Corpus verifier, fresh clone (no `corpus_raw/`) | 44 sources, 0 failures; FREEZE: all 15 frozen files match |
| Corpus verifier, working copy (with `corpus_raw/`) | 44 sources, all raw-verified, 0 failures; FREEZE matches |
| Tests, fresh clone | 67, OK |
| Mutation check, fresh clone | Control passes; 12/12 caught |
| Mock S01 run, fresh clone (scripted gates, operator "Claude Code (offline mock check, not Aditya)") | Succeeded; `python3 -m productlens verify` reports "export matches the Gate 2 approval"; `brief.md` carries 4 credit lines; `runs/` and `out/` stayed out of git |
