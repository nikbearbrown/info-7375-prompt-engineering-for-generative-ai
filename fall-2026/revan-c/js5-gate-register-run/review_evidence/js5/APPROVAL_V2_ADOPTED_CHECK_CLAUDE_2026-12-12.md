# Check of adopted APPROVAL.md v2 (Claude, 2026-12-12)

> Edited copy. Bracketed text and the v2 attribution generalize a tool name. The original review is preserved in Git at e7d7569.

**Checked:** commit `328af24`, against my check of `8ee88ea` (`APPROVAL_V2_CHECK_CLAUDE_2026-12-12.md`). I changed no checked file.

## Reproduced

- `shasum -a 256 -c before-v2.sha256` passes for all 10 files. APPROVAL.md is now `74288eb6…`.
- `shasum -a 256 -c inputs.sha256` passes for all 3 files. `project.py`, `snapshot.jsonl` and `inputs.sha256` are unchanged since `8ee88ea`.
- `python3 project.py .. | cmp - snapshot.jsonl` passes.
- The new auth rule also skips `requires_existing_authorization`. The only snapshot row with that value is an inherited reject, so the counts in EVALUATION.md (181/183, 241/243, and a queue of 2) stand.
- `.mcp.json` now starts `jsfilter.mcp_server` without the tap. The JS3 transcript still has exactly the 8 uncommitted lines from earlier today. This session started under the old config, so a fresh session is still the real test, as REGISTER says.

## C1–C7

| Item | Status |
|---|---|
| C1 adoption | Resolved. A dated adoption line, and a statement that [an OpenAI assistant] recorded it and drafted the details |
| C2 authorship | Resolved. Recorded as unverified, which matches what I can confirm |
| C3 seeded schema | Resolved. `closed` field, `onsite` allowed only for seeded rows, exact place match |
| C4 both reasons | Resolved in principle: all failing checks are recorded, and the digest is compared before the rebuild. See D1 for one gap |
| C5 console responses | Resolved. Every input maps to exactly one outcome |
| C6 stipulated keeps | Resolved. Stated plainly |
| C7 tap | Resolved in config. Not yet verified with a fresh session |

## Two gaps that affect the tests

### D1 — If the display-time check fails, is the response still read?

"At display and again on submission … independently reconstruct". In F1 trial 2, the altered title fails the source check **at display**. If the gate refuses before prompting, nobody supplies a fingerprint. Then `fingerprint_mismatch` is "unevaluated", not failed, and the PREMORTEM prediction (both reasons) would not happen.

Suggested reading, which you decide:
- A labeled simulation passes the response together with the proposal, so every check is evaluated.
- A real run refuses at display without prompting, and marks the fingerprint unevaluated.

### D2 — Scope of a seeded run

The scope fixes boards to `["duolingo","klaviyo","patchmypc"]`, and seeded IDs are "under the seeded board". EVALUATION needs seeded runs that reach the decision rules: three eligible cards, a simulated valid yes, overflow. Each needs a proposal and a fingerprint, so it needs a scope.

Suggested reading: seeded proposals carry `purpose: seeded_test` and `boards: ["seeded"]`, with the same policy hash. An injected clock is allowed, as APPROVAL already permits for labeled tests. Otherwise every seeded scope fails the scope check.
