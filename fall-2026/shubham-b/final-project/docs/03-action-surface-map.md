# 03 · Action-surface map

> **State: drafted by Claude Code from the source on 2026-12-18 (code inspection; each row names the test that exercises it). The author, as project owner, is responsible for checking it against the code.** Capability (what a part *can* do) is kept apart from authority (what it needs before it *may*). External or hard-to-undo effects are marked **EXTERNAL**.

## The four tools and the model

| Part | Can read | Can write | Can send | Authority it needs | Enforced in | Tests |
|---|---|---|---|---|---|---|
| **Scanner** (`src/adapters/playwright-scanner.ts`) | allow-listed pages, through a real browser and through a fetch in this process | screenshots to the artifact directory | HTTP GET requests to allow-listed origins (and to public hosts for a page's own assets) **EXTERNAL** | the URL must be on the run's allow-list (exact origins, optional path prefix); redirects judged hop by hop | `src/policy.ts` (`checkScan`, `checkNavigation`, `allowsRequest`), `src/adapters/network-policy.ts` | `test/policy.scan.test.ts`, `test/network-policy.test.ts`, `test/adapters/browser-isolation.test.ts` |
| **Re-scanner** (`src/adapters/playwright-rescanner.ts`) | the sandbox working tree, served on `127.0.0.1` | screenshots and diff images | nothing: every request outside the local server is refused, popups closed, WebSockets blocked | the sandbox id and working branch must be this run's | `src/policy.ts` (`checkRescan`), the adapter's own route | `test/adapters/browser-isolation.test.ts`, `test/adapters/browser.test.ts` |
| **Editor** (`src/adapters/git-sandbox.ts`) | files in the sandbox clone with an allowed extension | one commit at a time on `a11yproof/<runId>`, by exact-text replacement (the text must occur exactly once); no create, delete or rename | nothing | working branch only, never a protected branch; this run's sandbox; path rules; size caps; the content lint | `src/policy.ts` (`checkEdit`, `checkRead`, `checkReset`), `src/content-lint.ts`; the editor checks branch and sandbox again itself | `test/policy.edit.test.ts`, `test/adapters/git-sandbox.test.ts` |
| **PR opener** (`src/github/opener.ts`, `src/adapters/git-publisher.ts`) | the working branch, the remote base branch tip (`git ls-remote`) | nothing local | **one** pushed commit to `refs/heads/a11yproof/<runId>` and **one** pull request into the base branch **EXTERNAL, hard to undo** (a PR can be closed; a push cannot be unsent) | a signed approval for the exact diff, verified at run time; the base branch must not have moved; no PR already open on the branch | `src/policy.ts` (`checkOpenPr`), `verifyApproval` in `src/approval.ts`, the opener's own re-checks | `test/github.opener.test.ts`, `test/policy.pr.test.ts`, `test/approval.test.ts`, `test/adapters/git-publisher.test.ts` |
| **Model** (`src/adapters/claude-agent.ts`) | fenced page text and repository files it asks for through `readFile` | nothing: it **proposes** one tool call, which the guard judges | prompts to the Anthropic API **EXTERNAL** (page and repository text leaves the machine) | none beyond an API key; it has no authority over any tool | `src/policy.ts` (`guardTools`), `src/prompt.ts` | `test/guard.test.ts`, `test/prompt.test.ts`, `test/controlled-failure.test.ts` |

## The supporting parts

| Part | What it can do | Authority | Where |
|---|---|---|---|
| **Gate service** (`src/gate/`, `src/adapters/gate-server.ts`) | shows a person the exact diff, hash, screenshots and what was not verified; signs `approve`, `refuse` or `defer` with the **only** private key | a person with the UI token, on `127.0.0.1`; the agent has only a submit token and cannot decide | `test/gate.service.test.ts`, `test/gate.http.test.ts`, `test/gate.keys.test.ts` |
| **Ledger** (`src/adapters/file-ledger.ts`) | append one validated JSON line; read all | none: it is the run's record and the agent's memory; it has no update or delete | `test/ledger.test.ts`, `test/adapters/file-ledger.test.ts` |
| **Release command** (`src/release.ts`, `src/cli/release.ts`) | append one `proposal_released` entry, lifting the block on a violation whose pull request was opened | a person running it; **no signature** (same trust as the ledger file) | `test/release.test.ts` |
| **Entry points** (`src/cli/`) | check a run config (default, no side effects), start a run (`--run`), run the gate, make and revoke gate keys | the person running them; a run refuses to start without a repository, an allow-list and both budget caps | `test/run.test.ts`, `test/config.test.ts` |

## What no part can do

- **Merge, auto-merge, force-push, delete a branch or touch any branch except its own working branch.** The code has no such method; the GitHub client has a fixed list of four API calls and refuses every other path (`src/adapters/github-app.ts`; ADR-0011).
- Run a shell command or an arbitrary tool: `git_push`, `merge_pr`, `shell` do not exist (`UNKNOWN_TOOL`).
- Read `.env*`, `.git`, `.github`, `node_modules`, or a file outside the allowed extensions.
- Edit its own permission policy, the allow-list, the trusted keys or the budget: they come from the run configuration, frozen when the run starts.
- Decide for the person: the agent holds public keys only and cannot sign.

## Where authority is thin (read before trusting this map)

- Public hosts are **not** restricted: a page's script can send what it can read to any public host.
- A navigation host's **resolved address** is not checked for private ranges (review finding R-01, open).
- The release command is unsigned.
- The model provider receives page and repository text; nothing detects personal data in it.

See [CONTRACT.md](CONTRACT.md) sections 3 and 8 and [09-audit-note.md](09-audit-note.md).
