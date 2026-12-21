/**
 * Audit finding A-3 (2026-12-20): the loop checks the dollar budget once before `act`, but the Claude adapter's
 * `act` may take up to four model turns (it reads files before it edits), and the entry point never set the
 * adapter's per-act spend cap. So one act could spend several calls past the cap, against CONTRACT section 7
 * ("spend can exceed the cap only by that one call's overshoot"). The entry point now passes the configured reserve
 * as `maxUsdMicrosPerCall`: once an act has spent its reserve, no further turn starts, so every model call starts
 * while the run is still under its cap, and the cap can be passed only by the last call's own cost.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { ClaudeAgent, DEFAULT_MODEL, type MessagesClient, type ModelReply } from '../src/adapters/claude-agent';
import { usageToUsdMicros } from '../src/adapters/pricing';
import { runLoop } from '../src/loop';
import type { ActInput } from '../src/types';
import { V1, untrusted } from './support/builders';
import { FakeIds } from './support/fakes';
import { makeWorld } from './support/world';

const usage = { input_tokens: 1000, output_tokens: 200 };
/** What one stub model call costs. */
const C = usageToUsdMicros(DEFAULT_MODEL, usage);

const actInput = (): ActInput => ({
  runId: 'run_0001', step: 1, sandboxId: 'sbx_1', workingBranch: 'a11yproof/run_0001', previousFailures: [],
  violation: { key: V1.key, ruleId: V1.ruleId, impact: V1.impact, pageUrl: V1.pageUrl, target: V1.target, html: V1.html, failureSummary: V1.failureSummary },
  readFile: async () => untrusted('<p>x</p>', 'repo:index.html'),
});

/** A model that picks the first eligible violation, then only ever asks to read a file. */
function readingModel() {
  let calls = 0;
  let acts = 0;
  const client: MessagesClient = {
    messages: {
      create: async (params) => {
        calls += 1;
        const tools = (params as { tools: { name: string }[] }).tools.map((t) => t.name);
        if (tools.includes('choose_violation')) {
          return { content: [{ type: 'tool_use', id: `t${calls}`, name: 'choose_violation', input: { violationKey: V1.key } }], usage } as ModelReply;
        }
        acts += 1;
        return { content: [{ type: 'tool_use', id: `t${calls}`, name: 'read_file', input: { path: 'index.html' } }], usage } as ModelReply;
      },
    },
  };
  return { client, calls: () => calls, actCalls: () => acts };
}

async function run(o: { cap: number; reserve: number; perActCap: number | null }) {
  const m = readingModel();
  const w = await makeWorld({ config: { budget: { maxSteps: 5, maxUsdMicros: o.cap, reserveUsdMicrosPerModelCall: o.reserve } } });
  const agent = new ClaudeAgent({ client: m.client, ids: new FakeIds(), ...(o.perActCap === null ? {} : { maxUsdMicrosPerCall: o.perActCap }) });
  const result = await runLoop({ ...w.deps, agent }, w.config);
  return { m, w, result };
}

describe('one act cannot run past the dollar cap (A-3)', () => {
  it('the entry point passes the configured reserve as the per-act cap (a check of the source text)', () => {
    const cli = readFileSync(new URL('../src/cli/a11yproof.ts', import.meta.url), 'utf8');
    expect(cli).toContain('maxUsdMicrosPerCall: config.budget.reserveUsdMicrosPerModelCall');
  });

  it('the adapter alone: with the cap at one call, a reading act makes one call; with no cap it makes four', async () => {
    const input = actInput();
    const capped = readingModel();
    const a = await new ClaudeAgent({ client: capped.client, ids: new FakeIds(), maxUsdMicrosPerCall: C }).act(input);
    expect(capped.calls()).toBe(1);
    expect(a.usageUsdMicros).toBe(C);
    const open = readingModel();
    const b = await new ClaudeAgent({ client: open.client, ids: new FakeIds() }).act(input);
    expect(open.calls()).toBe(4);
    expect(b.usageUsdMicros).toBe(4 * C);
  });

  it('a cap of two and a half calls\u2019 worth: each follow-up turn starts only while under the reserve', async () => {
    const capped = readingModel();
    const input = actInput();
    const r = await new ClaudeAgent({ client: capped.client, ids: new FakeIds(), maxUsdMicrosPerCall: Math.floor(2.5 * C) }).act(input);
    // turns 1 and 2 start under the cap (0 and C spent), turn 3 starts at 2C < 2.5C, and then 3C >= 2.5C stops it
    expect(capped.calls()).toBe(3);
    expect(r.usageUsdMicros).toBeLessThan(Math.floor(2.5 * C) + C);
  });

  it('through the loop: before the fix the run ended 3 calls over its cap; with the reserve as the per-act cap it ends at most one call over', async () => {
    // decide costs C; the act pre-check needs C (used) + C (reserve) <= cap, so the act starts with exactly one reserve left
    const before = await run({ cap: 2 * C, reserve: C, perActCap: null });
    expect(before.m.actCalls()).toBe(4);
    expect(before.result.budget.usdMicrosUsed).toBe(5 * C);
    expect(before.result.budget.usdMicrosUsed - 2 * C).toBe(3 * C);

    const after = await run({ cap: 2 * C, reserve: C, perActCap: C });
    expect(after.m.actCalls()).toBe(1);
    expect(after.result.budget.usdMicrosUsed).toBeLessThanOrEqual(2 * C + C);
    expect(after.result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'dollars' });
    // the ledger shows every dollar charged, and nothing beyond what was spent
    const charged = after.w.ledger.ofType('budget_charged').filter((e) => e.source !== 'step').reduce((n, e) => n + e.usdMicros, 0);
    expect(charged).toBe(after.result.budget.usdMicrosUsed);
  });

  it('an exhausted budget: when the reserve no longer fits, no act call is made at all', async () => {
    const { m, result } = await run({ cap: 2 * C - 1, reserve: C, perActCap: C });
    expect(m.calls()).toBe(1); // the decide call only
    expect(m.actCalls()).toBe(0);
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'dollars' });
    expect(result.budget.usdMicrosUsed).toBeLessThanOrEqual(2 * C - 1);
  });

  it('existing accounting is unchanged: a run that never reaches the cap stops for its own reason and charges what it spent', async () => {
    const { m, result, w } = await run({ cap: 100 * C, reserve: C, perActCap: C });
    expect(m.calls()).toBeGreaterThan(0);
    expect(result.budget.usdMicrosUsed).toBeLessThanOrEqual(100 * C);
    const charged = w.ledger.ofType('budget_charged').reduce((n, e) => n + e.usdMicros, 0);
    expect(charged).toBe(result.budget.usdMicrosUsed);
  });
});
