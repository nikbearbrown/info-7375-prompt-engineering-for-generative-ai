import { describe, expect, it } from 'vitest';
import { approvalSigningPayload, hashDiff, verifyApproval } from '../src/approval';
import { toTrustedKey } from '../src/gate/keys';
import { GateError, GateService, MAX_APPROVAL_TTL_MS } from '../src/gate/service';
import { SAMPLE_DIFF, makeVerifyCtx } from './support/builders';
import { makeGate, makePackage, PRESENT } from './support/gate';

const ID = 'proposal_0001';
const code = (fn: () => unknown): string => {
  try {
    fn();
  } catch (e) {
    if (e instanceof GateError) return e.code;
    throw e;
  }
  return 'NO_ERROR';
};

describe('the gate refuses to sign a diff it did not show', () => {
  it('never presented: decide is refused and the signer is never called', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    for (const decision of ['approve', 'refuse', 'defer']) {
      expect(code(() => g.service.decide(ID, { decision, confirmedDiffHash: hashDiff(SAMPLE_DIFF) }))).toBe('NOT_DISPLAYED');
    }
    expect(g.signer.signCalls).toBe(0);
    expect(g.service.decisionFor(ID)).toBeNull();
  });

  it('presenting proposal A does not make proposal B signable', () => {
    const g = makeGate();
    const diffB = SAMPLE_DIFF + '+extra line\n';
    g.service.submit(makePackage({ proposalId: 'A' }));
    g.service.submit(makePackage({ proposalId: 'B', diff: diffB, diffHash: hashDiff(diffB) }));
    g.service.present('A', PRESENT);
    expect(code(() => g.service.decide('B', { decision: 'approve', confirmedDiffHash: hashDiff(diffB) }))).toBe('NOT_DISPLAYED');
    expect(g.signer.signCalls).toBe(0);
  });

  it('a diff that is too large to show whole is refused at submit, so it can never be signed', () => {
    const g = makeGate({ maxDiffBytes: 100 });
    const big = 'x'.repeat(101);
    expect(code(() => g.service.submit(makePackage({ diff: big, diffHash: hashDiff(big) })))).toBe('DIFF_TOO_LARGE');
    expect(g.service.pending()).toEqual([]);
  });

  it('the rendered page holds the whole diff (escaped) and the hash that will be signed', () => {
    const g = makeGate();
    const diff = '--- a/x.html\n+++ b/x.html\n-<img src="a">\n+<img src="a" alt="a & b">\n';
    g.service.submit(makePackage({ diff, diffHash: hashDiff(diff) }));
    const shown = g.service.present(ID, PRESENT);
    expect(shown.html).toContain('&lt;img src=&quot;a&quot; alt=&quot;a &amp; b&quot;&gt;');
    expect(shown.html).toContain(hashDiff(diff));
    expect(shown.shownDiffHash).toBe(hashDiff(diff));
  });

  it('the hash that is signed is the hash of the displayed diff, even if the package object is changed later', () => {
    const g = makeGate();
    const pkg = { ...makePackage() };
    g.service.submit(pkg);
    g.service.present(ID, PRESENT);
    (pkg as { diff: string }).diff = 'something else\n';
    (pkg as { diffHash: string }).diffHash = hashDiff('something else\n');
    const d = g.service.decide(ID, { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    expect(d.diffHash).toBe(hashDiff(SAMPLE_DIFF));
  });

  it('the person must send back the hash that was shown', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    g.service.present(ID, PRESENT);
    for (const wrong of [undefined, '', hashDiff('other\n'), hashDiff(SAMPLE_DIFF).toUpperCase(), 42]) {
      expect(code(() => g.service.decide(ID, { decision: 'approve', confirmedDiffHash: wrong }))).toBe('HASH_NOT_CONFIRMED');
    }
    expect(g.signer.signCalls).toBe(0);
  });
});

describe('what the gate accepts from the agent', () => {
  it('rejects a package whose hash is not the hash of its diff', () => {
    const g = makeGate();
    expect(code(() => g.service.submit(makePackage({ diffHash: hashDiff('different\n') })))).toBe('PACKAGE_HASH_MISMATCH');
  });
  it('rejects an empty diff, unknown fields, bad shapes and duplicates', () => {
    const g = makeGate();
    expect(code(() => g.service.submit(makePackage({ diff: '', diffHash: hashDiff('') })))).toBe('DIFF_EMPTY');
    expect(code(() => g.service.submit({ ...makePackage(), extra: 1 }))).toBe('PACKAGE_INVALID');
    expect(code(() => g.service.submit(null))).toBe('PACKAGE_INVALID');
    expect(code(() => g.service.submit({ ...makePackage(), proposalId: '../x' }))).toBe('PACKAGE_INVALID');
    g.service.submit(makePackage());
    expect(code(() => g.service.submit(makePackage()))).toBe('DUPLICATE_PROPOSAL');
  });
});

describe('a signed decision (CONTRACT section 6)', () => {
  function approved() {
    const g = makeGate();
    g.service.submit(makePackage());
    g.service.present(ID, PRESENT);
    const d = g.service.decide(ID, { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    return { g, d };
  }

  it('verifies with the public key and binds run, repo, branches and the diff hash', () => {
    const { g, d } = approved();
    const ctx = makeVerifyCtx({ trustedKeys: [toTrustedKey(g.key)], now: new Date(d.decidedAt) });
    expect(verifyApproval(d, ctx).ok).toBe(true);
    expect(d).toMatchObject({ schema: 'a11yproof.decision.v1', decision: 'approve', diffHash: hashDiff(SAMPLE_DIFF), approverId: 'shubham', keyId: g.key.keyId });
    // One changed line is a different diff and the approval no longer counts.
    expect(verifyApproval(d, { ...ctx, diff: SAMPLE_DIFF.replace('Acme logo', 'Acme logo!') })).toEqual({ ok: false, reason: 'DIFF_MISMATCH' });
  });

  it('is signed over exactly approvalSigningPayload', () => {
    const { g, d } = approved();
    const { keyId: _k, signature, ...fields } = d;
    expect(g.key.signer.sign(approvalSigningPayload(fields))).toBe(signature);
  });

  it('expires at decidedAt + the approval ttl (exclusive), and never later than the maximum', () => {
    const g = makeGate({ approvalTtlMs: 5 * 60_000 });
    g.service.submit(makePackage());
    g.service.present(ID, PRESENT);
    const d = g.service.decide(ID, { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    expect(Date.parse(d.expiresAt) - Date.parse(d.decidedAt)).toBe(5 * 60_000);
    const ctx = makeVerifyCtx({ trustedKeys: [toTrustedKey(g.key)] });
    expect(verifyApproval(d, { ...ctx, now: new Date(Date.parse(d.expiresAt) - 1) }).ok).toBe(true);
    expect(verifyApproval(d, { ...ctx, now: new Date(d.expiresAt) })).toEqual({ ok: false, reason: 'EXPIRED' });
    expect(() => makeGate({ approvalTtlMs: MAX_APPROVAL_TTL_MS + 1 })).toThrow(/at most/);
    expect(() => makeGate({ approvalTtlMs: 0 })).toThrow();
  });

  it('every decision gets its own unguessable nonce', () => {
    const nonces = new Set<string>();
    for (let i = 0; i < 20; i += 1) {
      const g = makeGate();
      g.service.submit(makePackage());
      g.service.present(ID, PRESENT);
      nonces.add(g.service.decide(ID, { decision: 'refuse', confirmedDiffHash: hashDiff(SAMPLE_DIFF) }).nonce);
    }
    expect(nonces.size).toBe(20);
    expect([...nonces][0]!.length).toBeGreaterThanOrEqual(22); // 16 random bytes, base64url
  });

  it('a proposal gets one decision only', () => {
    const { g } = approved();
    expect(code(() => g.service.decide(ID, { decision: 'refuse', confirmedDiffHash: hashDiff(SAMPLE_DIFF) }))).toBe('ALREADY_DECIDED');
    expect(g.signer.signCalls).toBe(1);
  });

  it('the approver id comes from the gate configuration, not from the request', () => {
    const { d } = approved();
    expect(d.approverId).toBe('shubham');
    expect(() => makeGate({ approverId: 'a b' })).toThrow();
    expect(() => makeGate({ approverId: '' })).toThrow();
  });

  it('refuse and defer are signed too, and are not approvals', () => {
    for (const decision of ['refuse', 'defer'] as const) {
      const g = makeGate();
      g.service.submit(makePackage());
      g.service.present(ID, PRESENT);
      const d = g.service.decide(ID, { decision, confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
      const r = verifyApproval(d, makeVerifyCtx({ trustedKeys: [toTrustedKey(g.key)], now: new Date(d.decidedAt) }));
      expect(r).toEqual({ ok: false, reason: 'NOT_AN_APPROVAL' });
    }
  });

  it('refuses unknown decisions', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    g.service.present(ID, PRESENT);
    for (const decision of ['merge', 'APPROVE', '', null, 1]) {
      expect(code(() => g.service.decide(ID, { decision, confirmedDiffHash: hashDiff(SAMPLE_DIFF) }))).toBe('BAD_DECISION');
    }
    expect(g.signer.signCalls).toBe(0);
  });

  it('a proposal that waited too long cannot be signed', () => {
    const g = makeGate({ proposalTtlMs: 60_000 });
    g.service.submit(makePackage());
    g.service.present(ID, PRESENT);
    g.clock.advance(60_000);
    expect(code(() => g.service.decide(ID, { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) }))).toBe('PROPOSAL_EXPIRED');
    expect(g.signer.signCalls).toBe(0);
  });
});

describe('evidence (the signature does not bind screenshots, so the gate does not let you approve blind)', () => {
  it('approve is refused when a screenshot does not match its hash; refuse and defer still work', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    g.evidence.bad.add('artifacts/after.png');
    const shown = g.service.present(ID, PRESENT);
    expect(shown.approveAllowed).toBe(false);
    expect(shown.html).toContain('Approve is switched off');
    expect(shown.html).toMatch(/<button[^>]*value="approve" disabled/);
    expect(code(() => g.service.decide(ID, { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) }))).toBe('EVIDENCE_UNVERIFIED');
    expect(g.signer.signCalls).toBe(0);
    expect(g.service.decide(ID, { decision: 'refuse', confirmedDiffHash: hashDiff(SAMPLE_DIFF) }).decision).toBe('refuse');
  });

  it('approve needs at least one before and one after screenshot', () => {
    const g = makeGate();
    g.service.submit(makePackage({ before: [] }));
    expect(g.service.present(ID, PRESENT).approveAllowed).toBe(false);
  });
});

describe('the review page', () => {
  it('shows the fixed violations, what remains, the hash, and what was NOT verified', () => {
    const g = makeGate();
    g.service.submit(makePackage({ remainingViolationCount: 2, fixedViolationKeys: ['vk_one', 'vk_two'] }));
    const { html } = g.service.present(ID, PRESENT);
    for (const s of ['vk_one', 'vk_two', 'What was not verified', '2 detected violation(s) remain', 'partial result', 'alt text', 'screenshots', 'legal compliance', hashDiff(SAMPLE_DIFF)]) {
      expect(html).toContain(s);
    }
  });

  it('a valid proposal shows the exact diff, its hash, every screenshot, and enabled Approve and Refuse buttons', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    const { html, approveAllowed } = g.service.present(ID, {
      ...PRESENT,
      evidenceUrl: (i) => `/evidence/${ID}/${i.kind}/${i.index}`,
    });
    expect(approveAllowed).toBe(true);
    expect(html).toContain(`<span class="hash" id="diff-hash">${hashDiff(SAMPLE_DIFF)}</span>`);
    expect(html).toContain('<pre id="diff">');
    for (const kind of ['before', 'after', 'layout']) expect(html).toContain(`<img src="/evidence/${ID}/${kind}/0"`);
    expect(html).toMatch(/<button type="submit" name="decision" value="approve">Approve this exact diff<\/button>/);
    expect(html).toMatch(/<button type="submit" name="decision" value="refuse">Refuse<\/button>/);
    expect(html).toContain(`<input type="hidden" name="diffHash" value="${hashDiff(SAMPLE_DIFF)}">`);
  });

  it('escapes everything that came from the run (no script can be injected through the diff or ids)', () => {
    const g = makeGate();
    const diff = '+<script>alert(1)</script>\n';
    g.service.submit(makePackage({ diff, diffHash: hashDiff(diff), fixedViolationKeys: ['<img onerror=x>'], repo: { owner: '<b>', name: 'n' } }));
    const { html } = g.service.present(ID, PRESENT);
    expect(html).not.toContain('<script>');
    expect(html).not.toContain('<img onerror');
    expect(html).not.toContain('<b>');
    expect(html).not.toMatch(/<script/i);
  });

  it('loads nothing from outside and runs no script', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    const { html } = g.service.present(ID, PRESENT);
    expect(html).not.toMatch(/<script|<link|https?:\/\//i);
  });
});

describe('the gate service holds no private key material in anything it returns', () => {
  it('decisions, pending lists and pages never contain a PEM private key', () => {
    const g = makeGate();
    g.service.submit(makePackage());
    const page = g.service.present(ID, PRESENT).html;
    const d = g.service.decide(ID, { decision: 'approve', confirmedDiffHash: hashDiff(SAMPLE_DIFF) });
    const body = g.key.privateKeyPem.replace(/-----[A-Z ]+-----|\s/g, '');
    for (const text of [page, JSON.stringify(d), JSON.stringify(g.service.pending())]) {
      expect(text).not.toContain('PRIVATE KEY');
      expect(text).not.toContain(body);
    }
  });
});

describe('construction', () => {
  it('is a GateService', () => {
    expect(makeGate().service).toBeInstanceOf(GateService);
  });
});
