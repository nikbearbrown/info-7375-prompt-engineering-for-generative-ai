#!/usr/bin/env -S npx tsx
/**
 * Lifts the block on the violations of one opened proposal, so a later run may propose them again.
 *
 *   npx tsx src/cli/release.ts --ledger .a11yproof/ledger.jsonl --repo owner/name \
 *       --proposal proposal_ab12cd34ef56 --by "Your Name" --reason "why it is safe to propose again"
 *
 * Run by a person, never by the agent. It appends one `proposal_released` entry (ADR-0015). It is not signed.
 */

import { resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { FileLedger } from '../adapters/file-ledger';
import { releaseProposal } from '../release';

const { values: a } = parseArgs({
  options: {
    ledger: { type: 'string', default: '.a11yproof/ledger.jsonl' },
    repo: { type: 'string' },
    proposal: { type: 'string' },
    by: { type: 'string' },
    reason: { type: 'string' },
  },
  strict: true,
});

function fail(message: string): never {
  console.error(message);
  process.exit(1);
}

const [owner, name, ...rest] = (a.repo ?? '').split('/');
if (!owner || !name || rest.length > 0 || !a.proposal || !a.by || !a.reason) {
  fail('usage: release --repo <owner/name> --proposal <id> --by <your name> --reason <why> [--ledger <path>]');
}

try {
  const { violationKeys } = await releaseProposal(new FileLedger({ path: resolve(a.ledger!), clock: { now: () => new Date() } }), {
    repo: { owner, name },
    proposalId: a.proposal,
    releasedBy: a.by,
    reason: a.reason,
  });
  console.log(`released proposal ${a.proposal}: ${violationKeys.length} violation(s) may be proposed again\n  ${violationKeys.join('\n  ')}`);
} catch (e) {
  fail((e as Error).message);
}
