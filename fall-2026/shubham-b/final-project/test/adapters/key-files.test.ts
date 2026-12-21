import { chmodSync, existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { createGateKeyFiles, listGateKeys, loadGateSigner, revokeGateKey } from '../../src/adapters/key-files';
import { insideGitWorkTree } from '../../src/adapters/secure-file';
import { verifyApproval } from '../../src/approval';
import { hashDiff } from '../../src/approval';
import { GateService } from '../../src/gate/service';
import { SAMPLE_DIFF, makeVerifyCtx } from '../support/builders';
import { FakeClock } from '../support/fakes';
import { FakeEvidence, makePackage, PRESENT } from '../support/gate';
import { tempDir } from './helpers';

describe('gate key files (ADR-0010)', () => {
  it('creates an owner-only private key and a public JSON, and prints nothing secret', () => {
    const dir = join(tempDir('keys'), 'gate');
    const pub = createGateKeyFiles(dir);
    const priv = join(dir, `${pub.keyId}.key.pem`);
    expect(statSync(priv).mode & 0o777).toBe(0o600);
    expect(readFileSync(priv, 'utf8')).toContain('PRIVATE KEY');
    const pubText = readFileSync(join(dir, `${pub.keyId}.pub.json`), 'utf8');
    expect(pubText).not.toContain('PRIVATE');
    expect(JSON.parse(pubText)).toEqual(pub);
    expect(JSON.stringify(pub)).not.toContain('PRIVATE');
  });

  it('a loaded signer signs approvals that the agent verifies with the public key alone', () => {
    const dir = tempDir('keys');
    const pub = createGateKeyFiles(dir);
    const signer = loadGateSigner(dir, pub.keyId);
    const service = new GateService({ signer, clock: new FakeClock(), approverId: 'shubham', evidence: new FakeEvidence() });
    service.submit(makePackage());
    service.present('proposal_0001', PRESENT);
    const d = service.decide('proposal_0001', { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    expect(verifyApproval(d, makeVerifyCtx({ trustedKeys: [pub], now: new Date(d.decidedAt) })).ok).toBe(true);
  });

  it('never overwrites an existing key', () => {
    const dir = tempDir('keys');
    const a = createGateKeyFiles(dir);
    const b = createGateKeyFiles(dir);
    expect(b.keyId).not.toBe(a.keyId);
    expect(listGateKeys(dir).map((k) => k.keyId).sort()).toEqual([a.keyId, b.keyId].sort());
  });

  it('refuses a key file that other users can read, and a key under the wrong name', () => {
    const dir = tempDir('keys');
    const a = createGateKeyFiles(dir);
    const b = createGateKeyFiles(dir);
    chmodSync(join(dir, `${a.keyId}.key.pem`), 0o644);
    expect(() => loadGateSigner(dir, a.keyId)).toThrow(/readable by other users/);
    writeFileSync(join(dir, `${a.keyId}.key.pem`), readFileSync(join(dir, `${b.keyId}.key.pem`)), { mode: 0o600 });
    chmodSync(join(dir, `${a.keyId}.key.pem`), 0o600);
    expect(() => loadGateSigner(dir, a.keyId)).toThrow(/different key/);
  });

  it('a revoked key cannot be loaded again, and rotation keeps the other key working', () => {
    const dir = tempDir('keys');
    const oldKey = createGateKeyFiles(dir);
    const newKey = createGateKeyFiles(dir);
    revokeGateKey(dir, oldKey.keyId);
    expect(() => loadGateSigner(dir, oldKey.keyId)).toThrow(/revoked/);
    expect(loadGateSigner(dir, newKey.keyId).keyId).toBe(newKey.keyId);
    expect(listGateKeys(dir).find((k) => k.keyId === oldKey.keyId)?.revoked).toBe(true);
    expect(existsSync(join(dir, `${oldKey.keyId}.key.pem`))).toBe(true); // left for the owner to destroy
    expect(() => revokeGateKey(dir, 'gk_0000000000000000')).toThrow(/no such key/);
    expect(() => revokeGateKey(dir, '../x')).toThrow();
  });

  it('refuses to create or load a key inside a git work tree', () => {
    const repo = tempDir('repo');
    mkdirSync(join(repo, '.git'));
    expect(insideGitWorkTree(join(repo, 'keys', 'x'))).toBe(true);
    expect(() => createGateKeyFiles(join(repo, 'keys'))).toThrow(/git working tree/);
    const outside = tempDir('keys');
    const k = createGateKeyFiles(outside);
    expect(insideGitWorkTree(join(outside, `${k.keyId}.key.pem`))).toBe(false);
  });
});
