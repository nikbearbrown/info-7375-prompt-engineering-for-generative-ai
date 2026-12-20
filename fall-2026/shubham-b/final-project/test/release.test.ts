/**
 * Lifting the block on a violation whose pull request was opened (remediation A4, docs/DECISIONS.md ADR-0015).
 *
 * Only a person's explicit act lifts it: `releaseProposal`, run through `npx tsx src/cli/release.ts`.
 * Closing or merging the pull request never does. The entry records who, why, which proposal and which keys.
 * Note: the entry is not signed. It has the same trust as the ledger file itself (ADR-0004).
 */
import { describe, expect, it } from 'vitest';
import { findOpenProposal } from '../src/ledger';
import { releaseProposal } from '../src/release';
import { REPO, V1, V2 } from './support/builders';
import { FakeClock, InMemoryLedger } from './support/fakes';
import { priorOpenedProposal, priorRefusal, priorRelease } from './support/world';

async function ledgerWith(entries: Parameters<InMemoryLedger['append']>[0][]): Promise<InMemoryLedger> {
  const l = new InMemoryLedger(new FakeClock());
  for (const e of entries) await l.append(e);
  return l;
}
const ask = { repo: REPO, proposalId: 'proposal_prev', releasedBy: 'shubham', reason: 'the maintainers closed the pull request unmerged' };

describe('releaseProposal', () => {
  it('writes one entry that names the proposal, every violation key it fixed, who released it and why', async () => {
    const l = await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key, V2.key] }));
    const out = await releaseProposal(l, ask);
    expect(out.violationKeys).toEqual([V1.key, V2.key]);
    const [entry] = l.ofType('proposal_released');
    expect(entry).toMatchObject({ proposalId: 'proposal_prev', repo: REPO, violationKeys: [V1.key, V2.key], releasedBy: 'shubham', reason: ask.reason });
    expect(l.entries.at(-1)).toBe(entry);
  });

  it('lifts the block, and only for that proposal', async () => {
    const l = await ledgerWith([...priorOpenedProposal({ violationKeys: [V1.key], proposalId: 'p_one' }), ...priorOpenedProposal({ violationKeys: [V2.key], proposalId: 'p_two' })]);
    await releaseProposal(l, { ...ask, proposalId: 'p_one' });
    const entries = await l.readAll();
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V1.key })).toBeNull();
    expect(findOpenProposal(entries, { repo: REPO, violationKey: V2.key })).not.toBeNull();
  });

  it('refuses a proposal the ledger does not know', async () => {
    const l = await ledgerWith([]);
    await expect(releaseProposal(l, ask)).rejects.toThrow(/no opened pull request/i);
    expect(l.entries).toHaveLength(0);
  });

  it('refuses a proposal that was approved but never opened, a refusal, and a proposal in another repo', async () => {
    const [approval] = priorOpenedProposal({ violationKeys: [V1.key] });
    await expect(releaseProposal(await ledgerWith([approval!]), ask)).rejects.toThrow(/no opened pull request/i);
    await expect(releaseProposal(await ledgerWith([priorRefusal({ violationKeys: [V1.key] })]), ask)).rejects.toThrow(/no opened pull request/i);
    await expect(
      releaseProposal(await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key], repo: { owner: 'acme', name: 'other-site' } })), ask),
    ).rejects.toThrow(/no opened pull request/i);
  });

  it('refuses to release the same proposal twice', async () => {
    const l = await ledgerWith([...priorOpenedProposal({ violationKeys: [V1.key] }), priorRelease({ violationKeys: [V1.key] })]);
    await expect(releaseProposal(l, ask)).rejects.toThrow(/already released/i);
  });

  it.each([
    ['an empty name', { releasedBy: ' ' }],
    ['an empty reason', { reason: '' }],
    ['a reason that is only spaces', { reason: '   ' }],
    ['an over-long reason', { reason: 'x'.repeat(501) }],
  ])('refuses %s, because a release has to say who and why', async (_name, over) => {
    const l = await ledgerWith(priorOpenedProposal({ violationKeys: [V1.key] }));
    await expect(releaseProposal(l, { ...ask, ...over })).rejects.toThrow();
    expect(l.ofType('proposal_released')).toHaveLength(0);
  });
});
