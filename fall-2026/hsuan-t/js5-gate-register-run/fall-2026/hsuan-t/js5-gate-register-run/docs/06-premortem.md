# 06 — Premortem

Imagine JS5 failed. The likeliest reasons and their guards:

- A shortlist is edited after approval and used anyway — the fingerprint check in
  [gate/decide.py](../gate/decide.py) refuses it.
- The screen silently keeps postings it should skip — the independent skip-rate check, proven by
  the [controlled failure](../failure/PREDICTION.md).
- Documents claim more than the evidence shows — each claim in [CLAIMS.md](../CLAIMS.md) quotes its
  source, and [check_links.py](../check_links.py) fails on a quote it cannot find.
- The agent fills in the person's decision — sign-off fields stay PENDING; [verify.py](../verify.py)
  never exits 0 until Isaac fills them.

JS4's premortem: [PREMORTEM.md](../../../../PREMORTEM.md).
