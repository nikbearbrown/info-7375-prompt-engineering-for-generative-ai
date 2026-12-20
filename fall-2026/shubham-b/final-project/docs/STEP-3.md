# STEP 3: the human gate and the GitHub App

Build step 3 of [PROJECT-BRIEF.md](PROJECT-BRIEF.md). Steps 1 and 2 wrote the contract and the loop; step 3 replaces the two fakes that were left at the ports: `HumanGate` (shows a person the exact diff and returns a signed decision) and `PrOpenerTool` (pushes the working branch and opens a pull request).

**What this step is not:** the evaluation (step 4) and the pilot on real repositories (step 5). **Nothing in this step has been run against a real site, a real repository, the GitHub API or the model API**, no GitHub App exists yet, no real key was made in the repository, and nothing has been measured. The film's numbers are targets, not results.

Decisions: [ADR-0009 to ADR-0012](DECISIONS.md). Contract changes (additions only): [CONTRACT.md](CONTRACT.md) sections 2.4, 2.5, 6.4 and 10.

## What is in the code

| Part | Files |
|---|---|
| Gate logic (no network, no files) | `src/gate/keys.ts`, `service.ts` (signs only a displayed diff), `render.ts` (the review page), `http.ts` (a pure request handler), `package-schema.ts` |
| Gate adapters | `src/adapters/gate-server.ts` (binds the handler to 127.0.0.1), `key-files.ts` (key directory), `secure-file.ts` (owner-only, outside git), `remote-gate.ts` (the agent's side of the gate) |
| PR opener | `src/github/opener.ts`, `src/github/ports.ts`; adapters `src/adapters/github-app.ts` (App JWT, installation token, four allow-listed API calls) and `src/adapters/git-publisher.ts` (re-derives the diff, pushes one commit to one branch) |
| PR text check | `src/pr-text.ts` gained `isCanonicalPrText` |
| Run wiring | `src/run.ts` (`reserveRunId`, `checkRunConfig`, `executeRun`), `src/adapters/compose.ts`, entry points `src/cli/a11yproof.ts` and `src/cli/gate.ts` |

## Run the tests

```bash
npm install
npm run typecheck
npm run test:step1        # type check + the whole default suite, none skipped
npm run test:adapters     # opt-in: real git into a local bare repo, key files, the gate over a loopback socket
```

No test needs a network, a key from outside, or a token. Test keys are generated when the test runs. There are no real-GitHub tests; if one is ever added it must sit behind an environment variable and stay out of the default run.

## Run the gate locally

The gate is run by the person who approves, in a terminal the agent does not share (see "Keep the two processes apart" below).

```bash
# 1. Make a signing key. The private key goes to a file in the directory you name
#    (owner-only, must be outside any git repository). Only the public key is printed.
npm run gate -- keygen --dir ~/.config/a11yproof/gate

# 2. Put the printed public key in your run config under gate.trustedKeys.

# 3. Start the gate. It listens on 127.0.0.1 only.
npm run gate -- serve --dir ~/.config/a11yproof/gate --key gk_<id> --approver <your handle> \
  --artifacts .a11yproof/artifacts
```

`serve` prints two things: a link for your browser (it signs you in once) and a submit token for the agent. Export the token as `A11YPROOF_GATE_SUBMIT_TOKEN` in the agent's environment (or set it yourself before starting the gate and the gate will use it). Open the link, then wait for the agent to send a proposal. The review page shows the hash it will sign, the exact diff, what was fixed and what remains, the screenshots, and what was not verified. Approve is switched off if the screenshots are missing or do not match their hashes.

Other gate commands: `gate keys --dir <dir>` lists keys, `gate revoke --dir <dir> --key <id>` stops this gate signing with a key.

### Rotating and revoking a key

Rotation: `gate keygen` again, add the new public key next to the old one in `gate.trustedKeys`, restart the gate with `--key <new>`, and after at most 60 minutes (the longest an approval can live) remove the old one. Revocation: remove the key from `gate.trustedKeys` (this is what makes `verifyApproval` refuse it) and run `gate revoke`. Details and limits: ADR-0010.

## Check a run config (this is safe: it runs nothing)

```bash
npm run a11yproof -- --config run.json
```

Prints the plan (repository, allow-list, targets, budget, trusted keys, which environment variables are set) and exits. It refuses to start if the config lacks the repository, an explicit allow-list, or either budget cap (steps and dollars), if a target is outside the allow-list, or if a trusted key's id does not match its public key. `--run` is the only thing that starts a real run, and it is not something this step did.

A config has this shape (all of these parts are required; there are no defaults for the allow-list or the caps):

```json
{
  "repo": { "owner": "<owner>", "name": "<repo>" },
  "baseBranch": "main",
  "targets": [{ "url": "https://<site>/", "viewports": [{ "name": "desktop", "width": 1280, "height": 800 }] }],
  "wcagTags": ["wcag2a", "wcag2aa"],
  "allowList": [{ "origin": "https://<site>" }],
  "sandbox": { "branchPrefix": "a11yproof/", "protectedBranches": ["main", "master", "develop", "HEAD"],
               "allowedExtensions": [".html", ".css"], "deniedPathPrefixes": [], "maxFilesPerFix": 3, "maxChangedLinesPerFix": 40 },
  "budget": { "maxSteps": <n>, "maxUsdMicros": <micro-USD>, "reserveUsdMicrosPerModelCall": <micro-USD> },
  "verification": { "maxLayoutDiffRatio": <0..1, calibrated on the dev set in step 4>, "maxAttemptsPerViolation": 2 },
  "gate": { "timeoutMs": 600000, "trustedKeys": [ <the public key JSON that gate keygen printed> ] }
}
```

## Creating the GitHub App (a person has to do this)

I could not and did not create it. These are the steps for the repo owner. GitHub's screens are renamed now and then, so check them against GitHub's current documentation for "registering a GitHub App" and "installing a GitHub App". The first time, do all of this against a **throwaway repository**, not a project repository.

1. GitHub, then your account's Settings, Developer settings, GitHub Apps, **New GitHub App**.
2. Name it (for example `a11yproof-<yourname>`). Homepage URL: any page you control, such as this repository's URL.
3. **Webhook: turn "Active" off.** The agent does not receive events. No callback URL. Do not request user authorization during installation.
4. **Repository permissions** (set exactly these, everything else stays "No access"):
   - **Contents: Read and write**
   - **Pull requests: Read and write**
   - **Metadata: Read-only** (GitHub adds this itself)
5. **Account permissions and organization permissions: none.** Do not give Administration, Workflows, Actions, Checks, Issues, Secrets or anything else.
6. **Subscribe to events:** none.
7. "Where can this GitHub App be installed?": **Only on this account.**
8. Create the App. Note the **App ID** (a number at the top of the App's settings page).
9. On the same page, **Generate a private key.** A `.pem` file downloads. Move it out of any repository and make it owner-only:
   ```bash
   mkdir -p ~/.config/a11yproof && mv ~/Downloads/<app>.*.private-key.pem ~/.config/a11yproof/github-app.pem
   chmod 600 ~/.config/a11yproof/github-app.pem
   ```
10. **Install the App** (left menu, Install App) on your account, choose **Only select repositories**, and select the one repository. After installing, the address bar shows `https://github.com/settings/installations/<number>`. That number is the **installation ID**.
11. **Protect the base branch of that repository** (this is a required safeguard, ADR-0011): add a branch ruleset (or branch protection rule) for `main` that requires a pull request and at least one approving review before merging, blocks force pushes and deletion, and has **no bypass for the App** (leave the bypass list empty or limited to people). Then, on the throwaway repository, check once by hand that a direct push to `main` as the App is refused.

### Which secret goes where

| Secret | Where it lives | Who can see it |
|---|---|---|
| Gate private key (`gk_<id>.key.pem`) | The gate's key directory, mode 0600, outside any git repository | The gate process only |
| Gate public key | The run config (`gate.trustedKeys`) | Anyone. It is public |
| Gate submit token | Environment variable `A11YPROOF_GATE_SUBMIT_TOKEN`, in the gate and the agent | Gate and agent. It lets the agent send a proposal, not decide |
| Gate link token | Printed once in the gate terminal | You |
| GitHub App private key (`.pem`) | `~/.config/a11yproof/github-app.pem`, mode 0600, outside any git repository. Path in `A11YPROOF_GITHUB_APP_KEY_FILE` | The agent process |
| App ID, installation ID | `A11YPROOF_GITHUB_APP_ID`, `A11YPROOF_GITHUB_INSTALLATION_ID` | The agent process |
| Anthropic API key | `ANTHROPIC_API_KEY` in the agent's environment | The agent process |
| Installation token | Made per PR, held in memory, revoked after the push and the PR call | Nobody; never stored or logged |

None of these belong in the repository, in a config file that is committed, in the ledger or in a log. `.gitignore` excludes `*.pem` and `.a11yproof/`; the key tools also refuse a file inside a git work tree.

### Keep the two processes apart

"The agent holds public keys only" is true of the code. If the gate and the agent run as the same user on the same machine, the agent *process* could still read the gate's key file. For anything beyond local development run the gate as a different operating-system user, in a container, or on another machine, and give the agent no read access to the gate's key directory.

## The base-branch check (added after step 3, ADR-0016)

Before the opener pushes anything, it reads the tip of the base branch on the remote with `git ls-remote` (read-only, the same token header as the push, no GitHub API call) and compares it with the commit the sandbox was cut from. If they differ it stops with the tool error `BASE_MOVED`: nothing is pushed, no pull request is opened, and the approval is not used up. The fix was proved against the old base, so it may conflict or be out of date. The loop records `tool_failed` and the gate outcome is `open_failed`. What to do: run again on the current base and approve the new diff. A base branch that cannot be read is a `PUSH_FAILED`, also before any push.

Limits: the base can still move in the short time between this check and the creation of the pull request, and on a busy repository any push to the base cancels an approved run. The branch protection described above is still the backstop. This was tested with fakes and with a real local git repository standing in for the remote; it has not been tried against GitHub.

## Releasing a violation after its pull request was opened (added after step 3, ADR-0015)

A violation that is in a pull request this ledger opened is not proposed again. Merging or closing the pull request does not lift that, because the ledger cannot see either. A person lifts it:

```bash
npx tsx src/cli/release.ts --ledger .a11yproof/ledger.jsonl --repo owner/name \
  --proposal <proposal id from the pr_opened ledger entry> --by "Your Name" --reason "why it is safe to propose again"
```

It appends one `proposal_released` entry naming the proposal, the violation keys that proposal fixed, who and why. It refuses a proposal that was not opened, one in another repository and one already released. **The entry is not signed.** Anyone who can append to the ledger file can write one, which is the same trust as the ledger itself. No tool the model can reach calls it.

## What is intentionally not done

- **No GitHub App was created, no real key exists, and nothing was run** against a site, a repository, the GitHub API or the model API. The opener's GitHub calls and git push are tested against fakes and a local bare repository only.
- **No auto-merge, no merge method, no overlay, no personal data, no claim of legal compliance.** The code has no merge call and its GitHub client refuses any path that is not on a four-entry allow-list. The App's permissions (contents and pull requests write) could technically merge a pull request into an *unprotected* base branch, which is why step 11 above (base-branch protection with a required review and no bypass for the App) is required, not optional.
- **No hosted gate, no accounts, no multi-approver rules.** One person, one machine (ADR-0009). Pending proposals live in memory.
- **No fork-based pull requests.** The App must be installed on the repository being fixed (a step 5 question).
- **No signed commits.** Commits show as unverified on GitHub.
- **No hardware key and no key server.** Rotation and revocation are config edits (ADR-0010).
- **The evaluation and the pilot** (steps 4 and 5). `maxLayoutDiffRatio` has still not been chosen or measured. The controlled failure has not been run against a real model.

## Left for step 4 (the evaluation)

- Build the development and held-out pages with the planted failures, and calibrate `maxLayoutDiffRatio` on the development set only.
- Run the controlled failure (PF-04) against a real model on a real poisoned page.
- Decide how the gate is driven during an evaluation run (a person, or a scripted approver that is clearly marked as not a human decision), so evaluation numbers never count a scripted approval as a human one.
- Report measured results as measured, whatever they are.
