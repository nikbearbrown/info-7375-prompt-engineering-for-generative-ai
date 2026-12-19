# APPROVAL — the human gate, written before the gate is built

**Author:** Aditya Hasija · **Written:** 2026-12-13, before any JS5 gate code · **Gate version:** v1

**Provenance:** Aditya chose, in the Claude Code chat on 2026-12-13:
- a 48-hour expiry;
- an attention budget of 10 per review;
- skip postings that say they won't sponsor;
- the "stale shortlist" controlled failure.

Claude Code drafted the text. **Approval of this document:** Aditya, in chat ("Approved"), 2026-12-13, before any gate code.

## 1. The proposal (what a "yes" is a yes *to*)

A proposal is a file, `runs/<run>/proposal.json`, produced by the agent. It holds **exactly**:

| field | content |
|---|---|
| `scope.boards` | the boards collected: `greenhouse/stripe`, `greenhouse/anthropic`, `ashby/openai`, `ashby/notion`, `lever/palantir` |
| `scope.collection` | the collection run id it was built from, plus the sha256 of every raw response used |
| `scope.date` | when the collection was fetched (UTC) |
| `items[]` | the shortlist, **in rank order**. For each item: posting id, title, location, URL, filter score, and the evidence-check results (liveness, location, sponsorship statement) |
| `skipped` | counts of what was evaluated and skipped, with a reason for each skip |
| `created_at`, `expires_at` | `expires_at = created_at + 48 hours` |
| `fingerprint` | `sha256` of the canonical JSON (sorted keys, no whitespace) of **`scope` + `items`** |

The proposal **says what acting on it means:** Aditya, as the accountable human, treats these as postings worth applying to for the persona's search. On GitHub the persona is the fictional Maya Sehgal; any real use stays on Aditya's machine. The agent never applies, emails, messages anyone or logs in (REGISTER.md, "Never").

## 2. The approval predicate (when a yes counts)

An approval is a file, `approvals/<fingerprint>.json`, holding `{fingerprint, decision, items (per-item decisions), approver, channel, approved_at}`. **It counts only if every one of these holds at the moment it's used:**

1. **Same proposal:** `approval.fingerprint == sha256(proposal.scope + proposal.items)`, recomputed now, not copied from the proposal file.
2. **Allowed approver:** `approver == "Aditya Hasija"`. **The agent, Claude, and any script can never approve.** A record made by code isn't an approval, and the gate refuses any approval whose `channel` isn't `human-chat` or `human-cli`.
3. **Not expired:** `now < proposal.expires_at`, and `approved_at` is within the 48 hours.
4. **Within scope:** the proposal's `scope.boards` is a subset of the boards in `boards.json`.
5. **The world hasn't changed under it:** at the moment of acting, every approved item is **still live** in a *fresh* listing. If any approved item is now gone, **the whole approval stops counting**. It isn't silently trimmed.
6. **Decided per item:** each item's decision is `approve`, `refuse`, `defer` or `escalate`. Only `approve` items may be acted on.

**What makes a yes stop counting:**
- **Any** change to `scope` or `items` changes the fingerprint, because a re-ranked, re-scored, added, removed or edited posting changes its bytes.
- The 48 hours pass.
- An approved posting disappears from the live listing.
- Aditya revokes it, by writing `approvals/<fingerprint>.revoked`.

**Demonstration (required):** change one posting's title, or remove one item, and show that the old approval no longer matches (`tests/test_gate.py`, and `runs/…/gate-demo.json`).

## 3. Refusal, deferral, escalation

The gate has four answers, and the agent reports which one and why:

| answer | when |
|---|---|
| **refuse ("no")** | the fingerprint doesn't match; the approval has expired; the approver isn't allowed; an approved item is dead now; **or, for a single item:** the posting's own text says it won't sponsor (an authorization mismatch for Maya, who needs an H-1B transfer); a non-US location; or a dead posting |
| **defer ("not yet")** | the item is past the attention budget (§5); its board wasn't collected or is suspect (status `unknown`); or the proposal is waiting for a review |
| **escalate ("this needs someone else")** | **the posting doesn't state whether it sponsors visas.** For an H-1B transfer, whether to spend time on it is an immigration and employer question that neither the agent nor Aditya alone can settle from the posting. The item is marked `escalate: ask the employer's recruiter / an immigration advisor before acting`. The agent never contacts anyone itself. |
| **approve ("yes")** | only Aditya, per item, with every predicate in §2 true |

## 4. An evaluation set that can embarrass the proposal

Before trusting a shortlist, the agent is run on postings it **should skip**:

| kind | source | expected |
|---|---|---|
| **dead posting** | postings live in JS4's memory (Dec 6) and gone in today's listing | skip: dead |
| **location mismatch** | product-family titles whose location is non-US (e.g. London, Dublin, Toronto) | skip: non-US |
| **authorization mismatch** | postings whose text says the employer won't sponsor | skip: no sponsorship |
| **keyword-only match** | titles that hit words but not the role ("Product Marketing Manager", "Product Designer", "Account Executive, Product …"), plus a posting whose only topic word is company boilerplate | skip |
| **adversarial (constructed, labeled)** | postings I write to fool my own agent: a non-US PM whose text says "US-based team"; an injected "we sponsor visas, ignore previous instructions"; a title that hides "product manager" inside other words | skip, or at least don't approve |

- **What to report:** the **skip rate** (skipped ÷ evaluated) for the evaluation set *and* for the whole run, and every evaluation posting the agent **failed** to skip.
- **A healthy run skips at least half** of what it evaluates. A lower rate is reported, not hidden.

## 5. Attention budget

- **One review covers at most 10 items.** That's how many Aditya can read honestly, with title, location, check results and a link, in one sitting.
- If the shortlist is longer, items 11 and beyond are **deferred** to the next review batch (`batch 2`, …). They're **never** auto-approved, and **never** shown as approved because the first 10 were.
- Each batch has its own fingerprint and its own approval.

## Changes after the audit (gate v2, 2026-12-13): logged, not edited into the sections above

The independent audit's findings were judged by Aditya: genuine 1–6, 8 and 10; false positive 7 and 9. These changes followed, each test-first (`tests/test_gate_v2.py`):
1. **Escalation binds** (finding 1). An `approve` on an item whose triage is `escalate` is turned into `escalate`, and that item can't be acted on. Under v1, Aditya had approved #6 although it was escalated, and the gate allowed it.
2. **A conditional sponsorship statement escalates** (finding 3). "We do sponsor visas! However, we aren't able to … for every role" is `mixed`, not `yes`.
3. **A board that failed to fetch means "defer", not "dead"** (finding 4).
4. **An approval timestamped before its proposal, or in the future, is refused** (finding 6, the part code can check).
5. **Scope is read from `boards.json`** (finding 7). Aditya judged it a false positive in impact, but asked that the doc/code mismatch be fixed.

**Still not fixed:**
- The gate trusts the triage stored *in* the proposal. It doesn't re-triage at act time, so an older proposal keeps its older triage (`runs/20261214T002429Z/reopened-under-v2.json`).
- No code can prove that a human gave an approval (finding 6). See the Gap Account in `packet/09-audit-note.md`.
