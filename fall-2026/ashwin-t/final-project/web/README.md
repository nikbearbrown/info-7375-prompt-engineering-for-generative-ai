# TraceCase Console

A read-only interface over the evidence this project already produces. Declared as
[C-014](../docs/CONTRACT-CHANGES.md); the plan it was built from is
[docs/FRONTEND-PLAN.md](../docs/FRONTEND-PLAN.md).

**Phase 1 is what exists:** the investigations list and the investigation detail page. The
evidence explorer, approval center, audit history, evaluation and overview are Phases 2 and 3,
and the navigation shows them as not built rather than hiding them.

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
| `npm --prefix web test` | component tests (Vitest) |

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
