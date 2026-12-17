# Implementation freeze

**Date:** Dec 17, 2026

Frozen before the held-out evaluation (packet/PLAN.md section 7, step 5). The
held-out evaluation has not happened: no held-out run has been started,
`heldout.csv` has not been read by the agent, and `labels_heldout.csv` has not
been read by the scorer.

## Code

HEAD commit: `0ff90d73f17e50e8dec02a1552c9511a3a47dbc8`
("final-project: record dev/held-out label split hashes (no rows)"). Every file
below was checked identical to that commit when this record was written.

| File | SHA-256 |
|---|---|
| `agent/__init__.py` | `e30e6fb5e4d79592065a184d6902c365ee50bfaacb20e1be44efdd61d0d2f785` |
| `agent/checks.py` | `275022cb811d113dbf670aaf51870aab510a0c10d4edc6c19d4dd7721afc8bf9` |
| `agent/formats.py` | `b43d8e8f53f4624bb2bce2937c299a3113ee240a648584822c51aa4dc4546225` |
| `agent/gate.py` | `4886f4d1f2c49a1c1e96abe0d14c0093db2f7fd1de80751cb16631996742c56c` |
| `agent/loop.py` | `bb4eb7465514862cde2d717c2b688c0861b148ea74672486ad6b4ac24c5b6380` |
| `agent/manifest.py` | `67e032a421ab43ce83a67ac2d723fa1f219b4bd00ad38cf65c8b4c9861139cf0` |
| `agent/model.py` | `ffc6f3b5f351107f084b601216a00e6dbc62d68f95c1ccd77a75702c52bf918b` |
| `agent/policy.py` | `cbc9f834bc9c7e728a4fd064298ceab0409a573de8816b7563ea74d4c722a46a` |
| `agent/PROVENANCE.md` | `5bdb12e19f8bf6501df422f991240469c3b3ef68b25f6d7184593563e0798884` |
| `agent/retrieve.py` | `bb8c2520849f7bcaf3f57ed4dd1b01615f3ab086b5053899ee2e8fa1bc46096f` |
| `agent/review_cli.py` | `67f30f4b4625b09b253e356dd9d39a503497b4368c9d41dd297ced4c583c64b1` |
| `agent/state.py` | `6f166c936dfd3d089023b7bfb93d9fe7a713b99ff4f4809bb502f23b16c0d4fa` |
| `evaluation/score.py` | `6b01c4b4b569782e4ebaca100ae01288fb480b3d038325cd395f0cd8a124ee98` |
| `config/manifest.json` | `842da4a3f7e8fb8009e77a3b7cfaf70ac590b3513a8d5bd99b48888aee9ac6cf` |

## Model launcher

- Claude Code CLI: 2.1.308
- Model: `claude-opus-5-5`
- Pre-flight record: run `20261217T031005Z`, summary SHA-256
  `7ec4d157b4e68864c96952f93cefeb9a4394858fbbb83473aa4485fad7c4a09c`

## Scoring rules

packet/PLAN.md sections 10 and 11, implemented in `evaluation/score.py` above.
No code, test, scoring rule or existing result was changed after DEV-1
(DEV-1-RESULTS.md, tuning decision).
