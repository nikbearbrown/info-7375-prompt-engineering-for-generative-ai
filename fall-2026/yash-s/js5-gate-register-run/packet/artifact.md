# Artifact — Job-Search Agent 5

*Packet document 8 of 10 (Chapter 15). What was built and what it produced. Drafted by Claude Code on 2026-12-13 from the committed records. Citations such as [C14] point to [the claim-to-evidence graph](../claims/CLAIM-GRAPH.md). How to run everything is in the [README](../README.md).*

## What the artifact is

An approval gate around my JS1–JS4 job-search agent, and what the gate produced:
- **What the agent does:** it reads two public job boards, filters and scores postings for the fictional persona Priya Nair, and writes a **proposal**.
- **What the gate does:** it lets a posting onto my **local shortlist** only when three things hold. I approved that exact posting in that exact proposal (fingerprint, scope, date, 24-hour expiry), none of P1–P7 failed ([APPROVAL.md](../APPROVAL.md) §3), and the posting was still listed at that moment.
- **What approval permits:** adding an entry to a file on my machine. It never permits applying, emailing, messaging, logging in or contacting anyone ([REGISTER.md](../REGISTER.md), [action-surface map](action-surface-map.md)).

## What it produced: my shortlist, version 1 (LIVE, December 12)

| Posting | Title (quoted, untrusted) | Category | Added | Liveness when added | Approved in |
|---|---|---|---|---|---|
| `anthropic:5364804008` | Machine Learning Infrastructure Engineer, Safeguards Research | `review` | 2026-12-13T00:50:48Z | in the fresh listing | [approval 1](../approvals/prop-js5-live-2026-12-12.1.json) |
| `openai:577e6673-0a4a-491b-9a0d-facbdd3bdf3c` | Applied AI Engineer, Codex Core Agent | `review` | 2026-12-13T00:50:48Z | in the fresh listing | [approval 1](../approvals/prop-js5-live-2026-12-12.1.json) |

- **These are the postings I approved; the 8 I refused were refused** [C14].
- **Liveness:** both were listed when added; nothing has checked them since [C16].
- **Unconfirmed:** both stay `review`, not confirmed and not eligible [C17]. Being on this list does not mean Priya is eligible for either role [C37: unsupported].
- **Each entry names its records:** the proposal and its fingerprint, the item fingerprint, and the approval file with its sha256 ([`shortlist/approved.v1.json`](../shortlist/approved.v1.json)). Every write is in [`shortlist/log.jsonl`](../shortlist/log.jsonl).

**Where it came from:**
- **The proposal:** 1,622 postings evaluated and 44 proposed, of which I reviewed 10 and the other 34 were deferred [C10].
- **My approval 1:** 2 approve, 8 refuse [C13].

## The code

Python 3, standard library only.

| File | What it does |
|---|---|
| [`run_js5.py`](../run_js5.py), [`js5_worker.py`](../js5_worker.py) | The supervised run. Each board gets one JS4 worker running on JS5's own `runs/` and `memory/`. Then JS4's S12 checks run, then the proposal is written. It refuses to start live on any folder but this one |
| [`reuse.py`](../reuse.py) | Loads the JS4 files, pinned by sha256 at JS4's final commit `afc7b424`, without changing them |
| [`proposal.py`](../proposal.py) | Classifies every listed posting (JS3 v1.2 first, then the authorization screen) and writes one create-only proposal. It has no path to `approvals/` |
| [`fingerprint.py`](../fingerprint.py) | The canonical SHA-256 of a proposal and of each item ([APPROVAL.md](../APPROVAL.md) §2) |
| [`approve.py`](../approve.py) | **My** command, and the only code that writes approval records. It takes `--root` for a demonstration copy |
| [`gate.py`](../gate.py) | P1–P7, the P7 liveness check (at most 14 requests), the shortlist versions and the log. `apply --live` acts only on this folder |
| [`pause.py`](../pause.py) | My fail-closed pause: `config/PAUSED`, or an unreadable state, stops every entry point |
| [`evaluation_set.py`](../evaluation_set.py) | The 53-case evaluation set and its scoring |
| [`pm1_demo.py`](../pm1_demo.py), [`independent_check.py`](../independent_check.py) | The controlled failure on copies, and its independent fingerprint check, which imports no project module [C34] |
| [`claim_graph_check.py`](../claim_graph_check.py), [`link_check.py`](../link_check.py) | The claim-to-evidence graph check and the document link check |
| [`tests/`](../tests/), [`wrong_versions.py`](../wrong_versions.py) | The offline tests, isolated from the network, and the planted wrong versions they must catch [C33] |

## The records it keeps

| Folder | Contents | Written by |
|---|---|---|
| `runs/<run>/` | Raw listings, lookups, traces and summaries of a supervised run | The run |
| `memory/` | The shared posting memory, versioned (v1–v7 so far) | The run |
| `proposals/` | Proposals, create-only, never edited | `proposal.py` |
| `approvals/` | My approval records, create-only | `approve.py`, by me |
| `shortlist/` | Shortlist versions, the current view, and the log | `gate.py` (and `approve.py`'s log lines) |
| `checks/` | Every check's output, dated | The checks |
| `demo/controlled-failure/` | PM1's two copies and their results, SYNTHETIC | `pm1_demo.py`, and my decision in the copy |

## Its limits

- **Approver identity:** the gate cannot tell who ran `approve.py` [C35: unsupported].
- **OpenAI removals:** it cannot confirm that an OpenAI posting was removed [C36: unsupported].
- **Eligibility:** no part of it decides whether Priya is eligible for a role [C37: unsupported].
- **The evaluation:** its result is consistency with my labels on a stratified set, not proof of correct judgment [C38: unsupported].
- **The shortlist is not maintained (unresolved):** once added, an item stays despite a later refusal or a later removal. A revocation takes effect only at the next apply [C41]. Treat the shortlist as a dated record of what I approved, not as a current list.
- **Authorization phrasings (unresolved):** four tested phrasings that should skip or escalate match nothing. Such a posting reaches my review as "unknown" [C40].
- **More:** the full list is in [evidence.md §8](evidence.md#8-what-this-evidence-does-not-show). My decision for my own use is in the [transfer reflection](transfer-reflection.md).
