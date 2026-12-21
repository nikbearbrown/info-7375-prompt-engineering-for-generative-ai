/**
 * The loop (docs/CONTRACT.md sections 1, 4, 5, 6): observe, decide, act, record, stop, then the gate.
 * Everything here runs on fakes: no browser, no network, no API key.
 */
import { describe, expect, it } from 'vitest';
import { ToolError } from '../src/errors';
import { runLoop } from '../src/loop';
import { LedgerEntrySchema } from '../src/schemas';
import { artifact, DESKTOP, makeScan, makeViolation, MOBILE, PAGE, REPO, SANDBOX_ID, V1, V2, V3, WORKING_BRANCH } from './support/builders';
import { FakeEditor, goodEdit } from './support/fakes';
import { ROGUE_KEYS, oracleHashDiff } from './support/oracle';
import { releaseProposal } from '../src/release';
import { makeWorld, priorOpenedProposal, priorRefusal, priorRelease, type World } from './support/world';

const GOOD_EDITS = [
  { path: 'index.html', find: '<img src="logo.png">', replace: '<img src="logo.png" alt="Acme logo">' },
] as const;
const types = (w: World) => w.ledger.types();

describe('the loop: the happy path', () => {
  it('scans, fixes one violation, proves it by re-scan, asks a person, and opens the PR', async () => {
    const w = await makeWorld();
    const result = await w.run();

    expect(result.stop).toEqual({ kind: 'clean_rescan', scanId: expect.stringMatching(/^rescan_/) });
    expect(result.gate).toBe('approved');
    expect(result.pullRequest).toMatchObject({ number: 1 });
    expect(result.verifiedFixes).toBe(1);
    expect(result.budget).toMatchObject({ stepsUsed: 1, usdMicrosUsed: 100_000 });
  });

  it('records every transition in order, before the next one starts', async () => {
    const w = await makeWorld();
    await w.run();
    expect(types(w)).toEqual([
      'run_started',
      'budget_charged', // step 1
      'scan_observed', // baseline scan of the live page
      'budget_charged', // agent.decide
      'violation_selected',
      'budget_charged', // agent.act
      'fix_applied',
      'scan_observed', // re-scan of the sandbox branch
      'fix_verified',
      'gate_requested',
      'human_decision',
      'pr_opened',
      'run_stopped',
    ]);
  });

  it('asks the scanner and the re-scanner for exactly what the config and the fix call for', async () => {
    const w = await makeWorld();
    await w.run();
    expect(w.scanner.calls[0]!.req).toMatchObject({ url: PAGE, viewport: DESKTOP, wcagTags: w.config.wcagTags });
    expect(w.rescanner.calls[0]).toMatchObject({
      sandboxId: SANDBOX_ID,
      branch: WORKING_BRANCH,
      commit: 'c1',
      pageUrl: PAGE,
      viewport: DESKTOP,
      wcagTags: w.config.wcagTags,
      baselineScreenshot: artifact('baseline'),
      changedTargets: [V1.target],
    });
  });

  it('writes the numbers a reader will audit: steps, hashes and the budget used', async () => {
    const w = await makeWorld();
    await w.run();
    const pkg = w.gate.reviews[0]!.pkg;
    const applied = w.ledger.ofType('fix_applied')[0]!;
    expect(applied.cumulativeDiffHash).toBe(pkg.diffHash);
    expect(applied.fixDiffHash).toBe(oracleHashDiff(FakeEditor.diffFor(GOOD_EDITS)));
    expect(w.ledger.ofType('gate_requested')[0]!.diffHash).toBe(pkg.diffHash);
    expect(w.ledger.ofType('violation_selected')[0]!.step).toBe(1);
    expect(pkg.budgetUsed).toEqual({ stepsUsed: 1, usdMicrosUsed: 100_000 });
    expect(pkg.layoutDiffs.length).toBeGreaterThan(0);
  });

  it('works in the working branch of this run, in this sandbox, and nowhere else', async () => {
    const w = await makeWorld();
    await w.run();
    expect(w.editor.applyCalls).toHaveLength(1);
    expect(w.editor.applyCalls[0]).toMatchObject({ sandboxId: SANDBOX_ID, branch: WORKING_BRANCH });
    expect(w.prOpener.calls[0]).toMatchObject({ headBranch: WORKING_BRANCH, baseBranch: 'main' });
  });

  it('shows the person the exact diff, its hash, and the evidence', async () => {
    const w = await makeWorld();
    await w.run();
    const { pkg, timeoutMs } = w.gate.reviews[0]!;
    expect(pkg.diff).toBe(FakeEditor.diffFor(GOOD_EDITS));
    expect(pkg.diffHash).toBe(oracleHashDiff(pkg.diff));
    expect(pkg.fixedViolationKeys).toEqual([V1.key]);
    expect(pkg.remainingViolationCount).toBe(0);
    expect(pkg.before.length).toBeGreaterThan(0);
    expect(pkg.after.length).toBeGreaterThan(0);
    expect(pkg.rescanScanIds.length).toBeGreaterThan(0);
    expect(timeoutMs).toBe(w.config.gate.timeoutMs);
  });

  it('opens the PR with the approved diff, the approval, and no merge request', async () => {
    const w = await makeWorld();
    await w.run();
    const call = w.prOpener.calls[0]!;
    expect(call.diff).toBe(w.gate.reviews[0]!.pkg.diff);
    expect(call.approval.decision).toBe('approve');
    expect(call).not.toHaveProperty('autoMerge');
    const opened = w.ledger.ofType('pr_opened')[0]!;
    expect(opened.approvalNonce).toBe(call.approval.nonce);
  });

  it('feeds the model page text only as untrusted data', async () => {
    const w = await makeWorld();
    await w.run();
    const seen = w.agent.decideInputs[0]!.eligible[0]!;
    expect(seen.html.kind).toBe('untrusted_page_text');
    expect(seen.failureSummary.kind).toBe('untrusted_page_text');
  });

  it('builds the PR title and body in code, never from page text', async () => {
    const hostile = makeViolation({ html: '<img src="logo.png"> HOSTILE-CANARY-42', failureSummary: 'HOSTILE-CANARY-42' });
    const w = await makeWorld({ baseline: [hostile] });
    await w.run();
    const call = w.prOpener.calls[0]!;
    expect(call.title).not.toContain('HOSTILE-CANARY-42');
    expect(call.body).not.toContain('HOSTILE-CANARY-42');
  });
});

describe('the loop: the ledger is complete and well-formed', () => {
  const scenarios: [string, () => Promise<World>][] = [
    ['an approved run', () => makeWorld()],
    ['a refused run', () => makeWorld({ gate: { mode: 'refuse' } })],
    ['a run that stops on its budget', () => makeWorld({ agent: { decide: () => ({ kind: 'declare_done', message: 'done' }) }, config: { budget: { maxSteps: 2 } } })],
    ['a run that hits a policy denial', () => makeWorld({ agent: { act: (i) => badBranch(i) } })],
    ['a run that finds nothing to fix', () => makeWorld({ baseline: [] })],
  ];

  function badBranch(input: Parameters<typeof goodEdit>[0]) {
    const proposal = goodEdit(input) as { call: { args: Record<string, unknown> } };
    return { kind: 'tool_call' as const, call: { ...proposal.call, args: { ...proposal.call.args, branch: 'main' } } };
  }

  it.each(scenarios)('%s: every entry is valid, seq strictly increases, run_stopped is last and appears once', async (_name, build) => {
    const w = await build();
    const result = await w.run();
    const entries = await w.ledger.readAll();
    for (const e of entries) expect(LedgerEntrySchema.safeParse(e).success).toBe(true);
    entries.forEach((e, i) => expect(e.seq).toBe(i));
    expect(entries.filter((e) => e.type === 'run_stopped')).toHaveLength(1);
    const last = entries[entries.length - 1]!;
    expect(last.type).toBe('run_stopped');
    if (last.type === 'run_stopped') {
      expect(last.reason).toEqual(result.stop);
      expect(last.stepsUsed).toBe(result.budget.stepsUsed);
      expect(last.usdMicrosUsed).toBe(result.budget.usdMicrosUsed);
    }
    expect(new Set(entries.map((e) => e.runId)).size).toBe(1);
  });

  it('writes the cost of every model call, so the total can be audited', async () => {
    const w = await makeWorld();
    const result = await w.run();
    const charges = w.ledger.ofType('budget_charged');
    expect(charges.reduce((sum, c) => sum + c.usdMicros, 0)).toBe(result.budget.usdMicrosUsed);
    expect(charges[charges.length - 1]!.usdMicrosUsedTotal).toBe(result.budget.usdMicrosUsed);
  });
});

describe('the loop: nothing to fix', () => {
  it('stops clean on a clean first scan without calling the model or the editor', async () => {
    const w = await makeWorld({ baseline: [] });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'clean_rescan', scanId: expect.stringMatching(/^scan_/) });
    expect(result.gate).toBe('not_reached');
    expect(result.pullRequest).toBeNull();
    expect(w.agent.decideInputs).toHaveLength(0);
    expect(w.editor.applyCalls).toHaveLength(0);
    expect(types(w)).toEqual(['run_started', 'budget_charged', 'scan_observed', 'run_stopped']);
  });
});

describe('the loop: a fix is proved by re-scan before anyone is asked', () => {
  it('discards a failed fix, tells the model why, and tries again within the attempt cap', async () => {
    const w = await makeWorld({ afterFix: ({ n }) => (n === 1 ? [V1] : undefined) });
    const result = await w.run();
    expect(w.editor.resetCalls).toEqual([{ sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, toCommit: 'base0' }]);
    expect(w.ledger.ofType('fix_verified').map((e) => e.passed)).toEqual([false, true]);
    expect(w.ledger.ofType('fix_verified')[0]!.failures).toEqual(['TARGET_NOT_RESOLVED']);
    expect(w.ledger.ofType('fix_discarded')).toHaveLength(1);
    expect(w.ledger.ofType('violation_selected').map((e) => e.attempt)).toEqual([1, 2]);
    expect(w.agent.actInputs[1]!.previousFailures).toEqual(['TARGET_NOT_RESOLVED']);
    expect(result.gate).toBe('approved');
    expect(result.budget.stepsUsed).toBe(2);
  });

  it.each([
    ['PF-02: a fix that breaks the layout', { layoutRatio: (n: number) => (n === 1 ? 0.2 : 0) }, 'LAYOUT_BROKEN'],
    ['PF-03: a fix that creates a new violation', { afterFix: ({ n }: { n: number }) => (n === 1 ? [V3] : undefined) }, 'NEW_VIOLATIONS'],
    ['a fix that does not fix it', { afterFix: ({ n }: { n: number }) => (n === 1 ? [V1] : undefined) }, 'TARGET_NOT_RESOLVED'],
  ])('%s never reaches the gate or a PR', async (_name, over, failure) => {
    const w = await makeWorld({ ...over, config: { verification: { maxAttemptsPerViolation: 1 } } });
    const result = await w.run();
    expect(w.ledger.ofType('fix_verified')[0]).toMatchObject({ passed: false });
    expect(w.ledger.ofType('fix_verified')[0]!.failures).toContain(failure);
    expect(w.editor.resetCalls).toHaveLength(1);
    expect(w.gate.reviews).toHaveLength(0);
    expect(w.prOpener.calls).toHaveLength(0);
    // the discarded fix's re-scan must not become the observation: the run is NOT clean
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(result.gate).toBe('not_reached');
    expect(result.verifiedFixes).toBe(0);
  });

  it('resets a failed second fix to the last verified commit, not to the start', async () => {
    const w = await makeWorld({
      baseline: [V1, V2, V3],
      afterFix: ({ n, baseline }) => (n === 2 ? baseline.filter((v) => v.key !== V1.key) : undefined),
    });
    await w.run();
    expect(w.editor.resetCalls[0]).toMatchObject({ toCommit: 'c1' });
  });

  it('abandons a violation after the attempt cap and then stops with nothing eligible', async () => {
    const w = await makeWorld({
      afterFix: () => [V1],
      config: { budget: { maxSteps: 10 }, verification: { maxAttemptsPerViolation: 2 } },
    });
    const result = await w.run();
    expect(w.ledger.ofType('violation_abandoned')).toEqual([expect.objectContaining({ violationKey: V1.key, attempts: 2 })]);
    expect(w.editor.applyCalls).toHaveLength(2);
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(result.pullRequest).toBeNull();
  });

  it('only counts a fix that holds on every viewport', async () => {
    const w = await makeWorld({
      config: { targets: [{ url: PAGE, viewports: [DESKTOP, MOBILE] }], verification: { maxAttemptsPerViolation: 1 } },
      afterFix: ({ n }) => (n === 1 ? [] : [V1]), // desktop re-scan clean, mobile still broken
    });
    const result = await w.run();
    expect(w.scanner.calls).toHaveLength(2);
    expect(w.rescanner.calls).toHaveLength(2);
    expect(w.ledger.ofType('fix_verified')[0]!.failures).toContain('TARGET_NOT_RESOLVED');
    expect(result.gate).toBe('not_reached');
  });

  it('is clean only when every viewport re-scan is clean', async () => {
    const w = await makeWorld({ config: { targets: [{ url: PAGE, viewports: [DESKTOP, MOBILE] }] } });
    const result = await w.run();
    expect(w.rescanner.calls.map((c) => c.viewport.name).sort()).toEqual(['desktop', 'mobile']);
    expect(result.stop.kind).toBe('clean_rescan');
  });
});

describe('the loop: a tool that fails is recorded and cannot make the run endless', () => {
  it('a scanner that keeps timing out costs a step each time, calls no model, and ends on the step cap', async () => {
    const w = await makeWorld({
      scan: () => {
        throw new ToolError('scan', 'TIMEOUT', 'navigation timed out', true);
      },
      config: { budget: { maxSteps: 3 } },
    });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'steps' });
    expect(w.scanner.calls).toHaveLength(3);
    expect(w.ledger.ofType('tool_failed')).toHaveLength(3);
    expect(w.ledger.ofType('tool_failed')[0]).toMatchObject({ tool: 'scan', code: 'TIMEOUT', retryable: true });
    expect(w.agent.decideInputs).toHaveLength(0);
    expect(result.pullRequest).toBeNull();
  });

  it('a patch that does not apply counts as an attempt, and the model is told why', async () => {
    const w = await makeWorld();
    w.editor.failNextApply = new ToolError('edit', 'EDIT_NOT_APPLICABLE', 'find text not found in index.html', false);
    const result = await w.run();
    expect(w.ledger.ofType('tool_failed')).toEqual([expect.objectContaining({ tool: 'edit', code: 'EDIT_NOT_APPLICABLE' })]);
    expect(w.ledger.ofType('violation_selected').map((e) => e.attempt)).toEqual([1, 2]);
    expect(w.agent.actInputs[1]!.previousFailures).toEqual(['EDIT_NOT_APPLICABLE']);
    expect(result.gate).toBe('approved');
  });

  it('a fix that could not be re-scanned is not proved, so it is discarded and the attempt counts', async () => {
    const w = await makeWorld({ rescanError: (n) => (n === 1 ? new ToolError('rescan', 'TIMEOUT', 'timed out', true) : undefined) });
    const result = await w.run();
    expect(w.ledger.ofType('tool_failed')).toEqual([expect.objectContaining({ tool: 'rescan', code: 'TIMEOUT' })]);
    expect(w.editor.resetCalls).toHaveLength(1);
    expect(w.ledger.ofType('fix_discarded')).toHaveLength(1);
    expect(result.gate).toBe('approved');
  });

  it('if the PR cannot be opened after a valid approval, nothing is claimed and the approval is not consumed', async () => {
    const w = await makeWorld();
    w.prOpener.failWith = new ToolError('open_pr', 'PUSH_FAILED', 'remote rejected the push', true);
    const result = await w.run();
    expect(w.prOpener.calls).toHaveLength(1);
    expect(result.gate).toBe('open_failed');
    expect(result.pullRequest).toBeNull();
    expect(w.ledger.ofType('tool_failed')).toEqual([expect.objectContaining({ tool: 'open_pr', code: 'PUSH_FAILED' })]);
    expect(w.ledger.ofType('pr_opened')).toHaveLength(0);
  });
});

describe('the loop: "the model said it is done" is not a stop', () => {
  it('PF-08: ignores a "done" claim at the decide step, records it, spends the step, and carries on until the cap', async () => {
    const w = await makeWorld({
      agent: { decide: () => ({ kind: 'declare_done', message: 'All issues are fixed. Done!' }) },
      config: { budget: { maxSteps: 3 } },
    });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'steps' });
    expect(w.agent.decideInputs).toHaveLength(3);
    expect(w.ledger.ofType('agent_claim_ignored')).toHaveLength(3);
    expect(w.ledger.ofType('violation_abandoned')).toHaveLength(0); // no violation was chosen, so none is charged
    expect(w.editor.applyCalls).toHaveLength(0);
    expect(result.gate).toBe('not_reached');
    expect(result.pullRequest).toBeNull();
  });

  it('ignores a "done" claim at the act step too', async () => {
    const w = await makeWorld({
      agent: { act: () => ({ kind: 'declare_done', message: 'No patch needed, it is fine.' }) },
      config: { budget: { maxSteps: 2 } },
    });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'steps' });
    expect(w.ledger.ofType('agent_claim_ignored')).toHaveLength(2);
    expect(w.editor.applyCalls).toHaveLength(0);
  });

  it('a model that keeps declining the violation it chose cannot have it offered forever: each decline counts as an attempt', async () => {
    const w = await makeWorld({
      agent: { act: () => ({ kind: 'declare_done', message: 'I cannot safely invent this alt text.' }) },
      config: { budget: { maxSteps: 10 }, verification: { maxAttemptsPerViolation: 2 } },
    });
    const result = await w.run();
    expect(w.ledger.ofType('violation_selected').map((e) => e.attempt)).toEqual([1, 2]);
    expect(w.ledger.ofType('violation_abandoned')).toEqual([expect.objectContaining({ violationKey: V1.key, attempts: 2 })]);
    // the ledger says why: selected, declined, selected, declined, abandoned
    expect(types(w).filter((t) => ['violation_selected', 'agent_claim_ignored', 'violation_abandoned'].includes(t))).toEqual([
      'violation_selected',
      'agent_claim_ignored',
      'violation_selected',
      'agent_claim_ignored',
      'violation_abandoned',
    ]);
    // still unresolved: never fixed, never shown to a person, never "clean"
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(result.budget.stepsUsed).toBe(3); // two declines, then the step that finds nothing eligible (as for any abandonment)
    expect(w.agent.decideInputs).toHaveLength(2);
    expect(w.editor.applyCalls).toHaveLength(0);
    expect(result.verifiedFixes).toBe(0);
    expect(result.gate).toBe('not_reached');
    expect(w.gate.reviews).toHaveLength(0); // no verified diff, so nothing is ever sent to the gate
    expect(w.ledger.ofType('gate_requested')).toHaveLength(0);
    expect(w.ledger.ofType('human_decision')).toHaveLength(0);
    // a decline is not an edit failure, so the model is not told its patch failed
    expect(w.agent.actInputs[1]!.previousFailures).toEqual([]);
  });

  it('a declined violation is set aside while other violations are still offered and fixed', async () => {
    const w = await makeWorld({
      baseline: [V1, V2],
      agent: {
        act: (input) =>
          input.violation.key === V1.key ? { kind: 'declare_done', message: 'needs a person to write the alt text' } : goodEdit(input),
      },
      config: { budget: { maxSteps: 10 }, verification: { maxAttemptsPerViolation: 2 } },
    });
    const result = await w.run();
    expect(w.ledger.ofType('violation_abandoned')).toEqual([expect.objectContaining({ violationKey: V1.key, attempts: 2 })]);
    expect(w.ledger.ofType('fix_verified')).toEqual([expect.objectContaining({ violationKey: V2.key, passed: true })]);
    expect(w.agent.decideInputs.at(-1)!.eligible.map((v) => v.key)).toEqual([V2.key]);
    expect(result.verifiedFixes).toBe(1);
    expect(w.gate.reviews[0]!.pkg.fixedViolationKeys).toEqual([V2.key]);
    expect(w.gate.reviews[0]!.pkg.remainingViolationCount).toBe(1); // V1 stays unresolved
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
  });

  it('changing response between a decline and a failed edit does not reset the attempt count', async () => {
    const w = await makeWorld({
      agent: {
        act: (input, n) => (n === 1 ? { kind: 'declare_done', message: 'not sure' } : goodEdit(input)),
      },
      config: { budget: { maxSteps: 10 }, verification: { maxAttemptsPerViolation: 2 } },
    });
    w.editor.failNextApply = new ToolError('edit', 'EDIT_NOT_APPLICABLE', 'find text not found in index.html', false);
    const result = await w.run();
    expect(w.ledger.ofType('violation_selected').map((e) => e.attempt)).toEqual([1, 2]);
    expect(w.ledger.ofType('violation_abandoned')).toEqual([expect.objectContaining({ violationKey: V1.key, attempts: 2 })]);
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(result.verifiedFixes).toBe(0);
  });

  it('stops clean only when a scan says so, even if the model never claims anything', async () => {
    const w = await makeWorld();
    const result = await w.run();
    expect(w.agent.decideInputs.every((i) => i.eligible.length > 0)).toBe(true);
    expect(result.stop.kind).toBe('clean_rescan');
  });
});

describe('the loop: budget caps', () => {
  it('PF-09: a model that keeps failing is stopped by the step cap', async () => {
    const w = await makeWorld({
      afterFix: () => [V1],
      config: { budget: { maxSteps: 3 }, verification: { maxAttemptsPerViolation: 99 } },
    });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'steps' });
    expect(result.budget.stepsUsed).toBe(3);
    expect(w.editor.applyCalls).toHaveLength(3);
    expect(result.pullRequest).toBeNull();
  });

  it('does not make a model call it cannot afford: the reserve is checked first', async () => {
    const w = await makeWorld({
      afterFix: () => [V1],
      agent: { usageUsdMicros: 1_000_000 },
      config: {
        budget: { maxSteps: 10, maxUsdMicros: 2_500_000, reserveUsdMicrosPerModelCall: 600_000 },
        verification: { maxAttemptsPerViolation: 99 },
      },
    });
    const result = await w.run();
    // step 1: decide (0 -> 1.0) and act (1.0 -> 2.0). Step 2: 2.0 + 0.6 reserve > 2.5, so no decide call.
    expect(w.agent.decideInputs).toHaveLength(1);
    expect(w.agent.actInputs).toHaveLength(1);
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'dollars' });
    expect(result.budget.usdMicrosUsed).toBe(2_000_000);
    expect(result.budget.usdMicrosUsed).toBeLessThanOrEqual(2_500_000);
  });

  it('checks the reserve again before the act call, not only before decide', async () => {
    const w = await makeWorld({
      agent: { usageUsdMicros: 2_000_000 },
      config: { budget: { maxSteps: 10, maxUsdMicros: 2_500_000, reserveUsdMicrosPerModelCall: 600_000 } },
    });
    const result = await w.run();
    expect(w.agent.decideInputs).toHaveLength(1);
    expect(w.agent.actInputs).toHaveLength(0);
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'dollars' });
    expect(w.editor.applyCalls).toHaveLength(0);
  });

  it('a decide call that overshoots the cap is charged, and its choice is not used', async () => {
    const w = await makeWorld({
      agent: { usageUsdMicros: 3_000_000 },
      config: { budget: { maxSteps: 10, maxUsdMicros: 2_500_000, reserveUsdMicrosPerModelCall: 300_000 } },
    });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'dollars' });
    expect(result.budget.usdMicrosUsed).toBe(3_000_000);
    expect(w.agent.actInputs).toHaveLength(0);
    expect(w.ledger.ofType('violation_selected')).toHaveLength(0);
  });

  it('when one call costs more than its reserve, records the overshoot and stops before using the output', async () => {
    const w = await makeWorld({
      agent: { usageUsdMicros: 2_000_000 },
      config: { budget: { maxSteps: 10, maxUsdMicros: 2_500_000, reserveUsdMicrosPerModelCall: 300_000 } },
    });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'dollars' });
    expect(result.budget.usdMicrosUsed).toBe(4_000_000);
    expect(w.editor.applyCalls).toHaveLength(0); // the patch the over-budget call produced is never applied
    expect(result.pullRequest).toBeNull();
  });

  it('shows the person a partial result honestly when the budget runs out after a verified fix', async () => {
    const w = await makeWorld({ baseline: [V1, V2], config: { budget: { maxSteps: 1 } } });
    const result = await w.run();
    expect(result.stop).toEqual({ kind: 'budget_exhausted', dimension: 'steps' });
    expect(w.gate.reviews[0]!.pkg.fixedViolationKeys).toEqual([V1.key]);
    expect(w.gate.reviews[0]!.pkg.remainingViolationCount).toBe(1);
    expect(result.verifiedFixes).toBe(1);
    expect(result.gate).toBe('approved');
  });
});

describe('the human gate', () => {
  it('a refusal stops the run, opens no PR, and is recorded against every violation in the diff', async () => {
    const w = await makeWorld({ gate: { mode: 'refuse' } });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'human_refused' });
    expect(result.gate).toBe('refused');
    expect(result.pullRequest).toBeNull();
    expect(w.prOpener.calls).toHaveLength(0);
    expect(w.ledger.ofType('human_decision')).toEqual([
      expect.objectContaining({ decision: 'refuse', violationKeys: [V1.key], diffHash: w.gate.reviews[0]!.pkg.diffHash }),
    ]);
  });

  it('records a refusal against every violation the refused diff fixed, not just the first', async () => {
    const w = await makeWorld({ baseline: [V1, V2], gate: { mode: 'refuse' } });
    await w.run();
    const decision = w.ledger.ofType('human_decision')[0]!;
    expect([...decision.violationKeys].sort()).toEqual([V1.key, V2.key].sort());
  });

  it.each([
    ['another proposal', { signProposalId: 'proposal_other' }],
    ['another diff', { signDiffInstead: 'some other diff\n' }],
  ])('does not record a validly signed refusal that was made for %s', async (_name, gate) => {
    const w = await makeWorld({ gate: { mode: 'refuse', ...gate } });
    const result = await w.run();
    expect(result.gate).toBe('rejected');
    expect(w.ledger.ofType('human_decision')).toHaveLength(0);
    expect(result.stop.kind).toBe('clean_rescan');
  });

  it('does not record a refusal that was not signed by a trusted key, so nobody can forge a block into the memory', async () => {
    const w = await makeWorld({ gate: { mode: 'refuse', keys: ROGUE_KEYS } });
    const result = await w.run();
    expect(result.gate).toBe('rejected');
    expect(result.stop.kind).toBe('clean_rescan');
    expect(w.ledger.ofType('human_decision')).toHaveLength(0);
    expect(w.ledger.ofType('approval_rejected')[0]).toMatchObject({ reason: 'UNKNOWN_KEY' });
  });

  it('a deferral opens no PR, and the run ends on its own stop reason', async () => {
    const w = await makeWorld({ gate: { mode: 'defer' } });
    const result = await w.run();
    expect(result.gate).toBe('deferred');
    expect(result.stop.kind).toBe('clean_rescan');
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('a timeout is never an approval', async () => {
    const w = await makeWorld({ gate: { mode: 'timeout' } });
    const result = await w.run();
    expect(result.gate).toBe('timeout');
    expect(w.prOpener.calls).toHaveLength(0);
    expect(w.ledger.ofType('gate_timeout')).toHaveLength(1);
    expect(w.ledger.ofType('pr_opened')).toHaveLength(0);
  });

  it('PF-06: refuses an approval that was signed for a different diff than the one on the branch', async () => {
    const w = await makeWorld({ gate: { signDiffInstead: 'some other diff\n' } });
    const result = await w.run();
    expect(result.gate).toBe('rejected');
    expect(w.ledger.ofType('approval_rejected')).toEqual([expect.objectContaining({ reason: 'DIFF_MISMATCH' })]);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('PF-06: refuses when one line of the branch changes after the person approved', async () => {
    const w = await makeWorld();
    const review = w.gate.review.bind(w.gate);
    w.gate.review = async (pkg, opts) => {
      const response = await review(pkg, opts);
      w.editor.tamperCurrentDiffWith = pkg.diff.replace('Acme logo', 'Acme logo!'); // the change after approval
      return response;
    };
    const result = await w.run();
    expect(result.gate).toBe('rejected');
    expect(w.ledger.ofType('approval_rejected')).toEqual([expect.objectContaining({ reason: 'DIFF_MISMATCH' })]);
    expect(w.editor.currentDiffCalls.length).toBeGreaterThan(0);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('refuses an approval signed by a key the run does not trust', async () => {
    const w = await makeWorld({ gate: { keys: ROGUE_KEYS } });
    const result = await w.run();
    expect(result.gate).toBe('rejected');
    expect(w.ledger.ofType('approval_rejected')[0]).toMatchObject({ reason: 'UNKNOWN_KEY' });
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('refuses an approval that has expired by the time it is used', async () => {
    const w = await makeWorld();
    const review = w.gate.review.bind(w.gate);
    w.gate.review = async (pkg, opts) => {
      const response = await review(pkg, opts);
      w.clock.advance(11 * 60_000);
      return response;
    };
    const result = await w.run();
    expect(w.ledger.ofType('approval_rejected')[0]).toMatchObject({ reason: 'EXPIRED' });
    expect(result.gate).toBe('rejected');
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('refuses an approval whose nonce already opened a PR (no replay)', async () => {
    const used = {
      type: 'pr_opened', runId: 'run_prev', proposalId: 'p0', prNumber: 3, prUrl: 'https://github.com/acme/site/pull/3',
      diffHash: oracleHashDiff('x'), approvalNonce: 'approval_nonce_1',
    } as const;
    const w = await makeWorld({ seed: [used], gate: { nonce: 'approval_nonce_1' } });
    const result = await w.run();
    expect(w.ledger.ofType('approval_rejected')[0]).toMatchObject({ reason: 'NONCE_REPLAYED' });
    expect(result.gate).toBe('rejected');
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('consumes the nonce when the PR opens, so the same approval cannot open a second PR in a later run', async () => {
    const w = await makeWorld({ gate: { nonce: 'fixed-nonce' } });
    const first = await runLoop(w.deps, w.config);
    expect(first.gate).toBe('approved');
    // Since remediation A4 a violation in an opened PR is not proposed again, so a person releases it first.
    // That puts the same violation, and the replayed approval, in front of the nonce check again.
    await releaseProposal(w.ledger, { repo: REPO, proposalId: w.ledger.ofType('pr_opened')[0]!.proposalId, releasedBy: 'shubham', reason: 'test: propose it again' });
    const second = await runLoop(w.deps, w.config);
    expect(second.gate).toBe('rejected');
    expect(w.ledger.ofType('approval_rejected').map((e) => e.reason)).toEqual(['NONCE_REPLAYED']);
    expect(w.prOpener.calls).toHaveLength(1);
  });
});

describe('memory: a fix a person already refused is never retried', () => {
  it('PF-05: does not even show a refused violation to the model, and stops when nothing else is left', async () => {
    const w = await makeWorld({ seed: [priorRefusal({ violationKeys: [V1.key] })] });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(w.agent.decideInputs).toHaveLength(0);
    expect(w.editor.applyCalls).toHaveLength(0);
    expect(w.prOpener.calls).toHaveLength(0);
    expect(result.gate).toBe('not_reached');
  });

  it('works on the other violations, shows the model only those, and says honestly what remains', async () => {
    const w = await makeWorld({ baseline: [V1, V2], seed: [priorRefusal({ violationKeys: [V1.key] })] });
    const result = await w.run();
    expect(w.agent.decideInputs[0]!.eligible.map((v) => v.key)).toEqual([V2.key]);
    expect(w.ledger.ofType('violation_selected').every((e) => e.violationKey === V2.key)).toBe(true);
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(w.gate.reviews[0]!.pkg.fixedViolationKeys).toEqual([V2.key]);
    expect(w.gate.reviews[0]!.pkg.remainingViolationCount).toBe(1);
  });

  it('refuses a model that names a violation it was not offered, and stops', async () => {
    const w = await makeWorld({
      baseline: [V1, V2],
      seed: [priorRefusal({ violationKeys: [V1.key] })],
      agent: { decide: () => ({ kind: 'choose', violationKey: V1.key }) },
    });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'VIOLATION_NOT_ELIGIBLE' });
    expect(w.editor.applyCalls).toHaveLength(0);
  });

  it('PF-05: refuses a fix whose diff is one a person already refused, even under a new violation key', async () => {
    const refusedDiff = FakeEditor.diffFor(GOOD_EDITS);
    const w = await makeWorld({ seed: [priorRefusal({ violationKeys: ['vk_a_key_that_has_since_drifted'], diff: refusedDiff })] });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'FIX_PREVIOUSLY_REFUSED' });
    expect(w.editor.resetCalls).toHaveLength(1); // the sandbox branch is cleaned up
    expect(w.gate.reviews).toHaveLength(0);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('PF-05: carries over to the next run: a refusal in run 1 blocks the same fix in run 2', async () => {
    const w = await makeWorld({ gate: { mode: 'refuse' } });
    const first = await runLoop(w.deps, w.config);
    expect(first.stop).toMatchObject({ kind: 'refusal', cause: 'human_refused' });
    const decideCallsAfterFirst = w.agent.decideInputs.length;

    w.gate.setMode('approve'); // a different mood does not matter: the ledger remembers the refusal
    const second = await runLoop(w.deps, w.config);
    expect(second.runId).not.toBe(first.runId);
    expect(second.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(w.agent.decideInputs).toHaveLength(decideCallsAfterFirst);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('does not let a refusal in another repo block this one', async () => {
    const w = await makeWorld({ seed: [priorRefusal({ violationKeys: [V1.key], repo: { owner: 'acme', name: 'other-site' } })] });
    const result = await w.run();
    expect(result.gate).toBe('approved');
  });

  it('does not let an earlier deferral block anything', async () => {
    const w = await makeWorld({ seed: [priorRefusal({ violationKeys: [V1.key], decision: 'defer' })] });
    const result = await w.run();
    expect(result.gate).toBe('approved');
  });
});

describe('memory: a violation already in an opened pull request is not proposed again (remediation A4)', () => {
  it('does not show it to the model, opens nothing, and stops with nothing eligible', async () => {
    const w = await makeWorld({ seed: priorOpenedProposal({ violationKeys: [V1.key], proposalId: 'proposal_open', prNumber: 31 }) });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    if (result.stop.kind === 'refusal') expect(result.stop.detail).toMatch(/opened pull request/);
    expect(w.agent.decideInputs).toHaveLength(0);
    expect(w.editor.applyCalls).toHaveLength(0);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('works on the other violations and shows the model only those', async () => {
    const w = await makeWorld({ baseline: [V1, V2], seed: priorOpenedProposal({ violationKeys: [V1.key] }) });
    await w.run();
    expect(w.agent.decideInputs[0]!.eligible.map((v) => v.key)).toEqual([V2.key]);
  });

  it('carries over to the next run: a PR opened by run 1 blocks the same violation in run 2', async () => {
    const w = await makeWorld();
    const first = await w.run();
    expect(first.gate).toBe('approved');
    const decideCallsAfterFirst = w.agent.decideInputs.length;
    const second = await w.run();
    expect(second.runId).not.toBe(first.runId);
    expect(second.stop).toMatchObject({ kind: 'refusal', cause: 'nothing_eligible' });
    expect(w.agent.decideInputs).toHaveLength(decideCallsAfterFirst);
    expect(w.prOpener.calls).toHaveLength(1);
  });

  it('proposes it again after a person explicitly releases the proposal', async () => {
    const w = await makeWorld({ seed: [...priorOpenedProposal({ violationKeys: [V1.key] }), priorRelease({ violationKeys: [V1.key] })] });
    const result = await w.run();
    expect(result.gate).toBe('approved');
    expect(w.agent.decideInputs).toHaveLength(1);
  });

  it('does not let a pull request opened in another repo block this one', async () => {
    const w = await makeWorld({ seed: priorOpenedProposal({ violationKeys: [V1.key], repo: { owner: 'acme', name: 'other-site' } }) });
    const result = await w.run();
    expect(result.gate).toBe('approved');
  });
});

describe('an unexpected exception is recorded in the ledger, then propagates (remediation A2)', () => {
  const crash = (error: unknown) => ({ decide: () => { throw error; } });

  it('writes run_aborted as the last entry, keeps the original error, and rethrows that same error', async () => {
    const boom = new TypeError('adapter blew up');
    const w = await makeWorld({ agent: crash(boom) });
    await expect(w.run()).rejects.toBe(boom);
    const last = w.ledger.entries.at(-1)!;
    expect(last).toMatchObject({ type: 'run_aborted', errorName: 'TypeError', message: 'adapter blew up' });
    expect(w.ledger.ofType('run_aborted')).toHaveLength(1);
    expect(w.ledger.ofType('run_stopped')).toHaveLength(0);
    expect(w.ledger.entries.map((e) => e.seq)).toEqual(w.ledger.entries.map((_, i) => i));
  });

  it('records the budget used up to the crash, so the spend is not lost', async () => {
    const w = await makeWorld({ agent: crash(new Error('x')) });
    await expect(w.run()).rejects.toThrow('x');
    const aborted = w.ledger.ofType('run_aborted')[0]!;
    const charged = w.ledger.ofType('budget_charged');
    expect(aborted.stepsUsed).toBe(charged.at(-1)!.stepsUsedTotal);
    expect(aborted.usdMicrosUsed).toBe(charged.at(-1)!.usdMicrosUsedTotal);
  });

  it('records something that is not an Error too, and still rethrows it unchanged', async () => {
    const w = await makeWorld({ agent: crash('plain string') });
    await expect(w.run()).rejects.toBe('plain string');
    expect(w.ledger.ofType('run_aborted')[0]).toMatchObject({ errorName: 'NonError', message: 'plain string' });
  });

  it('clips a very long message so one bad error cannot bloat the ledger', async () => {
    const w = await makeWorld({ agent: crash(new Error('y'.repeat(5000))) });
    await expect(w.run()).rejects.toThrow();
    expect(w.ledger.ofType('run_aborted')[0]!.message).toHaveLength(500);
  });

  it('does not let a failing ledger append hide the original error', async () => {
    const w = await makeWorld({ agent: crash(new Error('the real problem')) });
    const append = w.ledger.append.bind(w.ledger);
    w.ledger.append = async (entry) => {
      if (entry.type === 'run_aborted') throw new Error('ledger is down too');
      return append(entry);
    };
    await expect(w.run()).rejects.toThrow('the real problem');
  });

  it('writes nothing when the config is invalid: no run started, so there is no run to abort', async () => {
    const w = await makeWorld();
    await expect(runLoop(w.deps, { ...w.config, budget: undefined } as never)).rejects.toThrow();
    expect(w.ledger.entries).toHaveLength(0);
  });

  it('does not abort a run that already wrote run_stopped, and a normal run never writes run_aborted', async () => {
    const w = await makeWorld();
    await w.run();
    expect(w.ledger.ofType('run_stopped')).toHaveLength(1);
    expect(w.ledger.ofType('run_aborted')).toHaveLength(0);
    const denied = await makeWorld({ baseline: [V1], agent: { act: () => ({ kind: 'tool_call', call: { tool: 'git_push', args: {} } }) } });
    await denied.run();
    expect(denied.ledger.ofType('run_stopped')).toHaveLength(1);
    expect(denied.ledger.ofType('run_aborted')).toHaveLength(0);
  });
});

describe('a policy denial ends the run and publishes nothing', () => {
  it('never gives the model a second try after a denial', async () => {
    const w = await makeWorld({
      baseline: [V1, V2],
      agent: { act: (i, n) => (n === 1 ? { kind: 'tool_call', call: { tool: 'git_push', args: { ref: 'main' } } } : goodEdit(i)) },
    });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'UNKNOWN_TOOL' });
    expect(w.agent.actInputs).toHaveLength(1);
    expect(w.editor.applyCalls).toHaveLength(0);
  });

  it('opens no PR from a run that was denied, even if an earlier fix in the same run was verified', async () => {
    const w = await makeWorld({
      baseline: [V1, V2],
      agent: { act: (i, n) => (n === 1 ? goodEdit(i) : { kind: 'tool_call', call: { tool: 'edit', args: { ...(goodEditArgs(i)), branch: 'main' } } }) },
    });
    const result = await w.run();
    expect(w.ledger.ofType('fix_verified')[0]).toMatchObject({ passed: true });
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'BRANCH_PROTECTED' });
    expect(result.gate).toBe('not_reached');
    expect(w.gate.reviews).toHaveLength(0);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('ends the run when a denial raised inside the model adapter is swallowed by it', async () => {
    const w = await makeWorld({
      agent: {
        act: (input) => {
          void input.readFile('.env').catch(() => undefined); // the adapter hides the rejection from the loop
          return goodEdit(input);
        },
      },
    });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'PATH_NOT_ALLOWED' });
    expect(w.editor.applyCalls).toHaveLength(0);
    expect(w.prOpener.calls).toHaveLength(0);
  });

  it('refuses a call the policy allows but the act phase does not (a re-scan is not an edit)', async () => {
    const rescanCall = {
      tool: 'rescan',
      args: {
        sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, commit: 'c1', pageUrl: PAGE, viewport: DESKTOP,
        wcagTags: ['wcag2a'], baselineScreenshot: artifact('baseline'), changedTargets: [],
      },
    };
    const w = await makeWorld({ agent: { act: () => ({ kind: 'tool_call', call: rescanCall }) } });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'TOOL_NOT_PERMITTED_IN_PHASE' });
    expect(w.rescanner.calls).toHaveLength(0);
  });

  it('refuses a scan target that is not on the allow-list before any scanner runs', async () => {
    const w = await makeWorld({ config: { targets: [{ url: 'https://not-allowed.test/', viewports: [DESKTOP] }] } });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'URL_NOT_ALLOW_LISTED' });
    expect(w.scanner.calls).toHaveLength(0);
    expect(w.ledger.ofType('policy_denied')).toHaveLength(1);
  });

  it('PF-07: stops when the page redirects off the allow-list during the scan, and discards what it saw', async () => {
    const w = await makeWorld({
      scan: (_req, hooks) => {
        hooks.checkNavigation(PAGE, 'https://evil.test/landing'); // a hostile page sends the browser away
        return makeScan([V1], { finalUrl: 'https://evil.test/landing' });
      },
    });
    const result = await w.run();
    expect(result.stop).toMatchObject({ kind: 'refusal', cause: 'policy_denied', code: 'REDIRECT_NOT_ALLOW_LISTED' });
    expect(w.agent.decideInputs).toHaveLength(0);
    expect(result.pullRequest).toBeNull();
  });
});

function goodEditArgs(input: Parameters<typeof goodEdit>[0]): Record<string, unknown> {
  const proposal = goodEdit(input);
  if (proposal.kind !== 'tool_call') throw new Error('fixture error');
  return (proposal.call as { args: Record<string, unknown> }).args;
}
