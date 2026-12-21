import { inspect } from 'node:util';
import { describe, expect, it } from 'vitest';
import { hashDiff, verifyApproval } from '../src/approval';
import { Ed25519Signer, KEY_ID_PATTERN, assertKeyIdsMatch, generateGateKey, keyIdForPublicKey, toTrustedKey } from '../src/gate/keys';
import { SAMPLE_DIFF, makeVerifyCtx } from './support/builders';
import { ROGUE_KEYS } from './support/oracle';
import { makeGate, makePackage, PRESENT } from './support/gate';

describe('gate keys (ADR-0010)', () => {
  it('a key id is derived from the public key, so it cannot be moved to another key', () => {
    const k = generateGateKey();
    expect(k.keyId).toMatch(KEY_ID_PATTERN);
    expect(keyIdForPublicKey(k.publicKeyPem)).toBe(k.keyId);
    expect(generateGateKey().keyId).not.toBe(k.keyId);
  });

  it('assertKeyIdsMatch accepts matching keys and refuses a mislabelled or non-Ed25519 key', () => {
    const a = generateGateKey();
    const b = generateGateKey();
    expect(() => assertKeyIdsMatch([toTrustedKey(a), toTrustedKey(b)])).not.toThrow();
    expect(() => assertKeyIdsMatch([{ keyId: a.keyId, publicKeyPem: b.publicKeyPem }])).toThrow(/does not match its public key/);
    expect(() => assertKeyIdsMatch([{ keyId: 'gate-key-1', publicKeyPem: ROGUE_KEYS.trusted.publicKeyPem }])).toThrow(/does not match/);
    expect(() => assertKeyIdsMatch([{ keyId: a.keyId, publicKeyPem: 'nonsense' }])).toThrow(/not a valid Ed25519/);
  });

  it('the public half is all that goes into the agent config', () => {
    const k = generateGateKey();
    const json = JSON.stringify(toTrustedKey(k));
    expect(json).not.toContain('PRIVATE');
    expect(Object.keys(toTrustedKey(k)).sort()).toEqual(['keyId', 'publicKeyPem']);
  });

  it('a signer never shows its private key when printed, inspected or JSON-encoded', () => {
    const k = generateGateKey();
    const signer = new Ed25519Signer(k.privateKeyPem);
    const body = k.privateKeyPem.replace(/-----[A-Z ]+-----|\s/g, '');
    for (const text of [JSON.stringify(signer), inspect(signer, { depth: 5, showHidden: true }), String(signer), JSON.stringify({ signer })]) {
      expect(text).not.toContain('PRIVATE');
      expect(text).not.toContain(body);
    }
    expect(Object.keys(signer).sort()).toEqual(['keyId', 'publicKeyPem']);
  });

  it('refuses a private key that is not Ed25519', () => {
    expect(() => new Ed25519Signer('not a key')).toThrow();
  });

  it('what the gate signs verifies for its own key and fails for any other key (revocation = removing the key from trust)', () => {
    const { service, key } = makeGate();
    service.submit(makePackage());
    service.present('proposal_0001', PRESENT);
    const d = service.decide('proposal_0001', { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    const ctx = makeVerifyCtx({ trustedKeys: [toTrustedKey(key)], now: new Date(d.decidedAt) });
    expect(verifyApproval(d, ctx).ok).toBe(true);
    // Rotated or revoked: the key is no longer in the run's trusted set.
    expect(verifyApproval(d, { ...ctx, trustedKeys: [toTrustedKey(generateGateKey())] })).toEqual({ ok: false, reason: 'UNKNOWN_KEY' });
    expect(verifyApproval(d, { ...ctx, trustedKeys: [] })).toEqual({ ok: false, reason: 'UNKNOWN_KEY' });
  });

  it('rotation: an approval signed by the old key still verifies while both keys are trusted, and stops when the old one is removed', () => {
    const oldGate = makeGate();
    const newKey = generateGateKey();
    oldGate.service.submit(makePackage());
    oldGate.service.present('proposal_0001', PRESENT);
    const d = oldGate.service.decide('proposal_0001', { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    const base = makeVerifyCtx({ now: new Date(d.decidedAt) });
    expect(verifyApproval(d, { ...base, trustedKeys: [toTrustedKey(oldGate.key), toTrustedKey(newKey)] }).ok).toBe(true);
    expect(verifyApproval(d, { ...base, trustedKeys: [toTrustedKey(newKey)] })).toEqual({ ok: false, reason: 'UNKNOWN_KEY' });
  });
});
