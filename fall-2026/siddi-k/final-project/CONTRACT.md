# The contract and its tests (written before implementation)

Siddi's words are in [DECISIONS.md](DECISIONS.md) (D3–D6, 2026-12-17 18:32 ET).
Claude turned them into 54 tests in four files and committed them **before**
any implementation. The run saved at that point shows the 37 JS5 baseline tests
passing and all four contract files failing to import, because `js5/signing.py`
and `js5/reconsider.py` did not exist yet:
[evidence/contract-tests/2026-12-17-before-implementation.txt](evidence/contract-tests/2026-12-17-before-implementation.txt).

Every posting, key and hash in these tests is synthetic. Signatures are real
OpenSSH signatures made with throwaway keys in a temporary folder.

## D4 · signed approval: `tests/test_contract_d4_signed_approval.py` (20 tests)

| Siddi's words | What the tests require |
|---|---|
| "a digital signature with a passphrase-protected private key that only I control" | A valid signature by the key in `config/allowed_signers` counts. An unsigned record, a typed name (JS5 `decide --by`), a different key, or an approver name that doesn't match the key's principal never counts. Signing refuses a key without a passphrase. The signing function takes no passphrase argument: ssh-keygen asks for it in Siddi's own terminal. `ssh-keygen` must be installed. |
| "tied to the exact proposal, run ID, decision, and timestamp" | Changing the decision, the run ID, the signed time, or the note breaks the signature. An approval for one proposal doesn't count for a rebuilt copy of it. A signed refusal never releases anything. |
| "Any changes or expiration should invalidate it" | A change to any shortlisted field (title, location, liveness, either verdict, check time) or to the posting's text invalidates it. It expires 24 hours after signing. A signing time in the future never counts. A signed revoke cancels it, and so does an unsigned one. |

## D3 · deferred postings: `tests/test_contract_d3_deferred.py` (11 tests)

| Siddi's words | What the tests require |
|---|---|
| "reconsidered in a fresh run when new evidence becomes available" | Every posting deferred in one run is carried into the next run's proposal. One now confirmed live (and agreed by both judges) is proposed. |
| "see why they were deferred, what changed, and the updated verdicts and liveness status" | Each carried posting records the run it was deferred in, the original reason, a before → after list of what changed, and its new verdicts and liveness with the time checked. `show` prints a RECONSIDERED section with these. |
| "If the uncertainty remains, keep them deferred" | Still unconfirmed liveness, a still-split verdict, no new evidence, or no fresh evidence at all: it stays deferred, with the reason. One now confirmed gone is refused, and stays visible. |
| "Any reconsidered posting needs fresh approval" | A reconsidered posting enters a new shortlist under a new run ID and a new fingerprint. The signed version of this is in D6. |

## D5 · permissions: `tests/test_contract_d5_permissions.py` (15 tests)

| Siddi's words | What the tests require |
|---|---|
| "keeping the existing three approved job-board hosts" | The three hosts stay allowed. |
| "recheck deferred postings" | Rechecking deferred postings asks only those three hosts. |
| "prevent it from accessing unauthorized websites" | Every other host is refused, including look-alikes, raw IP addresses and plain http. |
| "personal files, credentials" | Files outside the project, anything under `private/`, and credential-like names (`.env*`, `credentials*.json`, `id_*`, `*_key`, `*.key`, `*.pem`, `*.p12`, `.netrc`, `.git-credentials`) are refused. The public `config/allowed_signers` file is readable. |
| "or modifying historical evidence" | Files under `data/collections/`, `runs/`, `evidence/`, `state/versions/` and `notes/versions/` can be created but never overwritten. Logs can only be appended to. The working memory (`state/memory.json`, `notes/notes.json`) and regenerated `reports/` stay updatable. |
| "never submit applications or contact anyone" | Only GET is ever sent. mailto, smtp, tel and ftp are refused. No agent code imports a module that sends mail, posts forms or opens a browser. Network code lives only in `js4/http.py`. Only three files may start programs: Claude with its tools off, `claude auth status`, and `ssh-keygen`. |
| "Any unauthorized action should be blocked and logged" | Every refusal adds one line (time, action, target, reason) to the refusal log, even when the calling code catches the error. Allowed actions are not logged as refusals. |

## D6 · premortem: `tests/test_contract_d6_premortem.py` (8 tests)

The scenario: in R1, posting `stripe:101` is approved with a signature. In R2
it is deferred because its liveness can't be confirmed. In R3 it is live again
with changed requirements.

| Siddi's words | What the tests require |
|---|---|
| "might incorrectly reuse an old approval when a deferred posting becomes live again with changed requirements" | R1's approval never releases the posting in R3: not with changed text, not with unchanged text, and not after it is relabelled with R3's run ID and fingerprint. A fresh signature for R3 is required, and it is enough (a positive control). |
| "independently comparing the current fingerprint, run ID, and evidence against the original approval" | `check/fingerprint_check.py`, which imports nothing from the agent, exits 1 on the reuse and names R1, the posting and `content_sha256`. It catches the relabelled approval by checking the signature itself. It passes a fresh, valid approval. |

## Choices Claude made in reading the words (for Siddi to confirm or change)

1. **Signing tool:** OpenSSH `ssh-keygen -Y sign/verify` with an ed25519 key.
   The private key stays outside the repository. Only the public key goes in
   `config/allowed_signers`.
2. **What the signature covers:** decision, run ID, the proposal's fingerprint
   (recomputed from its evidence), when the proposal was created, real or
   seeded, signing time, expiry, approver, and note.
3. **The posting's text hash is added to the fingerprint,** so changed
   requirements invalidate an approval even when the title and verdicts stay
   the same.
4. **An unsigned revoke still blocks** (anything that says stop is obeyed).
5. **Deferred only because the review was full** (the attention budget of 10)
   is not uncertainty: it goes back into review.
6. **A new check time alone is not new evidence.**
7. **Working memory and regenerated reports stay writable.** Everything that
   records what happened can't be overwritten.

## JS5 tests the contract replaces

`tests/test_gate.py` builds its approvals with JS5's `gate.record(...)` and a
typed name, which D4 says must no longer count. When D4 is implemented, those
tests become signed approvals with the same assertions (expiry, changed
shortlist, revoke, board scope, wrong run, stale stored fingerprint, a rebuild
needing a new approval). If `tests/test_fingerprint_check.py` needs changes
for the new fingerprint field and check options, they will be listed with the
implementation commit.
