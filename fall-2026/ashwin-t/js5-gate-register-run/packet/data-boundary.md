# 2. Data boundary

- **The register:** [REGISTER.md](../REGISTER.md) (my words): every data source labeled public, public-derived,
  synthetic or personal, with storage, retention and deletion (R1); owners (R2); the never-list (R3); people and
  consent (R4); one deferral case (R5).
- **Allowed hosts and paths:** `boards-api.greenhouse.io`, list and per-job paths for the two configured boards
  only ([agent5/config.py](../agent5/config.py), `check_allowed`). Every request in both JS5 runs and the release
  went there: claim C16 in [the claim check](../claims/CHECK.md).
- **No model at runtime:** both run manifests record `"runtime_model_calls": 0` (claim C15).
- **Kept out of the repository:** my real résumé, contacts and the Claude Code transcripts (R1). The persona is
  fictional ([config/filter.json](../config/filter.json) holds only her preferences).
- **Earlier boundaries:** [JS2 GATE.md](../../js2-loop-tools-diff/GATE.md) set the allow-list idea that JS4 and JS5 keep.
