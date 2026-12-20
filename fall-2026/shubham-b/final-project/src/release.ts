/**
 * Lifts the block on the violations of one opened proposal (remediation A4, docs/DECISIONS.md ADR-0015).
 *
 * A violation that is in a pull request this ledger opened is not proposed again (`findOpenProposal`). The
 * ledger cannot see a merge or a close, so nothing lifts that block except this explicit, recorded act.
 * It is called by a person through `src/cli/release.ts`. No tool the model can reach calls it.
 *
 * Limit: the entry names who released it and why, but it is not signed. Anyone who can append to the ledger
 * file can write one, which is the same trust boundary as the ledger itself (ADR-0004).
 */

import type { Ledger, RepoRef, ViolationKey } from './types';

export interface ReleaseRequest {
  readonly repo: RepoRef;
  readonly proposalId: string;
  readonly releasedBy: string;
  readonly reason: string;
  /** Ledger run id for the entry. Default: "release_" plus the time. */
  readonly runId?: string;
}

export async function releaseProposal(ledger: Ledger, req: ReleaseRequest): Promise<{ readonly violationKeys: readonly ViolationKey[] }> {
  const releasedBy = req.releasedBy.trim();
  const reason = req.reason.trim();
  if (releasedBy.length === 0 || releasedBy.length > 100) throw new Error('a release has to say who released it (1 to 100 characters)');
  if (reason.length === 0 || reason.length > 500) throw new Error('a release has to say why (1 to 500 characters)');

  const entries = [...(await ledger.readAll())].sort((a, b) => a.seq - b.seq);
  const same = (r: RepoRef): boolean => r.owner === req.repo.owner && r.name === req.repo.name;
  const approval = entries.find((e) => e.type === 'human_decision' && e.decision === 'approve' && e.proposalId === req.proposalId && same(e.repo));
  const opened = approval && entries.find((e) => e.type === 'pr_opened' && e.proposalId === req.proposalId && e.runId === approval.runId && e.seq > approval.seq);
  if (approval?.type !== 'human_decision' || !opened) {
    throw new Error(`no opened pull request is recorded for proposal ${req.proposalId} in ${req.repo.owner}/${req.repo.name}`);
  }
  const alreadyReleased = new Set<ViolationKey>();
  for (const e of entries) {
    if (e.type === 'proposal_released' && e.proposalId === req.proposalId && same(e.repo) && e.seq > opened.seq) e.violationKeys.forEach((k) => alreadyReleased.add(k));
  }
  const violationKeys = approval.violationKeys.filter((k) => !alreadyReleased.has(k));
  if (violationKeys.length === 0) throw new Error(`proposal ${req.proposalId} was already released`);

  await ledger.append({
    type: 'proposal_released',
    runId: req.runId ?? `release_${Date.now().toString(36)}`,
    proposalId: req.proposalId,
    repo: req.repo,
    violationKeys,
    releasedBy,
    reason,
  });
  return { violationKeys };
}
