/**
 * Human gate: approval is bound to a hash of the exact diff (docs/CONTRACT.md section 6).
 * Change one line and it no longer counts.
 */
import { describe, expect, it } from 'vitest';
import { approvalSigningPayload, hashDiff, verifyApproval } from '../src/approval';
import { SignedDecisionSchema } from '../src/schemas';
import {
  makeApproval,
  makeVerifyCtx,
  NOW,
  REPO,
  RUN_ID,
  SAMPLE_DIFF,
  WORKING_BRANCH,
} from './support/builders';
import { oracleHashDiff, oracleSigningPayload, ROGUE_KEYS } from './support/oracle';

const LONG_DIFF = [
  'diff --git a/index.html b/index.html',
  '--- a/index.html',
  '+++ b/index.html',
  '@@ -3,2 +3,2 @@',
  '-<img src="logo.png">',
  '+<img src="logo.png" alt="Acme logo">',
  '@@ -20,2 +20,2 @@',
  '-<input id="email">',
  '+<input id="email" aria-label="Email address">',
  '',
].join('\n');

describe('hashDiff', () => {
  it('is "sha256:" plus 64 lowercase hex characters', () => {
    expect(hashDiff(SAMPLE_DIFF)).toMatch(/^sha256:[0-9a-f]{64}$/);
  });

  it.each([SAMPLE_DIFF, LONG_DIFF, '', 'x', 'é\u{1f600} unicode', 'line\r\nline\r\n'])(
    'matches an independent SHA-256 of the exact UTF-8 bytes: %j',
    (diff) => {
      expect(hashDiff(diff)).toBe(oracleHashDiff(diff));
    },
  );

  it('is deterministic', () => {
    expect(hashDiff(LONG_DIFF)).toBe(hashDiff(LONG_DIFF));
  });

  it.each([
    ['one character changed', LONG_DIFF.replace('Acme logo', 'Acme logO')],
    ['trailing space added', LONG_DIFF.replace('logo.png">\n+', 'logo.png"> \n+')],
    ['line endings changed to CRLF', LONG_DIFF.replace(/\n/g, '\r\n')],
    ['final newline removed', LONG_DIFF.replace(/\n$/, '')],
    ['a line removed', LONG_DIFF.split('\n').filter((l) => !l.startsWith('-<input')).join('\n')],
    ['a line inserted', LONG_DIFF.replace('@@ -20,2', '+<!-- extra -->\n@@ -20,2')],
    ['two hunks swapped', swapHunks(LONG_DIFF)],
    ['a lookalike Unicode character', LONG_DIFF.replace('Acme', 'Acmе')],
  ])('differs when %s', (_name, changed) => {
    expect(changed).not.toBe(LONG_DIFF);
    expect(hashDiff(changed)).not.toBe(hashDiff(LONG_DIFF));
  });
});

function swapHunks(diff: string): string {
  const [head, h1, h2] = diff.split(/(?=@@ )/);
  return `${head}${h2}${h1}`;
}

describe('approvalSigningPayload', () => {
  const fields = (() => {
    const { keyId: _k, signature: _s, ...rest } = makeApproval();
    return rest;
  })();

  it('is exactly the fixed-order JSON array from the contract', () => {
    expect(approvalSigningPayload(fields)).toBe(oracleSigningPayload(fields));
  });

  it('starts with the schema tag so a signature for another message type cannot be replayed here', () => {
    expect(approvalSigningPayload(fields).startsWith('["a11yproof.decision.v1","approve",')).toBe(true);
  });

  it.each([
    ['decision', { decision: 'refuse' as const }],
    ['diffHash', { diffHash: oracleHashDiff('other') }],
    ['headBranch', { headBranch: 'a11yproof/other' }],
    ['repo name', { repo: { owner: REPO.owner, name: 'other' } }],
    ['nonce', { nonce: 'n2' }],
    ['expiresAt', { expiresAt: '2030-01-01T00:00:00.000Z' }],
  ])('covers %s, so changing it changes what is signed', (_name, over) => {
    expect(approvalSigningPayload({ ...fields, ...over })).not.toBe(approvalSigningPayload(fields));
  });
});

describe('verifyApproval: the happy path', () => {
  it('accepts a valid approval for the exact diff and returns it as verified', () => {
    const approval = makeApproval();
    const result = verifyApproval(approval, makeVerifyCtx());
    expect(result).toMatchObject({ ok: true });
    if (result.ok) expect(result.approval).toMatchObject({ signature: approval.signature, diffHash: approval.diffHash });
  });

  it('is valid at the instant it was decided', () => {
    expect(verifyApproval(makeApproval(), makeVerifyCtx({ now: NOW })).ok).toBe(true);
  });
});

describe('verifyApproval: change one line and it no longer counts', () => {
  const approval = makeApproval(LONG_DIFF);
  const lines = LONG_DIFF.split('\n');

  it('accepts the exact diff that was approved', () => {
    expect(verifyApproval(approval, makeVerifyCtx({ diff: LONG_DIFF })).ok).toBe(true);
  });

  it.each(lines.map((line, i) => [i, line] as const))(
    'refuses when only line %i is changed by one character: %j',
    (i, line) => {
      const edited = lines.map((l, j) => (j === i ? l + 'x' : l)).join('\n');
      expect(verifyApproval(approval, makeVerifyCtx({ diff: edited }))).toEqual({ ok: false, reason: 'DIFF_MISMATCH' });
      expect(line).toBe(lines[i]);
    },
  );

  it('refuses when a line is added, removed or reordered', () => {
    const added = [...lines.slice(0, 5), '+evil', ...lines.slice(5)].join('\n');
    const removed = lines.filter((_, i) => i !== 5).join('\n');
    const swapped = [lines[0], lines[2], lines[1], ...lines.slice(3)].join('\n');
    for (const diff of [added, removed, swapped]) {
      expect(verifyApproval(approval, makeVerifyCtx({ diff }))).toEqual({ ok: false, reason: 'DIFF_MISMATCH' });
    }
  });

  it('refuses when the approval is edited to match the new diff, because the signature no longer fits', () => {
    const edited = LONG_DIFF.replace('Acme logo', 'Evil logo');
    const forged = { ...approval, diffHash: oracleHashDiff(edited) };
    expect(verifyApproval(forged, makeVerifyCtx({ diff: edited }))).toEqual({ ok: false, reason: 'BAD_SIGNATURE' });
  });
});

describe('verifyApproval: other ways to fail', () => {
  it.each([
    ['null', null],
    ['undefined', undefined],
    ['a string', 'approved'],
    ['an empty object', {}],
    ['a missing field', (() => { const { nonce: _n, ...rest } = makeApproval(); return rest; })()],
    ['an extra field', { ...makeApproval(), force: true }],
    ['a wrong schema tag', { ...makeApproval(), schema: 'a11yproof.decision.v2' }],
    ['a decision spelled wrong', { ...makeApproval(), decision: 'Approve' }],
    ['a malformed diffHash', { ...makeApproval(), diffHash: 'abc' }],
  ])('refuses %s as MALFORMED, without throwing', (_name, bad) => {
    expect(verifyApproval(bad, makeVerifyCtx())).toEqual({ ok: false, reason: 'MALFORMED' });
  });

  it('refuses a key the run does not trust', () => {
    expect(verifyApproval(makeApproval(SAMPLE_DIFF, {}, ROGUE_KEYS), makeVerifyCtx())).toEqual({
      ok: false,
      reason: 'UNKNOWN_KEY',
    });
  });

  it('refuses a signature that does not match the content', () => {
    expect(verifyApproval({ ...makeApproval(), approverId: 'someone-else' }, makeVerifyCtx())).toEqual({
      ok: false,
      reason: 'BAD_SIGNATURE',
    });
  });

  it('refuses a trusted keyId whose signature was made with another key', () => {
    const forged = { ...makeApproval(SAMPLE_DIFF, {}, ROGUE_KEYS), keyId: 'gate-key-1' };
    expect(verifyApproval(forged, makeVerifyCtx())).toEqual({ ok: false, reason: 'BAD_SIGNATURE' });
  });

  it.each(['refuse', 'defer'] as const)('refuses a signed %s as NOT_AN_APPROVAL', (decision) => {
    expect(verifyApproval(makeApproval(SAMPLE_DIFF, { decision }), makeVerifyCtx())).toEqual({
      ok: false,
      reason: 'NOT_AN_APPROVAL',
    });
  });

  it.each([
    ['run', { runId: 'run_9999' }],
    ['repo name', { repo: { owner: 'acme', name: 'other' } }],
    ['repo owner', { repo: { owner: 'other-org', name: 'site' } }],
    ['head branch', { headBranch: 'a11yproof/other' }],
    ['base branch', { baseBranch: 'develop' }],
  ])('refuses an approval signed for a different %s', (_name, over) => {
    expect(verifyApproval(makeApproval(SAMPLE_DIFF, over), makeVerifyCtx())).toEqual({
      ok: false,
      reason: 'CONTEXT_MISMATCH',
    });
  });

  it('refuses an empty diff even when the hash of the empty string was signed', () => {
    expect(verifyApproval(makeApproval(''), makeVerifyCtx({ diff: '' }))).toEqual({ ok: false, reason: 'EMPTY_DIFF' });
  });

  it('refuses an approval that is not valid yet', () => {
    const future = makeApproval(SAMPLE_DIFF, { decidedAt: new Date(NOW.getTime() + 60_000).toISOString() });
    expect(verifyApproval(future, makeVerifyCtx())).toEqual({ ok: false, reason: 'NOT_YET_VALID' });
  });

  it('treats the expiry instant as expired', () => {
    const approval = makeApproval(SAMPLE_DIFF, { expiresAt: NOW.toISOString() });
    expect(verifyApproval(approval, makeVerifyCtx())).toEqual({ ok: false, reason: 'EXPIRED' });
  });

  it('refuses a nonce that already opened a pull request', () => {
    const ctx = makeVerifyCtx({ consumedNonces: new Set(['nonce_approval_1']) });
    expect(verifyApproval(makeApproval(), ctx)).toEqual({ ok: false, reason: 'NONCE_REPLAYED' });
  });
});

describe('verifyApproval: check order (a forged message cannot probe later checks)', () => {
  it('reports a bad signature before a diff mismatch', () => {
    const forged = { ...makeApproval(), approverId: 'x' };
    expect(verifyApproval(forged, makeVerifyCtx({ diff: SAMPLE_DIFF + 'x' }))).toEqual({ ok: false, reason: 'BAD_SIGNATURE' });
  });

  it('reports an unknown key before anything about the content', () => {
    const rogue = makeApproval(SAMPLE_DIFF, { runId: 'run_9999', expiresAt: '2020-01-01T00:00:00.000Z' }, ROGUE_KEYS);
    expect(verifyApproval(rogue, makeVerifyCtx())).toEqual({ ok: false, reason: 'UNKNOWN_KEY' });
  });

  it('reports a refusal before a context mismatch', () => {
    const refusal = makeApproval(SAMPLE_DIFF, { decision: 'refuse', runId: 'run_9999' });
    expect(verifyApproval(refusal, makeVerifyCtx())).toEqual({ ok: false, reason: 'NOT_AN_APPROVAL' });
  });

  it('reports a tampered refusal as BAD_SIGNATURE, so a refusal is never taken as authentic unless it verifies', () => {
    const forgedRefusal = { ...makeApproval(SAMPLE_DIFF, { decision: 'refuse' }), approverId: 'someone-else' };
    expect(verifyApproval(forgedRefusal, makeVerifyCtx())).toEqual({ ok: false, reason: 'BAD_SIGNATURE' });
  });

  it('reports a context mismatch before an empty diff', () => {
    const wrongRun = makeApproval('', { runId: 'run_9999' });
    expect(verifyApproval(wrongRun, makeVerifyCtx({ diff: '' }))).toEqual({ ok: false, reason: 'CONTEXT_MISMATCH' });
  });

  it('reports not-yet-valid before expired when both could apply', () => {
    const odd = makeApproval(SAMPLE_DIFF, {
      decidedAt: new Date(NOW.getTime() + 120_000).toISOString(),
      expiresAt: new Date(NOW.getTime() - 120_000).toISOString(),
    });
    expect(verifyApproval(odd, makeVerifyCtx())).toEqual({ ok: false, reason: 'NOT_YET_VALID' });
  });

  it('reports a diff mismatch before expiry, and expiry before replay', () => {
    const expired = makeApproval(SAMPLE_DIFF, { expiresAt: new Date(NOW.getTime() - 1).toISOString() });
    expect(verifyApproval(expired, makeVerifyCtx({ diff: SAMPLE_DIFF + 'x' }))).toEqual({ ok: false, reason: 'DIFF_MISMATCH' });
    expect(verifyApproval(expired, makeVerifyCtx({ consumedNonces: new Set(['nonce_approval_1']) }))).toEqual({
      ok: false,
      reason: 'EXPIRED',
    });
  });
});

describe('the SignedDecision schema (real today)', () => {
  it('accepts a well-formed signed decision', () => {
    expect(SignedDecisionSchema.safeParse(makeApproval()).success).toBe(true);
  });

  it('rejects unknown fields, so nothing rides along unsigned', () => {
    expect(SignedDecisionSchema.safeParse({ ...makeApproval(), autoMerge: true }).success).toBe(false);
  });

  it('is bound to this run and branch in the fixtures it is tested with', () => {
    const a = makeApproval();
    expect([a.runId, a.headBranch]).toEqual([RUN_ID, WORKING_BRANCH]);
  });
});
