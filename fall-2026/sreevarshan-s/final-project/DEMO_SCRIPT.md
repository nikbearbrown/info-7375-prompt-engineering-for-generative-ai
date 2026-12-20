# Demo script: 5 minutes

Presenter: the author. Run everything from the `final_project/` root in a Terminal using Python 3.13 (Anaconda here). Use a large font and clear the screen between segments.

## Before recording (not on camera)

1. **Run `pytest`** once; it should show 191 passed.
2. **Prepare a fresh signing-test proposal.** Both approved proposals (`da1e60ea…` and `c45061b4…`) are already signed; `c45061b4…` has also been executed, so Rule 14 refuses a replay, and it expires at 2026-12-20T12:00:00Z. If you record after approving, show the committed record, its audit lines and `output/approved_shortlist.json` instead of approving live. Segment 4 needs one that is still open. Ask Claude to rebuild `output/signing_test/proposal.json` with a current SEEDED clock (production mode, author as approver, SYNTHETIC liveness, labelled), and note its fingerprint. Approve it **only on camera**.
3. **Confirm `approvals/` holds only the 2026-12-18 record,** so the new one is visibly created during the demo.
4. **Keep the key out of ssh-agent:** `ssh-add -l` should not list `final_project_approval`.

## 00:00–00:30 — What the project is and why

**Say:** "This is a job-search agent for an F-1 OPT candidate. The candidate, Priya Nair, is fictional. The agent reads 47 public postings from Databricks, Stripe and Spotify and proposes at most ten for manual review. Its only action is adding approved postings to a local shortlist file. It never applies and never sends anything. In JS5, every production approval was refused, so it could never act. The final project makes a real approval possible, but only if it carries my SSH signature."

**Show:** [`README.md`](README.md) top paragraph, then [`AUTHOR_GATE_CONTRACT.md`](AUTHOR_GATE_CONTRACT.md) decision D6.

## 00:30–01:30 — The loop running

```bash
python3 -m agent.loop
```

**Say while it runs:** "This is a bounded loop: observe, decide, act, record, stop. It has three runs, one real and two evaluations. Its budget is 100 requests and 120 seconds. It can write only under output/ and can only send GET requests. Offline, it sends zero requests."

**Point at the output:**
- `"status": "finished"` and `"requests_made": 0`;
- `real`: `defer`, because the bundled evidence is stale and nothing was proposed;
- `eval_seeded`: `approve`;
- `eval_changed`: `refused_by_gate`, failed rule 1. "Changing a posting after approval breaks the fingerprint."

Then show the trace:

```bash
tail -3 output/loop_trace.jsonl
```

**Say:** "With `--live`, on 2026-12-19, it checked all 47 postings. 14 were live and 33 gone, and every posting that passed the content checks was gone, so it correctly proposed nothing. The first live attempt failed on TLS certificates; that failure is kept in the evidence."

## 01:30–02:30 — The gate refusing an unsigned record

```bash
sed -n '/=== CASE A_unsigned/,/audit line/p' output/controlled_failure_demo.txt
```

**Say:** "Before building anything, I committed a prediction: an unsigned production record would be refused by Rule 16 even if everything else was valid. Here, rules 0 to 15 all pass: fingerprint, times, approver, flags. Rule 16 fails: no SSH signature. Nothing is written."

Then the independent checker, which shares no code with the agent:

```bash
python3 controlled_failure_check.py --proposal output/controlled_failure/proposal.json --record output/controlled_failure/A_unsigned/approvals/fda67356ba9d6b26a72601d2bbccb4f950d106c8c1417ac4cc6d405179e0c75b.json --now 2026-12-01T13:00:00Z
```

**Point at:** `FAIL rule 16` and `caught by: rule 16`. Mention case B, where a forged signature string was rejected by the real `ssh-keygen` with exit 255.

*`output/controlled_failure/` is local, not committed. If it is gone, show the same lines from `output/controlled_failure_demo.txt`.*

## 02:30–03:30 — Approving with my SSH key

```bash
python3 -m agent.approve output/signing_test/proposal.json
```

**Say while it prints:** "It shows me every posting, every flag, the expiry and the full fingerprint, and it only runs in a real terminal."

**Type, on camera:**
1. Your name.
2. The first 12 characters of the fingerprint.
3. `approve`.
4. Each flag by name: `clearance_unverified`, `sponsorship_unverified`, then `clearance_unverified`, `gone_twin`, `sponsorship_unverified`.
5. The key passphrase, when `ssh-keygen` asks. Do not show it.

**Point at:**
- `Signed with key fingerprint: QH5s4y7QelYwhtzaN8TeXi6yLhWr55EK6j1DlE/PpGA`;
- `Signature check against allowed-signers.txt: verified`.

**Say:** "The signature covers the whole record, including the proposal fingerprint. The agent cannot produce it: it needs my private key and passphrase, and the key is not in ssh-agent."

## 03:30–04:30 — The independent check passing

```bash
python3 controlled_failure_check.py --proposal output/signing_test/proposal.json --record approvals/<new fingerprint>.json
```

**Point at:** every rule `PASS`, then Rule 16: `ssh-keygen -Y verify … exited 0: Good "final-project-approval" signature for author`.

**Say:** "This script recomputes the fingerprint with its own code and calls ssh-keygen directly. It agrees with the agent."

**Optional, if time allows:** run the supervised step and show it act.

```bash
python3 -m agent.supervised_run --proposal output/signing_test/proposal.json
```

**Say:** "This proposal uses synthetic liveness, labelled as such, because no real posting is currently proposable. So this shortlist is test output."

## 04:30–05:00 — Held-out evaluation

```bash
python3 -m agent.eval_events eval/held_out
```

**Say:** "Ten held-out cases, frozen with hashes before any run: senior role, location outside the US, sponsorship refused in the text, removed posting, keyword-only match, and five more. 10 of 10 passed. To be honest about it: Claude wrote these labels after reading the gate, and I spot-checked three, so this shows the gate matches the specification as written, not that it generalizes. What this agent does not claim is in SIGN_OFF.md."

**End on:** [`SIGN_OFF.md`](SIGN_OFF.md), "Not claiming".
