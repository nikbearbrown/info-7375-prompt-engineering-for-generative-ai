# DECISIONS

Short architecture decision records for A11yProof. One per decision that would be expensive to reverse later. Newest last.

---

## ADR-0001: TypeScript on Node, tested with Vitest

**Status:** accepted, 2026-12-10 (build step 1)

### Context

The agent has to drive a real browser, run axe-core on the page, patch source files, compare screenshots, call the Claude API, and talk to GitHub as an App. The permission policy and the approval check are security code that must be easy to test without a browser, a network or an API key. Step 1 writes the contract and the tests before any implementation, so the language also has to give typed interfaces that the tests can compile against.

### Options considered

| Option | For | Against |
|---|---|---|
| **TypeScript + Node + Vitest** | axe-core and Playwright are JavaScript-first, so the scanner runs in the language it was built for with no bridge. Octokit (GitHub App) and the Anthropic SDK are first-class in TypeScript. Interfaces, discriminated unions (the ledger entries, the stop reasons) and branded types (`VerifiedApproval`) are native, and the compiler checks the tests too. Ed25519 and SHA-256 come from `node:crypto`, so the approval gate needs no dependency. Vitest runs TypeScript with no build step and starts fast. | Node is not the course's usual language. Types vanish at run time, so shapes that cross a file boundary (the ledger) need a runtime schema. |
| Python + pytest, Playwright for Python, axe-core injected as a script | Familiar from the course. Strong for evaluation scripts. | axe-core is injected as JavaScript anyway, so the scanner is JavaScript inside Python. Discriminated unions and "this value was verified" types are weaker, and the type checker is optional. |
| Deno or Bun | Built-in TypeScript and test runner | A smaller ecosystem for Playwright and the GitHub App tooling. Another thing to get wrong in a project whose point is safety. |

### Decision

TypeScript (strict, ESM) on Node 22 or later. Vitest for tests. zod for the runtime schemas that must exist as data (ledger entries, run config, signed decisions, the evaluation manifest), with the static types derived from them where the shape is shared. `node:crypto` for hashing and signatures. Playwright and axe-core arrived in step 2 behind the `ScannerTool` and `RescannerTool` ports, so the contract tests never need a browser.

Versions are pinned to what was current when step 1 was written: Vitest 5, zod 4, TypeScript 5.9. TypeScript 5.9 was chosen over the newer 7.x for stability; it stayed at 5.9 in step 2.

### Consequences

- Every port in `src/types.ts` is an interface. Tests use in-memory fakes, so the whole suite is pure logic and runs in about a second with no network.
- The "enforced in code" claim can be tested as call counts on the raw tools: a denied call must leave them at zero.
- `VerifiedApproval` and `VerifiedOpenPrRequest` are types the compiler will not let a caller build without going through `verifyApproval`. This is a second line of defence next to the tests.
- Some of the contract is already real and green in step 1 (zod schemas). In step 1 the behaviour was stubbed and red on purpose; step 2 implemented it and the stubs are gone. See [STEP-1.md](STEP-1.md) and [STEP-2.md](STEP-2.md).
- Anyone running the project needs Node 22 or later.

---

## ADR-0002: One run, one working branch, one gated pull request

**Status:** accepted, 2026-12-10

### Context

The loop fixes violations one at a time and stops on a clean re-scan, so the re-scan has to see all earlier fixes. The brief also says a person approves **the exact diff**, bound to a hash.

### Decision

A run works on a single branch `a11yproof/<runId>` in a sandbox. Each verified fix is one commit, and the branch head is always a verified state (a failed fix is reset away). After the loop the person reviews **one diff**, the whole branch against base, and one signed approval for that diff's hash opens at most one pull request.

### Consequences

- What the person approves is exactly what the last re-scan proved.
- A refusal of the diff blocks every violation in it (the refused list is in the ledger entry). That is coarser than per-fix refusal. If it proves annoying in the pilot, the fix is to review smaller diffs, not to weaken the binding.
- Per-fix pull requests would need stacked branches, which break the "the re-scan proved this exact state" property. Not chosen.

---

## ADR-0003: Approvals are Ed25519 signatures the agent can verify but not make

**Status:** accepted, 2026-12-10

### Context

"Approval is bound to a hash of the exact diff" is only worth something if the agent, or a page that steers it, cannot create an approval.

### Decision

The gate service signs decisions with an Ed25519 private key. The agent is configured with the matching **public** keys only. The signed message is a fixed-order JSON array that includes the run, repo, branches, diff hash, expiry and a single-use nonce. A symmetric MAC (HMAC) was rejected because verifying it would require the agent to hold the signing secret.

### Consequences

- Key custody is a step 3 concern (the GitHub App side). Step 1 fixes the message format, the verification order and the failure codes, and tests them with throwaway keys.
- An approval is valid for one diff, one run, one repo, one branch pair, one use, until it expires.
- **Update (2026-12-20, R3, after the stranger run):** the ledger's `human_decision` entry now also records the signed `headBranch`, `baseBranch` and `expiresAt`, copied from the signed decision, so the signature can be checked from the entry alone with its `runId`. The fields are optional so that older entries stay readable; they are never filled in afterwards. Older versions of the code reject a ledger holding a new entry. The message format and the verification order are unchanged. Tests: `test/human-decision-record.test.ts`.

---

## ADR-0004: The ledger is one JSON Lines file with a lock

**Status:** accepted, 2026-12-10 (build step 2)

### Context

The ledger is the run record and the agent's memory of what a person refused. Two runs can share it (the memory is per repo, across runs). It must stay append-only and must never lose or reorder a refusal. CONTRACT section 9 left the format and the interleaving question open.

### Options considered

| Option | For | Against |
|---|---|---|
| **JSON Lines file, lock file, strict reads** | Readable with `cat` and `jq`. Matches the schema (one object per line). No dependency. Easy to audit. | Local filesystem only. A crash mid-write needs a human to repair the tail. |
| SQLite | Real transactions | A dependency, a binary file, and a database that supports UPDATE and DELETE sits behind an interface that must not. |
| One file per run | No sharing problem | The cross-run memory (`findRefusal`) would have to merge many files, and `seq` could not be strictly increasing across runs. |

### Decision

`FileLedger` (`src/adapters/file-ledger.ts`). Every append: take `<ledger>.lock` (created with `O_EXCL`, retried with jitter, a lock older than 30 s is taken over as a crashed writer's), read the file to learn the next `seq`, validate the full entry with `LedgerEntrySchema`, write exactly one line, fsync, release. Appends inside one process queue in order. Reads are strict: a line that is not JSON, does not match the schema, has the wrong `seq`, or a file that does not end in a newline raises `LedgerCorruptError`, and so does the next append.

### Consequences

- Two runs cannot interleave a line, and `seq` rises strictly across runs (tested with two writers on one file).
- The cost of an append is a read of the whole file. Fine at the scale of this project; an index is the fix if ledgers grow large.
- A torn tail needs a person to repair it. That is deliberate: skipping a damaged line could forget a refusal.
- Network filesystems are not supported (`O_EXCL` is not reliable there).

---

## ADR-0005: One git clone per run; the editor checks the branch itself

**Status:** accepted, 2026-12-10 (build step 2)

### Context

The editor must write only to `a11yproof/<runId>` in a sandbox, never to main, and the repository it edits is untrusted (hooks, symlinks, odd paths).

### Decision

`provisionSandbox` makes a fresh single-branch clone of the repo and cuts the working branch from the base branch. `GitSandboxEditor` serves exactly that sandbox and branch and re-checks both on every call, so a bug in the guard cannot become a write to the base branch. Git runs without a shell, with hooks disabled (`core.hooksPath=/dev/null`), `--no-verify`, no system config and no prompts. Paths are resolved against the real path of the clone and any symlink on the way is refused. An edit is applied in memory to every file first and written only if all of them apply (`find` must occur exactly once), so a failed edit leaves the branch as it was. `diff` is `git diff <base> HEAD` with fixed options and prefixes, so the bytes that are hashed are reproducible. `reset` accepts only a commit that is an ancestor of the branch head. Nothing in this code pushes.

### Consequences

- A sandbox is a full clone: slow for very large repositories. Sparse or shallow clones are a later optimisation.
- Commits carry a configurable identity that defaults to `A11yProof <a11yproof@invalid>`. Deciding whose name the real pull request commits carry is step 3.
- The sandbox is a directory, not a container. It is not isolation from a hostile build step; the agent runs no build or repo scripts, only reads and rewrites files.
- **Update (2026-12-20, audit finding A-2):** every diff (the branch diff, the fix diff, the changed-line count and the publisher's diff against base, all from `DIFF_FLAGS`) is now made with `--text`. Before, a repository could set `*.html -diff` in `.gitattributes`, and the gate showed and signed `Binary files … differ` instead of the edited lines. For a repository without such an attribute the diff and its hash are byte-identical to before.

---

## ADR-0006: Playwright and axe-core; redirects are checked by hand; the re-scan is hermetic

**Status:** accepted, 2026-12-10 (build step 2)

### Context

The scanner has to obey the URL allow-list on every hop, the re-scanner has to prove a fix against the sandbox branch and not the live site, and "the layout did not break" needs an algorithm. The contract left the screenshot comparison open and said `maxLayoutDiffRatio` is calibrated on the development set only.

### Decision

- **Scanner.** Chromium through Playwright, `@axe-core/playwright` for axe. One browser context per scan, discarded afterwards. Top-level navigations go through `hooks.checkNavigation`. **Playwright does not call a route handler for the hops of an HTTP redirect (the browser follows them itself).** This was found by a test in step 2, before any release: the first version let a redirect off the allow-list through. (Corrected 2026-12-18, see ADR-0019: the fix below checked only the first hop. A two-hop redirect still reached an origin nobody had judged, because the browser follows the later hops without calling the handler.) The scanner now fetches each top-level navigation with `maxRedirects: 0`, checks the `Location` target with the hook, and only then passes the redirect on, so the next hop comes back through the handler. Meta refresh and script `location` changes are new requests and are caught directly. Both are tested against local servers. Subresource requests to loopback, private and link-local literals are refused. The page's CSP is bypassed (`bypassCSP`) so axe can run; this slightly changes how a CSP-strict page behaves during a scan and is accepted.
- **Violation identity.** Keys are computed from the URL that was asked for (`ScanRequest.url` and `RescanRequest.pageUrl`), so the baseline and the re-scan agree even though the re-scan loads a local copy.
- **Re-scanner.** Serves the sandbox working tree from a static server on `127.0.0.1` (ephemeral port, no listings, no `.git`, no symlinks) and aborts every request to any other origin. It first checks that the sandbox is at the commit it was asked to scan.
- **Screenshot comparison.** Full-page PNGs, compared pixel by pixel; a channel differs if it is off by more than 16 of 255; pixels inside the bounding boxes of `changedTargets` (measured on the re-scanned page) are not counted; if the two images differ in size, the larger canvas is compared and pixels that exist in only one image count as different. Ratio = different pixels outside the boxes / compared pixels. Horizontal overflow is "introduced" if the page is wider than the viewport now and the baseline screenshot was not.
- **Threshold.** `maxLayoutDiffRatio` is config. No value is chosen here and none has been measured. It is calibrated on the development set only, in step 4, and the held-out set stays sealed.

### Consequences

- The layout check compares the re-scan (local, offline) with a baseline taken from the live page (online). That is only a fair comparison for pages whose assets are in the repo. A page that loads fonts or images from other hosts will look different offline and may be reported as `LAYOUT_BROKEN`. This fails closed. Pilot targets (step 5) should be static, self-contained sites, or this needs a better baseline (a re-scan of the base commit).
- Boxes are measured on the re-scanned page only. A fix that moves the changed node itself shows up as a difference at its old position.
- Open shadow roots work; closed shadow roots, and elements that need interaction to appear, are not covered. axe covers only part of accessibility; the gate and a person with a screen reader stay necessary.
- Iframes are scanned as part of the page. Pages that load third-party frames from other origins also load them in the re-scan only if they are served from the repo.
- **Update (2026-12-20, audit finding A-1):** "no symlinks" was checked only on the last part of the path, so a committed directory symlink led out of the sandbox. The static server now resolves the real path and serves it only if it is a regular file inside the sandbox root and outside `.git`; it reads the path it checked. Left open: a check-then-read window if something else writes the sandbox while the re-scan runs (the agent does not).
- **Update (2026-12-20, audit finding A-4):** for a whole-page rule (`html-has-lang`, `document-title` and others name `html` or `body`), the "boxes of `changedTargets`" rule masked that element's whole box, which is the page's content: 1280 × 247 (316,160 pixels) of the 1280 × 800 screenshot on the approval run's page. Only the area outside the box, below the content, was compared. The check had a large blind spot for those rules, but it did not mask the whole page, and its ratio was not necessarily 0. Whole-page targets are no longer masked; element targets still are. For such a rule any difference between the live baseline and the offline re-scan now counts in full; a page whose offline copy renders differently fails closed, as above. On the browser-test fixture this is 0.0015625 of the page with no visible edit: exactly its 40×40 logo, blank in the baseline screenshot and drawn in the re-scan. That difference predates these fixes (the previous static server gives the same value) and comes from the test's own scan hooks: they allow no subresource (`allowsRequest`), so the baseline scan refused the logo; with hooks that allow it the value is 0. The test was kept as it is. Earlier runs, including `run_ece612c152a2`, are not re-judged.

---

## ADR-0007: The Claude adapter proposes; cost comes from token counts

**Status:** accepted, 2026-12-10 (build step 2)

### Context

`Agent` must return `usageUsdMicros` so the loop can charge it, and the model must be unable to widen its own permissions.

### Decision

`ClaudeAgent` (`src/adapters/claude-agent.ts`) calls the Messages API through the official SDK. The default model is `claude-opus-5-5`; any model with a price in `src/adapters/pricing.ts` can be named (`claude-fable-5-2`, `claude-sonnet-5-5`, `claude-haiku-5-5`). Request shape: tools offered with `tool_choice: auto` (the current models reject forced tool choice), `strict` tool schemas, `output_config.effort` (default `medium`), no `thinking` setting and no sampling parameters (the current models reject or ignore them). The model's reply is turned into a raw `DecideChoice` or `ActProposal`: a `choose_violation` call becomes a choice, an `edit` call becomes `{tool: "edit", args}` **unvalidated**, any other tool name is passed on as-is so the policy can deny it, and prose, `declare_done` or a refusal becomes a "done" claim, which the loop records and ignores. `act` may let the model call `read_file` (through the guarded `readFile`, results fenced as data) for a few turns before it edits.

Cost: `usageUsdMicros` = input, output, cache-write (1.25x input, an overestimate) and cache-read tokens times a per-model price in micro-USD per token (USD per million tokens is the same number), rounded up. If the reply names a different model than asked, that model's price is used. A model with no known price makes the constructor throw, and a call that cannot be priced is not charged as zero. Prices are a snapshot with a date in the file and must be updated when prices change.

### Consequences

- The loop's dollar cap works on real numbers, and the pre-flight reserve plus the overshoot rule (CONTRACT section 5.1) cover a call that costs more than expected. `maxUsdMicrosPerCall` additionally stops `act` from starting another turn.
- **Update (2026-12-20, audit finding A-3):** the line above held for the adapter but not for the entry point, which did not pass `maxUsdMicrosPerCall`. It now passes `reserveUsdMicrosPerModelCall`, so the turns of one act share the reserve the loop checked before it, and the overshoot rule of CONTRACT section 5.1 holds as written.
- Server-side refusal fallbacks are not enabled: a fallback model may be priced differently inside one reply, and a refusal is already handled safely (it becomes an ignored claim and the step is spent). Revisit if refusals turn out to be common in the pilot.
- No call is made unless a real client is passed in. The adapter tests use a stub; no API key is stored or needed by the repo.

---

## ADR-0008: Prompt wording, and what the loop does with the unexpected

**Status:** accepted, 2026-12-10 (build step 2). The "unexpected exceptions are not hidden" bullet is partly superseded by ADR-0017 (2026-12-18): such a run now ends with a `run_aborted` entry.

### Decision

- **Prompts.** `src/prompt.ts` holds the wording. The system messages are fixed, say what the data markers mean, and never contain page text; the user message carries the run, the sandbox, the working branch, earlier failure reasons and the fenced data. Identifiers the loop prints (keys, rule ids, branch) are reduced to a harmless character set. The fence id comes from `ids.nonce()`, once per prompt. Text is cleaned of control, bidi, zero-width and Unicode tag characters, runs of `<<<`/`>>>` are replaced, and the marker's own `origin` attribute is cleaned harder than the body.
- **A failed `edit` or `read` counts as an attempt with the reason `EDIT_NOT_APPLICABLE`**, whatever the editor's own code (the attempt-failure type has no other value for it). A failed re-scan counts as an attempt with no reason, because it says nothing about the model's patch.
- **A refused diff is checked by both hashes**: the cumulative diff (what a person is shown) and the single fix diff.
- **`readFile` dies with its step.** A model adapter that keeps a reference and calls it after `act` returned gets an error, so no late tool call can write to the ledger after `run_stopped`.
- **Unexpected exceptions are not hidden.** A bug, a corrupt ledger or a non-`ToolError` from an adapter propagates out of `runLoop` and the ledger ends without `run_stopped` (CONTRACT section 2.6). The alternative, writing a stop reason, would have to be one of the three real reasons, and none would be true.
- **A denial at PR time** (the guard refuses after the loop already verified the approval, for example because the branch changed in between) is recorded as `policy_denied`, ends the run as `refusal`/`policy_denied`, and the gate outcome is `rejected`.

### Consequences

- The wording can change without touching the contract, as long as the fencing tests stay green.
- A run that crashes leaves its ledger without a stop. Readers must treat that as an aborted run, as before.

---

## ADR-0009: The gate is a local web page in its own process, on loopback

**Status:** accepted, 2026-12-10 (build step 3)

### Context

The gate has to show a person the exact diff, its hash, the before and after screenshots and what was not verified, and return a signed decision. The agent, and any page that steers it, must not be able to produce or influence that decision. CONTRACT section 6 left the form of the gate open ("the GitHub App's review screen").

### Options considered

| Option | For | Against |
|---|---|---|
| **Local web page, separate process, 127.0.0.1 only** | Can show images and a long diff readably. No infrastructure, no accounts. The private key stays in a process the agent does not run in. A pure request-to-response handler means every rule is unit-tested without sockets. | The person must be on the same machine (or use an SSH tunnel). One person, no accounts. Proposals are in memory: restarting the gate loses them, and the agent then times out (which is never an approval). |
| Terminal prompt (CLI) | Smallest thing | Cannot show screenshots, which the contract says the person sees. A long diff in a terminal is easy to skim past. |
| Hosted service | Works for a team | Needs hosting, TLS, accounts and a threat model of its own. Out of proportion for a course project with one approver. |
| GitHub's own PR review as the approval | No new UI | A GitHub review is not bound to the hash of a diff the agent proposed, and the PR would have to exist before the approval, which reverses the contract ("nothing leaves the sandbox before an approval"). |

### Decision

`src/gate/` holds the logic and `src/adapters/gate-server.ts` binds it to `127.0.0.1` (never `0.0.0.0`). The agent talks to it through `RemoteHumanGate`, which implements the `HumanGate` port.

- **Two secrets, two jobs.** The *submit token* lets the agent send a review package and poll for the decision. The *UI token* is printed in the gate's own terminal for the person; it is needed to view a proposal and to decide. The agent never has it, so even a fully compromised agent process cannot decide. (It also cannot sign: it has no private key, ADR-0010.)
- **The gate signs only what it showed.** `GateService.present()` renders the page, checks that the whole escaped diff and its hash are in the page, and only then marks the proposal displayed. `decide()` refuses without that mark, recomputes the hash from the displayed diff, and requires the person to send back the same hash. A diff too large to display whole is refused at submit, so it can never be signed.
- **Approve needs evidence.** CONTRACT 6.3 noted that the signature does not bind screenshots. The gate therefore switches approve off, and refuses it in code, unless at least one before and one after screenshot are present and every screenshot's bytes match the SHA-256 in its reference. Refuse and defer stay available.
- **One decision per proposal**, signed with a fresh random nonce and a short expiry. The approver id comes from the gate's configuration, never from a request.
- **Local web hygiene.** Host header must be the gate's own loopback address (against DNS rebinding), a POST's Origin must be the gate, the cookie is `HttpOnly; SameSite=Strict`, the form carries a per-proposal CSRF token, and a strict Content-Security-Policy forbids scripts and outside resources. The page contains no script at all.
- **The agent side never throws on gate trouble.** If the gate is unreachable, refuses the package, or nobody answers in time, `RemoteHumanGate` returns `timeout`. That is recorded as `gate_timeout` and is never an approval.

### Consequences

- A person and the agent must be able to reach the same loopback port and the same artifact directory (the gate reads screenshots from it and checks their hashes).
- The gate is a second process the owner starts by hand. That is intended: it is the human's tool.
- Loopback is not a security boundary against another user on the same machine, or against the agent process itself running as the same OS user. See ADR-0010 for what that means for the private key.

---

## ADR-0010: Gate keys: generation, key id, custody, rotation, revocation, nonce and expiry

**Status:** accepted, 2026-12-10 (build step 3)

### Decision

- **Generation.** `gate keygen --dir <dir>` makes an Ed25519 pair with the system CSPRNG (`node:crypto`). The private key is written once, with `O_EXCL` (never overwrites a key) and mode `0600`, to `<keyId>.key.pem`. The public key is written to `<keyId>.pub.json` as a `TrustedKey`, which is what goes in the run config. The command prints the public key and never the private key. The directory must be outside any git work tree (checked), so a key cannot be committed by accident, and `.gitignore` also excludes `*.pem`.
- **Key id.** `gk_` + the first 16 hex characters of the SHA-256 of the public key's SPKI DER. The id is derived from the key, so it cannot be attached to another key. The entry point refuses to start if a trusted key's id does not match its public key (`assertKeyIdsMatch`). (The contract tests still use the readable ids `gate-key-1` and `rogue-key-1` with `verifyApproval`; that function does not require the derived form. Only the entry point does.)
- **Custody.** The private key exists only in the gate process: loaded from the file (which must be owner-only, a regular file and outside git, or loading fails) into a `#private` field of `Ed25519Signer`, which prints as its key id only. The agent is configured with `TrustedKey` values, which are public by construction. No code path puts a private key in the ledger, the review package, the PR text or a log; tests assert that on a full run.
- **What this does not give you.** If the agent and the gate run as the same operating-system user on one machine, the agent *process* could read the key file. "The agent holds public keys only" is a property of the code; separating the two processes at the OS level (a different user, a container, or another machine) is the owner's job and is listed in STEP-3. A compromised gate machine is a compromised gate. There is no HSM or hardware key.
- **Rotation.** (1) `gate keygen` a new key. (2) Add its public key to `gate.trustedKeys` of new runs, next to the old one. (3) Start the gate with `--key <new>`. (4) After the longest approval lifetime has passed (at most 60 minutes, below), remove the old public key from the config. Approvals signed by either key verify while both are trusted.
- **Revocation.** Removing a key from `gate.trustedKeys` is the effective act: from then on `verifyApproval` answers `UNKNOWN_KEY` for anything it signed, including approvals not yet used. `gate revoke --key <id>` additionally makes this gate refuse to load that key again (a marker file; the private file is left for the owner to destroy). Revocation cannot withdraw a pull request that already opened; the pull request is still a pull request that a maintainer reviews and merges, or does not.
- **Expiry.** Default 10 minutes, hard maximum 60 (the gate's constructor refuses more). Expiry is exclusive, as in CONTRACT 6.1: an approval is expired at its `expiresAt` instant. A proposal that waited an hour without a decision can no longer be signed.
- **Nonce.** 16 random bytes from the CSPRNG, base64url, new for every decision. It is single use. It is recorded in the ledger when a PR opens (`pr_opened.approvalNonce`), and the PR opener also keeps an in-process set that is filled from the ledger at start, and only after the pull request exists.

### Consequences

- Rotation and revocation are config edits plus one command. There is no key server.
- A lost private key is a new key and a config change; nothing else depends on it.

---

## ADR-0011: GitHub App authentication, the PR opener, and branch protection

**Status:** accepted, 2026-12-10 (build step 3). The App itself had not been created then: a person has to do that (STEP-3.md). **Update (2026-12-20):** a GitHub App now exists, installed only on the author's private throwaway repository, where it opened one pull request into a fixture branch after a signed approval ([07-evidence.md](07-evidence.md#the-human-gate-experiments-2026-12-20-one-refusal-one-approval)). This does not authorize production use or any other repository (the Narrow decision, [10-transfer-reflection.md](10-transfer-reflection.md) section 4).

### Context

The opener must push only `a11yproof/<runId>`, open a pull request, never merge, and must not be able to do more than that even if the code around it has a bug.

### Decision: authentication

A **GitHub App**, installed on the one repository, authenticating as an installation. A personal access token was rejected (long-lived, tied to a person, usually far broader). A deploy key was rejected (it cannot open pull requests). The flow in `src/adapters/github-app.ts`:

1. Sign a 9-minute RS256 JWT with the App's private key (`iss` = the App id).
2. `POST /app/installations/<id>/access_tokens` asking for **one repository** and **only `contents: write` and `pull_requests: write`**. The response is checked: if it grants anything wider (any other permission, a higher level, more than that one repository), the opener revokes it and fails.
3. Use the installation token to look for an existing open PR for the branch, push, and create the PR.
4. Revoke the token (`DELETE /installation/token`). It is never stored or logged, and it is scrubbed from error text.

The client has a fixed allow-list of four (method, path) pairs: the token request, the token revocation, list pulls and create pull. A request to any other path, including every merge, ref, branch, workflow and admin endpoint, throws before anything is sent. Requests use `redirect: "error"`.

**Permissions the App is created with:** Repository: Contents read and write, Pull requests read and write, Metadata read (always added by GitHub). Nothing else: no Administration, no Workflows, no Actions, no Checks, no Issues, no account permissions, no webhooks.

### Decision: what the opener does

`GitHubPrOpener.open` takes a `VerifiedOpenPrRequest` and, in this order: re-runs the permission policy's `checkOpenPr` (so a cast around the `VerifiedApproval` brand does not help); re-derives the diff from the branch through `BranchPublisher.inspect` and compares it, byte for byte and by hash, with the approved diff (`DIFF_MISMATCH` before anything is sent); checks that title and body are exactly the text `pr-text.ts` builds from structured fields (`isCanonicalPrText`: parse the fields, rebuild, require identical text); gets a token; refuses if a PR for the branch is already open (`PR_ALREADY_EXISTS`); pushes; opens the PR; and **only then** marks the approval nonce consumed. The push sends exactly `<commit>:refs/heads/<workingBranch>` to `https://github.com/<owner>/<name>.git`, a URL built from the run's repo and not read from the clone's own config. No force, no tags, no other ref, no deletion. The token reaches git through the environment (an http extra header), not the command line. The class has no merge, close, delete or force method and neither do the ports it uses (tested).

### Decision: branch protection

An installation token with `contents: write` **cannot be restricted to one branch namespace** by GitHub. So the restriction to `a11yproof/<runId>` is enforced in our code (policy, opener, publisher), and **the owner must add a server-side backstop on the target repository**: protect the base branch with a branch ruleset or protection rule that requires a pull request and at least one review, blocks force pushes and deletion, and has **no bypass for the App**. Then even a bug in the opener cannot change `main`, and a merge needs a person. Because the App has no Workflows permission, GitHub also refuses a push that changes workflow files. GitHub's settings screens change names over time; the exact steps in STEP-3 should be checked against GitHub's current documentation, and the protection should be tested once by hand on a throwaway repository before the pilot.

### Decision: commit identity

Open since ADR-0005. The identity stays configurable (`--commit-name`, `--commit-email`); the default is still `A11yProof <a11yproof@invalid>`. For a real pilot the recommended value is the App's bot identity (`<slug>[bot]` with the `users.noreply.github.com` address GitHub shows for the App), so no person's name or address is used. Commits are not signed, so GitHub shows them as unverified.

### Consequences

- The App must be installed on the repository to be fixed. Fork-based pull requests (for maintainers who will not install an App) are not supported. That is a step 5 question.
- Re-running after a failure is safe: pushing the same commit again is a no-op for git, an open PR is reported, and the approval stays usable until it expires because the nonce was not consumed.
- If the PR is created but the process dies before the ledger entry `pr_opened` is written, a retry sees the open PR and stops with `PR_ALREADY_EXISTS`. A person looks at it. That is the safe side of the failure.

---

## ADR-0012: One run id for sandbox, branch and loop; a check-only entry point

**Status:** accepted, 2026-12-10 (build step 3)

### Context

In step 2 the loop took the run id from `ids.next('run')`, and the caller had to provision the sandbox with the same id before the loop ran.

### Options considered

Add an optional `runId` to `LoopDeps` (small, but it changes the contract text that says the loop mints it), or leave the loop alone and mint the id outside.

### Decision

`executeRun` (`src/run.ts`) mints the id once with `reserveRunId(ids)`, provisions the sandbox and builds the tools (including the PR opener, which needs the working branch) with that id, and hands the loop an `IdSource` whose `next('run')` returns the reserved id exactly once and then throws. The loop is unchanged and every contract test is untouched. After the run it checks that the loop really took the reserved id.

The `a11yproof` entry point (`src/cli/a11yproof.ts`):

- **Check only by default.** Without `--run` it validates the config, prints the plan and which environment variables are present (names only), and exits. It makes no network call and spends nothing. `--run` is explicit.
- **Refuses to start** without a config that names the repository, an explicit allow-list and both budget caps (`checkRunConfig`, which names the missing part), if any target is outside the allow-list, or if a trusted key's id does not match its public key. This happens before a sandbox is created.
- Secrets come from the environment or from owner-only files (App key). Nothing is read from the repo.
- `tsx` was added as a development dependency to run the TypeScript entry points. The default test suite does not import the CLI files; `executeRun`, `checkRunConfig` and the composition are tested directly.

### Consequences

- The wiring is tested end to end with fakes (and the real gate service and real opener) in `test/run.test.ts`. Nothing in this step has been run against a real site, repository or model.

---

# Remediation after step 3 (2026-12-18)

ADR-0013 to ADR-0018 were written **after** steps 1 to 3 were built and merged, in response to the premortem in [PREMORTEM.md](PREMORTEM.md). They are not pre-implementation decisions. Each was implemented test-first on local fixtures only; nothing has been run against a real site, repository or model.

## ADR-0013: Browser network rules: origin-aware subresources, frames, popups, WebSockets

**Status:** accepted, 2026-12-18 (remediation of premortem finding A1)

### Context

`isPrivateHost` in `src/adapters/browser-common.ts` blocked every non-top-level request to a private literal. Reading it, then running a verbatim copy in Node, showed: IPv4-mapped IPv6, NAT64, 6to4, `fe90::` and `febf::`, carrier-grade NAT, `192.0.0.0/24`, `198.18.0.0/15`, `localhost.` and `metadata.google.internal` all got through, and ordinary public names starting `fc` or `fd` were blocked. A page served from an allow-listed `localhost` or `127.0.0.1` had its own stylesheet and images blocked in the baseline scan but not in the re-scan (observed in a browser test), which would turn every such page into a spurious layout failure. Routing was page-level, and a popup's request reached a local probe server (observed). Iframe navigations never reached `checkNavigation`. WebSockets are not seen by `route`; the current scanner happened to block them only as a side effect of fulfilling the main document, and the re-scanner did not.

### Decision

- `src/adapters/network-policy.ts` (pure): `isPrivateAddress` (Node's `isIP` and `BlockList`, with IPv4 carried inside IPv6 judged as that IPv4), `isPrivateHostname` (trailing dots, `*.localhost`, `.local`, `.localdomain`, `.internal`, `.home.arpa`, single labels), `decideSubresource` (origin-aware; optional resolver; fail closed on a failed or empty lookup), `systemResolver`.
- A request to the scanned page's origin, or to an origin the allow-list accepted during the scan, is allowed even if private, **but only at URLs the allow-list covers** (amended 2026-12-18 after review finding R-02: the first version allowed any path of that origin). The scanner asks the guard through the optional `ScanHooks.allowsRequest`, which uses the same matcher as navigation and records nothing; without it, or if it throws, the exception is not granted. A public allow-listed origin's own assets are not narrowed by the prefix. Any other private destination is refused. Clarification (2026-12-20): This statement was broader than the implemented classifier supports. Refusal applies to destinations the classifier recognises as private; the A-R07 limitations documented in CONTRACT.md section 8 remain. This ADR does not establish complete private-network protection. Origins the scan may load from are collected as navigations are accepted.
- Both adapters use a **context-level** route, close any popup that has an opener (pages with no opener are left alone because axe-core opens its own helper page; a regression test caught this), refuse requests from any page other than the scanned one, and call `context.routeWebSocket` to close every WebSocket.
- Iframe navigations go through `hooks.checkNavigation` and the same redirect-hop check as top-level ones. A frame on a non-accepted origin ends the scan, like any off-list navigation.
- `isPrivateHost` is removed so two classifiers cannot diverge.

### Consequences

- **DNS rebinding is not solved.** The name is resolved in Node and again by Chromium. Closing it needs control of the browser's egress (a proxy, a network namespace or a container). Not built. WebRTC is not intercepted. A `noopener` window is not closed but cannot make a request. These stay listed as limits (CONTRACT section 8).
- A page that embeds a third-party iframe now ends the scan with a denial instead of loading it. That is stricter and deliberate; the evaluation uses synthetic local pages.
- **Not fixed (review finding R-01):** navigation requests (the top-level page, redirect hops, iframe documents) are fetched by the Node process and the resolved address of an allow-listed name is not checked, so a name whose DNS points at a private address is fetched from the scanner's machine. Public egress is also unrestricted. See CONTRACT section 3.1.
- Tests: `test/network-policy.test.ts` (default suite), `test/adapters/browser-isolation.test.ts` (opt-in, real Chromium and local probe servers).

## ADR-0014: A blank, empty or non-HTML page is a tool failure, never a clean scan

**Status:** accepted, 2026-12-18 (premortem finding A3)

### Context

Both adapters rejected only HTTP 400 and above, and skipped the check when `page.goto` returned `null`. A 200 response with an empty body, hidden-only text, JSON or plain text had no axe violations, so the baseline scan could end the run `clean_rescan` before any model call (observed: the scan resolved instead of failing). After a fix, a blank page usually differs from the baseline screenshot, but that guard is only as good as `maxLayoutDiffRatio`, which has no value yet.

### Decision

`src/adapters/page-content.ts` (pure): `responseProblem(status, contentType)` and `contentProblem(snapshot)`. Both adapters map a problem to `NAVIGATION_FAILED`, a code that already exists, so no contract type changes. The content check runs after load, fonts and network-idle, so script-drawn content counts, and hidden text does not.

### Consequences

- A fix that empties the page is discarded as an unproved fix (rule 1 of CONTRACT section 1) instead of passing.
- A soft 404 with real markup and text still passes. Only the gate's screenshots show it.
- Tests: `test/page-content.test.ts`; `test/adapters/browser-pages.test.ts` (opt-in, real pages).

## ADR-0015: A violation in an opened pull request is not proposed again until a person releases it

**Status:** accepted, 2026-12-18 (premortem findings A4 and D2). Decision 1 of my approval.

### Context

The eligible set removed only refused and abandoned violations. The opener's duplicate check looks for an open PR on the same branch, and every run has its own branch, so a later run could re-fix and re-propose a violation that already had an open PR.

### Decision

`findOpenProposal` (`src/ledger.ts`) joins an approving `human_decision` (which carries the proposal id and violation keys) with the `pr_opened` entry of the same run and proposal, and blocks those keys. The block **does not lift when the pull request is merged or closed**; only a new `proposal_released` ledger entry does (proposal id, violation keys, who, why). `releaseProposal` (`src/release.ts`) writes it, `src/cli/release.ts` runs it, and no model-reachable tool does. No new endpoint is called.

### Consequences

- **The release is not signed.** It has the ledger file's trust (ADR-0004). A signed release would need a new decision kind at the gate; not built.
- A closed-unmerged or regressed fix is never re-proposed until a person releases it. Deliberate: nothing silently re-opens.
- Concurrent runs on one repository can still both propose a violation, because both read the ledger before either opens a PR.
- The existing nonce-replay loop test needed one added step (a release between the two runs) because a second run no longer reaches the gate for the same violation. Its assertions are unchanged.

## ADR-0016: The base branch must be where the sandbox was cut from when the PR opens

**Status:** accepted, 2026-12-18 (premortem finding A5)

### Context

`inspect` diffs against the clone-time base commit and nothing checked the remote base before pushing. GitHub diffs a pull request against the merge base, so a moved base does not break the approval binding. The risks are a conflicting or outdated fix, and that the re-scan proved the fix against a base that no longer exists (ADR-0002).

### Decision

`BranchSnapshot` carries `baseCommit`. `BranchPublisher.remoteBaseHead` runs `git ls-remote --heads` for the base branch, read-only, with the same token header as the push. The opener calls it after opening the token session and before anything is pushed, and refuses with the new tool error `BASE_MOVED` if the tip differs. An unreadable base is `PUSH_FAILED`, also before any push. The approval nonce is untouched in both cases. The signed approval payload is **not** changed.

### Consequences

- Stays inside ADR-0011's four-endpoint API allow-list (git transport, not the API).
- A short gap remains between the check and `createPullRequest`.
- Tests: `test/github.opener.test.ts` (fakes); `test/adapters/git-publisher.test.ts` (opt-in, local bare repository).

## ADR-0017: `run_aborted`: an unexpected exception is recorded, then rethrown

**Status:** accepted, 2026-12-18 (premortem finding A2). Decision 2 of my approval. Partly supersedes ADR-0008.

### Context

CONTRACT section 1 said `run_stopped` is "always last, exactly once" while section 2.6 and ADR-0008 accepted that an unexpected exception leaves the ledger without it. Adding a fourth stop reason is ruled out by `CLAUDE.md` ("stop only on a clean re-scan, an exhausted budget or a refusal") and by the test that `StopReason` has exactly three kinds.

### Decision

A separate ledger entry, `run_aborted` (error name, message clipped to 500 characters, steps and dollars used). `runLoop` is a thin wrapper around the old body: if the body throws after the run has an id and has not written `run_stopped`, the wrapper appends `run_aborted` and rethrows **the same error object**. If that append fails, the original error still propagates. Nothing is written for an invalid config. `StopReason` is unchanged.

### Consequences

- Section 1 now reads "last, exactly once, on every normal end", and section 2.6 describes the new behavior.
- The entry carries the loop's own error text. A message that quotes untrusted text is clipped but not filtered.
- Tests: `test/loop.test.ts` ("an unexpected exception is recorded in the ledger, then propagates"), `test/ledger.test.ts` (the sample for the new entry type).
- **Update (2026-12-20, R3, after the stranger run):** the `a11yproof` entry point no longer lets the rethrown error end in a Node stack trace. After `runThenClose` has closed the browser, it prints one sanitized `run failed: …` line and exits with status 1 (`src/cli/finish.ts`; CONTRACT section 2.6). The `run_aborted` entry is unchanged, and its message is still stored clipped but not redacted. Tests: `test/cli-finish.test.ts`, `test/adapters/cli-exit.test.ts`.

## ADR-0018: A conservative content lint, and a layout tolerance that cannot be switched off

**Status:** accepted, 2026-12-18 (premortem finding P2 and `maxLayoutDiffRatio`). Decision 3 of my approval, with its conditions.

### Context

The policy judged the structure of an edit (branch, sandbox, path, extension, size) and never its content, so a prompt-injected or confused model could write a script element, an inline handler or a `javascript:` link through an allowed edit. The schema allowed `maxLayoutDiffRatio` up to 1, which makes every pixel change pass.

### Decision

- `src/content-lint.ts` refuses a replacement that adds a `<script` element, an `on…=` attribute, or a `javascript:` URL, seeing through case, whitespace and control characters inside the scheme, numeric references and `&Tab;`, `&NewLine;`, `&colon;`. Denial code `EDIT_CONTENT_NOT_ALLOWED`, checked after the size rules. Only the new text is judged.
- **This is defense in depth, not a safety property.** It over-refuses (for example an attribute named `online=`) and misses everything semantic. Human approval of the exact diff stays mandatory.
- `maxLayoutDiffRatio` must be at least 0 and **below 1** (schema and `judgeFix`). **No value is chosen.** The value is calibrated on the development set only, frozen before the held-out set runs, and the evidence is recorded. `checkLayoutCalibration` (`src/eval.ts`) is a function that checks such a record. No evaluation harness exists yet and nothing calls it; `authorizeEvalRun` does not.

### Consequences

- A legitimate fix that needs an inline handler cannot be made by the agent; a person makes it.
- Step 4 must produce the calibration record and its harness must call the check before a held-out run. Until that harness exists nothing enforces it: `authorizeEvalRun` still allows a held-out `final` run with no calibration record. The check also cannot prove that the value was frozen before the held-out run (it compares no times and does not verify the evidence it names).

## ADR-0019: Redirects are followed by the scanner, never by the browser; a path prefix refuses ambiguous separators

**Status:** accepted, 2026-12-18. Written after the first remediation, in response to two findings from an automated security review of the committed work. Not a pre-implementation decision.

### Context

1. **Redirect hops (review finding 1).** An allowed subresource ended in `route.continue()`, and a navigation redirect was fulfilled after its first `Location` was checked. A small experiment in Chromium (Playwright 1.65.2, headless shell 153, 2026-12-18) showed that the route handler is **not** called for redirect hops the browser follows itself, after `continue()` or after a fulfilled 3xx. Observed: a same-origin redirect out of the allowed path prefix was requested; a two-hop top-level redirect whose second hop led to an origin the hook refuses was requested, and the scan returned a result. In one configuration the browser itself refused a redirect from a fulfilled page to another private origin; that looks like a browser-level protection and nothing here relies on it. ADR-0006's step 2 fix therefore covered only the first hop.
2. **Encoded separators (review finding 2).** `new URL()` normalises `..` and `%2e%2e`, but not `%2f`, `%5c`, `%25` or `;`. The prefix matcher (step 1) compares the normalised path, so `/demo/..%2fsecret` passed a `/demo` prefix. Servers that decode `%2f`, or that treat `..;` as a dot-segment, serve `/secret` for it. Which servers do so was not tested here.

### Decision

- **Redirects.** The scanner follows redirects itself, one hop at a time (`route.fetch({ url, maxRedirects: 0 })`), and asks before requesting each target. Subresources: each target goes through `decideSubresource` (including the allow-list check for private same-origin assets), then the final response is fulfilled. Iframes: each target goes through `checkNavigation`, a redirect may not change the frame's origin, then the final response is fulfilled. Top-level navigations: the redirect is not fulfilled; the navigation is aborted and the scan navigates to the next hop itself (`page.goto`), so every hop is a fresh routed navigation and the page's URL, origin and `redirectChain` stay truthful. Limit of 10 hops, then `NAVIGATION_FAILED`. A redirect that changes protocol is refused (the fetch cannot follow it).
- **Paths.** `urlVerdict` refuses a path containing `%2f`, `%5c`, `%25`, any `%2e`, an encoded control character or DEL, or `;`, when every matching allow-list rule has a path prefix. Rules without a prefix are unaffected. The matcher is shared by `checkScan`, `checkNavigation`, `checkRescan` and `allowsRequest`.

### Consequences

- **Behavior change for every subresource:** the response is fetched by the Node process and handed to the browser. Bodies are buffered in memory. Relative URLs inside a redirected resource resolve against the address asked for. Redirects from `http` to `https` are refused, so a page that depends on one loses that asset (fails closed and may show as a layout difference).
- **DNS rebinding now applies to the scanner's own process** as well as the browser (the name is resolved by the check and again by the fetch). Still not closed. R-01 (navigation hosts are not checked for private resolved addresses) is still open.
- The path rule is deliberately conservative: a legitimate path with `;` or an encoded dot under a prefix rule is refused, and the owner would have to use a rule without a prefix.
- Tests: `test/adapters/browser-isolation.test.ts` (redirect chains on navigations, iframes and subresources, in real Chromium; the red run showed the chain bypass and the same-origin escape), `test/policy.scan.test.ts`, `test/network-policy.test.ts`, `test/guard.test.ts`, `test/static-server.test.ts`.

## ADR-0020: A subresource redirect may not change origin

**Status:** accepted, 2026-12-18. A post-implementation security decision, not part of the original architecture: it arose from an automated security review of the WIP checkpoint commit `da6bcd3` on 2026-12-18 and changes code written under ADR-0019. The original design is ADR-0006 (redirects checked by hand); the first remediation is ADR-0019 (the scanner follows every hop itself); this ADR closes a gap that ADR-0019 left in the subresource branch.

### Context

Under ADR-0019 the scanner follows a subresource's redirects itself and then fulfills the browser's request with the final response. The fulfilled response keeps the URL the browser first asked for. For iframes, ADR-0019 already refused a redirect that changes the frame's origin. For subresources, each hop was judged only by `decideSubresource`, which allows any origin the run may load. So a page script could request a URL on its own origin that redirects to another origin the run may load, and read that origin's response as if it were its own, past the browser's same-origin and CORS rules. The response is fetched from the machine running the scanner, so what this exposes depends on what that machine can reach on origins the run may load. Cross-origin images and stylesheets served this way would also be readable through canvas and CSSOM.

Observed in real Chromium with the opt-in browser test (2026-12-18): before the change, the page's script read the second origin's JSON through its own `/api` address and sent it back to its own server. After the change, the request failed and the second origin was not contacted for the data.

### Decision

In the subresource branch of the scanner's route handler, a redirect target is requested only if it has the same origin as the URL first requested **and** `decideSubresource` allows it. Otherwise the request is aborted before the target is fetched. This mirrors the iframe rule from ADR-0019. Top-level navigations are unchanged: they are re-navigated hop by hop, so the page's URL and origin stay truthful.

### Consequences

- **Behavior change:** a legitimate cross-origin asset redirect (a CDN or image-host hop, for example) now fails closed. The asset does not load, which may show as a layout difference.
- **Limitations:**
  - Only the script-request route (XHR) is tested. Images, stylesheets and fonts take the same code path but have no test of their own.
  - A cross-origin request with no redirect is still fulfilled under its own URL and relies on the browser's CORS rules; that was not tested here.
  - Unchanged and still open: R-01 (navigation hosts are not checked for private resolved addresses), DNS rebinding, and unrestricted public egress (CONTRACT.md section 3.1).
- Tests: `test/adapters/browser-isolation.test.ts` ("does not serve another origin under the page’s own address"), opt-in with `A11YPROOF_ADAPTER_BROWSER=1`.

## ADR-0021: A violation the model declines spends an attempt

**Status:** accepted, 2026-12-20. A post-implementation fix, not part of the original architecture. It came from the first real-model PF-04 run (`run_4807edbdbc8c`, `claude-opus-5-5`, 2026-12-20), which was run before this change. It changes the act step of the loop in CONTRACT.md section 1; the attempt cap itself is unchanged.

### Context

In `run_4807edbdbc8c` the model, in each of the six steps, chose the same image-alt violation, read `pf04.html` and called `declare_done`. Its message said that the markup gives no basis for the alt text and that a person should write it. The prompt (`src/prompt.ts`) asks for exactly that when the image's meaning cannot be told from the markup. The ledger recorded `violation_selected` with `attempt: 1` six times, each followed by `agent_claim_ignored`, then `run_stopped` with `budget_exhausted / steps`. The run made 18 model calls, cost 0.2031 USD (203,120 micro-USD in the ledger) and made no edit. No diff reached the gate.

Root cause: at the act step, a `declare_done` was recorded as `agent_claim_ignored` and the step ended, but the attempt count for the chosen violation was not increased. Only a patch that failed to apply, a failed re-scan, or a failed verification increased it. So `maxAttemptsPerViolation` (2 in that run's config) never applied, the violation was never abandoned, and it was offered again in every step until the step budget ran out.

### Decision

At the act step, a `declare_done` for the chosen violation still writes `agent_claim_ignored` and still ends the step, and it now also counts one attempt for that violation (`countFailedAttempt(chosen.key, [])` in `src/loop.ts`). That is the same counter and the same cap (`verification.maxAttemptsPerViolation`) that a failed fix uses. At the cap the existing `violation_abandoned` entry is written and the violation leaves `eligible` for the rest of the run. When nothing eligible is left the run stops with the existing `refusal / nothing_eligible`.

- **The model is not told that a patch failed.** The attempt is counted with no `AttemptFailure`. `previousFailures` reaches the model on its next try, and `EDIT_NOT_APPLICABLE` there would tell it that a patch it never wrote did not apply. A false message there could push it to write a patch it had declined to write on purpose.
- **An unresolved violation stays unresolved.** A decline does not write `fix_applied` or `fix_verified` and does not add the key to the fixed list. The violation stays in the observation, counts in `remainingViolationCount` if another fix reaches the gate, and keeps the run from stopping clean. Only a re-scan can say a violation is gone (CONTRACT.md rule 2).
- **Abandoning is not a human refusal.** No `human_decision` is written, so `findRefusal` does not see it and a later run may offer the violation again. A refusal is something a person signs at the gate (CONTRACT.md section 4.1). Abandoning is the loop's own per-run decision to stop spending steps on a violation.
- **The ledger says why.** The order `violation_selected (attempt n)`, `agent_claim_ignored (message)`, ..., `violation_abandoned (attempts n)` shows that the attempts were declines, and the model's reason is in each message. No ledger field was added. The schema is strict, and the ledger is also the memory across runs.
- A `declare_done` at the decide step names no violation, so it charges no attempt. It still spends the step, and the step cap bounds it (PF-08, unchanged).

### Alternatives considered

- **Abandon on the first decline.** Rejected for now because it would treat a decline differently from every other failed attempt and bypass the configured cap. With the cap at 2, a declined violation can be offered twice. Setting the cap to 1 gives first-decline behaviour without a code change.
- **A new global retry limit, or a cap on `declare_done` per run.** Rejected. The step and dollar caps already bound the run. The problem was one violation being offered without limit, and the per-violation cap is the existing control for that.
- **Record the decline as a refusal.** Rejected. It would invent a human decision that never happened and would block the violation in every later run.
- **A new failure code (for example `AGENT_DECLINED`) or a new ledger field.** Rejected as unnecessary. The order of the existing entries already records the reason, and adding one would change the strict schema and the agent's input type.
- **Change the prompt so the model does not decline.** Rejected. Declining when the alt text cannot be known is the behaviour the project wants (PF-01, made-up alt text).

### Consequences

- A model that keeps declining one violation now uses at most `maxAttemptsPerViolation` steps on it, then the loop moves to other violations or stops with `nothing_eligible`.
- Declines and failed fixes share one counter, so switching between them does not reset it.
- `src/adapters/claude-agent.ts` turns a reply without an `edit` call (prose, a refusal, or reading files without editing) into `declare_done`. All of these now spend an attempt, so two such replies abandon the violation for the rest of the run.
- The stop for a run that abandoned everything is `refusal / nothing_eligible`. The `refusal` kind means the run refuses to go on. Only the cause `human_refused` means a person refused something. The CLI's summary line prints only the kind (`stopped (refusal)`), which can read as a human refusal. The ledger's `run_stopped` entry has the cause.
- **Update (2026-12-20, after ADR-0022):** the summary line now says why the run stopped in words, and keeps the kind and cause in brackets (`src/cli/finish.ts`). For `nothing_eligible` it says no violation is left to try and that no person refused anything in the run; only `human_refused` speaks of a person. Tests: `test/cli-finish.test.ts`. No real run has printed the new line.
- **Not shown by any real run.** `run_4807edbdbc8c` ran the code before this change. No real-model run has been made since. The change is covered by fixture tests only.
- **Update (2026-12-20, later):** the line above was true when written. Later real-model runs used this change: `run_00707753f5c2` counted its two selections as attempts 1 and 2, and in `run_d9d4a5203e48` the model declined both attempts and the run stopped as `refusal / nothing_eligible` ([07-evidence.md](07-evidence.md)). The post-fix run `run_da85439dbfcc` did not exercise it: the model edited at its first attempt.
- Tests (`test/loop.test.ts`, the "model said it is done" group): repeated declines are abandoned at the cap and the run stops `nothing_eligible` with no edit, gate request or human decision; a declined violation is set aside while another one is fixed and reaches the gate with one violation remaining; a decline plus a failed edit reach the cap together; a decide-step claim abandons nothing.

## ADR-0022: The review page sends its origin with the decision form, and a decision POST must carry the gate's origin

**Status:** accepted, 2026-12-20. A post-implementation security fix, not part of the original architecture. It was found in the real-model PF-04 run after ADR-0021 (`run_00707753f5c2`), and it amends the "local web hygiene" rule of ADR-0009. That run used the gate **before** this fix. No run with a real model has used the fixed gate.

### Context

In `run_00707753f5c2` a proposal reached the gate for the first time with a real person at the browser. I opened the review page in Chrome and clicked Refuse. The gate answered "The request did not come from the gate page." Nothing was signed, no `human_decision` was written, and the gate timed out after 600 s (`gate_timeout`, never an approval). No pull request was opened, and `main` did not change.

Root cause, confirmed in the code and in Chromium:
- Every gate response carried `Referrer-Policy: no-referrer`, the review page included.
- Under that policy the Fetch standard serialises the request's origin as `null` for a POST, so Chromium sent `Origin: null` with the decision form. A throwaway experiment against a separate local server showed `null` under `no-referrer`, and the real origin under `same-origin` or with no policy.
- The decision handler accepted only `http://127.0.0.1:<port>` or `http://localhost:<port>`, so it refused every decision made in a real browser: approve, refuse and defer alike. It failed closed: nothing could be approved.

Why the tests missed it: every test of the decision path built its request by hand. The unit tests call the pure handler, and the end-to-end test (`test/adapters/gate-e2e.test.ts`) uses `fetch` from Node. Both set the `Origin` header to the gate's address themselves, so no test ever saw the header a browser actually sends.

A second gap found while checking the code: the handler accepted a POST with **no** `Origin` header (`origin !== undefined && …`). ADR-0009 says a POST's Origin must be the gate. Browsers send Origin on every POST, so only a non-browser client could omit it. Such a client still needed the UI cookie and the CSRF token, but the documented rule was not enforced.

### Decision

- The review page (`GET /p/<proposal>`), the only page with a decision form, is sent with `Referrer-Policy: same-origin`. A same-origin form submission then carries the gate's own origin, and no referrer at all is sent to any other origin. Every other response keeps `no-referrer`, including the sign-in response whose URL holds the UI token.
- A decision POST is accepted only if its `Origin` header is present and exactly `http://127.0.0.1:<port>` or `http://localhost:<port>`. A missing, `null`, foreign or otherwise unexpected Origin (another port, `https`, a trailing slash) is refused with 403 before the CSRF check. There are no wildcards.
- Nothing else changes:
  - the Host check, the `HttpOnly; SameSite=Strict` cookie and the per-proposal CSRF token;
  - the signature, the nonce and the expiry;
  - the rule that the gate signs only a diff it displayed, the person must send back the displayed hash, and a proposal gets one decision;
  - the loop's verification of the signed decision against the branch diff;
  - the evidence requirement for approve.

### Consequences

- A person can approve, refuse or defer from a real browser.
- Same-origin requests from the review page (its screenshots, its form) now carry a `Referer` with the review page's path. Only the gate receives them, and the path holds no secret. Requests to any other origin still carry no referrer.
- A client that sends no Origin header (for example `curl` with the cookie and the CSRF token) can no longer decide. That is the documented ADR-0009 rule, now enforced.
- **Tests that use a real browser** (`test/adapters/gate-browser.test.ts`, opt-in with `A11YPROOF_ADAPTER_BROWSER=1`). Chromium signs in with the printed link, opens the review page from the home page and clicks the buttons. No Origin header or cookie is set by hand. The full run uses the real gate server, the real `RemoteHumanGate` and the real pull-request opener, on fakes and an in-memory GitHub. The cases:
  - the page shows the exact diff and its hash;
  - Refuse is signed, verifies with the public key, is recorded as `human_decision`, and nothing is pushed or opened; a later Approve on that proposal gets `ALREADY_DECIDED`;
  - Defer is recorded and is not an approval;
  - Approve passes every existing check and opens a pull request only on the in-memory fake, from the run's working branch;
  - without signing in, or with a wrong link, nothing can be seen or decided;
  - a form on another origin of the same machine, with the cookie and a valid CSRF token, is refused, and so is the same form from a `no-referrer` page (`Origin: null`);
  - a decision cannot be moved to another proposal (403, wrong CSRF token) or another diff hash (400, `HASH_NOT_CONFIRMED`).
- **Seen failing before the fix:** the Refuse, Defer and Approve tests and the hash-swap test (403, or no decision ever arriving). This was observed in the session that made the fix; that output was not saved, and the test file has changed since (a corrected assertion, and DOM-free page scripts for the type check).
- **Which test covers which binding:** in the browser, moving a form to another proposal is refused by that proposal's CSRF token, and a changed hash by `HASH_NOT_CONFIRMED` before anything is signed. That a *signed* approval is bound to its exact diff hash is covered by the `verifyApproval` tests in `test/approval.test.ts` ("change one line and it no longer counts"), not by the browser tests.
- **Unit tests** (`test/gate.http.test.ts`): a missing Origin, `null`, another port, `https` and a trailing slash are refused even with a valid CSRF token. The CSRF cases now send the gate's own Origin, so they test the CSRF check and not the Origin check. Only the review page sends `same-origin`.
- A missing Origin cannot be produced by a browser, so that case is tested at the handler level only.
- **Not covered:** browsers other than Chromium (the behaviour comes from the Fetch standard, but only Chromium was run); a person deciding through an SSH tunnel or another host name. The separate CLI shutdown issue seen in the same run (the agent process does not exit because the browser is not closed) is not part of this change.
- **Update (2026-12-20, after this ADR):** that shutdown issue was fixed separately. The entry point runs `executeRun` inside `runThenClose` (`src/cli/finish.ts`), which closes the shared browser when the run returns or throws, and reports a failure to close without hiding the run's result or error. Tests: `test/cli-finish.test.ts` (close runs on both paths; a close failure hides nothing; the entry point calls `executeRun` only this way, a check of the source text) and the opt-in `test/adapters/cli-exit.test.ts` (a child process holding the shared Chromium stays alive without the close and exits with status 0 with it). No real `--run` has been made since the fix.
- **Update (2026-12-20, later):** the fixed gate has since received three real-model proposals, each with a signed decision by me: a refusal (`run_b916442092dd`) and an approval (`run_ece612c152a2`) in the human-gate experiments of [07-evidence.md](07-evidence.md#the-human-gate-experiments-2026-12-20-one-refusal-one-approval), and a later planned refusal (`run_da85439dbfcc`) after R3 and A-1 to A-4 ([07-evidence.md](07-evidence.md#the-post-fix-real-model-run-2026-12-20-after-r3-and-a-1-to-a-4)). The status line above was true when this ADR was written. A real deferral has still not been made.
