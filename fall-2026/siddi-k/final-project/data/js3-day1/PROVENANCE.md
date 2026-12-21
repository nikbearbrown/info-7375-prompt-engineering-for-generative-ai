# JS3's day-1 collection, copied into this folder

**Why it is here.** The agent's memory starts from JS3's saved collection of 2026-11-26 (run `2026-11-26T02-59-56Z`).
Until review finding 5 (D21 judged it genuine; D22 decided the fix), the code read it from the sibling folder
`../js3-filter-tool-score/data/collections/`, so a fresh clone or export of this folder alone could not run `propose`,
`run` or `evalset`. Siddi, D22: "Include the JS3 collection in the folder with provenance."

**Where it came from.**
- Source: `fall-2026/siddi-k/js3-filter-tool-score/data/collections/2026-11-26T02-59-56Z/` in this repository.
- Committed by JS3 in `40f9ea3e` (2026-11-25 22:00:29 -0500, "feat(fall-2026/siddi-k): JS3 collector and the live
  collection run 2026-11-26T02-59-56Z"). The folder's tree is identical at `40f9ea3e` and at `b586e791` (the commit
  before this copy): `git ls-tree -r` lists the same 33 blobs at both.
- Copied by writing each of those 33 committed blobs (`git cat-file blob`) to the same relative path here. `.gitattributes`
  marks `data/**` as `-text`, so no line endings were changed.
- What it is: public job postings from the public board APIs of Greenhouse (stripe), Ashby (notion) and SmartRecruiters
  (Canva), collected by JS3's collector. No personal data, credentials or account paths (checked for the account name:
  none found).

**How to check it.** `summary.json` holds JS3's own hashes: `postings_sha256` over the decompressed `postings.jsonl.gz`,
and `raw_sha256` over each raw file **after decompressing it** (`js3/collect.py`). All 31 match for this copy (the test
`tests/test_review_f5_self_contained.py`; `js4/memory.py` `build_v1` also refuses a collection whose postings hash
differs). The agent never writes here: `data/js3-day1` is outside the policy's write roots (`js4/policy.py`).

**SHA-256 of each file's bytes as copied** (the same bytes as the source folder; compared with `cmp`):

| File | SHA-256 |
|---|---|
| `postings.jsonl.gz` | `97c6a9950d0ae5d342d580451314528a1c331555ca80416414e2998f030536b7` |
| `raw/Canva-detail-6000000001232280.json.gz` | `7a3148c8f201efd1dc8472f1cf052ea8a2afeef9d5efc940cb8f79ec27c34137` |
| `raw/Canva-detail-6000000001378909.json.gz` | `585e89172d173ebf7b75ca310a831ab1ca6b79227dce877942f11121f2474325` |
| `raw/Canva-detail-6000000001379035.json.gz` | `e8d53d8ed279b812399f603638263dffc91a50ea82e4bdd2db1df8a2a3d31c28` |
| `raw/Canva-detail-6000000001395091.json.gz` | `b54bf8e8afa387dea3940845d3414fdd25bf9b5722b393cab45c451b7692e874` |
| `raw/Canva-detail-6000000001488524.json.gz` | `fb218fa4715c67184d18eebe656066fbcf38013923b896c153df7278b3330311` |
| `raw/Canva-detail-6000000001488851.json.gz` | `e13187e333dccf8902cb1f2ae45fad66b3657afa789f934317e2dd5526948f90` |
| `raw/Canva-detail-6000000001508808.json.gz` | `e5152bd925b9963bc5232d6ed80d12f10a664c4d38d6f7e25183b4b44b53da6a` |
| `raw/Canva-detail-6000000001510195.json.gz` | `4eb15904965c7cb45291901b10cf745ad7f33d83130e5076f87533bec0c9a0cc` |
| `raw/Canva-detail-6000000001510200.json.gz` | `97b42184d52040f54f8d476e55f2ee4fd3538421f9f421221be3d38bceb05d19` |
| `raw/Canva-detail-6000000001510205.json.gz` | `f7ab2a3bf1ab8e64b5887cfb04d3fa50e56837cf7a0a0082ffd14cf33e1e86e5` |
| `raw/Canva-detail-6000000001514536.json.gz` | `65e44f8ac6e287e0442b57a208aaaf871113c2846d5c555e88198be62c892650` |
| `raw/Canva-detail-6000000001522401.json.gz` | `021dba9bd4dfd81839ca0e1f63c24847bf2d88534422f46200dcb899e652b8d0` |
| `raw/Canva-detail-6000000001541552.json.gz` | `06ae26c149e3f2e91f634141852e59f3ed87c77076ce8cad44804e6609f957ae` |
| `raw/Canva-detail-6000000001554825.json.gz` | `fa7e4f72934cd975353f15f274c8bf405a5a1c68a95b02217f781567012e05f6` |
| `raw/Canva-detail-6000000001554828.json.gz` | `7023c868592fa8f66c7c9d2c92d2b1bad66f6b95704057860c58822a80d36397` |
| `raw/Canva-detail-6000000001554832.json.gz` | `aed690c211d40d303cfc79439fb1765b5d77343cd9a686c35aaba62674066697` |
| `raw/Canva-detail-6000000001554834.json.gz` | `a9b971335ac184fb00965d67892dca4d251663bd61614956519e1cc63c38d6c3` |
| `raw/Canva-detail-6000000001554836.json.gz` | `cdc461b819f7109f56c29941d7ec85c9d34cd40ede376bd4b5531530f18f2b09` |
| `raw/Canva-detail-6000000001556784.json.gz` | `8e51411d0c12bdfd1769c1308b01812df5cb28e5862753bc8c2dcb1992c1ccc0` |
| `raw/Canva-detail-6000000001574061.json.gz` | `9655227bce521c9e0f77c5a3db46be6ed7bb5cc8d1d4bf2c015841ed55ea999c` |
| `raw/Canva-detail-6000000001580180.json.gz` | `fb0cde65fbe6c4c6b1db4b34b77b231e5b20ee8d2456140bd6e8ae96f0126ea1` |
| `raw/Canva-detail-6000000001589703.json.gz` | `74eb05a2c9255327a316c51d8395dc99f9e07cbe86aac9e3de1abe06f9c90bd8` |
| `raw/Canva-detail-6000000001589970.json.gz` | `52d3d0aadf2149fbc8d11b82f3e24dc496bdcdd95411663b17ec44bcf1bfe0cd` |
| `raw/Canva-detail-6000000001591054.json.gz` | `1fc61fda611cc7b7c2780abbf8716c1b5b9836f73b47f67a7b1a44cb588e0ca7` |
| `raw/Canva-detail-6000000001599072.json.gz` | `eb20fdb413951e2694a80c39f2964fc577967f50b5fc65d9429f8da27e1807ec` |
| `raw/Canva-detail-6000000001606266.json.gz` | `df5b66399ec045292358d79b6bc17f1b9d29042e0069941e5c99cae563dbbb09` |
| `raw/Canva-detail-6000000001607163.json.gz` | `71067143c217664d2f230570962deff7d1f3cb0eb1a1983876ea340713b86c72` |
| `raw/Canva-list.json.gz` | `b37d5cfab19cb82d7c5b6ce37a8fb15d76c4ae6e8e3b0fcb9fb7346757f49a70` |
| `raw/notion-list.json.gz` | `bc3e78fd59077d3c0f0144ecc69417f9e523608addc794a57d09b87e24f8cb10` |
| `raw/stripe-list.json.gz` | `d447e2fa8985f0e4b41aa3c3277927e3304394bd482605f4d8e6483bfec10d7b` |
| `summary.json` | `30a923039d6e40bf862573bbbc43bf44426cbc2a85c275f616252d781b57d9c0` |
| `trace.jsonl` | `49df1dac10993eef008ef8db4605ea149c39ec892f523477f755b4c65d4dc3ab` |
