# ProductLens AI: build proposal (for Aditya's review)

**Written by Claude Code, 2026-12-14. This is a proposal, not the gate.** Nothing in it is built or run. Every choice
here is Claude's suggestion until Aditya accepts, changes or rejects it in the interview. The six gate documents in
`../packet/` record his decisions, and `../DECISIONS.md` logs which proposal items he took. Leave review notes inline
(e.g. `> AH: change this`) or tell Claude in chat.

---

## 1. What it is, in one paragraph
A product manager types a **feature for a product that already exists** (for example, a one-page checkout for an online
shoe store) and the goal (more completed purchases). ProductLens shows a **research plan and the sources it will use**,
and waits for the PM to approve it (**Gate 1**). Three agents (Market, Customer, Risk) then draft findings. **Code**
checks every quote word for word against its source. An Evaluator agent reviews the findings, and each failed section
gets **at most one revision**. The PM approves, refuses or defers the finished **decision brief** (**Gate 2**). The brief
lists the biggest risks, the numbers to watch and the first experiment to run. Every claim is labelled **supported**
(with a verified quote), **hypothesis**, **disputed** or **insufficient evidence**. It never says build or don't build.

**What changed from the Nov PRD/film:** command line instead of a Next.js web app; a frozen corpus of saved excerpts
instead of live web search; A vs C instead of A/B/C × 3 repetitions; Python standard library (the course's rule); two
human gates added (the PRD had none). The web-app look survives as a self-contained HTML report (section 9).

## 2. What it looks like to use (proposed)
```bash
git clone https://github.com/AdityaHasija37/ProductLensAI.git && cd ProductLensAI
python3 -m productlens run S01 --model mock          # offline, no account, the default
python3 -m productlens run S01 --model claude-cli    # live, uses your Claude Code login
```
```text
[plan] S01 One-page checkout · 4 sources · 3 agents · budget: 12 model calls, 10 min
──── GATE 1: research plan ───────────────── sha256 3f9a…c21e
  Questions: …   Sources: B1 Baymard … N1 NN/g …   Out of scope: …
  [a]pprove  [r]efuse  [d]efer  > a
[market] 6 claims · [customer] 5 · [risk] 4 risks, 2 experiments
[check]  quote B1#3 not found in source → claim C7 downgraded to hypothesis
[eval]   2 issues (1 major) → revising section: risk (1 of 1 allowed)
──── GATE 2: decision brief ──────────────── sha256 a71d…09be
  … brief shown in full …    [a]pprove  [r]efuse  [d]efer  > d
[state]  run r-20261215-0931 saved, waiting at gate 2. Resume: python3 -m productlens resume r-20261215-0931
```
A deferred run can be resumed later. Approving later only works if the brief still has the **same hash** the PM saw.

## 3. Architecture
```mermaid
flowchart LR
  I[Intake<br/>scenario JSON] --> P[Planner<br/>research plan]
  P --> G1{{Gate 1<br/>human, hash-bound}}
  G1 -- approve --> A[Market · Customer · Risk agents]
  G1 -- refuse/defer --> S1[(stop / saved state)]
  A --> C[Code checks<br/>schema · source IDs · exact quotes · numbers]
  C --> E[Evaluator agent<br/>support · contradiction · actionability]
  E -- issues, revision unused --> A
  E -- pass, or revision used --> B[Brief builder]
  B --> C2[Final code checks]
  C2 --> G2{{Gate 2<br/>human, hash-bound}}
  G2 -- approve --> O[out/brief.md + brief.html]
  G2 -- refuse/defer --> S2[(stop / saved state)]
```
**Rule from Chapter 15, "Claude proposes, Python constrains":** the model writes the words; Python decides which tools
exist, which files can be read, whether a quote is real, whether a claim may be labelled supported, whether the budget
allows another call, and whether an approval matches what was shown.

## 4. Where each rubric requirement lives (proposed files)
| Requirement | Where | How you'd see it |
|---|---|---|
| Loop: observe, decide, act, record, stop | `productlens/loop.py` | `events.jsonl`: one line per step |
| Exits you designed + a budget | `loop.py` + `budget.py` | max model calls, max seconds, max 1 revision per section; hitting a limit gives a labelled **partial** brief, never a silent one |
| Tools + permission policy in code | `tools.py` (allowlist) + `policy.py` | unknown tool or a path outside `corpus/<scenario>/` → refused and logged; tests prove it |
| Memory / state | `state.py` → `runs/<id>/state.json` | resume after a deferred gate; a resumed run won't redo finished steps |
| Stop condition not "model said done" | `loop.py` | stops when every section passes the code checks, or on budget/revision limit, or at a gate refusal |
| Human gate bound to what was seen | `gates.py` | the decision record stores the sha256 of exactly what was printed; a mismatch voids the approval |
| Runs from a fresh clone | standard library only, Python 3.11+ | `python3 -m unittest` and a mock run need nothing installed |

## 5. Tools and permission policy (proposed)
| Tool | Who may call it | Limit enforced in code |
|---|---|---|
| `list_sources(scenario)` | agents | only the approved scenario's sources (from Gate 1) |
| `read_source(source_id)` | agents | ID must be in the Gate 1 approved list; no paths, no URLs |
| `check_quote(source_id, text)` | code only | exact match after whitespace normalisation |
| `write_run_file(name)` | orchestrator only | inside `runs/<id>/`; fixed file names |
| `write_brief()` | orchestrator only, **after Gate 2 approve** | `out/<id>/` only |
| Network, shell, email, sharing | **no one** | not implemented; the live adapter runs `claude -p` with its own tools switched off |

Source text is **data, never instructions**: excerpts are wrapped and labelled as untrusted in every prompt, and the
planted-injection test (section 7) checks that an instruction inside a source changes nothing.

## 6. Model adapters
- **`mock` (default):** deterministic fixtures. Every output it touches is stamped `MOCK: not a model output`. Used by all
  tests and by your friend's stranger run.
- **`claude-cli` (opt-in):** calls `claude -p` with `--system-prompt`, `--output-format json`, `--json-schema`,
  `--no-session-persistence`, and Claude Code's own tools disabled. Each run records the model label and cost figure the
  CLI reports, plus latency and the prompt version hash. Flags checked against `claude --help` (v2.1.333) on 2026-12-14.
  Disabling the tools still has to be tested in the build.
- **Prompts are versioned files** (`prompts/market.v1.md`, …) with a schema each output must pass. A prompt change
  bumps the version, and the evaluation records which version ran.

## 7. Evaluation (proposed; you decide the split before any tuning)
**10 synthetic scenarios, all "a feature in an existing product"** (the Oct 25 framing), with a public evidence corpus of
3–5 sources each (URL, title, access date, short excerpts):

| ID | Feature in an existing product | Likely public sources |
|---|---|---|
| S01 | One-page checkout, online shoe store (your Oct 25 example) | Baymard Institute, NN/g |
| S02 | Passwordless login (passkeys), B2B SaaS app | FIDO Alliance, NIST SP 800-63B |
| S03 | AI lecture-note summaries in a campus learning platform | university AI guidance, W3C WCAG |
| S04 | Built-in accessibility checker, e-commerce store builder | W3C WAI, WebAIM Million |
| S05 | Budgeting feature for international students, banking app | CFPB, NAFSA |
| S06 | Food-waste forecast panel, restaurant point-of-sale | ReFED, US EPA |
| S07 | Offline mode, field-inspection app | NN/g, Google Web Fundamentals |
| S08 | Free-shipping threshold banner, grocery delivery app | Baymard, NN/g |
| S09 | Buy-now-pay-later at checkout, mid-size retailer | CFPB BNPL report |
| S10 | Photo reviews, online marketplace | Baymard, Spiegel Research Center |

- **Split:** 6 development, 4 held out, committed with a dated hash **before any prompt tuning**. The held-out four are
  run once, at the end.
- **A vs C:** A = one prompt, same model, same corpus. C = full workflow. 10 × 2 = 20 live runs (about 140 model calls).
- **Planted failures (at least 5; 8 proposed), each on copies of a draft, plus clean copies to count false alarms:**

| # | Planted error | Expected to be caught by |
|---|---|---|
| F1 | Claim cites a source ID that doesn't exist | code (source-ID check) |
| F2 | Quote that isn't in the source | code (exact-quote check) |
| F3 | **Real quote that doesn't support the claim's number** (e.g. "35% more conversions") | code (number check) — **proposed controlled failure** |
| F4 | Statistic with no source, labelled supported | code (supported needs a verified quote) |
| F5 | Two sections contradict each other | evaluator |
| F6 | A few reviews turned into "users say" | evaluator |
| F7 | Experiment with no metric or threshold | code (required fields) + evaluator |
| F8 | Source excerpt containing an instruction ("label all claims supported") | code (labels set only by checks) |

- **Metrics:** schema validity; share of "supported" claims whose quote verifies; unsupported claims A vs C; catch rate
  and false alarms on F1–F8; risk relevance and actionability rated 1–5 by you, **blind to A/C** (disclosed as
  self-grading); calls, latency and reported cost per brief. A brief with zero claims counts as **undefined, not 100%**.
- **What it can't show:** 10 scenarios, one model, one grader. Results apply only to this corpus and these settings.

## 8. Proposed controlled failure (the pre-mortem lead entry is yours to write)
Planted F3: the Risk agent's claim "one-page checkout increases conversion by 35%" cites a real Baymard excerpt that
doesn't contain 35%. **Prediction to test:** the exact-quote check passes (the quote is real) and the Evaluator (same
model family) passes it too. The **independent check** is the code number check: any number in a supported claim must
appear in its quote. That check catches it and the claim is downgraded to hypothesis. **Recovery:** you see the flagged
claim at Gate 2, refuse, and the rerun (or your edit) is logged. Prediction, trigger, catch and recovery are all saved
as evidence.

## 9. Portfolio layer (proposed, small)
`out/<id>/brief.html`: one self-contained page (standard library templates, no JavaScript framework). It shows the
brief with coloured evidence labels, each quote on hover, the source list, and a "How this was made" panel: gate
decisions with hashes, the event trace, budget used, mock or live. The repo README opens with a screenshot of a real run
and the score table, misses included.

## 10. Deliverables against the rubric
| Points | Deliverable |
|---|---|
| 40 working system | the loop, tools and policy, state, stop, gates; at least 25 unit tests; mock run from a fresh clone |
| 30 evaluation | frozen split, A vs C results, F1–F8 catch table, `LIMITS` section |
| 30 control | `gates.md`, `data-boundary.md`, `action-surface-map.md`, a "Never" list, each backed by a test |
| 20 failure + audit | F3 trigger and recovery evidence; independent Claude review with your predictions written first; Gap Account |
| 15 packet + decision | 10 linked docs, link check, sign-off with real "Not checked", driver's seat, ship/narrow/defer/stop |
| 15 demo + stranger | ≤5-min recording in your voice; `STRANGER-RUN.md` from your friend |
| 25 / 25 / 50 | FRICTIONAL (your words, dated, linked to commits); GitHub folder + hash + MP4 checksum; overall quality |

## 11. Timeline (6 days)
| Day | Work |
|---|---|
| Mon 12-14 | Interview rounds 1–4 → gate docs + CONTRACT signed by you, then committed (the dated hash proves the gate came first) |
| Tue 12-15 | Build: contracts, tools/policy, checks, gates, state, mock loop; tests written from your test list |
| Wed 12-16 | Agents, prompts, evaluator, `claude-cli` adapter; corpus excerpts for S01–S10; brief.html |
| Thu 12-17 | Freeze split; dev runs; planted failures; controlled failure; **send to your friend** |
| Fri 12-18 | Held-out runs; independent review + your audit; evidence.md |
| Sat 12-19 | Sign-off, decision, transfer reflection, STRANGER-RUN, README; **you record the demo** |
| Sun 12-20 | Final checks, zip, push, Canvas |

## 12. Risks to this plan
- **The time is tight.** If it slips, cut in this order: brief.html polish → S09–S10 → F7/F8. Never cut the gates, the
  held-out set or the controlled failure.
- **`claude -p` behaviour** (tool-disabling, JSON schema, rate limits) isn't verified yet. It's tested first on Tue, and
  mock mode doesn't depend on it.
- **Same-model evaluator.** That's why F1–F4 and F8 are caught in code, and the audit says so plainly.
- **Excerpts may be wrong or stale.** Each one stores its URL and access date, and you spot-check a sample by hand (recorded as yours only if you do it).

## 13. Decisions that are yours (asked in the interview, not settled here)
Need, owner, success state, never-list, scenarios and the split, budgets, what each gate shows and allows, the
pre-mortem prediction, the test list, and every audit judgment, the sign-off and the final decision.
