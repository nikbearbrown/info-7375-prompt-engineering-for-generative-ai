/**
 * The ledger (docs/CONTRACT.md section 4): append-only memory. A fix a person refused is never retried.
 * The schema part is real today and passes. The helpers (violationKey, findRefusal, consumedNonces) are red.
 */
import { describe, expect, expectTypeOf, it } from 'vitest';
import { consumedNonces, findOpenProposal, findRefusal, violationKey } from '../src/ledger';
import { LedgerEntrySchema, type NewLedgerEntry } from '../src/schemas';
import type { Ledger, LedgerEntry } from '../src/types';
import { REPO, V1, V2 } from './support/builders';
import { InMemoryLedger } from './support/fakes';
import { oracleHashDiff } from './support/oracle';
import { priorOpenedProposal, priorRefusal, priorRelease } from './support/world';

const H1 = oracleHashDiff('diff one\n');
const base = { schemaVersion: 1, seq: 0, ts: '2026-12-10T12:00:00.000Z', runId: 'run_0001' } as const;
const dh = oracleHashDiff('d');

/** One valid sample of every entry type. The coverage test below fails if a type is added without one. */
const SAMPLES: Record<string, unknown> = {
  run_started: { ...base, type: 'run_started', repo: REPO, baseBranch: 'main', sandboxId: 's', workingBranch: 'a11yproof/run_0001', maxSteps: 5, maxUsdMicros: 5_000_000 },
  scan_observed: { ...base, type: 'scan_observed', step: 1, scanId: 'scan_1', pageUrl: 'https://example.com/', viewport: 'desktop', violationCount: 1, violationKeys: ['vk_1'], isRescan: false },
  violation_selected: { ...base, type: 'violation_selected', step: 1, violationKey: 'vk_1', ruleId: 'image-alt', attempt: 1 },
  agent_claim_ignored: { ...base, type: 'agent_claim_ignored', step: 1, claim: 'declared_done', message: 'all done' },
  budget_charged: { ...base, type: 'budget_charged', step: 1, source: 'agent.decide', usdMicros: 50_000, stepsUsedTotal: 1, usdMicrosUsedTotal: 50_000 },
  policy_denied: { ...base, type: 'policy_denied', step: 1, tool: 'edit', code: 'BRANCH_PROTECTED', detail: 'branch main is protected' },
  tool_failed: { ...base, type: 'tool_failed', step: 1, tool: 'scan', code: 'TIMEOUT', retryable: true, detail: 'navigation timed out after 30s' },
  fix_applied: { ...base, type: 'fix_applied', step: 1, violationKey: 'vk_1', commit: 'c1', fixDiffHash: dh, cumulativeDiffHash: dh },
  fix_verified: { ...base, type: 'fix_verified', step: 1, violationKey: 'vk_1', commit: 'c1', passed: false, failures: ['LAYOUT_BROKEN'], newViolationKeys: [] },
  fix_discarded: { ...base, type: 'fix_discarded', step: 1, violationKey: 'vk_1', resetToCommit: 'base0' },
  violation_abandoned: { ...base, type: 'violation_abandoned', step: 2, violationKey: 'vk_1', attempts: 2 },
  gate_requested: { ...base, type: 'gate_requested', proposalId: 'p1', diffHash: dh, violationKeys: ['vk_1'] },
  gate_timeout: { ...base, type: 'gate_timeout', proposalId: 'p1' },
  human_decision: { ...base, type: 'human_decision', proposalId: 'p1', repo: REPO, decision: 'refuse', diffHash: dh, violationKeys: ['vk_1'], approverId: 'shubham', nonce: 'n', keyId: 'k', signature: 'c2ln', decidedAt: '2026-12-10T12:00:00.000Z' },
  approval_rejected: { ...base, type: 'approval_rejected', proposalId: 'p1', reason: 'DIFF_MISMATCH' },
  pr_opened: { ...base, type: 'pr_opened', proposalId: 'p1', prNumber: 7, prUrl: 'https://github.com/acme/site/pull/7', diffHash: dh, approvalNonce: 'n' },
  run_aborted: { ...base, type: 'run_aborted', errorName: 'TypeError', message: 'cannot read properties of undefined', stepsUsed: 2, usdMicrosUsed: 100_000 },
  proposal_released: { ...base, type: 'proposal_released', proposalId: 'p1', repo: REPO, violationKeys: ['vk_1'], releasedBy: 'shubham', reason: 'the pull request was closed unmerged' },
  run_stopped: { ...base, type: 'run_stopped', reason: { kind: 'refusal', cause: 'human_refused' }, stepsUsed: 2, usdMicrosUsed: 100_000 },
};

describe('ledger entry schema (real today)', () => {
  it('has a sample for every entry type', () => {
    const types = LedgerEntrySchema.options.map((o) => o.shape.type.value).sort();
    expect(Object.keys(SAMPLES).sort()).toEqual(types);
  });

  it.each(Object.entries(SAMPLES))('accepts a valid %s entry', (_type, entry) => {
    expect(LedgerEntrySchema.safeParse(entry).success).toBe(true);
  });

  it.each(Object.entries(SAMPLES))('rejects %s with an extra field (entries are strict)', (_type, entry) => {
    expect(LedgerEntrySchema.safeParse({ ...(entry as object), sneaky: 1 }).success).toBe(false);
  });

  it.each([
    ['an unknown type', { ...base, type: 'note_to_self' }],
    ['a wrong schema version', { ...(SAMPLES['run_stopped'] as object), schemaVersion: 2 }],
    ['a negative seq', { ...(SAMPLES['run_stopped'] as object), seq: -1 }],
    ['a fractional seq', { ...(SAMPLES['run_stopped'] as object), seq: 1.5 }],
    ['a non-ISO timestamp', { ...(SAMPLES['run_stopped'] as object), ts: 'yesterday' }],
    ['a diff hash without the sha256 prefix', { ...(SAMPLES['fix_applied'] as object), fixDiffHash: 'abc123' }],
    ['a diff hash in upper case', { ...(SAMPLES['fix_applied'] as object), fixDiffHash: dh.toUpperCase() }],
    ['a human decision naming no violation (a refusal must block something)', { ...(SAMPLES['human_decision'] as object), violationKeys: [] }],
    ['a decision that is not approve, refuse or defer', { ...(SAMPLES['human_decision'] as object), decision: 'maybe' }],
    ['a stop reason the contract does not have ("model_done")', { ...(SAMPLES['run_stopped'] as object), reason: { kind: 'model_done' } }],
    ['a deny code the contract does not have', { ...(SAMPLES['policy_denied'] as object), code: 'FORBIDDEN_ISH' }],
  ])('rejects %s', (_name, entry) => {
    expect(LedgerEntrySchema.safeParse(entry).success).toBe(false);
  });
});

describe('the ledger port is append-only (checked by the type checker)', () => {
  it('has append and readAll and nothing that edits or deletes', () => {
    expectTypeOf<Ledger>().toHaveProperty('append');
    expectTypeOf<Ledger>().toHaveProperty('readAll');
    expectTypeOf<Ledger>().not.toHaveProperty('update');
    expectTypeOf<Ledger>().not.toHaveProperty('delete');
    expectTypeOf<Ledger>().not.toHaveProperty('remove');
    expectTypeOf<Ledger>().not.toHaveProperty('clear');
    expectTypeOf<NewLedgerEntry>().not.toHaveProperty('seq');
    expect(true).toBe(true);
  });
});

describe('violationKey', () => {
  const v = { ruleId: 'image-alt', pageUrl: 'https://example.com/about', target: ['img.logo'] };

  it('looks like "vk_" plus 16 hex characters', () => {
    expect(violationKey(v)).toMatch(/^vk_[0-9a-f]{16}$/);
  });

  it('tells apart the same inner selector inside two different frames', () => {
    const a = violationKey({ ...v, target: ['iframe#a', 'img.logo'] });
    const b = violationKey({ ...v, target: ['iframe#b', 'img.logo'] });
    expect(a).not.toBe(b);
  });

  it('cannot be fooled by selectors that contain the joining character', () => {
    expect(violationKey({ ...v, target: ['a', 'b'] })).not.toBe(violationKey({ ...v, target: ['a>b'] }));
    expect(violationKey({ ...v, target: ['a', 'b'] })).not.toBe(violationKey({ ...v, target: ['a b'] }));
  });

  it('is the same for the same violation every time', () => {
    expect(violationKey(v)).toBe(violationKey({ ...v }));
  });

  it.each([
    ['rule', { ruleId: 'label' }],
    ['page path', { pageUrl: 'https://example.com/contact' }],
    ['page origin', { pageUrl: 'https://example.org/about' }],
    ['target selector', { target: ['img.footer-logo'] }],
    ['iframe in the target path (same inner node, different frame)', { target: ['iframe#a', 'img.logo'] }],
  ])('differs when the %s differs', (_name, over) => {
    expect(violationKey({ ...v, ...over })).not.toBe(violationKey(v));
  });

  it.each([
    ['a query string', { pageUrl: 'https://example.com/about?utm=1' }],
    ['a fragment', { pageUrl: 'https://example.com/about#top' }],
    ['host in upper case', { pageUrl: 'https://EXAMPLE.com/about' }],
    ['extra whitespace in the selector', { target: ['  img.logo '] }],
  ])('does not change with %s', (_name, over) => {
    expect(violationKey({ ...v, ...over })).toBe(violationKey(v));
  });
});

async function ledgerWith(entries: NewLedgerEntry[]): Promise<readonly LedgerEntry[]> {
  const l = new InMemoryLedger();
  for (const e of entries) await l.append(e);
  return l.readAll();
}

describe('findRefusal: a fix a person refused is never retried', () => {
  it('finds a refusal by violation key', async () => {
    const entries = await ledgerWith([priorRefusal({ violationKeys: [V1.key, V2.key] })]);
    expect(findRefusal(entries, { repo: REPO, violationKey: V2.key })).toMatchObject({
      scope: 'violation',
      violationKey: V2.key,
      approverId: 'shubham',
      runId: 'run_prev',
    });
  });

  it('finds a refusal by diff hash, even when the violation key has drifted', async () => {
    const entries = await ledgerWith([priorRefusal({ violationKeys: ['vk_old'], diff: 'diff one\n' })]);
    expect(findRefusal(entries, { repo: REPO, violationKey: 'vk_new', diffHash: H1 })).toMatchObject({
      scope: 'diff',
      diffHash: H1,
    });
  });

  it('finds nothing in an empty ledger', () => {
    expect(findRefusal([], { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('finds nothing when the query names neither a key nor a hash', async () => {
    const entries = await ledgerWith([priorRefusal({ violationKeys: [V1.key] })]);
    expect(findRefusal(entries, { repo: REPO })).toBeNull();
  });

  it.each(['approve', 'defer'] as const)('does not treat a %s as a refusal', async (decision) => {
    const entries = await ledgerWith([priorRefusal({ violationKeys: [V1.key], decision })]);
    expect(findRefusal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
    expect(findRefusal(entries, { repo: REPO, diffHash: H1 })).toBeNull();
  });

  it.each([
    ['another owner', { owner: 'other-org', name: 'site' }],
    ['another repo', { owner: 'acme', name: 'other-site' }],
  ])('does not apply a refusal made in %s', async (_name, otherRepo) => {
    const entries = await ledgerWith([priorRefusal({ violationKeys: [V1.key], repo: otherRepo })]);
    expect(findRefusal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('is not fooled by other entry types that carry the same key or hash', async () => {
    const entries = await ledgerWith([
      { type: 'violation_selected', runId: 'r', step: 1, violationKey: V1.key, ruleId: 'image-alt', attempt: 1 },
      { type: 'pr_opened', runId: 'r', proposalId: 'p', prNumber: 1, prUrl: 'u', diffHash: H1, approvalNonce: 'n' },
    ]);
    expect(findRefusal(entries, { repo: REPO, violationKey: V1.key, diffHash: H1 })).toBeNull();
  });

  it('returns the earliest matching refusal', async () => {
    const entries = await ledgerWith([
      priorRefusal({ violationKeys: [V1.key], runId: 'run_a' }),
      priorRefusal({ violationKeys: [V1.key], runId: 'run_b' }),
    ]);
    expect(findRefusal(entries, { repo: REPO, violationKey: V1.key })?.runId).toBe('run_a');
  });
});

describe('consumedNonces', () => {
  it('lists the nonces of approvals that opened a PR, and only those', async () => {
    const entries = await ledgerWith([
      priorRefusal({ violationKeys: [V1.key] }), // its nonce ("nonce_prev") never opened a PR
      { type: 'pr_opened', runId: 'r', proposalId: 'p', prNumber: 1, prUrl: 'u', diffHash: H1, approvalNonce: 'used_1' },
      { type: 'pr_opened', runId: 'r2', proposalId: 'p2', prNumber: 2, prUrl: 'u2', diffHash: H1, approvalNonce: 'used_2' },
    ]);
    expect([...consumedNonces(entries)].sort()).toEqual(['used_1', 'used_2']);
  });

  it('is empty for an empty ledger', () => {
    expect(consumedNonces([]).size).toBe(0);
  });
});

describe('findOpenProposal: a violation already in an opened pull request is not proposed again (remediation A4)', () => {
  it('finds the proposal by violation key and says which pull request it is', async () => {
    const entries = await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key, V2.key], proposalId: 'proposal_a', prNumber: 12, runId: 'run_a' }));
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V2.key })).toMatchObject({
      proposalId: 'proposal_a', runId: 'run_a', prNumber: 12, prUrl: 'https://github.com/acme/site/pull/12', violationKeys: [V1.key, V2.key],
    });
  });

  it('finds nothing for a violation that is in no opened proposal', async () => {
    const entries = await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key] }));
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V2.key })).toBeNull();
    expect(findOpenProposal([], { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('does not block on an approval whose pull request was never opened', async () => {
    const [approval] = priorOpenedProposal({ violationKeys: [V1.key] });
    const entries = await ledgerWith([approval!]);
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('does not block on a pull request that belongs to a different proposal id', async () => {
    const [approval] = priorOpenedProposal({ violationKeys: [V1.key], proposalId: 'p_one' });
    const [, opened] = priorOpenedProposal({ violationKeys: [V2.key], proposalId: 'p_two' });
    const entries = await ledgerWith([approval!, opened!]);
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('does not treat a refusal or a deferral as an opened proposal', async () => {
    const entries = await ledgerWith([priorRefusal({ violationKeys: [V1.key] }), priorRefusal({ violationKeys: [V1.key], decision: 'defer' })]);
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('does not let an opened proposal in another repo block this one', async () => {
    const entries = await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key], repo: { owner: 'acme', name: 'other-site' } }));
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
  });

  it('stays blocked when the pull request is closed or merged, because the ledger cannot see that', async () => {
    // There is deliberately no entry for "closed" or "merged": only a person's explicit release lifts the block.
    const entries = await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key] }));
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).not.toBeNull();
  });

  it('is lifted by an explicit release of that proposal, for the keys the release names', async () => {
    const entries = await ledgerWith([...priorOpenedProposal({ violationKeys: [V1.key, V2.key] }), priorRelease({ violationKeys: [V1.key] })]);
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V2.key })).not.toBeNull(); // not named in the release
  });

  it('is not lifted by a release of another proposal or of the same proposal in another repo', async () => {
    const opened = priorOpenedProposal({ violationKeys: [V1.key], proposalId: 'p_one' });
    const wrongProposal = await ledgerWith([...opened, priorRelease({ violationKeys: [V1.key], proposalId: 'p_other' })]);
    expect(findOpenProposal(wrongProposal, { repo: REPO, violationKey: V1.key })).not.toBeNull();
    const wrongRepo = await ledgerWith([...opened, priorRelease({ violationKeys: [V1.key], proposalId: 'p_one', repo: { owner: 'acme', name: 'other-site' } })]);
    expect(findOpenProposal(wrongRepo, { repo: REPO, violationKey: V1.key })).not.toBeNull();
  });

  it('blocks again when a released violation is proposed and opened a second time', async () => {
    const entries = await ledgerWith([
      ...priorOpenedProposal({ violationKeys: [V1.key], proposalId: 'p_one' }),
      priorRelease({ violationKeys: [V1.key], proposalId: 'p_one' }),
      ...priorOpenedProposal({ violationKeys: [V1.key], proposalId: 'p_two', prNumber: 9 }),
    ]);
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toMatchObject({ proposalId: 'p_two', prNumber: 9 });
  });
});
