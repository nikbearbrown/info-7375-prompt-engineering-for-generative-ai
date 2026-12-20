# action-surface map

*Compiled by Claude on 2026-12-20 from the code, which enforces each row; the contract tests that check it are in
[CONTRACT.md](../CONTRACT.md "expects: ### D5 · permissions"). Siddi's rule, D5: "I want the agent to recheck deferred
postings but prevent it from accessing unauthorized websites, personal files, credentials, or modifying historical
evidence. It should never submit applications or contact anyone. Any unauthorized action should be blocked and
logged." ([D5](../DECISIONS.md "expects: ### D5 · Permissions"))*

| Surface | What is allowed | Authority it needs | Enforced in |
|---|---|---|---|
| **Read files** | Files inside this folder, except `private/` and credential-like names (`.env`, `*_key`, `*.pem`, `id_*`) | none: the agent itself | [js4/policy.py](../js4/policy.py "expects: def check_read") |
| **Read the web** | `https` GET to three hosts only: `boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.smartrecruiters.com`. No credentials, and redirects are never followed | none: the agent itself, within the budgets | [js4/policy.py](../js4/policy.py "expects: ALLOWED_HOSTS"), [js4/http.py](../js4/http.py "expects: refuse_redirect") |
| **Send to Claude** | Posting text and the synthetic persona, through the `claude` CLI with its tools switched off and no session kept | none, within `claude_calls_per_run` | [js4/claude_cli.py](../js4/claude_cli.py "expects: --no-session-persistence") |
| **Write files** | Only under `data/collections`, `state`, `notes`, `runs`, `evidence`, `demo`, `reports` | none: the agent itself | [js4/policy.py](../js4/policy.py "expects: WRITE_ROOTS") |
| **History** | Created once, never overwritten or deleted; logs appended a line at a time | none can overwrite it | [js4/policy.py](../js4/policy.py "expects: HISTORY_ROOTS") |
| **Sign a decision** (approve, refuse, defer, escalate, revoke) | Only with Siddi's passphrase-protected private key, outside this folder; ssh-keygen asks for the passphrase in Siddi's terminal | **Siddi** (D4) | [js5/signing.py](../js5/signing.py "expects: def key_is_encrypted"), [config/allowed_signers](../config/allowed_signers "expects: siddi-kommuri") |
| **Hold** (an unsigned revoke) | Anyone who can run the command; it can only stop a release, never allow one | none: it only blocks | [js5/gate.py](../js5/gate.py "expects: an UNSIGNED revoke is a hold") |
| **Release** a shortlist | Writes a new file, only if a signed approval counts for this exact evidence now, and the boards just rechecked show every posting live with unchanged text | **Siddi's signature**, checked by the gate | [js5/__main__.py](../js5/__main__.py "expects: release refused: the shortlist is not released without a counting approval") |
| **The held-out set** | Loads only for a final run; each one is logged | Siddi's approval of a final run (D13); used once (D14) | [js5/evalset.py](../js5/evalset.py "expects: the held-out set is never used for") |
| **Contact anyone, apply, log in, POST** | Never: no code path sends anything but GET to the three hosts | none can grant it | [js4/policy.py](../js4/policy.py "expects: is never allowed: the agent only reads public boards") |
| **Refusals** | Every refused read, fetch, write, delete, release or signing attempt is a line in the refusal log, with time and reason | none | [js4/policy.py](../js4/policy.py "expects: def log_refusal"), [js5/__main__.py](../js5/__main__.py "expects: def _refused") |

**The signing row and ssh-agent (review finding 10b):** until 2026-12-20, an ssh-agent holding the key let
`ssh-keygen` sign with no passphrase typed. Since D24 the signing call reaches no agent, so each signature needs the
passphrase ([audit-note.md §4](audit-note.md "expects: Fixed after D24")).

Next: [plan.md](plan.md "expects: # plan").
