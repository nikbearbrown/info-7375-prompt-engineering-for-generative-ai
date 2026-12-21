# 05 · Gates

> **State: drafted by Claude Code from [CONTRACT.md](CONTRACT.md) section 6, ADR-0003, ADR-0009, ADR-0010 and ADR-0011, on 2026-12-18.** Every row below was tested with fakes and a local gate server. **No real approval has been made by a real person through this gate**: no run has reached it outside the tests. (As written on 2026-12-18. On 2026-12-20 three real-model runs reached the fixed gate and I made a signed decision in each: two refusals (`run_b916442092dd`, `run_da85439dbfcc`) and one approval (`run_ece612c152a2`), after which the GitHub App opened pull request #1 into a fixture branch of the private throwaway repository. An earlier run, `run_00707753f5c2`, reached the gate before the ADR-0022 fix; my Refuse was rejected and nothing was recorded. See [07-evidence.md](07-evidence.md#the-human-gate-experiments-2026-12-20-one-refusal-one-approval). No real deferral has been made.)

## Gate 1: approve, refuse or defer the exact diff (before any pull request)

| | |
|---|---|
| Who decides | the approver, fixed by the gate's configuration (`approverId`), never taken from a request. In this project: me. |
| What the approver sees | the **exact diff** and its SHA-256, the violations fixed, how many remain, before and after screenshots with their SHA-256, the layout diff images, the re-scan ids, what was **not** verified, and the budget used ([CONTRACT.md](CONTRACT.md) 6 and 6.4; `src/gate/render.ts`) |
| What the approval is bound to | the run, repository, head and base branch, the diff hash, the decision time, an expiry and a single-use nonce, signed with Ed25519 over a fixed-order array ([CONTRACT.md](CONTRACT.md) 6.1). Change one line of the diff and the approval no longer counts. It does **not** bind the screenshots; the gate therefore refuses `approve` unless a before and an after screenshot are present and match their recorded hashes |
| Who holds the key | the gate process only. The agent holds public keys and cannot sign; its submit token cannot decide |
| Evidence required to approve | at least one verified before screenshot and one after screenshot |
| What it can authorise | one push to `a11yproof/<runId>` and one pull request into the base branch. Not a merge. Never anything else |
| Effects and rollback limits | a pull request exists on the target repository until someone closes it; the pushed branch stays until someone deletes it. The agent cannot close or delete either. A maintainer's merge is a separate human act, backed by branch protection on the base branch (which the repository owner must set up; **not set up**). (As written on 2026-12-18. On 2026-12-20, before the real-model runs, a push to `main` of the private throwaway repository with the GitHub App's token was refused by a repository ruleset requiring changes through a pull request. That is a repository ruleset, not evidence that classic branch protection was configured. No other write to `main` was attempted. The evidence is kept outside this repository.) |
| Expiry | 10 minutes by default, 60 at most. An approval used after its expiry is refused |
| While review is pending | nothing leaves the sandbox. A timeout, an unreachable gate and a refused package all reach the loop as `timeout`, which is never an approval |
| Replay | a nonce opens at most one pull request; the opener marks it used only after the pull request exists |
| Recorded where | the ledger: `gate_requested`, `human_decision` (with the signature), `approval_rejected`, `pr_opened` |
| Tests | `test/approval.test.ts`, `test/gate.service.test.ts`, `test/gate.http.test.ts`, `test/gate.keys.test.ts`, `test/github.opener.test.ts`, `test/loop.test.ts` ("PF-06" cases) |

What a refusal does: the refused diff's every violation is blocked forever in that repository, in every later run, because the ledger is shared ([CONTRACT.md](CONTRACT.md) 4.1).

## Gate 2: the opener's own checks (after approval, before any push)

Not a person, but a gate on the approval: the opener re-runs the policy, re-derives the diff from the branch (`DIFF_MISMATCH` if it differs from the approved diff), requires the title and body to be exactly the text built in code, and refuses if the **base branch moved** since the sandbox was cut (`BASE_MOVED`, ADR-0016). A failure here leaves the approval unused.

## Gate 3: release of a blocked violation (a person, **unsigned**)

A violation that is in an opened pull request is not proposed again, and merging or closing the pull request does not lift that. A person lifts it with `src/cli/release.ts` ([STEP-3.md](STEP-3.md)). What the person sees: the proposal id and the violation keys it fixed, printed by the command. What is recorded: who, why, which proposal and keys. **The entry is not signed**; anyone who can append to the ledger file can write one. Test: `test/release.test.ts`.

## What is not a gate

- The content lint on edits is a deny list, not a safety property; it does not replace reading the diff.
- A clean re-scan does not approve anything.
- The film's targets are not gates.

## Reviewer's checklist for the approver (for harmful but well-formed edits)

The policy checks structure, not meaning. Before approving, read the diff for: added `<script>`, event-handler attributes, `javascript:` or `data:` URLs, `<iframe>`, `<meta http-equiv="refresh">`, `<base>`, new external links or forms; alt text that does not describe the image (axe cannot tell); changes unrelated to the violations listed; and edits to script-like files (`.js`, `.ts`, `.tsx`, `.vue`, `.svelte`), where the lint gives almost no protection.
