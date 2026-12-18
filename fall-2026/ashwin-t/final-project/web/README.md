# TraceCase Console

A read-only interface over the evidence this project already produces. Declared as
[C-014](../docs/CONTRACT-CHANGES.md); the plan it was built from is
[docs/FRONTEND-PLAN.md](../docs/FRONTEND-PLAN.md).

**Seven screens, all built:** overview, investigations, investigation detail, evidence explorer,
approvals, audit history and evaluation. Nothing in the navigation is a placeholder.

Three things it will not do, by construction:

- **It cannot write.** Zero write endpoints; every non-GET verb returns 405 before routing, and
  the server refuses to bind anything but loopback. Approval and release are terminal commands
  and stay there.
- **It never runs the harness.** The evaluation screen reads a frozen JSON report from
  `results/`. A number shown here was produced by a command somebody ran.
- **It never invents a number.** Two of the project's three figures are human judgements nobody
  has made; they render as a hatched `UNSCORED` chip with no digit anywhere near them, because
  unscored is not a zero and not a pass.

## Running it

```bash
npm --prefix web install
```

Once, and it needs network. Everything after this runs offline — the fonts are self-hosted from
npm, nothing is fetched at runtime.

```bash
scripts/dev-ui.sh
```

Starts the adapter on `127.0.0.1:8787` and the console on `http://localhost:5173`. Or separately:

```bash
python3 -m api.server
```

```bash
npm --prefix web run dev
```

| command | does |
|---|---|
| `npm --prefix web run dev` | dev server on 5173, proxying `/api` |
| `npm --prefix web run build` | typecheck and production build into `web/dist/` |
| `npm --prefix web run typecheck` | TypeScript, strict, no emit |
| `npm --prefix web test` | component and vocabulary tests (Vitest, 37) |
| `npx --prefix web playwright test` | end-to-end against a live adapter (31) |
| `npx --prefix web playwright test e2e/shots.spec.ts` | re-capture `docs/screenshots/` at 1440px and 1024px |

The Python side is unaffected by all of it. `python3 -m unittest` passes with no Node installed.

## What it will not do

It has no write path. Not a disabled one — the adapter answers `405` to every verb but `GET` and
`HEAD`, before routing, and `tests/test_api.py` asserts that the writing functions are not even
importable from `api/`.

So **approval happens at a terminal**, and there is no button here for it. `gate.approve` refuses
a non-tty on purpose (CONTRACT 3.4): the check is on the channel, because an unattended pipe
cannot be told apart from the agent approving its own work. A local server with a button is that
pipe wearing a different hat. Same for `gate release` and for `tracecase change-demo`.

The intended way to use this during the controlled failure is terminal on one side, browser on
the other. The fingerprint strip polls every two seconds and reacts to what you type.

## Four distinctions it exists to keep apart

Decided once in `src/lib/outcome.ts` and pinned by `src/test/outcome.test.ts`, because four
screens show a run's state and if each decided for itself they would disagree within a week:

| | is not | because |
|---|---|---|
| **Concluded** | **Gate-ready** | the agent reaching a diagnosis and the gate accepting it are different events; three dev runs concluded and were refused |
| **Abstained** | **Failed** | three held-out scenarios are recorded unanswerable so that an abstention can be the correct output |
| **Invalidated** | **Spent** | invalidated sounds temporary; spent is permanent, and restoring the evidence does not revive it (C-015) |
| **A run folder** | **An evaluation result** | eighteen folders, eighteen scenarios, eleven selected — three different numbers that look like one |

## What it refuses to render

Four rules, each with a test in `src/test/honesty.test.tsx`:

- **`UNSCORED` has no number in it.** Two of this project's three numbers are human judgements
  against a frozen rubric, and nobody has made them. They are rendered as a hatched state, never
  as `0`, never as a grey bar, never as "pending".
- **Wall clock and model time never merge.** They disagreed by an hour once (C-011). Runs with no
  telemetry report model time as `not recorded` rather than having it back-derived, and the gaps
  between step timestamps are labelled as wall gaps, not latency.
- **Truncation has three states.** `no`, `yes`, and `not measured`, because
  `agent.model.was_truncated` genuinely returns three answers and a collapsed prompt reports a
  *low* token count.
- **Failed runs are listed.** Four of the six live runs never reached a proposal. They are in the
  table with everything else.

## Layout

```
src/
  lib/api.ts        every call, all GET, TanStack Query
  lib/types.ts      the adapter's shapes
  lib/format.ts     formatting rules that encode judgements
  components/
    Shell.tsx             collapsible rail, environment badge
    FingerprintStrip.tsx  four inputs, one hash, valid or invalid
    StepTimeline.tsx      the run as steps, wall gaps marked
    StepDetail.tsx        thought, call, telemetry
    ProposalBlock.tsx     diagnosis, claims, citation chips, action
    EvidenceDrawer.tsx    one record, resolved against disk now
    ui.tsx                primitives
  pages/
    Investigations.tsx    all 18 runs
    Investigation.tsx     the centrepiece
```

## Design

Dark charcoal in four surface steps, one accent (`#2E7DFF`), no gradients and no shadows below
the overlay layer. Geist for the interface and **Geist Mono for every piece of data that came out
of a file** — run ids, hashes, locators, tool names, log bytes, timestamps. Tokens are in
`src/index.css` under `@theme`; there is no second place to change a colour.
