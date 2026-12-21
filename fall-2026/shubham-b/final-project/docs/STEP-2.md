# STEP 2: the loop and the tools

Build step 2 of [PROJECT-BRIEF.md](PROJECT-BRIEF.md). Step 1 wrote the contract and the tests; step 2 makes them pass and adds the real tools behind the ports.

**What this step is not:** the human gate service, key management and the GitHub App (step 3); the evaluation (step 4); the pilot (step 5). The agent has not been run against any real site, no API call has been made, and nothing has been measured. The film's numbers are targets.

## What is in `src/`

| Part | Files | Notes |
|---|---|---|
| Pure logic | `approval.ts`, `budget.ts`, `stop.ts`, `verify.ts`, `ledger.ts`, `eval.ts`, `prompt.ts`, `pr-text.ts` | Hashing and Ed25519 verification, caps in integer micro-USD, `judgeFix`, violation keys and refusal memory, evaluation metrics, fenced prompts, PR text built from structured fields only. |
| Permission policy and guard | `policy.ts` | `createPermissionPolicy` (frozen) and `guardTools`. Denials are thrown before any raw tool is touched, and the guard remembers its first denial. |
| The loop | `loop.ts` | Observe, decide, act, verify, record, stop, then the gate. Wraps raw tools itself. |
| Adapters | `adapters/` | `file-ledger`, `git-sandbox` (sandbox and editor), `playwright-scanner`, `playwright-rescanner`, `static-server`, `pixel-diff`, `artifact-store`, `claude-agent`, `pricing`. Not exported from `src/index.ts`, so importing the core never loads a browser. |

The one change to the contract: `PermissionPolicy` gained `checkReset` (additive), so `reset` is checked like `edit`. Everything else in [CONTRACT.md](CONTRACT.md) is unchanged apart from the status line, the ledger format sentence, the known-limit note and section 9, which now records the decisions (ADR-0004 to ADR-0008 in [DECISIONS.md](DECISIONS.md)).

## Run it

```bash
npm install
npm run typecheck
npm run test:step1        # type check + the whole contract suite, all green, none skipped
npm run test:adapters     # opt-in: git sandbox, file ledger, Claude adapter on a stub client
A11YPROOF_ADAPTER_BROWSER=1 npm run test:adapters   # also the Playwright tests (needs Chromium)
```

The contract suite needs no browser, network or API key. The adapter tests need none of the network or an API key either: the browser tests talk only to servers they start on `127.0.0.1`, and the Claude adapter is tested against a stub. They are outside the default run on purpose (`vitest.config.ts` excludes `test/adapters/`), so `test:step1` does not depend on them. If Chromium is somewhere other than Playwright's default, pass `executablePath` to the scanner and re-scanner.

## Wiring it together

The loop takes raw tools and an `Agent`; a caller builds them roughly like this (step 3 adds the real gate and PR opener):

```ts
const sandbox = await provisionSandbox({ source, baseBranch: 'main', runId, branchPrefix: 'a11yproof/', root });
const store = new ArtifactStore(artifactDir);
await runLoop(
  {
    tools: { scanner: new PlaywrightScanner(store), editor: new GitSandboxEditor(sandbox),
             rescanner: new PlaywrightRescanner(sandbox, store), prOpener /* step 3 */ },
    agent: new ClaudeAgent({ client: new Anthropic(), ids }),
    gate /* step 3 */, ledger: new FileLedger({ path, clock }), clock, ids, sandboxId: sandbox.sandboxId,
  },
  config,
);
```

`runId` must be the id `ids.next('run')` will return, because the loop derives the working branch from it. (Step 3 fixed this hand-off: `executeRun` in `src/run.ts` mints the id once, provisions the sandbox with it and gives the loop an id source that returns it. See [STEP-3.md](STEP-3.md) and ADR-0012.)

## What is still open for later steps

- **Step 3:** the gate service and its keys, the PR opener, the GitHub App, and what name the pull request commits carry.
- **Step 4:** the evaluation pages, calibrating `maxLayoutDiffRatio` on the development set only, the controlled-failure run against a real model.
- **Known limits written down in ADR-0006:** the layout comparison is only fair for self-contained pages; closed shadow roots are not covered; axe sees only part of accessibility.
