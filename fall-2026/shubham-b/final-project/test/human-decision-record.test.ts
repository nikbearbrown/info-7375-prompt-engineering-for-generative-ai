/**
 * The `human_decision` ledger entry keeps every field of the signed decision (stranger run, 2026-12-20): before,
 * it dropped `headBranch`, `baseBranch` and `expiresAt`, so the signature could not be checked from the ledger
 * alone. These tests check that new entries copy the exact signed values, that the signature verifies from the
 * entry alone with an independent re-implementation of the payload (test/support/oracle.ts), that changing any
 * signed field breaks it, and that entries written before the change still read, without the fields made up.
 */
import { verify as edVerify } from 'node:crypto';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { FileLedger } from '../src/adapters/file-ledger';
import { LedgerEntrySchema } from '../src/schemas';
import type { LedgerEntry, SignedDecision } from '../src/types';
import { REPO } from './support/builders';
import { FakeClock } from './support/fakes';
import { GATE_KEYS, oracleHashDiff, oracleSigningPayload } from './support/oracle';
import { makeWorld } from './support/world';

type Decision = Extract<LedgerEntry, { type: 'human_decision' }>;

async function decided(mode: 'approve' | 'refuse' | 'defer', signBranches?: { headBranch: string; baseBranch: string }) {
  const w = await makeWorld({ gate: { mode, ...(signBranches ? { signBranches } : {}) } });
  await w.run();
  const entries = w.ledger.ofType('human_decision');
  expect(entries).toHaveLength(1);
  expect(w.gate.decisions).toHaveLength(1);
  return { w, entry: entries[0] as Decision, signed: w.gate.decisions[0]! };
}

/** Rebuilds the signed decision from the ledger entry alone: its own runId plus the recorded fields. */
function fromEntry(e: Decision): SignedDecision {
  if (e.headBranch === undefined || e.baseBranch === undefined || e.expiresAt === undefined) throw new Error('entry lacks signed fields');
  return {
    schema: 'a11yproof.decision.v1',
    decision: e.decision,
    runId: e.runId,
    proposalId: e.proposalId,
    repo: { owner: e.repo.owner, name: e.repo.name },
    headBranch: e.headBranch,
    baseBranch: e.baseBranch,
    diffHash: e.diffHash,
    decidedAt: e.decidedAt,
    expiresAt: e.expiresAt,
    approverId: e.approverId,
    nonce: e.nonce,
    keyId: e.keyId,
    signature: e.signature,
  };
}

/** Independent check: the test oracle's payload and Node's Ed25519 verify, no code from src/approval.ts. */
function signatureHolds(d: SignedDecision): boolean {
  const { keyId: _k, signature, ...fields } = d;
  return edVerify(null, Buffer.from(oracleSigningPayload(fields), 'utf8'), GATE_KEYS.trusted.publicKeyPem, Buffer.from(signature, 'base64'));
}

describe('new human_decision entries record the exact signed values', () => {
  it.each(['approve', 'refuse', 'defer'] as const)('%s: every signed field in the entry equals the signed decision', async (mode) => {
    const { entry, signed } = await decided(mode);
    expect(entry.headBranch).toBe(signed.headBranch);
    expect(entry.baseBranch).toBe(signed.baseBranch);
    expect(entry.expiresAt).toBe(signed.expiresAt);
    expect(fromEntry(entry)).toEqual(signed);
  });

  it('the values come from the signature, not from the run: a refusal signed for other branches records those branches', async () => {
    const { w, entry } = await decided('refuse', { headBranch: 'feature/elsewhere', baseBranch: 'release' });
    const shown = w.gate.reviews[0]!.pkg;
    expect(shown.headBranch).not.toBe('feature/elsewhere');
    expect(entry).toMatchObject({ headBranch: 'feature/elsewhere', baseBranch: 'release' });
    expect(signatureHolds(fromEntry(entry))).toBe(true);
  });

  it('expiresAt is the signed expiry, not a value the loop computes', async () => {
    const { entry, signed } = await decided('approve');
    expect(Date.parse(entry.expiresAt!)).toBeGreaterThan(Date.parse(entry.decidedAt));
    expect(entry.expiresAt).toBe(signed.expiresAt);
  });
});

describe('the signature verifies from the ledger entry alone, and any change breaks it', () => {
  it.each(['approve', 'refuse', 'defer'] as const)('%s: verifies with the trusted public key', async (mode) => {
    const { entry } = await decided(mode);
    expect(signatureHolds(fromEntry(entry))).toBe(true);
  });

  const tampers: [string, (d: SignedDecision) => SignedDecision][] = [
    ['headBranch', (d) => ({ ...d, headBranch: `${d.headBranch}-x` })],
    ['baseBranch', (d) => ({ ...d, baseBranch: 'develop' })],
    ['expiresAt', (d) => ({ ...d, expiresAt: new Date(Date.parse(d.expiresAt) + 1000).toISOString() })],
    ['decision', (d) => ({ ...d, decision: d.decision === 'approve' ? 'refuse' : 'approve' })],
    ['runId', (d) => ({ ...d, runId: 'run_other' })],
    ['proposalId', (d) => ({ ...d, proposalId: 'proposal_other' })],
    ['repo.owner', (d) => ({ ...d, repo: { ...d.repo, owner: 'someone-else' } })],
    ['repo.name', (d) => ({ ...d, repo: { ...d.repo, name: 'other-site' } })],
    ['diffHash', (d) => ({ ...d, diffHash: oracleHashDiff('another diff\n') })],
    ['decidedAt', (d) => ({ ...d, decidedAt: new Date(Date.parse(d.decidedAt) - 1000).toISOString() })],
    ['approverId', (d) => ({ ...d, approverId: 'mallory' })],
    ['nonce', (d) => ({ ...d, nonce: 'nonce_other' })],
    ['signature', (d) => ({ ...d, signature: Buffer.from('x'.repeat(64)).toString('base64') })],
  ];

  it.each(tampers)('changing %s in the recorded entry makes the signature fail', async (_field, tamper) => {
    for (const mode of ['approve', 'refuse'] as const) {
      const { entry } = await decided(mode);
      const original = fromEntry(entry);
      expect(signatureHolds(original)).toBe(true);
      expect(signatureHolds(tamper(original))).toBe(false);
    }
  });
});

describe('compatibility with entries written before the change', () => {
  const historical = {
    schemaVersion: 1, seq: 0, ts: '2026-12-10T12:00:00.000Z', runId: 'run_0001', type: 'human_decision', proposalId: 'p1', repo: REPO,
    decision: 'refuse', diffHash: oracleHashDiff('d'), violationKeys: ['vk_1'], approverId: 'shubham', nonce: 'n', keyId: 'k',
    signature: 'c2ln', decidedAt: '2026-12-10T12:00:00.000Z',
  } as const;
  const signedFields = { headBranch: 'a11yproof/run_0001', baseBranch: 'main', expiresAt: '2026-12-10T12:10:00.000Z' };

  it('an entry without the three fields still parses, and nothing is filled in', () => {
    const parsed = LedgerEntrySchema.parse(historical);
    expect(parsed).toEqual(historical);
    for (const k of ['headBranch', 'baseBranch', 'expiresAt']) expect(parsed).not.toHaveProperty(k);
  });

  it('an entry with all three parses', () => {
    expect(LedgerEntrySchema.parse({ ...historical, ...signedFields })).toMatchObject(signedFields);
  });

  it.each(['headBranch', 'baseBranch', 'expiresAt'] as const)('an entry that has only some of them is refused (missing %s)', (k) => {
    const partial: Record<string, unknown> = { ...historical, ...signedFields };
    delete partial[k];
    expect(LedgerEntrySchema.safeParse(partial).success).toBe(false);
  });

  it('the recorded values are held to the same rules as the signed ones', () => {
    for (const bad of [{ headBranch: '' }, { baseBranch: '' }, { expiresAt: 'tomorrow' }]) {
      expect(LedgerEntrySchema.safeParse({ ...historical, ...signedFields, ...bad }).success).toBe(false);
    }
  });
});

describe('the fields survive the file ledger on disk', () => {
  it('a new entry is written with the three fields and reads back unchanged; an old line beside it still reads', async () => {
    const { entry, signed } = await decided('approve');
    const path = join(mkdtempSync(join(tmpdir(), 'a11yproof-hd-')), 'ledger.jsonl');
    const { schemaVersion: _v, seq: _s, ts: _t, ...newEntry } = entry;
    const old = { type: 'human_decision', runId: 'run_old', proposalId: 'p_old', repo: REPO, decision: 'refuse', diffHash: oracleHashDiff('old\n'), violationKeys: ['vk_old'], approverId: 'shubham', nonce: 'n_old', keyId: 'k', signature: 'c2ln', decidedAt: '2026-12-01T10:00:00.000Z' };
    writeFileSync(path, JSON.stringify({ schemaVersion: 1, seq: 0, ts: '2026-12-01T10:00:00.000Z', ...old }) + '\n');

    const ledger = new FileLedger({ path, clock: new FakeClock() });
    await ledger.append(newEntry);
    const line = JSON.parse(readFileSync(path, 'utf8').trim().split('\n')[1]!);
    expect(line).toMatchObject({ headBranch: signed.headBranch, baseBranch: signed.baseBranch, expiresAt: signed.expiresAt });

    const [first, second] = (await ledger.readAll()) as Decision[];
    expect(first).not.toHaveProperty('headBranch');
    expect(first).not.toHaveProperty('expiresAt');
    expect(signatureHolds(fromEntry(second!))).toBe(true);
    expect(fromEntry(second!)).toEqual(signed);
  });
});
