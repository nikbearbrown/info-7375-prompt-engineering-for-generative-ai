# Signal lists and test cases — version 1

**Lavanya R · written 2026-12-14, before any code existed.** Builds on the verdict rules in [draft 4](2026-12-14-rules-draft4.md).

Yes. If Claude’s cited quote doesn’t match the receipt, the defect isn’t confirmed: the step becomes **blocked**, and the report says the citation failed.

### 1. Warning signals

- `WARNING`
- `npm WARN`
- `deprecated`
- `EBADENGINE`

### 2. Network failure signals

- `ENOTFOUND`
- `EAI_AGAIN`
- `ETIMEDOUT`
- `ECONNREFUSED`
- `HTTP 503`

### 3. Test cases

| # | Situation | Expected result |
|---|---|---|
| 1 | Command exits 0; no warning signal or promised output to check | **Pass** |
| 2 | Command exits 0 and prints `npm WARN` | **Warning** |
| 3 | README gives a wrong config path; command fails, and Claude’s cited “file not found” text matches the receipt | **Fail** |
| 4 | README contains `git clone <repository-url>`; preflight detects the literal placeholder | **Fail**, with no command run |
| 5 | Command exits 0, but the README’s promised `Database synced!` output is absent and no outside cause is evident | **Fail** |
| 6 | README says only “set up your database,” without a runnable instruction | **Unclear** |
| 7 | Command fails with `ETIMEDOUT` while reaching a package registry | **Blocked** |
| 8 | Command exits nonzero, but the receipt doesn’t establish whether the README or an outside cause is responsible | **Blocked** |
| 9 | A step depends on a failed earlier step, so it is skipped | **Not run**, with the blocking step identified |
| 10 | Claude says **fail** and cites text that does not match the receipt | Override to **blocked**; report that the citation failed |
