# Friction log · December 12–13, 2026

I reconstructed this account from the project history, the review reports and the saved runs. The requests below are paraphrases. I used AI assistance to organize the log. The original conversations stay private.

## 1 · Choosing examples that actually test the rule

**Request.** I asked for a review of the evaluation examples against the earlier assignments. Claude’s original brief treated A07 as a keyword-only miss and a disappearing listing as dead.

**What changed.** I kept A07 for historical review with its 3+ years requirement visible. The JS3 analysis had judged the posting relevant. A claim about matching two years was the weak part. I also kept “absent” separate from confirmed closure. The [evaluation cases](EVALUATION.md) use S1 for explicit closure and S4 for the sales-only role. The distinction is recorded in the [design notes](DESIGN_NOTES.md) and the revisions from `977b97a` to `8ee88ea`.

## 2 · A high skip rate hid how little JS5 changed

**Request.** I wanted the inherited filter counted separately. Claude’s first review reported 236 inherited rejects. The snapshot has 237 hard-rule rejects and one below threshold.

**What changed.** I used present postings as the main denominator. Of 183, the earlier filter had already rejected 179. JS5 excluded two of the remaining four for sponsorship. I kept the separate all-records count so the absent keep would not disappear from the explanation. The [baseline test](test_js5_contract.py) checks the breakdown. The [probe report](runs/probes/2026-12-13T04-04-47Z/report.json) records two false positives even though all six mechanical predictions held. I still lack independent pre-run confirmation of the fixture labels.

## 3 · A failed display could hide one failure reason

**Request.** I wanted to see what happened to the old yes after a title changed. Claude pointed out that the live console would stop before asking for a response.

**What changed.** I accepted the distinction between a real prompt and a labeled simulation with a response supplied up front. The tests at `a1468f9` came before Claude’s gate at `307abb3`. The [first saved run](initial-pytest.txt) had three passes and 83 import errors. Those errors only showed the implementation was missing. In [F1](runs/f1/2026-12-13T03-58-09Z/report.json), T2 stopped before the prompt, T3 exposed both mismatches and T4 isolated the source check.

## 4 · Editing the wording changed the fingerprint

**Request.** I asked for the documents in my own voice and requested an AI-assisted check after the policy wording changed. The approval contract itself was hashed, so even the wording edit changed the proposal fingerprint.

**What changed.** I kept both runs. The first is recorded at `9a81f7c`. An OpenAI assistant reran F1, compared the two proposals and recomputed the later digest. The rerun is recorded at `e1657f4`. Only the policy hash differed across rebuilds. I reviewed the two recovered cards in the terminal under the later fingerprint. The [recovery note](runs/f1/2026-12-13T03-58-09Z/RECOVERY_REVIEW.md) records the decision. The assistant also checked the private local record. That access should have been clearer in the register.

## 5 · A passing checker could lose the reason I cared about

The [packet reviewer](PACKET_REVIEW.md) found that removing A07’s phrase and updating the pins could pass the original checker. I accepted that finding. A correct title alone wouldn’t tell me the experience caveat had disappeared.

Claude’s fix in `0050d96` added phrase and caveat checks. The [new tests](test_js5_checker_phrase.py) include blanking the phrase after recomputing the pins. The [combined suite](audit_checks.txt) passed. Both readers still rely on the same selected sentence, so I’m keeping the original-context check for myself. That limit shaped [my transfer decision](TRANSFER.md).
