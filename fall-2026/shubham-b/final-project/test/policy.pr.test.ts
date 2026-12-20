/**
 * Permission policy, pull-request side (docs/CONTRACT.md section 3.3).
 * A pull request needs a signed approval for the exact diff. Opening is the only publish action;
 * there is no merge.
 */
import { describe, expect, it } from 'vitest';
import { createPermissionPolicy } from '../src/policy';
import type { OpenPrArgs } from '../src/types';
import {
  makeApproval,
  makeConfig,
  makeCtx,
  NOW,
  REPO,
  SAMPLE_DIFF,
  WORKING_BRANCH,
} from './support/builders';
import { ROGUE_KEYS } from './support/oracle';

const policy = () => createPermissionPolicy(makeConfig());
const PAGE_URL = 'https://example.com/';

const args = (over: Partial<OpenPrArgs> = {}): OpenPrArgs => ({
  repo: REPO,
  headBranch: WORKING_BRANCH,
  baseBranch: 'main',
  title: 'Fix accessibility violations',
  body: 'Verified by axe re-scan. See the evidence attached to the review.',
  diff: SAMPLE_DIFF,
  approval: makeApproval(),
  ...over,
});

describe('pull request: a signed approval for the exact diff opens it', () => {
  it('allows a PR with a valid approval for the current diff', () => {
    expect(policy().checkOpenPr(args(), makeCtx(), SAMPLE_DIFF)).toEqual({ allowed: true });
  });

  it('allows autoMerge: false, because it asks for nothing', () => {
    expect(policy().checkOpenPr(args({ autoMerge: false }), makeCtx(), SAMPLE_DIFF)).toEqual({ allowed: true });
  });
});

describe('pull request: without a signed approval it is refused', () => {
  it('refuses a PR with no approval at all', () => {
    const { approval: _omitted, ...noApproval } = args();
    expect(policy().checkOpenPr(noApproval, makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'PR_APPROVAL_REQUIRED',
    });
  });

  it.each([
    ['null', null],
    ['an empty object', {}],
    ['a string', 'approved'],
    ['a made-up approval with a fake signature', { ...makeApproval(), signature: 'ZmFrZQ==' }],
  ])('refuses %s as the approval', (_name, approval) => {
    expect(policy().checkOpenPr(args({ approval: approval as never }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: expect.stringMatching(/^(PR_APPROVAL_REQUIRED|APPROVAL_INVALID)$/),
    });
  });

  it.each([
    ['a refusal', makeApproval(SAMPLE_DIFF, { decision: 'refuse' })],
    ['a deferral', makeApproval(SAMPLE_DIFF, { decision: 'defer' })],
    ['a signature from a key the run does not trust', makeApproval(SAMPLE_DIFF, {}, ROGUE_KEYS)],
    ['an approval for a different run', makeApproval(SAMPLE_DIFF, { runId: 'run_9999' })],
    ['an approval for a different repo', makeApproval(SAMPLE_DIFF, { repo: { owner: 'acme', name: 'other' } })],
    ['an approval for a different branch', makeApproval(SAMPLE_DIFF, { headBranch: 'a11yproof/other' })],
    ['an expired approval', makeApproval(SAMPLE_DIFF, { expiresAt: new Date(NOW.getTime() - 1000).toISOString() })],
  ])('refuses %s', (_name, approval) => {
    expect(policy().checkOpenPr(args({ approval }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'APPROVAL_INVALID',
    });
  });

  it('refuses an approval whose nonce was already used to open a PR', () => {
    const used = makeCtx({ consumedNonces: new Set(['nonce_approval_1']) });
    expect(policy().checkOpenPr(args(), used, SAMPLE_DIFF)).toMatchObject({ allowed: false, code: 'APPROVAL_INVALID' });
  });
});

describe('pull request: change one line and the approval no longer counts', () => {
  const changed = SAMPLE_DIFF.replace('Acme logo', 'Acme logo!');

  it('refuses when the diff in the request differs from the approved diff', () => {
    expect(policy().checkOpenPr(args({ diff: changed }), makeCtx(), changed)).toMatchObject({
      allowed: false,
      code: 'APPROVAL_INVALID',
    });
  });

  it('refuses when the branch has changed since the approval, even if the request still carries the approved diff', () => {
    expect(policy().checkOpenPr(args(), makeCtx(), changed)).toMatchObject({
      allowed: false,
      code: 'APPROVAL_INVALID',
    });
  });

  it('refuses when the request carries a different diff than the branch holds, even if the approval matches the request', () => {
    expect(policy().checkOpenPr(args({ approval: makeApproval(changed), diff: changed }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'APPROVAL_INVALID',
    });
  });
});

describe('pull request: where it may point', () => {
  it('never opens a PR from a protected branch, even with an approval signed for it', () => {
    const approval = makeApproval(SAMPLE_DIFF, { headBranch: 'main' });
    expect(policy().checkOpenPr(args({ headBranch: 'main', approval }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'BRANCH_PROTECTED',
    });
  });

  it.each([
    ['another repo', { repo: { owner: 'acme', name: 'other' } }],
    ['a head branch that is not this run’s working branch', { headBranch: 'a11yproof/other' }],
    ['a base branch other than the configured one', { baseBranch: 'develop' }],
  ])('refuses %s', (_name, over) => {
    expect(policy().checkOpenPr(args(over), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'PR_TARGET_NOT_ALLOWED',
    });
  });

  it('refuses a request whose diff differs from the branch diff even when the approval matches the branch', () => {
    expect(policy().checkOpenPr(args({ diff: SAMPLE_DIFF + 'x' }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'APPROVAL_INVALID',
    });
  });

  it.each([['yes'], [1], [null], [{}], ['false']])('refuses autoMerge: %j, because only false or absent is allowed', (autoMerge) => {
    expect(policy().checkOpenPr(args({ autoMerge: autoMerge as never }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'AUTO_MERGE_FORBIDDEN',
    });
  });

  it('refuses any request to merge, because the agent cannot merge', () => {
    expect(policy().checkOpenPr(args({ autoMerge: true }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'AUTO_MERGE_FORBIDDEN',
    });
  });
});

describe('model-proposed calls go through the same checks (checkToolCall)', () => {
  const call = (tool: string, a: unknown) => ({ tool, args: a });
  const goodEdit = {
    sandboxId: 'sbx_1',
    branch: WORKING_BRANCH,
    summary: 'Fix',
    edits: [{ path: 'index.html', find: 'a', replace: 'b' }],
  };

  it.each([null, undefined, 'edit', 42, [], { args: {} }, { tool: 7 }])('denies the malformed call %j', (c) => {
    expect(policy().checkToolCall(c, makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: expect.stringMatching(/^(INVALID_ARGUMENTS|UNKNOWN_TOOL)$/),
    });
  });

  it.each(['git_push', 'shell', 'bash', 'merge_pr', 'delete_branch', 'EDIT', 'edit ', 'fetch', ''])(
    'denies the unknown tool %j',
    (tool) => {
      expect(policy().checkToolCall(call(tool, {}), makeCtx(), SAMPLE_DIFF)).toMatchObject({
        allowed: false,
        code: 'UNKNOWN_TOOL',
      });
    },
  );

  it('denies an edit call with missing arguments', () => {
    expect(policy().checkToolCall(call('edit', {}), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'INVALID_ARGUMENTS',
    });
  });

  it('denies an edit call that carries an argument the contract does not define (for example force)', () => {
    expect(policy().checkToolCall(call('edit', { ...goodEdit, force: true }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'INVALID_ARGUMENTS',
    });
  });

  it('routes a valid edit call to the editor rules (main is protected)', () => {
    expect(policy().checkToolCall(call('edit', { ...goodEdit, branch: 'main' }), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'BRANCH_PROTECTED',
    });
  });

  it('routes a valid scan call to the allow-list rules', () => {
    const scan = { url: 'https://evil.test/', viewport: { name: 'desktop', width: 1280, height: 800 }, wcagTags: ['wcag2a'] };
    expect(policy().checkToolCall(call('scan', scan), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'URL_NOT_ALLOW_LISTED',
    });
  });

  it('routes an open_pr call to the approval rules (no approval, no PR)', () => {
    const { approval: _omitted, ...noApproval } = args();
    expect(policy().checkToolCall(call('open_pr', noApproval), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'PR_APPROVAL_REQUIRED',
    });
  });

  it.each([
    ['scan', { url: PAGE_URL, viewport: { name: 'desktop', width: 1280, height: 800 }, wcagTags: ['wcag2a'], follow: true }],
    ['read', { sandboxId: 'sbx_1', branch: WORKING_BRANCH, path: 'index.html', encoding: 'binary' }],
    ['rescan', { sandboxId: 'sbx_1', branch: WORKING_BRANCH, commit: 'c1', pageUrl: PAGE_URL, viewport: { name: 'desktop', width: 1280, height: 800 }, wcagTags: ['wcag2a'], baselineScreenshot: { path: 'a.png', sha256: 'a'.repeat(64) }, changedTargets: [], extra: 1 }],
    ['open_pr', { repo: REPO, headBranch: WORKING_BRANCH, baseBranch: 'main', title: 't', body: 'b', diff: SAMPLE_DIFF, approval: makeApproval(), force: true }],
    ['edit', { ...goodEdit, edits: [{ path: 'index.html', find: 'a', replace: 'b', mode: 'delete' }] }],
  ])('denies a %s call that carries an argument the contract does not define', (tool, a) => {
    expect(policy().checkToolCall(call(tool, a), makeCtx(), SAMPLE_DIFF)).toMatchObject({
      allowed: false,
      code: 'INVALID_ARGUMENTS',
    });
  });

  it('keeps the allow-list it was created with, even if the caller later changes the config object', () => {
    const config = makeConfig();
    const p = createPermissionPolicy(config);
    (config.allowList as { origin: string }[]).push({ origin: 'https://evil.test' });
    expect(p.checkScan({ url: 'https://evil.test/', viewport: { name: 'desktop', width: 1280, height: 800 }, wcagTags: [] })).toMatchObject({
      allowed: false,
      code: 'URL_NOT_ALLOW_LISTED',
    });
  });

  it('allows a well-formed edit call on the working branch', () => {
    expect(policy().checkToolCall(call('edit', goodEdit), makeCtx(), SAMPLE_DIFF)).toEqual({ allowed: true });
  });
});
