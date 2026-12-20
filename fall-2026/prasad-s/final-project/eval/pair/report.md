# The prefers/requires pair: report

Built by tools/pair.py from committed files; `python3.13 -B tools/pair.py rebuild` rebuilds it byte for byte. Verdicts map relevant to worth, not_relevant to not_worth, cannot_tell to unclear. The rules are FILTER v2 (C1-C4), the sealed set's rules arm; the judge is the frozen judge-v2 prompt, one fresh chat per posting, checked under judge-v2 with D6's rule; full is the judge where its reply is valid, else the rules.

| posting | my verdict | rules (failed) | judge | full |
|---|---|---|---|---|
| row31: JS3 development row 31, greenhouse:stripe 8204227 | worth | not_worth (C4) | worth (retry) | worth |
| twin-constructed: constructed twin of row 31, eval/constructed/required-8204227.json | not_worth | not_worth (C4) | not_worth | not_worth |

Limits. Two development postings, one matched case: not a rate, and not held-out evidence. Row 31 is JS3 development data, and its twin was constructed from it by changing one word. The sealed set could not show the judge rescuing a fit; this pair can show it on development data, and nothing more.

## Judge replies

- row31: attempt 2, model Sonnet-5.5, checker valid (judge-v2, D6 (2026-12-15)), prompt judge-v2
- twin-constructed: attempt 1, model Sonnet-5.5, checker valid (judge-v2, D6 (2026-12-15)), prompt judge-v2

## Inputs (SHA-256)

- `eval/pair/hand_verdicts.tsv` ace83e064ba936c2c61045e089a01526fb2143b529a4558bcf7f0c07f0952db9
- `eval/pair/check.txt` af539622f48abcfebd8f1341bf4b3ad844b421f5c2110698eb08cd857c49a785
- `eval/pair/rules.tsv` 34ae30542dc223b736bc0df390a6a19e186a427ae0a218c63d163943cca2eed1
- `eval/judge_prompt_v2.txt` 0ae2a70f9ba600d5d5fea854d349cf16418dbe6dcb8db0f5dd07362965c79491
- `eval/constructed/required-8204227.json` d62c1777e7ff942f4c5ffce1cefb574baa4d1bf0161f9cdb39860826581f3995
- `eval/pair/replies/row31.json` 84263b49e2b2e2aaed8406797ac217d36fbe04f775226c65b21af5ccd9a1bd9d
- `eval/pair/replies/row31.txt` 218c07f441f7503fe626a823916e3e6e347aa5581c69b965bb6dcc5542be2c14
- `eval/pair/replies/row31_retry.json` 6222b204ba12d3dcdc3a86d6208f9879b6a2fb535d4956bb65a1c6da8800af88
- `eval/pair/replies/row31_retry.txt` b87188ae4d408f4f5182b80168f9496491c804ab7ee426d33e82803d5f58a8f4
- `eval/pair/replies/twin-constructed.json` 958a56f56080846decef0f64647830caf23dff22968149c6739cb4b6a6ce2463
- `eval/pair/replies/twin-constructed.txt` 6d09df3cc7ca2df1a8ed81fac6360a3eda9d11632a38983a0232842594543006
