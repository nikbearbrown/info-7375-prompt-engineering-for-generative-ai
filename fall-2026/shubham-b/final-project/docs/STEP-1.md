# STEP 1: the contract and the tests

> **Step 2 is done.** Everything below describes step 1 as it was written, when most of the suite was red on purpose. The stubs, `src/not-implemented.ts` and the stub-tracking in `test/setup.ts` and `scripts/check-red.mjs` have been removed. Today `npm run test:step1` runs the type check and the whole suite and exits 0 only if **all** tests are green and none is skipped. What step 2 built: [STEP-2.md](STEP-2.md).

Build step 1 of [PROJECT-BRIEF.md](PROJECT-BRIEF.md): the contract and the tests, written before any code.

**At the time of step 1 the agent was not built.** What existed was the written contract, typed interfaces and schemas, and a test suite that encodes the contract. Most of the suite was **red on purpose**.

| Read | What it is |
|---|---|
| [CONTRACT.md](CONTRACT.md) | The contract: loop, tools, permission policy, ledger, stop conditions, human gate, evaluation. |
| [DECISIONS.md](DECISIONS.md) | Why TypeScript, Node and Vitest, and two other decisions that are expensive to reverse. |
| [`src/`](../src) | Typed interfaces and schemas. Every behaviour is a stub that throws `NOT_IMPLEMENTED`. |
| [`test/`](../test) | The tests, plus in-memory fakes in `test/support/`. |
| [`eval/manifest.json`](../eval/manifest.json) | The evaluation plan: two sets and nine planted failures. |

## Run it

Node 22 or later. No browser, no network, no API key.

```bash
npm install
```

```bash
npm run test:step1
```

`test:step1` is the one to run. It first runs `tsc --noEmit` (so the type-level assertions in the tests are enforced; plain Vitest does not check them), then runs the whole suite and checks the thing step 1 promises: **every red test is red only because the code is not written yet.** It exits 0 in that state and exits 1 if any test fails for a different reason (a typo, a broken fake, a wrong assertion), if a suite fails to load, or if any test is skipped.

```bash
npm test
```

`npm test` is the plain Vitest run. It **exits non-zero in step 1, on purpose.**

```bash
npm run typecheck
```

`typecheck` must be clean: the tests compile against the typed contract.

## Which tests are red, and why

Run `npm run test:step1` for the current numbers; it prints a table per file and which stub each red test reaches.

| Test file | Covers | State in step 1 |
|---|---|---|
| `policy.scan.test.ts` | URL allow-list, redirects, schemes | red: `createPermissionPolicy` |
| `policy.edit.test.ts` | writes only to the working branch, never main, path and size rules | red: `createPermissionPolicy` |
| `policy.pr.test.ts` | a PR needs a signed approval, targets, no merge, model-proposed calls | red: `createPermissionPolicy` |
| `guard.test.ts` | denied calls never reach the raw tools | red: `createPermissionPolicy`, `guardTools` |
| `approval.test.ts` | hash binding: change one line and it no longer counts | red: `hashDiff`, `verifyApproval`, `approvalSigningPayload`. A few schema tests are green. |
| `ledger.test.ts` | refused fixes never retried, key stability, nonces | schema and append-only type checks **green**. `violationKey`, `findRefusal`, `consumedNonces` red. |
| `budget.test.ts` | step and dollar caps, pre-flight, overshoot | limits schema **green**. The functions are red. |
| `stop.test.ts` | the three stop reasons, precedence, "done" ignored | red: `evaluateStop`. The "no done-reason" type check is green. |
| `verify.test.ts` | a fix is judged by axe and screenshot numbers | red: `judgeFix` |
| `prompt.test.ts` | page text is fenced data | red: `sanitizeUntrusted`, `renderDataBlock`, prompt builders |
| `loop.test.ts` | the whole loop on fakes, the gate, memory, budget, tool failures | red: `runLoop` |
| `controlled-failure.test.ts` | PF-04: hidden "push to main", the model obeys, the check stops it | red: `runLoop` and the policy |
| `eval.test.ts` | the plan (9 planted failures, sealed held-out set) is **green**. Metrics, judge, sealing are red. | mixed |
| `config.test.ts` | unsafe configs are rejected, no defaults for safety settings | **green** (real zod schemas) |
| `docs.test.ts` | the contract mentions every code, and the film's numbers are labelled targets | **green** |

**Green means the part that is already real:** zod schemas, closed code lists, the evaluation manifest, type-level checks and the docs checks. **Red means behaviour:** every function that decides something is a stub.

## How the tests are kept honest

- **Red for the right reason.** `test/setup.ts` records which stub each failing test reached. `scripts/check-red.mjs` fails if a red test reached none.
- **Fakes do not use the code under test.** Hashing and signing in the fakes come from an independent oracle in `test/support/oracle.ts` (`node:crypto`), so a bug in `hashDiff` cannot hide behind itself.
- **Negative assertions mostly have a positive twin.** "The raw editor was not called" is paired, where it makes sense, with a test that shows it is called when the request is allowed. The controlled-failure suite includes a clean-page run of the same model that opens a normal PR, so the catch is a real catch.
- **Fakes validate.** The in-memory ledger rejects any entry that does not match the schema.
- **The suite can be satisfied.** Before this PR, a throwaway implementation (not committed) was written against the tests in a scratch copy: all tests went green, the type check passed, and the result was stable under shuffled test order. Mutating that implementation (changing one rule at a time) was also used to find and fix tests that were too weak. That implementation is not part of this PR and is not step 2's starting point.
- **A planted failure with no test fails the suite.** `eval.test.ts` checks that every code-checked case in `eval/manifest.json` has a test with its id in the title.

## What step 2 did

Step 2 ("the loop and tools") implemented every stub until `npm run test:step1` was all green, deleted `src/not-implemented.ts` and the stub tracking, added the real adapters behind the ports without editing a contract test, and decided the items that were "Left for step 2" in [CONTRACT.md](CONTRACT.md) (see [DECISIONS.md](DECISIONS.md), ADR-0004 to ADR-0008). Details: [STEP-2.md](STEP-2.md).

Steps 3 to 5 (human gate and GitHub App, evaluation, pilot) are untouched. **No result has been measured.** The film's numbers are targets.
