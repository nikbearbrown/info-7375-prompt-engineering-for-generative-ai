# TraceCase Console — frontend architecture proposal

**Status: proposal. Nothing built yet.** Written 2026-12-17, before any code, in the same
contract-first order the rest of this project uses.

This does not touch the evaluation, the frozen prompts, the gate, or any historical evidence. It
adds two things that did not exist: a read-only HTTP adapter over the files already on disk, and a
React client that reads it.

---

## 1. What is actually on disk

Everything below was read out of the repository today. It is the entire data surface the UI has to
work with, and it is the reason several screens will look thinner than a portfolio dashboard
usually does.

**18 run folders** in `evidence/runs/`. One `replay`, seventeen `ollama` (`qwen2.5:7b`):

| group | runs | notes |
|---|---|---|
| `demo-integration` | 1 | replay adapter, the offline fixture |
| `dev-*-a1` | 11 | the scored development batch, experiment A |
| `dev-stale-cache-01-live*` | 6 | the live-model attempt history, `-live` through `-live-06` |

Four of the six live runs failed, and they are preserved on purpose: `tool_error` after 3 steps,
`step_budget` at 12 steps, `step_budget` at 8, `step_budget` at 8, then two that reached
`supported`. **The UI shows all six.** A run history that hides its four failures is the kind of
dashboard this project exists to argue against.

Each run folder carries:

```
manifest.json     run_id, scenario_id, started/ended, model_adapter, steps_used,
                  step_budget, stop_reason, tool_calls[], evidence_count, exit_code
steps.json        per step: thought, kind, tool, allowed, evidence_added[],
                  and a 21-key telemetry object (prompt_chars, prompt_tokens,
                  input_token_ceiling, truncated, latency_s, load/prompt_eval/eval
                  durations, served_by, evidence_included_full/ref/omitted, ...)
run-config.json   adapter, model, num_ctx, num_predict, temperature, seed,
                  budgets, repeats_suppressed, any_step_truncated
draft.json        proposal_id, diagnosis, action{name,target,params}, claims[]
claims.json       claim_id, text, cites[], citation_status, support_label
evidence.json     records: evidence_id, kind, source, locator, observed_at,
                  content, sha256
proposal.json     + evidence_version, world_version, fingerprint, built_at
logs/ traces/ deploys/   the raw bytes every locator resolves against
```

**`evidence/approvals/gate-log.jsonl`** — 19 entries. Only `show` and `refused/show`. **No
`approve` and no `release` have ever been recorded.** Three of the entries are the fabricated
`demo-integration` refusals from C-012, still in the log because an append-only log does not get
tidied.

**`faults/catalogue.json`** — 18 scenarios, each with `scenario_id`, `title`, `family`,
`true_cause`, `answerable`, `split` (11 dev / 7 held-out), `deliberate_failure`.

**`results/` is empty.** The baseline arm has never run. `eval/labels/` holds a template and a
how-to and no scored labels.

**The harness runs clean but mostly unscored.** `--split dev --experiment A --run-manifest …`
reports 11 of 11 scenarios matched, 18 of 18 claims citation-verified, **claim support unscored**,
diagnosis 10 unscored / 1 answerable-abstention, 11 runs clean on truncation, baseline not
reported. (`--experiment A` is required; without it the manifest matches nothing and every
scenario reports "no run". The adapter must not forget that flag.)

### What this means for the design

Three of the seven screens have little or nothing real to show: the baseline comparison has no
data, the approval center has no approvals, and two of the three numbers are unscored. A generic
dashboard fills that space with plausible-looking figures. **This one renders the absence as a
first-class state**, and that is the most interview-legible thing in the whole build: it is easy to
make a chart, and rare to make a UI that refuses to.

---

## 2. Architecture

```
final-project/
  api/                     NEW — read-only HTTP adapter, Python stdlib only
    __init__.py
    server.py              http.server, binds 127.0.0.1 only
    reader.py              pure functions: disk -> JSON-able dicts
    provenance.py          labels every payload with its origin
  web/                     NEW — the client, fully isolated
    package.json           no Python here, no Node anywhere else
    vite.config.ts         dev proxy /api -> 127.0.0.1:8787
    src/
  agent/ eval/ tracecase/  UNCHANGED
```

### The API adapter

Python **standard library only**, matching the rest of the project — `http.server` plus `json`. No
Flask, no FastAPI. It is ~300 lines and it means the repo still runs on a clean checkout with no
pip install.

Three rules enforced in code, each with a test:

1. **It imports nothing that writes.** `agent.checker`, `agent.policy`, `agent.fingerprint`, the
   pure `gate._assemble`, `gate.evidence`, and `tracecase.changedemo.status` — all read-only.
   `gate.show`, `gate.approve`, `gate.release`, `changedemo.plant` and `changedemo.restore` are
   **not importable from `api/`**, asserted by a test that greps the module's own namespace.
2. **Every handler is GET.** `POST`/`PUT`/`DELETE` return 405 unconditionally, before routing.
3. **It binds `127.0.0.1`.** Not `0.0.0.0`. An evidence browser that answers the local network is a
   different threat model than the one this project reasoned about.

A fourth rule, checked the same way the suite already checks the gate log: a test hashes
`evidence/` before and after exercising every endpoint and asserts the digest is unchanged.

### Endpoints

| route | returns |
|---|---|
| `GET /api/health` | adapter version, project root, counts, `read_only: true` |
| `GET /api/scenarios` | the 18 catalogue entries + which runs exist per scenario |
| `GET /api/runs` | one summary row per run: manifest + provenance + gate state |
| `GET /api/runs/:id` | manifest, run-config, draft, claims, proposal |
| `GET /api/runs/:id/steps` | steps.json with telemetry, unmodified |
| `GET /api/runs/:id/evidence` | all records, with `cited_by[]` joined in |
| `GET /api/runs/:id/evidence/:ev` | record + **live bytes re-read from disk** + live sha256 + `verified\|mismatched\|missing` |
| `GET /api/runs/:id/gate` | approved vs live fingerprint, the four hash inputs, window state, per-citation status |
| `GET /api/runs/:id/controlled-failure` | `plant.json` + `history.jsonl` if present |
| `GET /api/gate-log` | the 19 entries, with the three C-012 entries flagged |
| `GET /api/evaluation` | the frozen harness report (see §6) |
| `GET /api/provenance` | the data-origin manifest the UI badges everything from |

`/api/runs/:id/gate` is the interesting one: it calls `gate._assemble` (pure, extracted in C-012
precisely so that reading does not write) and `changedemo.status`, so the browser sees the same
recomputation `gate.release` would do, **without** the ability to release.

### Client stack

| choice | why |
|---|---|
| React 19 + TypeScript 5 (strict) + Vite 7 | Node 26 / npm 11 are installed and current |
| Tailwind CSS v4 | CSS-first config, design tokens live in one `@theme` block |
| TanStack Query | polling, cache invalidation, and honest `loading / error / empty` states for free |
| React Router v7 | plain declarative routes; no framework, no SSR, no server |
| `lucide-react` | the icon set asked for |
| Radix UI primitives | accessible dialog/tooltip/tabs/popover, styled locally — not a full shadcn install |
| Recharts | four charts, no more (see §4) |
| `motion` | ~6 named transitions, all respecting `prefers-reduced-motion` |
| `cmdk` | ⌘K palette to jump between 18 runs and 18 scenarios — genuinely needed at this data size |
| Vitest + Testing Library, Playwright | component tests and navigation/responsive tests + screenshots |

Fonts are **self-hosted** via `geist` and `@fontsource-variable/inter` npm packages. No Google
Fonts, no CDN at runtime: this project's whole claim is that it runs offline, and a UI that
silently needs the network to render text would undercut it.

---

## 3. Navigation

A collapsible left rail, 240px expanded / 56px collapsed, state persisted. Seven destinations,
grouped so the shape of the workflow is visible in the nav itself:

```
TRACECASE                        ⌘K

  Overview                 /
  ────────────────────────────────
  INVESTIGATE
  Investigations           /runs
  Evidence explorer        /evidence
  ────────────────────────────────
  DECIDE
  Approval center          /approvals
  Audit history            /audit
  ────────────────────────────────
  MEASURE
  Evaluation               /evaluation
  ────────────────────────────────
  [ replay · live · offline ]      ← persistent environment badge
```

`/runs/:run_id` is the detail page and is reached from Investigations, from Overview, from the
Approval center and from the palette.

The footer badge is permanent and reads the live state: which adapter the selected run used,
whether Ollama is currently reachable, and `OFFLINE` when it is not. It is never decorative.

---

## 4. Visual system

Dark charcoal, one accent, no gradients.

```css
@theme {
  /* surfaces — four steps, not eight */
  --color-bg:        #0A0B0D;   /* app background */
  --color-surface:   #121316;   /* panels */
  --color-raised:    #17191D;   /* hover, selected rows */
  --color-overlay:   #1C1F24;   /* dialogs, popovers */
  --color-border:    #24262B;   /* 1px hairline, the only divider */
  --color-border-str:#31343A;   /* focus, active edges */

  /* text */
  --color-fg:        #E8EAED;
  --color-fg-muted:  #9AA1A9;
  --color-fg-faint:  #686E76;

  /* the one accent */
  --color-accent:    #2E7DFF;
  --color-accent-hv: #4C90FF;
  --color-accent-bg: #2E7DFF14;

  /* state — earned, never decorative */
  --color-verified:  #2DD4A7;
  --color-mismatch:  #F0A020;
  --color-refused:   #F0574E;

  --font-sans: "Geist", ui-sans-serif, system-ui;
  --font-mono: "Geist Mono", ui-monospace, monospace;
}
```

**Typography.** Geist for the interface, **Geist Mono for every piece of technical data without
exception** — run ids, hashes, locators, tool names, log bytes, timestamps, token counts. If it
came out of a file, it is monospace. That one rule does most of the work of making it read like a
developer tool rather than a product page.

Scale: 11px uppercase `tracking-[0.08em]` labels, 13px body, 13px mono data, 15px section heads,
20px page titles. Nothing larger. No hero type.

**Spacing.** 4px base; 8 / 12 / 16 / 24 / 32 only. Panels get `p-4`, page gutters `px-6`, section
gaps `gap-6`.

**Borders and elevation.** 1px `--color-border`, radius 6px (8px for dialogs). **No shadows** below
the overlay layer — depth comes from the four surface steps. This is the single biggest difference
from a generic dark dashboard, which reaches for `shadow-xl` and 16px radii.

**Motion.** Six transitions, named and reused: rail collapse 180ms, drawer slide 220ms, row hover
100ms, tab underline 150ms, fingerprint-state change 400ms, skeleton shimmer 1.2s. All
`cubic-bezier(0.2, 0, 0, 1)`. All disabled under `prefers-reduced-motion`.

**The unscored treatment.** The project's central rule is that three numbers never merge and that
unscored is not a pass. So *unscored is a visual state, not a missing value*: a diagonal hatch on
`--color-surface`, `--color-fg-faint` text reading `UNSCORED`, and **no number at all**. It is
never grey-green, never 0%, never a half-filled bar. A reviewer should be unable to misread it at a
glance from across a room.

**Charts — four, and that is the budget.** Step latency per run (bar), prompt chars against budget
and tokens against ceiling (stacked horizontal, one row per step), evidence retention under MS-1
(paired bars), citation status distribution (a single stacked bar, not a donut). Everything else is
a table. There are no sparklines for decoration, no area fills, no gauges.

---

## 5. The investigation detail page

The centerpiece. One route, `/runs/:run_id`, four regions.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ stale-cache-01 · Stale price served after a TTL change      [live·qwen2.5:7b]│
│ dev-stale-cache-01-live-06   supported   exit 0   123.6s   6/8 steps         │
├────────────┬──────────────────────────────────┬──────────────────────────────┤
│ TIMELINE   │  STEP 3 · query_traces           │  EVIDENCE  ev-0055           │
│            │                                  │                              │
│ 1 read_logs│  "I should look at the trace to  │  trace_span · service/api    │
│   +50 ev   │   see whether the cache was hit" │  locator:                    │
│ 2 read_dep │                                  │    trace_id 531f17a640ff5bbe │
│   +3 ev    │  args { }                        │    span_id  58d7ba41         │
│ 3 query_tr │  ──────────────────────────────  │                              │
│   +5 ev  ◀ │  returned 5 records              │  recorded 2bb15e8ba2b3…      │
│ 4 ⟲ repeat │  ──────────────────────────────  │  live     2bb15e8ba2b3…      │
│   suppress │  TELEMETRY                       │  ● verified                  │
│ 5 read_logs│  prompt   2 639 / 12 185 ch ▓░░░ │                              │
│ 6 conclude │  tokens     717 / 7 168     ▓░░░ │  { "attrs": {                │
│            │  latency   4.09s  (eval 2.67s)   │      "cache.hit": true,      │
│            │  truncated no                    │      "cache.age_s": 2641,    │
│            │  omitted   0 of 0                │      "cache.key":            │
│            │                                  │        "price:SKU-4821",     │
│            │  ╔═ PROPOSAL pr-0001 ═════════╗  │      "value": "19.99" } }    │
│            │  ║ price cache TTL increased  ║  │                              │
│            │  ║ to 3600s in the last deploy║  │  cited by cl-001             │
│            │  ║                            ║  │                              │
│            │  ║ cl-001 cache hit  [ev-0055]║  │                              │
│            │  ║ cl-002 TTL raised [ev-0052]║  │                              │
│            │  ║ action revert_deploy dp-0002  │                              │
│            │  ╚════════════════════════════╝  │                              │
├────────────┴──────────────────────────────────┴──────────────────────────────┤
│ FINGERPRINT  diagnosis ✓  action ✓  evidence_version ✓  world_version ✓      │
│              approved 1840cf232a7c…   live 1840cf232a7c…   ● MATCH           │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Left rail — the timeline.** One row per step, showing the tool, the evidence delta, and a 2px
latency bar scaled across the run. Repeat-suppressed steps render with a `⟲` and a muted row:
`-live-06` has one, and surfacing it is the point — it is the mechanism that stopped the loop
spinning. Selecting a step drives the centre.

**Centre — the step, then the proposal.** The model's own `thought` verbatim, the tool call with
its real args, the record count, and the telemetry panel. The two budget bars are the honest
version of a "context usage" widget: prompt chars against the 12,185 budget, prompt tokens against
the 7,168 ceiling, with the truncation verdict spelled out as `no` / `yes` / `unknown` — three
states, because `agent.model.was_truncated` genuinely returns three.

The proposal block sits below, always visible. Citation chips are the primary interaction: click
`[ev-0055]` and the right drawer resolves it.

**Right drawer — evidence resolution.** Locator, recorded sha256, **live sha256 re-read from disk
on every request**, the resolved bytes pretty-printed, and which claims cite it. For a `log_line`
the surrounding lines render with the cited line highlighted, so a citation is visibly a pointer
into a file rather than a quotation.

**Bottom strip — the fingerprint.** Pinned. Four inputs, one hash. In the normal state all four are
`✓` and the two hashes match. This strip is where the controlled failure happens, below.

Three honest states this page must handle, all of which exist in the real data:

- **`-live`**: 3 steps, `tool_error`, 3 records, no proposal. The page renders the timeline and an
  explicit "no proposal — the run stopped at step 3" panel. Not an empty card.
- **`-live-02`**: 12 steps, `step_budget`, and a 61-minute wall clock that is mostly machine sleep.
  The duration shows **wall 4100s / model 420s** side by side, because reporting one number there
  would be the exact mistake C-011 was written about.
- **`dev-slow-query-01-a1`**: `insufficient_evidence`, exit 1. The agent abstained. Rendered as a
  legitimate outcome with its own treatment, not as a failure.

---

## 6. Making the controlled failure visible

This is the sequence a reviewer should be able to follow without explanation, and the fingerprint
strip is the whole device.

**State 1 — approved.** Four inputs `✓`, approved and live hashes identical, strip edge
`--color-verified`. A window countdown ticks beside it.

**State 2 — evidence changes.** He runs `python3 -m tracecase change-demo dev-stale-cache-01-live-06`
in the terminal. The UI polls `/api/runs/:id/gate` every 2s. Within two seconds:

- `evidence_version` flips `✓ → ✗` and animates to `--color-mismatch`; the other three stay `✓`
- the live hash changes character by character into `21b4146f54ff…` and turns `--color-refused`
- the strip edge turns red and the state reads **`INVALID — approval no longer applies`**
- in the evidence drawer, `ev-0055` flips `verified → mismatched`, and the recorded and live
  sha256 render as a two-line diff
- a banner names exactly what moved: *one cited locator, `traces/531f17a640ff5bbe.json`, span
  `58d7ba41`* — read from `plant.json`, not guessed

**State 3 — why a fresh review is required.** An explainer panel, built from real values, not prose:
the fingerprint is `sha256(diagnosis + action + evidence_version + world_version)`; the approval was
signed against `1840cf232a7c`; the live state hashes to `21b4146f54ff`; the signature was bound to
the first and cannot transfer to the second. It names what the gate does *not* do — it makes no
attempt to decide the change was benign.

**State 4 — the refusal.** He runs `gate release`, which refuses. The new `refused/release` entry
appears in the audit stream within one poll, and the UI shows the actual message:
`state changed since approval: approved …, now …. Nothing released; collect again, propose again,
approve again.`

**State 5 — restore.** `change-demo --restore` returns the bytes, the strip goes green, and the
history panel shows both events from `history.jsonl`.

Terminal on one side, browser on the other. **Every write in that sequence happens at the
terminal.** The browser never plants, never approves, never releases. That is a deliberate feature
of the demo rather than a limitation of it, and I would say so on the screen.

---

## 7. The other six screens

**Overview.** Not a KPI wall. Four honest counters (18 scenarios / 18 runs / 0 approvals recorded /
0 releases), the run history as a compact table including the four failures, the current gate state
if any proposal is live, and a "what is not measured yet" panel listing baseline-not-run,
claim-support-unscored, diagnosis-unscored. The absences are given the same visual weight as the
counts.

**Investigations.** Table of all 18 runs: scenario, run id, adapter badge, steps used / budget,
evidence count, stop reason, exit code, duration (wall and model), and whether a proposal exists.
Filter by split, adapter, stop reason. Sortable. Dense — 32px rows.

**Evidence explorer.** All records across all runs, searchable by content and filterable by kind,
severity, source, and cited/uncited. Its most useful column is **cited** — for `-live-06` it
immediately shows that 56 of 58 records were collected and never cited, including `ev-0057`, the
only record carrying both prices. That is the finding from the gate review, made visible as a
property of the data instead of a sentence in a document.

**Approval center.** Today it has nothing to show, so it shows that: pending proposals (currently
one, `-live-06`), window countdown, the four hash inputs, and the exact terminal command to run —
copyable, with a short note on why there is no button. If approvals existed it would list them;
there are none, and it says `no approval has ever been recorded` rather than rendering an empty
table.

**Evaluation.** Three panels that physically cannot be averaged, because they are three panels:
citation validity `18 of 18 verified` (real, from code), claim support `UNSCORED` (hatched),
diagnosis `10 unscored · 1 abstention on an answerable scenario` (hatched, with the abstention
shown separately since the harness is explicit that those are never correct). Baseline arm renders
as `NOT RUN`. Below: the context telemetry table, the freeze fingerprint, and the harness's own
`problems[]` list printed verbatim — a results screen that shows the three complaints the harness
makes about its own inputs is more credible than one that does not.

**Audit history.** The 19 gate-log entries as a stream, grouped by run, each expandable to raw
JSON. The three C-012 entries are marked with an amber rule and a note: *fabricated by a test run,
retained because the log is append-only — see C-012*. A log that displays its own contamination is
worth more than a clean one.

---

## 8. Build order

Depth before breadth, as asked.

**Phase 1 — the spine.** `api/` with its four safety tests, the Vite app, design tokens, the shell
with collapsible nav, Investigations, and the full investigation detail page including the
fingerprint strip. Playwright screenshots at 1440 / 1024 / 768 / 390.

**Phase 2 — the demonstration.** Evidence explorer with the cited/uncited column, approval center,
the live-polling controlled-failure sequence, command palette.

**Phase 3 — the measurements.** Overview, Evaluation, Audit history.

Phase 1 is the interview artifact. If only Phase 1 ships it is still a complete, defensible thing.

### Running it

```bash
npm --prefix web install          # once, needs network
python3 -m api.server             # :8787, stdlib only, read-only
npm --prefix web run dev          # :5173, proxies /api
```

Wrapped in `scripts/dev-ui.sh` so it is one command. The Python suite, the CLI, and the offline
workflow are untouched — `python3 -m unittest` still passes with no Node installed, and
`verify_suite.py` keeps its floor.

### What I will not do

- No write endpoint, of any kind, for any reason.
- No browser approval. The gate refuses a non-tty on purpose; routing around that through a local
  server would defeat the one control this project is actually about. If you want browser approval
  later it needs its own design review, as you said.
- No change to `agent/`, `eval/`, the frozen prompts, the catalogue, or any run folder.
- No fabricated figures, no placeholder incidents, no seeded "recent activity".

This gets recorded as **C-014** in `docs/CONTRACT-CHANGES.md` before Phase 1 lands: the contract
names no UI, and adding one without declaring it would be the first undeclared deviation in the
project.

---

## 9. Decisions I need from you

1. **Evaluation data source.** I propose the API reads a *frozen report file* that the existing CLI
   writes to `results/`, rather than invoking the harness on request. Reason: running the harness
   is a write, and I want the adapter to have no write path at all. The cost is that the Evaluation
   screen is only as fresh as the last `python3 -m eval.harness … --out results/…`.
2. **Scope before review.** Phase 1 only, then you look at screenshots and redirect — or all three
   phases straight through.

Nothing here is started. Nothing is pushed.

---

## 10. As built — Phase 1, 2026-12-17

Both decisions in §9 were taken: the evaluation screen will read a **frozen report file**, and
**Phase 1 was built and stopped for review**.

### What exists

| piece | state |
|---|---|
| `api/` read-only adapter | 13 GET routes, stdlib only, 57 tests |
| `web/` client | React 19 · TS strict · Vite 7 · Tailwind v4, 22 component tests, 17 Playwright tests |
| Investigations | all 18 runs, filterable, sortable |
| Investigation detail | timeline, step detail, telemetry, proposal, citations, evidence drawer, fingerprint strip |
| Overview, Evidence explorer, Approval center, Audit history, Evaluation | **not built**, shown in the nav as `soon` |

### Three things the build changed from the plan

**1. The plan said two outcomes; the data has three.** A run can conclude and still be refused by
the gate. Three did — `exhausted-connection-pool-01`, `exhausted-connection-pool-02` and
`-live-05`, all `action_not_grounded`. "13 concluded · 10 gate-ready · 3 refused by the gate ·
5 stopped without a conclusion" replaced a binary that would have made a refusal look like a run
that gave up. The gate refusing is the gate working.

**2. `-live-02` cannot report model time, so it does not.** §5 promised "wall 4100s / model 420s
side by side". The 420s was *my analysis*, not a measurement: that run predates per-step
telemetry and the file carries no latency at all. The UI reports `model not recorded` and surfaces
the sleep where it actually is — in the gaps between step timestamps, 2,904s then 884s, labelled
as wall gaps rather than latency. Back-deriving the number would have been the same mistake C-011
was written about, committed a second time in a nicer font.

**3. The controlled-failure sequence was already live when the page was first rendered.** §6
described five states to demonstrate. By the time the UI existed, Ashwin had run the whole
sequence at a terminal — approve at 17:10:24Z, plant at 17:11:30Z, release refused at 17:11:38Z —
so the detail page's *default* state for `-live-06` is the invalid one, built from `plant.json`
and the live recomputation rather than from a scripted demo.

### Two test-suite corrections the controlled failure forced

Neither was a frontend problem; both were found because the frontend needed the tree in a state
the suite had assumed away.

- `TheToolMustNotTouchTheRealTree` asserted an *absolute* state — no plant present, fingerprint
  matching. A deliberate plant made by a person failed it. The test's actual subject is whether
  the suite misbehaves, so it is now differential against a snapshot taken at import.
- Four test classes copy `-live-06` as a fixture and broke when its cited span stopped matching.
  `tests/runfixture.py` now un-plants the copy using the pristine sources `change-demo` keeps.

### Verified

880 Python tests on 3.9 and 3.12 · `verify_suite` OK · claimcheck 432 links, 0 broken · 22 Vitest
· 17 Playwright across 1440 / 1024 / 768 / 390 with zero horizontal overflow · `evidence/`
byte-identical before and after the whole suite · production build 344 kB JS (107 kB gzipped).

Screenshots in [docs/screenshots/](screenshots/).

---

## 11. As built — the refinement and Phase 2, 2026-12-17 (later)

Written after the supervisor reviewed Phase 1 and asked for a distinctive, premium interface
before the design went across every screen, plus the five remaining screens. Everything below is
what shipped, including the places where his direction and the project's constraints pulled
against each other.

### The brand

`web/src/components/Logo.tsx`. Three stacked bars read as a trace waterfall; the middle one is
cut short, drawn in the accent colour, and carries a filled dot — one span, singled out, cited.
Two brackets enclose it: the case. The whole product in one glyph, drawn on a 16-unit grid
with 1.5-unit strokes so it holds at 16px, which is the only size that matters in a rail.

It is drawn rather than borrowed. Nothing in it is another observability tool's mark with the
colours changed, which was the specific failure mode worth avoiding given the named references.

The wordmark is **TraceCase** in Geist 13.5px semibold with a tracked `console` beside it, and it
appears in exactly one place.

### What changed in the visual system

| | before | after | why |
|---|---|---|---|
| surfaces | 4 steps | **5** — `sunken` added | raw payloads and log context needed a well, not another panel |
| `--color-fg-muted` | `#9aa1a9` | **`#b0b6be`** | secondary text read as disabled; it is now a real second level |
| `--color-fg-faint` | `#686e76` | **`#7b828b`** | reserved for labels and metadata, never for a sentence |
| `--color-bg` | `#0a0b0d` | **`#08090b`** | one more step between the page and a panel |
| accent | `#2e7dff` | **`#3b82f6`** | less purple under the raised foreground |
| state colours | 3 | **4** — `spent` (`#a78bfa`) added | see below; spent needed a colour nothing else uses |
| rail | 224 / 56 px | **216 / 52 px** | a little back for the content column |

New component classes: `.well`, `.row` (hover by surface, never by movement — a dense list that
shifts under the pointer is noise), `.stat-value`, `.tnum`, `.rise`, `.pulse-line`.

### The outcome vocabulary, decided in one place

`web/src/lib/outcome.ts`, and this is the part worth defending. The console shows a run's state
in four places. If each read `stop_reason` and `has_proposal` for itself they would disagree
within a week, and each would look reasonable alone. So one function decides, and
`web/src/test/outcome.test.ts` pins the four distinctions that collapse most easily:

- **concluded is not gate-ready.** The agent reaching a diagnosis and the gate accepting it are
  different events. Three dev runs concluded and were then refused.
- **abstained is not failed.** Three held-out scenarios are recorded unanswerable precisely so an
  abstention can be correct. It is rendered in the verified colour, not a warning colour.
- **invalidated is not spent.** C-015. "Invalidated" sounds temporary. Spent is permanent.
- **a run folder is not an evaluation result.** See below.

Status badges: Gate-ready · Refused by gate · Concluded · Abstained · Out of steps · Out of time ·
Tool error, plus Evaluation run · Development record · Undeclared, plus Live · Invalidated ·
Spent · Expired · Released on approvals.

### The eighteen that are not the same eighteen

The supervisor's correction: *"The 18 historical investigation records must not be presented as
the 18 evaluation scenarios."* He was right and the fix is in the backend, not the styling —
a label the UI invents is a label the UI can get wrong.

`api/reader.run_selection()` reads `eval/RUN-MANIFEST.json` and gives every run one of three
declared states. `run_summary` carries it on every row; `overview` reports `runs`,
`runs_selected`, `runs_excluded`, `runs_undeclared` and `scenarios_with_a_selected_run` as
separate counts and will not let them be confused. **Absence of the manifest marks every run
`undeclared`, never `selected`** — the failure had to be safe in the right direction.

Eleven selected, seven preserved development records each with its stated reason, seven
catalogue scenarios with no run at all. Six tests in `tests/test_api.py` and four in
`e2e/console.spec.ts` fail if any of that silently merges again.

### Investigations, rebuilt

Metrics strip of six figures in place of the summary sentence. Search over run id, scenario,
title, family, diagnosis and action, focused with `/`. Two segmented filters: scope
(all / evaluation / development) and result. Sort by start, steps, evidence or wall time.

The table became a two-line list. **The outcome is now in the first 200 pixels**; the old table
put it past the right edge where a reader had to scroll to learn whether the run worked. Scenario
titles render in full — they were being clipped mid-clause. `e2e` asserts
`scrollWidth - innerWidth <= 0` at 1440 so this cannot regress.

### Evidence explorer, and a finding it is built around

The supervisor observed that the agent *"missed all 39 warning-level records"*. The console as
built could not have shown that: all 50 log records the agent collected are `info`, so a page
reporting collected evidence would have said "warnings: 0" and a reader would have concluded
there were none. There are 39.

So `run_evidence` now returns `available` — the level histogram of the log files in the run
folder, counted from disk, beside the histogram of what was collected. The page reads
**"0 / 39 warning records read · 39 never collected"**. The gap between the two columns is the
agent's reading, and it is the kind of thing a console exists to make visible rather than leave
to somebody who thinks to grep.

### Approvals

`GET /api/approvals`, derived from the append-only log, with four standings and the fourth is
why it exists: **spent**. It gets the purple nothing else uses, a sentence saying it can never be
used again, and the reason — restoring the evidence puts the fingerprint back and the approval
still fails, because a signature is bound to the state it was given.

The page cannot approve anything and says so. Moving approval into a browser would mean
reimplementing the gate's checks where a fetch could bypass them.

The reviewer's statement is quoted verbatim, never summarised.

### Audit history, Evaluation, Overview

**Audit history** shows all 22 gate events, newest first, with the four flagged entries kept and
their annotations and contract references shown. There is no delete affordance and the page says
why: *a log that gets tidied when its contents are inconvenient is worth nothing.*

**Evaluation** reads `results/dev-A.json`, generated today. Three panels that never touch: one
real number (18/18 citations verified), two hatched `UNSCORED` chips with no digit anywhere near
them. The missing baseline arm gets its own section stating it is the largest gap in the
evaluation rather than being omitted. An e2e test asserts exactly two `span.unscored` on the page.

**Overview** gives "Not measured" the same space as the figures, above the fold.

### What I did not do

- **No approval, release or restore button**, anywhere. The adapter still has zero write
  endpoints and `tests/test_api.py` still asserts every non-GET verb returns 405 before routing.
- **No change to evaluation logic, the frozen prompt, the rubric or any historical evidence.**
  The only files under `evidence/` that changed are two measurement files I wrote in
  `evidence/context/`; `evidence/runs/`, the gate log, the approvals and the controlled-failure
  store are byte-identical, checked by subtree digest.
- **No fabricated metric.** Every number on every screen comes from a file on disk.

### Verified

- `npx tsc -b --noEmit` clean · `npx vitest run` **37 passed** · `npx playwright test` **31 passed**
- Full-page screenshots at **1440px and 1024px** for all seven screens in `docs/screenshots/`,
  captured by `e2e/shots.spec.ts`, which also asserts no horizontal scroll at either width.
- `python3 -m unittest` **916 passed** · `scripts/verify_suite.py` OK · `scripts/claimcheck.py`
  0 broken links.
