# Job-Search Agent — INFO7375 Final Project

A bounded job-search agent that builds on eng_job_5 (JS5). It evaluates 47 bundled public job postings (Databricks, Stripe, Spotify) for a **fictional** candidate. A gate decides propose, skip, defer or escalate for each posting and builds at most one proposal of up to 10 postings. The only action the agent can take is appending approved postings to a local shortlist file, `output/approved_shortlist.json`. It never applies for jobs, sends messages or logs in. The final project changes one thing from JS5, by the author's decision D6 (see `AUTHOR_GATE_CONTRACT.md`): Rule 16 no longer refuses every production approval. A production approval now authorizes the action only if it carries an SSH signature from the author's key, checked against `allowed-signers.txt`.

## How this differs from the October pitch

The October pitch described the concept. This implementation adds a production-grade human approval gate with SSH signature verification, a real agentic loop with enforced permission policy, versioned state, and complete Chapter 15 documentation.

## Demo recording

- File name: Final_Project_Demo_Edited.mp4
- Link: https://drive.google.com/file/d/1uaE5qyRkOAwJTOxVnC1m7P20X30KBp4q/view?usp=sharing
- SHA-256: f4195910f12c27c7ac4af2f372deb615e7f76fd33dfe3610ab8aab70674e3244

This is an edit of my original narrated screen recording: pauses removed, terminal output zoomed and outlined, explanatory slides added, captions added. The narration is my own voice, unchanged in wording and order. The recording is kept out of GitHub. The script is [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md).

## Stranger run

Two stranger runs completed. Dec 19: Gnanasudharsana Ashokumar — loop worked, pytest unavailable (pip not in PATH). Dec 20: Rithika Sankar Rajeswari — 191 tests passed on Python 3.15.3 (Homebrew), loop finished correctly. pip install required a venv on Homebrew Python. README cd command pointed to wrong folder name. See STRANGER-RUN.md.

## Language and toolchain

- **Language:** Python 3.13 (tested with 3.13.9), standard library only.
- **Toolchain:** `pytest` (tested with 8.4.2), and `ssh-keygen` (OpenSSH, built into macOS at `/usr/bin/ssh-keygen`).

If pytest is not found, run: python3 -m pip install pytest certifi

```bash
python3 -m pip install pytest certifi
```

### Setup in a virtual environment (works on Homebrew Python)

On Homebrew Python, `python3 -m pip install` is refused (PEP 668, "externally managed environment"). These steps worked in the second stranger run (2026-12-20, Python 3.15.3, fresh unzip: 191 passed, loop finished). The ZIP unzips to `Sathiyamurthy_Sreevarshan_INFO7375_FinalProject/`.

```bash
cd Sathiyamurthy_Sreevarshan_INFO7375_FinalProject
```

```bash
python3 -m venv ~/sr-test-venv
```

```bash
source ~/sr-test-venv/bin/activate
```

```bash
python -m pip install pytest certifi
```

```bash
pytest
```

```bash
python3 -m agent.loop
```

## Commands

Run every command from the repository root.

Run the tests:

```bash
pytest
```

Run the agent loop. The default is offline: liveness comes from the bundled file and no HTTP request is sent.

```bash
python3 -m agent.loop
```

The real run's liveness check can also send up to 47 read-only GET requests, to `boards-api.greenhouse.io` and `api.lever.co` only. Use this only on the author's explicit yes:

```bash
python3 -m agent.loop --live
```

Approve, refuse, defer or escalate a proposal. The author runs this in their own terminal:

```bash
python3 -m agent.approve output/loop/<loop id>/real/proposal.json
```

Run the supervised step on its own (the loop already does this):

```bash
python3 -m agent.supervised_run --proposal output/loop/<loop id>/real/proposal.json
```

Re-run the held-out evaluation. It refuses to run if any held-out case differs from `eval/held_out/FROZEN.sha256`:

```bash
python3 -m agent.eval_events eval/held_out
```

To stop the loop, create a file named `STOP` in the repository root. The loop checks for it before every iteration.

## How approval works

1. **The loop runs at most 3 iterations.**
   - **`real`:** production mode, real UTC clock. Liveness → gate → proposal, if anything is proposed → supervised run.
   - **`eval_seeded`:** test mode, at a seeded clock, with a TEST approval record. It is expected to write a TEST shortlist.
   - **`eval_changed`:** the same as `eval_seeded`, but one posting's title is changed after approval. It is expected to be refused by Rule 1.
2. **Budgets and permissions.** The whole loop gets 100 HTTP requests and 120 seconds. These limits are enforced in code: the loop writes files only under `output/`, sends GET requests only (no POST, PUT or DELETE), uses no login headers or credentials, and follows no redirects.
3. **Stop conditions.** The loop stops when a `STOP` file exists, when the budget is used up, when the queue is empty, when a tool raises an error, or when it reaches the iteration limit. The exit status is `finished`, `incomplete`, `budget_exhausted` or `error`. It is saved in `output/loop_state.json`, and every observation, decision and result is appended to `output/loop_trace.jsonl`.
4. **Approving.** `agent.approve` shows every posting and flag, then asks the author to type their name, the first 12 characters of the fingerprint, the decision, and each flag. It writes the record to `approvals/<fingerprint>.json`. It then signs the record with `ssh-keygen -Y sign -f ~/.ssh/final_project_approval -n final-project-approval`. The signed bytes are `final-project-approval-record-v1\n` followed by the record as sorted, compact JSON, without `ssh_signature`. The command stores the signature in `ssh_signature`, rewrites the file, and prints the key fingerprint.
5. **Verifying.** Rule 16 runs `ssh-keygen -Y verify -f allowed-signers.txt -I author -n final-project-approval` over the same bytes. Rules 0–15 still apply unchanged. If the signature is missing, invalid, made by another key, or the record was edited after signing, Rule 16 fails with `AUTHENTICITY_REFUSAL`.

**Keys.** `allowed-signers.txt` contains the author's public key and was committed by the author. **Claude must not edit this file.** No settings rule is relied on to enforce that. The security comes from the SSH signature itself: a record verifies only if it was signed by the private key matching a public key the author listed. Any change to this file shows up in `git diff` and in the author's review. `agent.approve` needs the author's private key, `~/.ssh/final_project_approval`, and asks for **its passphrase** in the terminal. It removes `SSH_AUTH_SOCK` from the environment so that ssh-agent cannot sign in place of the key file. A signature proves that the author's key and passphrase were used. It does not prove who was typing.

## Known Issues

**TLS certificate failure on the first live run (2026-12-18).**
- **What happened:** all 47 GETs failed with `URLError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate`. Every posting came back `error`, and the gate escalated six of them as `liveness_error` instead of judging them.
- **Likely cause:** a Python install with no usable CA bundle. The python.org build at `/usr/local/bin/python3` has none until its *Install Certificates* step is run.
- **Fix (Phase 6):** `agent/loop.py` builds its TLS context from `certifi`'s CA bundle when certifi is installed. Verification stays on and is never turned off. Each live run records the interpreter, its version and the CA source in `liveness_results.json`. The rerun on 2026-12-19 with `/opt/anaconda3/bin/python3` and certifi had 0 errors: 14 live, 33 gone.
- **If you see this error:** run the loop with the documented interpreter (Python 3.13, Anaconda here), or install certifi for the Python you use:

```bash
python3 -m pip install certifi
```

For a python.org install, you can instead run its bundled `Install Certificates.command`. The original failure is kept in `packet/evidence.md`.

**No real proposal to approve.** On 2026-12-19 every posting that passes the content checks was gone (404), so the live gate proposed nothing. The real signing path was shown on a production-mode signing-test proposal with labelled synthetic liveness (`output/signing_test/`, record `approvals/da1e60ea….json`).

## What ran, and what did not (as of 2026-12-19, Phase 7)

**Ran:**

- `pytest`: **191 passed**. Every `ssh-keygen` call in the tests is replaced by a fake (`tests/fake_ssh.py`), and every HTTP call by a fake `get`.
- `python3 -m agent.loop` (offline) at 2026-12-17T17:41:19Z: `finished`, 0 HTTP requests.
  - `real`: the Nov-30 evidence is stale, so nothing was proposed and the supervised run recorded `defer`.
  - `eval_seeded`: `approve`, as expected.
  - `eval_changed`: `refused_by_gate` (Rule 1), as expected.
- Controlled failure (commit `1ca2785`, `output/controlled_failure_demo.txt`): unsigned and forged production records were refused by Rule 16 alone. `controlled_failure_check.py` agreed independently.
- Held-out evaluation, `python3 -m agent.eval_events eval/held_out`: **10/10** on the frozen set (`eval/held_out/results_report.md`). The labels were written by Claude after reading `gate.py`, so this shows agreement with the spec as Claude read it, not independent generalization.
- `python3 -m agent.loop --live`: on 2026-12-18 (the author), all 47 requests failed TLS verification (see Known Issues). On 2026-12-19, after the fix, two runs (Claude at 17:18Z on the author's instruction, then the author at 17:24Z) gave identical results: 47 requests, 14 live, 33 gone; 46 skipped, 1 escalated, 0 proposed.
- `python3 -m agent.approve`, run by the author with their key, twice: on 2026-12-18 (record `da1e60ea…`; the proposal expired before the supervised run) and on 2026-12-19 (record `c45061b4…`). Both passed `controlled_failure_check.py`, including a real `ssh-keygen -Y verify`.
- `python3 -m agent.supervised_run --proposal output/signing_test/proposal.json`, by the author on 2026-12-19, in production at the real clock: rules 0–16 passed, effective `approve`, and `stripe:8224915` and `stripe:8243617` were written to `output/approved_shortlist.json`. **The signing-test proposal uses SYNTHETIC liveness** (Nov-30 statuses re-dated), so this shortlist is test output.

**Not run:**

- A refusal after changing the proposal post-signing, using the real key (shown only with the fake signer, and in test mode).
- An approval of a proposal built from real, fresh evidence. None exists: the live gate proposed nothing.

The packet (`packet/`) has the full account. The author's audit judgments are in `packet/audit-note.md`, the author's transfer reflection is in `packet/transfer-reflection.md`, and the signed decision (NARROW) is in `SIGN_OFF.md`.
