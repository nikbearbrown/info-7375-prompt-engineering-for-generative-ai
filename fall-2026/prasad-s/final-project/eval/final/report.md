# The final's sealed-set evaluation: report

Built by tools/eval_final.py from committed files only; `python3.13 -B tools/eval_final.py rebuild` rebuilds it byte for byte. Ids only, no titles. Verdicts map relevant to worth, not_relevant to not_worth, cannot_tell to unclear; only worth is kept.

## Numbers

### Rules arm (FILTER v2, C1-C4, no liveness check)

- fits missed: 1 of 1 fits
- fits marked unclear: 0
- non-fits kept: 0 of 19 non-fits
- postings: 20 of 20; labels unclear: 0 (in the 20, never a fit or a miss)

### Full system (the judge where it gave a valid reply, else the rules)

- fits missed: 1 of 1 fits
- fits marked unclear: 0
- non-fits kept: 0 of 19 non-fits
- postings: 20 of 20; labels unclear: 0 (in the 20, never a fit or a miss)

### The judge

- judge set: 17 of 20 (kept 0, cannot_tell 0, risky 2, random 15); seed 35c8b2b0
- valid replies: 17; invalid after a retry (abstained): 0; retries: 0
- valid on re-check: 17 of 17 re-checked (D6)

## Postings

| position | id | label | rules | failed | judge | full |
|---|---|---|---|---|---|---|
| 1 | 8118929 | not_worth | not_worth | C1; C2 | not_worth (re-check) | not_worth |
| 2 | 9c2e6e72-6dc0-496c-a705-32d441fa04c7 | not_worth | not_worth | C1; C2 | not judged | not_worth |
| 3 | 8080454 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 4 | 8156996 | not_worth | not_worth | C1; C2; C4 | not_worth (re-check) | not_worth |
| 5 | 7597613 | not_worth | not_worth | C1; C2; C4 | not_worth (re-check) | not_worth |
| 6 | 8070690 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 7 | 6494244 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 8 | 7896151 | not_worth | not_worth | C1; C2 | not_worth (re-check) | not_worth |
| 9 | 8036235 | not_worth | not_worth | C1; C4 | not judged | not_worth |
| 10 | 8248088 | not_worth | not_worth | C1 | not_worth (re-check) | not_worth |
| 11 | 8248415 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 12 | 8065034 | not_worth | not_worth | C2; C4 | not_worth (re-check) | not_worth |
| 13 | 8333757 | not_worth | not_worth | C1; C4 | not judged | not_worth |
| 14 | 8301646 | worth | not_worth | C4 | not_worth (re-check) | not_worth |
| 15 | 8282390 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 16 | 8267105 | not_worth | not_worth | C2; C4 | not_worth (re-check) | not_worth |
| 17 | 8174160 | not_worth | not_worth | C1; C2; C4 | not_worth (re-check) | not_worth |
| 18 | 8303870 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 19 | 8316059 | not_worth | not_worth | C1; C4 | not_worth (re-check) | not_worth |
| 20 | 8331310 | not_worth | not_worth | C2; C4 | not_worth (re-check) | not_worth |

## Inputs (SHA-256)

- `vault/final_heldout_ids.tsv` 62174255dd3f66f80568af2a846f374d9d9494f439b4a3d3c028e5706e959e98
- `vault/final_labels.sha256` 657d714d625f1aa175f845e12b40f75f9b7481fd583919c2692b1b2525cc2863
- `vault/final_labels.tsv` eac8039b564903ddeec6eeada8ac51ff6b9eeacee50abd306bb549b0768bf1f4
- `eval/final/rules.tsv` a94c2bddafe2926cfdb207fb43554dabeb2e98f0d9a49b241009eb162b75e600
- `eval/final/judge_set.tsv` 4a2de88870a03408b81715251a5f59d4eb920cdca7ae8ec1d0c3449e8385b38d
- `eval/judge_prompt_v2.txt` 0ae2a70f9ba600d5d5fea854d349cf16418dbe6dcb8db0f5dd07362965c79491
- `eval/judge_replies/position_01.json` 1d1593a0e4ffb41dd30e4bc457ecd0f15a968bb8f926d75d345d99c91d71c10c
- `eval/judge_replies/position_01.txt` b90f3611873142782c9cdd21cbc14e9f026aeee558ab9aff5c87c87c92659e11
- `eval/judge_replies/position_01_recheck.json` 6229e805a00ed49e2de646f779c556aec20874e8f4d244a8baa3d511fc379555
- `eval/judge_replies/position_03.json` 8bd85c3441f3dbf74b3fb7f4564fc9402e0c9b5a35d54d5a7e4d28e56b19a062
- `eval/judge_replies/position_03.txt` 86096928302e85fabb790ffdba5936d6999a13a1d024c756818ed3dd13d13c07
- `eval/judge_replies/position_03_recheck.json` aa9160b2dcb3c1183a662608dc9cd5752faf4dbe38152635303aa6bb548b340b
- `eval/judge_replies/position_04.json` ee4a3e01d969f1688a902058a92faa3fe0c3e4d4e8481cbb09439f21f6779a9d
- `eval/judge_replies/position_04.txt` 26bb656321ef6d26ccdbe392242e6b908758480350f9528fc39c22c6e8b6a027
- `eval/judge_replies/position_04_recheck.json` 1a8be7566d3d419b2920e1a95e5cea3b23f866cca67cc88c17e9ba82a98bd6b4
- `eval/judge_replies/position_05.json` 359991d251737d5992f8b499039fef66d74e01a153b1b2468dae8555bfc667a1
- `eval/judge_replies/position_05.txt` 2ed12f98d9192bc2dc9e789b527864d7cdb3ccaa6a4fc0d91a92eb17b410bbf5
- `eval/judge_replies/position_05_recheck.json` 54ee8751d598abb5df5bbe37c5199f8727e8428fddcdc5d680028ffcb8d0e6d9
- `eval/judge_replies/position_06.json` dfcf35f574478894923fdc30687de7cb8e9cd61d4fbfae52fe809b6ea28d3690
- `eval/judge_replies/position_06.txt` af0b0fc397ad9494cd518c28e191081ada48b3547632bc3af4580755fc9367a7
- `eval/judge_replies/position_06_recheck.json` 4d3bea29253eb5a04e997a040481c0c81fec1d60ed47d4524376c56499d88d81
- `eval/judge_replies/position_07.json` 981baf07918e9be8451969317e1201eaf0eee66800ea1a281be5600b9a40660c
- `eval/judge_replies/position_07.txt` a43eaa4d74af1206caae5a3e1e16821877084181420de19f4212801d60128ce2
- `eval/judge_replies/position_07_recheck.json` 1e7e2ff4c278765736348b9aa44d55bad987545dfcc498ec95538ac490fdfe6e
- `eval/judge_replies/position_08.json` 46e39d079c25b478692a85fde03d99339d6997da7f6835faeb2ebd23d81ec9f6
- `eval/judge_replies/position_08.txt` b03f9e3ecfa5e18a2a98f7cd95b96a00f0921574c286e0bd92fa1da10bc41ca0
- `eval/judge_replies/position_08_recheck.json` 2aadbe9fd435bc5c7defe29e889843ad9a9e5c35b8c9a3f028f9901d07a6f31d
- `eval/judge_replies/position_10.json` 4c67ef08edcc349210093ef0e423ee5ae3d5494d991e78685fb1eb63fb32a1e2
- `eval/judge_replies/position_10.txt` 16356cc8de78f4a6e93bd4736acf59d5dc297cb83911a89cc05c0b20800759e9
- `eval/judge_replies/position_10_recheck.json` 01a4f22a04dd4144c85f1b980d70c44e3c5d43e23fe201d6bb62876b9487f900
- `eval/judge_replies/position_11.json` 22dca521a52eb34eb94564808e4ba877314b404671058e8ab78f5eda9695b13b
- `eval/judge_replies/position_11.txt` ca4efc4bc633a4566170bb2fb81cb578c6c1a120fc49f570a3b3c9acc924d8f4
- `eval/judge_replies/position_11_recheck.json` 4d1e5b9c8fc5a07bc6ba16b43de8d112d57e3c7d9dfb9261361cecedda416e42
- `eval/judge_replies/position_12.json` bbecbc3df6f9224bfe1e90d99a85462e0def767e5afbd0c121fad9b0e942761a
- `eval/judge_replies/position_12.txt` 67818059b9d001658a25d4c1adc63427c2bfaa41c6118d23ecc58ac22c693313
- `eval/judge_replies/position_12_recheck.json` ca5727d8b7761e88aff90cd7dd5526788ef4ff98dba62d634166ff0e70060a81
- `eval/judge_replies/position_14.json` 2b787eda165d28fed488a9c94f98564c800f16f1a316ea00075eb4e6512eecd0
- `eval/judge_replies/position_14.txt` ca64e00e6050823aec7e1e1b3f8c30d9b7a1be01b09b019104b3f981df631fb7
- `eval/judge_replies/position_14_recheck.json` dedbcf7da8713bcb5cbe04bdbf02f78bc7e2c29d917ee817b54145bbcda77f51
- `eval/judge_replies/position_15.json` 7a52ec06117bd1b11c22137076b79c57e0e5d054cb40182f27d1c860ce4cd682
- `eval/judge_replies/position_15.txt` 501d86b9f0dd365f4a9b823c297c1dfd8f501691cd43ce77a5c99bc81148b9bc
- `eval/judge_replies/position_15_recheck.json` da69bb792658982adcce6714605bc256cb34b1c0dd2a594f88370a13b796069f
- `eval/judge_replies/position_16.json` 26adffbbbdaef1d67c8c4b2ec1d3cca177fc5722ef64c55ea991a06550dfa000
- `eval/judge_replies/position_16.txt` 9d0ad21de097c17bedd6e7bfe29ba0c137dfb4489dc529be0c9ec03e1d4da914
- `eval/judge_replies/position_16_recheck.json` a752bb7c53cdd32d5b142df4141a4a75a4b2400ad8098236ac119e6bd0ce4785
- `eval/judge_replies/position_17.json` 4bd87908b47c5616e44c2cb9535da7a89df096a49905669004f3caa693d4f0ab
- `eval/judge_replies/position_17.txt` 7a415e64f93505bb351c8d97b4933d758728569f3e8fcd8bfe2a74c2eec92299
- `eval/judge_replies/position_17_recheck.json` 2b01ac69066ee6efc7ef374477a201696dd4e49b5a18d3a2dc45c1fdc0d91cb5
- `eval/judge_replies/position_18.json` 1f76c4b1b8f789cf1a5b028c74f2fb4e7438ac7e1059f8a1b86c8d88fd36a56e
- `eval/judge_replies/position_18.txt` a429595d46b9a23e934634406e1fd09b33f82ca29af8efcedcf201aa3e84e1b2
- `eval/judge_replies/position_18_recheck.json` 375a6c0cb0a68720b7f69fcc891b69e1d42db80eb073488d42808c5aacbca2ce
- `eval/judge_replies/position_19.json` 6e0786ada3879f53777e1438bd2a16ab41eb841f3436261196ee774c30d3d543
- `eval/judge_replies/position_19.txt` 1eae755f762b4428538870338eb349e8a17837503a8ad1fc05a8ac0d1464f077
- `eval/judge_replies/position_19_recheck.json` 58e58d6709f228d1465022eb364585ec49fd8fe18fc4ff2255dcacca545f9421
- `eval/judge_replies/position_20.json` edac58b6e04964f58749062bbd08114e081522ba83e0c02096b360aebaed99f8
- `eval/judge_replies/position_20.txt` 5e79d3ec03735c7d4496b4b4ae22e03221fca30673a21a0de8b5eedc93569ff1
- `eval/judge_replies/position_20_recheck.json` 300c254369cece8c153a0129c46cc215fbeff5746633cfab0cc82e35ff4b806e
