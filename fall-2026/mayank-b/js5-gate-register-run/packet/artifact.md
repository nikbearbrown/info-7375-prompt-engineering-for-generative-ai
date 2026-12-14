# artifact

Packet document 8 of 10 (Ch15 L124). The usable output and how to reproduce it.

## The output
- **File:** [shortlist/approved-2026-12-10.json](../shortlist/approved-2026-12-10.json). It was written once, by the gate, at 2026-12-10T10:03:49Z.
- **`approved_items`:** 10 postings, each with its URL, title, location, text hash, sponsorship reading and why it was kept. These are exactly the items of `P-20261210T094826Z-2`, fingerprint `3d0134e9ef4e…`.
- **`queued_not_reviewed`:** 61 postings that **no one approved**. They are listed so they are not lost; they are not a recommendation.
- **`held_by_agent`:** 1 posting escalated to OGS for export-control wording (5445806008).
- **What the person read:** [proposals/P-20261210T094826Z-2.review.md](../proposals/P-20261210T094826Z-2.review.md).

## Reproduce
```bash
cd fall-2026/mayank-b/js5-gate-register-run
python3 -I -m unittest discover -s tests -t .          # 40 tests, offline
python3 -I scripts/wrong_versions.py                   # WV1-WV3 caught
python3 -I scripts/recompute_claims.py                 # every number in claims/REPORT.md
python3 -I js5.py eval --label my-eval                 # locked evaluation set, ~10 live GETs
python3 -I js5.py propose --mode live --label my-run   # a new proposal; postings will differ from 2026-12-10
# a decision counts only if --approver reads exactly "Mayank Bhadrasen" (the code checks the name, not the person)
```

A fresh `propose` will not reproduce the same postings. The boards change daily, and that is what F1 showed. The saved runs reproduce the 2026-12-10 numbers exactly, through `recompute_claims.py`.
