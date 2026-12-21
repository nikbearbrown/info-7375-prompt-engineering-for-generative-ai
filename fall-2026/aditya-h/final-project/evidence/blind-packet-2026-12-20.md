# Blind grading packet, 2026-12-20 UTC

**Who did what.** Aditya asked Claude Code to prepare the blind grading packet. Claude Code ran `python3 -m productlens.evaluation blind`, an offline step that makes no model call, using the frozen code (tag `prompts-config-freeze-2026-12-20`). It read 10 development and 10 held-out records from `eval/results/ab-*-live.json` and wrote 20 briefs in random order. Nothing was excluded: incomplete (`partial`) runs are included as written.

**Blinding:**
- Each brief has a random id, and the briefs are shuffled with Python's `random` with no fixed seed, so nobody can reconstruct the order.
- The only copy of the answer key is `eval/blind/.key.json`. It is kept out of git (`.gitignore`) until Aditya's grades are committed. Claude Code has not opened it; its SHA-256 was taken without reading it.
- Committing the hash now shows later that the key was not altered.
- Brief text was searched for words that could identify the system (approach, baseline, evaluator, revision, partial, gate, workflow, mock). Every match was ordinary scenario content, such as an experiment "baseline".

**Known limit (`packet/plan.md` decision 11).** The structure and labelling of a brief may still let the grader guess its approach. The guide asks Aditya to note any guesses, so the write-up can say how blind the grading really was.

## Integrity hashes

| File | SHA-256 |
|---|---|
| `eval/blind/.key.json` (**not committed yet**) | `4a11ff3793bbdc87c5acdc85cb85bf16e5a413822dd3a93194593a50176cddd6` |

Briefs, and the empty `grades.csv` as generated:

```
153f3788e39e0ccc88bf343472f7ae53274eaa1708fde7a6f79be40e807eb489  B11101.txt
81be989b8b705d6a08aab4d1a6eb990a0e0a4e4c27aee520631978fcc5d46600  B12013.txt
30e7660d25baac640d5bc5c51d7ad69c378a91584a1de207fa7c936047707745  B23220.txt
525816f1ae68bf30dc80c330633826f9edcd0f1776d1e7f86632661df8372e7a  B26206.txt
510d3d2528cc8bc87b98f07865fcb2ec9275f7f5b2001b6bdfba55d5e6e6aa21  B29903.txt
469c8b79e0b767741af47a02d04d884122b194f74e9962fb72d66605612d9218  B29917.txt
5be7ac8114ac7c4b383aaf91a009adda24ca0ea0f92c502790b1457de9918fb1  B30716.txt
5f8c9687d441ac3fc72cb91c6d22eb6b2b0da46788db2ab5969f9470ca9f43b2  B33118.txt
9094e04030c886b7a15527df3547fa31fd8fc5326be003ec40a2a44e8b992f72  B35712.txt
51d2282fb049471432e4ed268ebba3d1e0533ba2e824ba5f23b9cca00e596ed9  B35814.txt
a478e11636b91fea8f2f892a249106b6aae55c5a602bd132ea790499777be68d  B37002.txt
3e6fea49d4f04c70b8dad908b11541db3e9e7d84cd2c4fb27208fb29fb807df2  B46105.txt
5251b14505b5cecdc815b25697fabdd15417208bba19400cc25702a36043d1bd  B47207.txt
2524dce1308b424e5ab7e40038e09190d951a9458a7fdb1cbee1a796b895e292  B50615.txt
c0a27c79780c6d52af1d4ff7b2bca02a0033e06c65ebad4c20d6a9d20e0626cf  B64109.txt
6d9dfbe5786d4136258cdb972912445e84039431409373be14a14777fc7a0d2c  B68510.txt
2b637dd24fae30cd15c5abb76df88f08201608c29247d8128bec83c17655e3e8  B72211.txt
032a6bb7d613a0cee7f6c75e6a2cd853d4bb59e87c86876203e633f5ad28425d  B77304.txt
d899bfa3e78a70064acc5f5e9f3c8357b11287d5530e800b7b0869cbaaa57d09  B81308.txt
126726f8e59cdf506ab546193c9eb632fe465b1072a18018ffee5da313154e5c  B93619.txt
092923e29446819822a1a82b88772c8576415ffe6dc2192212b0337bba35a66d  grades.csv
```

## Grading materials

- [`eval/GRADING-GUIDE.md`](../eval/GRADING-GUIDE.md): beginner-friendly rules covering the columns, how to judge supported versus unsupported claims, the 1–5 scales, reference facts, incomplete briefs and the order of steps.
- [`eval/FAILURE-CASES.md`](../eval/FAILURE-CASES.md): the template for at least 5 held-out failure cases.
- Reference material: `corpus/CORPUS-REVIEW.md` (the stored excerpts and caveats) and `corpus/REFERENCE-FACTS.md` (44 essential facts: S04 has 6, S02 and S03 have 5, the rest have 4).

## Order that keeps the grading blind

1. Aditya grades all 20 briefs in `grades.csv` and records the failure cases.
2. Claude Code commits the completed `grades.csv` and `FAILURE-CASES.md`, **before** the key is used.
3. Aditya runs `python3 -m productlens.evaluation score`, which unblinds the briefs and writes `eval/results/scores.json`.
4. Claude Code then commits the key, checking it against the hash above, and reports the results against `packet/plan.md` §10, unchanged.
