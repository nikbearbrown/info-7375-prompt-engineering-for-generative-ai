# 05 · Gates

| Decision | What I saw | Binding and outcome |
|---|---|---|
| Split freeze | Four dev and six held-out IDs | `67347a590ebff4b084693d90201c45b7051f7a22644bb03d3e052c70202ba85a`. [Split](../data/ami/split.json), `73d370db3`. |
| Preimplementation checkpoint | The preimplementation contract, premortem and tests I used to set the build boundary | The versions at `73d370db3` precede the loop commits. [Contract](../CONTRACT.md) · [Drafting credits](../SOURCES.md). |
| Shared evidence, Dec 20 05:55 EST | The smoke case motivated a rule that handles overlapping quotes | I chose intersecting located spans in the same source. [Tests](../tests/unit/test_step5.py), `179eb5fd2`. |
| Live allocation, Dec 20 | Around 05:55 EST I cut planted-on-held-out and reserved 30 calls. After dev, I reviewed the 42 calls already used. | Around 06:20 EST I accepted `260 − 42 − 30 = 188` for planted dev. [Result](../out/planted-dev/result.json). |
| Held-out base, Dec 20 06:02 EST | The baseline stopped without a card | I chose the first SEEDED card I approve in clause order. Its vague rubric becomes v0 and its approved rewrite becomes v1. [Contract notes](../CONTRACT-NOTES.md) · [Approved-pair tests](../tests/unit/test_step7.py). |
| Case freeze, Dec 20 06:35:43 EST | Five variants, five controls and the fixed 5/5 plus 0/5 bar | `09a1a60f25bf5fb71b7c2296e1944cf69153544319fd2376a8b22053fcdd5c51`. [Cases](../eval/planted-cases.json), `25147fdb3`. |
| FIXTURE wrong hash, Dec 20 05:49:56 EST | I submitted `0000` for `r0-C4-1` and saw exit 2 and no v1 | [My sign-off](../SIGN-OFF.md), scratch ledger seq 140. |
| LIVE, SEEDED C2 approval, Dec 20 08:04:32 EST | I chose A and approved [r0-C2-4](../out/planted-dev/vague-C2/cards/r0-C2-4.json). The edit limits support to the cited turn and its direct neighbors. Claude chat suggested the phrase. | Card digest `e143f276c6f80aef5ed6695a588113bc9ec268e93f87159265e48d30fea7313b`. Seq 92 recorded `applied` and wrote v1 `812561d71f2981218f8cf379800be9e766f54e63ef3af558bfb0ba8230fd8896`. [Ledger](../out/planted-dev/vague-C2/ledger.jsonl), `b3cae0369`. |
| LIVE, SEEDED-base held-out, Dec 20 08:12:01–08:13:20 EST | I used the vague C2 variant and approved v1. The run manifest digest was `cba08caaef6b7c4ec02372fda953f6bb53a73fbefc73859cba785f74c11d80f9`. | One locked comparison, 24 calls. C2 agreement fell from 6/6 to 4/6 on six held-out meetings. Coverage stayed 6/6 for each version. [Result](../out/heldout-eval/result.json) · [Lock](../out/heldout.lock), `16494d34a`. |

When I approve, the gate hashes the canonical bytes on display, checks the active card and compares my answer to its recorded reading. A mismatched answer returns `refused_answer_mismatch`. The legacy C2 card has no recorded reading and returns `refused_reading_unrecorded` if submitted for approval. My rewrite produced a new card and digest. Two intermediate rewrite cards, `r0-C2-2` and `r0-C2-3`, contain unfilled template text from command entry. Neither was approved. At seq 87, an approval attempt on `r0-C2-2` used the unfilled digest `PASTE_HASH`. The gate returned `refused_hash_mismatch` and wrote no rubric version. [Ledger, seq 85–92](../out/planted-dev/vague-C2/ledger.jsonl). [Gate code](../readback/gate.py) · [Tests](../tests/unit/test_step8.py).

[← Previous: Plan](04-plan.md) | [Next: Premortem →](06-premortem.md)
