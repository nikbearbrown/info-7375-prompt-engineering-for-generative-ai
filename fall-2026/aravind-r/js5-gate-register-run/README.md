# Job-Search Agent 5 — gate, register and supervised run

Aravind Ravi · INFO 7375 · 2026-12-13. JavaScript ES modules, Node built-ins; Python standard library for independent verification. New work is Codex-authored assistance. Fictional job seeker: Maya Sehgal. **Owner sign-off covers the synthetic recovery review only. Live shortlist release is withheld pending Aravind’s sponsorship verification.**

Language/toolchain: Node.js 20.20.2 and 24.22.3 are available; final verification records exact versions in evidence/toolchain.json. Python 3 is required for the independent scripts. No npm dependencies or API key. The job-search run made zero model calls. Aravind subsequently obtained a Claude review of the packet. This JS5 assignment permits any language; earlier course sources' Python/Claude examples are reference, not a claim that this build used those tools.

## Run the reproducible offline checks

From this folder (not prior/js4):

```bash
node --test test/*.test.mjs
node tools/adversarial.mjs
node tools/controlled-failure.mjs
node tools/two-process-memory.mjs
python3 tools/verify-evidence.py
python3 tools/check-links.py
```

Inherited plan-check looks for a `claude` executable even when tests inject a stub and make no model calls. If Claude Code is absent, create a temporary **nonfunctional test stub**; it does not simulate a successful model response:

```bash
TEST_BIN=$(mktemp -d)
printf '#!/bin/sh\nexit 1\n' > "$TEST_BIN/claude"
chmod +x "$TEST_BIN/claude"
PATH="$TEST_BIN:$PATH" node --test test/*.test.mjs
rm -rf "$TEST_BIN"
```

If Claude Code is installed but missing from PATH, `export PATH="$HOME/.local/bin:$PATH"` resolves that inherited prerequisite. `node` must also be on PATH. Tests use constructed data and stubbed network/model calls. The two-process demo uses real OS processes with constructed observations. Controlled-failure verification uses a fixed synthetic time; execution timestamps are separately recorded. Re-running those commands overwrites their local demonstration records, so commit the delivered version before experimenting.

Check the exact saved live proposal without an approval:

```bash
node src/gate.mjs evidence/final/proposal.json
```

Non-approval exits 2. At capture it escalated sponsorship; after its expiry it refuses as expired. That is intentional. The gate CLI consumes an optional approval JSON as its second argument, but does not issue an owner's yes. Synthetic approval examples are not transferable to live proposals.

## What actually ran

| Command | Observed result and kind |
|---|---|
| `node --test test/js5-regressions.test.mjs` before repairs | Red; real execution of constructed regression inputs; [output](evidence/regressions-red.txt) |
| `node --test test/gate.test.mjs` before gate module | Red; missing module, [output](evidence/gate-red.txt) |
| `node --test test/*.test.mjs` after implementation | Initial 247/247 pass; audit-added tests brought the final Node 20 run to **255/255 pass after the final review**, recorded in [final test output](evidence/suite-final.txt) |
| `node tools/adversarial.mjs` | Constructed set: 6/12 skip, 3 defer, 3 candidate; original unsuccessful fixture run retained |
| `node tools/controlled-failure.mjs` | Synthetic yes: changed posting rejected, original restored and mechanically checked. Aravind accepted the saved recovery in chat on December 13 |
| `node tools/two-process-memory.mjs` | Two real processes, synthetic observations: stale write rejected, merge preserves gone |
| `node src/run.mjs --label js5-public-no-model --max-claude-calls 0` | Actual initial attempt: sandbox transport failures, exit 10; no jobs evaluated |
| `node src/run.mjs --label js5-public-network --max-claude-calls 0` | Actual public network run after environmental network access: Stripe 730, Spotify [] failed edge; exit 10 incomplete; zero model calls |
| `node tools/build-packet-evidence.mjs evidence/runs/20261213T231816Z-js5-public-network` | Produced exact three-item private-research proposal, metrics and ESCALATE result from saved data |
| `python3 tools/verify-evidence.py` | Independent offline count/hash/record recomputation; [result](evidence/independent-evidence-check.json) |

The live relevance skip rate is **722/730 = 98.90%**, not an accuracy estimate. Five Stripe postings were kept and three uncertain. Three kept items are proposed; two are overflow. Four single-posting checks ran, including all three proposed items. Spotify is excluded from the denominator, not assigned zero jobs. The partial run and sponsorship uncertainty block release. New live pay claims from a model were not observed.

A fresh public run is optional and changes evidence; respect the allow-list and site terms:

```bash
node src/run.mjs --label owner-supervised --max-claude-calls 0
```

This sends HTTPS GETs only to configured Stripe Greenhouse and Spotify Lever public endpoints; maximum 12 requests/180 seconds, 4 liveness checks per board, no retries. An empty Spotify board currently fails inherited `E_raw_listing`; the pipeline reports incomplete. This is not proof that Spotify has no jobs elsewhere. Never run a seed older than current state on the same state file; the inherited seed guard refuses it.

## Packet and implementation

[Approval contract](APPROVAL.md) · [register](REGISTER.md) · [controlled failure](CONTROLLED-FAILURE.md) · [claim graph](CLAIMS.md) · [sign-off](SIGNOFF.md) · [sources](SOURCES.md) · [Frictional](FRICTIONAL.md).

The ten-document packet: [brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [premortem](packet/premortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit and Gap Account](packet/audit-note.md), [transfer reflection](packet/transfer-reflection.md).

Active pipeline is in src/; new gate is src/gate.mjs. Changes to inherited code are timestamp-aware applyRun in src/memory.mjs, conservative quote+meaning verification in src/verify/quote.mjs and empty-pay guard in src/verify/pay.mjs. Inherited tests remain with one explicit sponsorship-value expectation update and renamed checker expectation. [Prior lineage](prior/LINEAGE.md) explains all four earlier assignments and the selected historical archive. Historical code/docs under prior/ are not the active implementation and are not a complete archive of prior run targets.

To reproduce Aravind’s sponsorship check from this folder, run `node JS5-replay-sponsorship.mjs`. The script uses copies of the earlier gate and quote checker from local commit `e5e4c01` and compares them against the included gate. The archived owner output names the previous PR revision whose gate code he exercised. [Owner’s saved run](evidence/sponsorship-refusal-owner-replay.json)

Clean-extraction verification also passed 250/250 tests, independent evidence checks and link checks with a temporary nonfunctional Claude stub; see [portability record](evidence/portability.json).


Publication branch: `js5-gate-register-run-aravind-r` in Aravind’s coursework fork. The folder and ZIP share the same files. The Canvas comment identifies the published commit.
