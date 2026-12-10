# Data boundary: what may enter, what crosses into the outputs, and what never enters

*Packet document 2 of 10. Its job: the boundary, and the flow across it.*
- **The authoritative inventory** (each file's class, source, location, retention and deletion) is [REGISTER.md §1](../REGISTER.md#1-data-every-source-and-file). This document does not repeat it. It shows what moves.
- **Previous:** [brief](brief.md) · **Next:** [action-surface map](action-surface-map.md).

## The boundary in one sentence

The inputs are:
- the files that [`config/scope.json`](../config/scope.json) names: the captures, the persona, the supplement and the filter;
- these configuration and evaluation files:
  - `config/prior_labels.json` (D7);
  - `config/boards.json` (the allow-list) and `config/reviewers.json`;
  - `eval/EVAL_SET.json`, `eval/planted/` and `eval/synthetic_reviewers.json` (eval, failure and tests only);
  - the decision files in `decisions/`.

*Corrected after review RF10:* the first version said that `scope.json` names every input.

All of these are public, synthetic, or Aditya's own (REGISTER D1–D8). No command reads anything else, and no JS5 code path reaches the network ([action-surface map](action-surface-map.md), row 11).

## The flow

```mermaid
flowchart LR
  D1["D1/D2 public captures<br>2026-12-06, sha256-checked"] --> S["screen S1<br>(js5/screen.py)"]
  D3["D3/D4 synthetic persona<br>+ supplement"] --> S
  D6["D6 frozen JS3 filter v1.1"] --> S
  S --> P["proposal.json<br>(quotes + raw fields + pointers)"]
  D7["D7 Aditya's JS3 labels"] --> P
  P --> C["independent checker<br>(re-reads D1/D2 itself)"]
  P --> V["PROPOSAL.md view"]
  V --> A(["Aditya"])
  A --> DEC["decisions/*.json (D8)"]
  DEC --> G["gate G0–G8"]
  C --> G
  G -->|APPROVED only| AP["out/approved/&lt;fp&gt;.json<br>(local, create-only)"]
```

## What crosses into the outputs, and in what form

| From | Into `proposal.json` / `PROPOSAL.md` | Not carried |
|---|---|---|
| D1/D2 posting records | title, location, URL **as text** (never fetched), selected **verbatim sentences** (workplace, authorization, level, pay), raw fields `isRemote` / `workplaceType`, JSON pointer, body sha256, observation time | full descriptions; every other field; any contact detail (`test_no_email_or_phone_in_the_proposal`) |
| D3/D4 persona | nothing about the persona itself. Only the rule outcomes (e.g. "states more experience than Priya has (0 full-time years; 8-month co-op)") | the persona's fake contact fields |
| D7 labels | Aditya's label and reason, verbatim, for covered and deferred items, with the source path | other rows of his label sheets |
| D5 planted records | **never** in a production proposal. They appear only in `eval/results/` (eval rows), labeled `PLANTED`. A proposal containing them fails G3. | — |

## Exclusions (what never enters)

| Excluded | Why | How the exclusion holds |
|---|---|---|
| Aditya's real résumé, contacts, tracker, credentials | personal; course privacy rule | no input path exists for them. `config/scope.json` names every input. |
| the Claude Code transcript | private conversation (REGISTER D12) | kept local. Only short, dated excerpts appear in FRICTIONAL. |
| other students' folders | not ours | sparse checkout of `fall-2026/aditya-r` only |
| the assignment PDFs | course material | stored outside the repo; excluded from the ZIP |
| anything from the live web | JS5 is offline | no network code; `test_full_run_and_eval_with_network_disabled` |

## What this boundary constrains in the action map

- **It is read-only.** The captures are never written, and G3 refuses a proposal if their bytes change.
- **The one write that needs approval** is `out/approved/<fingerprint>.json`, and it is local.
- **Nothing is sent or published by the agent.** Posting this folder to GitHub is Aditya's own act, outside the agent.

## Residual gaps (carried to the sign-off's "Not checked")

- **Personal names inside the 1,154 posting texts were not checked.** This was the orphan claim C12 in [claims/CLAIMS.md](../claims/CLAIMS.md).
- **Provider-side copies are not inspected.** These are Anthropic's processing of this session (D13), and Canvas and GitHub retention.
- **The captures' redistribution terms are unresolved** ([REGISTER §1, endpoint terms](../REGISTER.md#endpoint-terms)).
