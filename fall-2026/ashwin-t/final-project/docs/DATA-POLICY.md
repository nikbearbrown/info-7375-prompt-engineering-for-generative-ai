# Data policy: what leaves, what is kept, what is removed

Ashwin Thankachan · INFO 7375 · TraceCase. Written 2026-12-16.

Three things this project did not have and now does: a retention and deletion policy, a written
outbound data boundary, and a rule about whose name appears in committed evidence. They are together
because they are the same question asked three ways.

Companion to [packet/data-boundary.md](../packet/data-boundary.md), which classifies every source.
This file is the policy; that one is the inventory.

---

## 1. Outbound data boundary — what leaves this machine

The send surface is **not empty**, and an earlier draft nearly claimed it was. One component opens a
socket: `agent/model.py`. Nothing else in the project — not the three tools, not the checker, not the
gate, not the Java service — makes an outbound connection. Verified by grep over every non-test Python
file for `urllib|socket|requests|http.client|smtplib|subprocess|os.system|popen`, and over
`service/src/main/java/` for `HttpClient|RestTemplate|WebClient|HttpURLConnection|Socket(`.

| Adapter | Destination | Leaves the machine? | What is sent |
|---|---|---|---|
| `replay` | nothing — reads a local file | **no** | nothing |
| `ollama` | `http://localhost:11434` | **no** — loopback only | the prompt |
| `anthropic` | `https://api.anthropic.com/v1/messages` | **YES** | the prompt |

**What a prompt contains.** In the agent arm, every collected EvidenceRecord's `content`, each truncated
to 400 characters (`agent/loop.py`). In the baseline arm, the whole bundle — logs, traces and deploys —
in a single prompt, up to 200,000 characters (`eval/baseline.py`). That is service log content, not
metadata about it.

**The policy.**

1. `replay` is the default. `urllib` is imported lazily, so the ordinary path never loads the HTTP
   stack at all.
2. The live adapter for this project is **`ollama`, on loopback**. Everything the evaluation sends stays
   on the machine. This was a reason for choosing a local model, not only a cost decision.
3. The `anthropic` adapter stays in the code because CONTRACT §3.1 specifies a model interface rather
   than a vendor, and because the film promised one. **It is not used for this project's evaluation.**
   Using it would send synthetic service logs to a third party — acceptable for this data, which is
   generated, but it must be a deliberate act and recorded in the manifest, never a default.
4. No run may silently fall back between adapters during an evaluation. The record states the adapter
   that actually served each call, not the one requested.

**What this does not cover.** Ollama is a separate process; what it does with a prompt after receiving
it is outside this boundary. It runs locally and offline, which is the basis for the claim above, but
the claim is about the network, not about the process.

## 2. Retention

Until now: nothing. A grep for retention, purge or delete across `contracts/`, `docs/`, `eval/` and the
READMEs returned exactly one hit, and it was the word "retention" inside a *synthetic log line*.

| What | Where | Kept | Why |
|---|---|---|---|
| Run folders | `evidence/runs/<run_id>/` | until submission, then pruned to the cited ones | each holds a full copy of its source evidence, so they grow without bound |
| Failed runs | same | **kept permanently** | a preserved failure is evidence; `FAILED-RUN.md` says which and why |
| Gate log | `evidence/approvals/gate-log.jsonl` | permanently | append-only is what makes it evidence |
| Live model transcripts | `evidence/transcripts/` | permanently | an evaluation that cannot show its raw responses is not reproducible |
| Scoring labels | `eval/labels/` | permanently | the human judgements the three numbers rest on |
| Scratch | `sandbox/` | deleted freely, never cited | by definition not evidence |

**Pruning rule.** A run folder may be deleted only if no document links to it and it is not a preserved
failure. Everything cited stays. `scripts/claimcheck.py` is what makes this checkable: if a prune breaks
a link, it fails.

## 3. Deletion, and what cannot be deleted

Honest limits, because a deletion policy that overpromises is worse than none.

**Can be deleted:** uncited run folders, `sandbox/`, build artifacts, the Ollama model itself.

**Cannot be deleted, by design:**

- **The gate log is append-only.** That property is exactly what makes it evidence of what was approved
  and when. A deletion procedure that edited it would destroy the thing it is for.
- **Git history is permanent.** Anything committed — an approver's name, a statement, a run folder — is
  recoverable from history after any later `rm`. Deleting a file deletes it from the working tree, not
  from the repository.

The second point is why §4 exists. The right control for a name in committed evidence is not a deletion
procedure. It is not committing the name.

## 4. Approver identity in committed evidence

Approval records carry a typed name and a typed statement. Both are personal data, both are
append-only, and both end up in a public course repository permanently.

**The rule.** Committed evidence uses a fictional on-call engineer:

> **Priya Raman**, on-call engineer, platform team. Fictional. Not a real person, and not an alias for
> one.

The person operating the gate is Ashwin. The identity written into committed records is Priya Raman.
Every approval or refusal in `evidence/approvals/gate-log.jsonl` is a real decision made by a real
person at a real terminal — the recorded *name* is fictional, the *decision* is not, and the statement
is Ashwin's own words.

**Why not just use the real name.** Because the gate log cannot be edited without destroying its value,
git history cannot be rewritten without breaking submitted commit hashes, and this repository is public
and holds 48 students' work. A fictional identity costs nothing and removes the only durable personal
data in the project.

**Why this is not a fabrication.** Nothing about the decision is invented. The distinction being drawn
is between a *fictional persona*, which is declared here and in `packet/data-boundary.md`, and a *false
record*, which would be claiming an approval that never happened. This project refuses the second
everywhere; `evidence/runs/demo-integration/FAILED-RUN.md` is a preserved failure precisely because
deleting it would have been the second thing.

**Consequence to watch.** Any document saying "I approved" must mean Ashwin, and any record saying
"Priya Raman" means the same act. The sign-off must state this mapping plainly so a grader is never
misled about who decided.
