# artifact — Job-Search Agent 5

_Index page compiled by Claude (2026-12-13); the linked documents are the content and their authors are named there._

- **The usable output:** [../out/proposal/2026-12-13.json](../out/proposal/2026-12-13.json) — today's proposal (shortlist, scope, expiry, fingerprint).
- **The gate's decision on it:** [../out/proposal/2026-12-13.check.json](../out/proposal/2026-12-13.check.json).
- **The evaluation results:** [../out/eval/results.md](../out/eval/results.md).
- **Reproduce** (from the JS5 folder; all three are offline; corrected after review nit 2):

```bash
python3 -B -m agent.propose --run runs/2026-12-13T202124Z-live --boards-config config/boards.json --out out/proposal/2026-12-13.json
python3 -B -m agent.approval check --proposal out/proposal/2026-12-13.json
python3 -B -m agent.evalset --set eval/set.json
```
