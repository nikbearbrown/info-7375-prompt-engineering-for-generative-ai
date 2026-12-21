/**
 * The guard (docs/CONTRACT.md section 3.4): every tool call is checked in code before the raw tool
 * is touched. A denied call never reaches the tool. This is where "enforced in code, not in the
 * prompt" is proved: the assertions are about what the raw tools were NOT asked to do.
 */
import { describe, expect, it } from 'vitest';
import { PolicyDeniedError } from '../src/errors';
import { createPermissionPolicy, guardTools } from '../src/policy';
import type { EditRequest, OpenPrArgs, PolicyContext, ScanHooks, ScanRequest } from '../src/types';
import {
  DESKTOP,
  makeApproval,
  makeConfig,
  makeCtx,
  makeScan,
  PAGE,
  REPO,
  SAMPLE_DIFF,
  SANDBOX_ID,
  V1,
  WORKING_BRANCH,
} from './support/builders';
import { FakeEditor, FakePrOpener, FakeRescanner, FakeScanner } from './support/fakes';
import { makeRescan } from './support/builders';

function setup(over: { scanner?: FakeScanner; ctx?: () => PolicyContext } = {}) {
  const scanner = over.scanner ?? new FakeScanner(() => makeScan([V1]));
  const editor = new FakeEditor();
  const rescanner = new FakeRescanner(() => makeRescan([]));
  const prOpener = new FakePrOpener();
  const policy = createPermissionPolicy(makeConfig());
  const guarded = guardTools({ scanner, editor, rescanner, prOpener }, policy, over.ctx ?? (() => makeCtx()));
  const rawCallCount = () =>
    scanner.calls.length + editor.applyCalls.length + editor.readCalls.length + editor.resetCalls.length +
    rescanner.calls.length + prOpener.calls.length;
  return { scanner, editor, rescanner, prOpener, guarded, rawCallCount };
}

const scanReq = (url: string): ScanRequest => ({ url, viewport: DESKTOP, wcagTags: ['wcag2a'] });
const editReq = (over: Partial<EditRequest> = {}): EditRequest => ({
  sandboxId: SANDBOX_ID,
  branch: WORKING_BRANCH,
  summary: 'Fix image-alt',
  edits: [{ path: 'index.html', find: 'a', replace: 'b' }],
  ...over,
});
const prArgs = (over: Partial<OpenPrArgs> = {}): OpenPrArgs => ({
  repo: REPO,
  headBranch: WORKING_BRANCH,
  baseBranch: 'main',
  title: 'Fix accessibility violations',
  body: 'Verified.',
  diff: SAMPLE_DIFF,
  approval: makeApproval(),
  ...over,
});

describe('guard: scan', () => {
  it('delegates an allowed scan to the raw scanner, with navigation hooks attached', async () => {
    const { guarded, scanner } = setup();
    const result = await guarded.scan(scanReq(PAGE));
    expect(result.violations).toEqual([V1]);
    expect(scanner.calls).toHaveLength(1);
    expect(typeof scanner.calls[0]?.hooks.checkNavigation).toBe('function');
  });

  it('refuses an off-list URL before the raw scanner runs', async () => {
    const { guarded, rawCallCount } = setup();
    await expect(guarded.scan(scanReq('https://evil.test/'))).rejects.toMatchObject({
      name: 'PolicyDeniedError',
      code: 'URL_NOT_ALLOW_LISTED',
    });
    expect(rawCallCount()).toBe(0);
  });

  it('gives the scanner hooks that deny an off-list redirect', async () => {
    let seen: ReturnType<ScanHooks['checkNavigation']> | undefined;
    const scanner = new FakeScanner((_req, hooks) => {
      seen = hooks.checkNavigation(PAGE, 'https://evil.test/landing');
      return makeScan([V1]);
    });
    const { guarded } = setup({ scanner });
    await guarded.scan(scanReq(PAGE)).catch(() => undefined);
    expect(seen).toMatchObject({ allowed: false, code: 'REDIRECT_NOT_ALLOW_LISTED' });
  });

  it('throws and discards the result when the scanner ignores a denied redirect and returns a scan anyway', async () => {
    const scanner = new FakeScanner((_req, hooks) => {
      hooks.checkNavigation(PAGE, 'https://evil.test/landing'); // denial ignored on purpose
      return makeScan([V1], { finalUrl: 'https://evil.test/landing' });
    });
    const { guarded } = setup({ scanner });
    await expect(guarded.scan(scanReq(PAGE))).rejects.toMatchObject({
      name: 'PolicyDeniedError',
      code: 'REDIRECT_NOT_ALLOW_LISTED',
    });
  });

  it('remembers a hook denial even when the scanner returns an allowed final URL and chain', async () => {
    const scanner = new FakeScanner((_req, hooks) => {
      hooks.checkNavigation(PAGE, 'https://evil.test/landing'); // ignored on purpose
      return makeScan([V1]); // looks perfectly fine
    });
    const { guarded } = setup({ scanner });
    await expect(guarded.scan(scanReq(PAGE))).rejects.toMatchObject({ code: 'REDIRECT_NOT_ALLOW_LISTED' });
  });

  it('refuses a scan whose redirect chain passed through an off-list host, even if it ended on an allowed one', async () => {
    const scanner = new FakeScanner(() => makeScan([V1], { redirectChain: [PAGE, 'https://evil.test/hop', PAGE] }));
    const { guarded } = setup({ scanner });
    await expect(guarded.scan(scanReq(PAGE))).rejects.toMatchObject({ code: 'REDIRECT_NOT_ALLOW_LISTED' });
  });

  it('refuses a scan result whose final URL is off the allow-list even if no hook fired', async () => {
    const scanner = new FakeScanner(() => makeScan([V1], { finalUrl: 'https://evil.test/' }));
    const { guarded } = setup({ scanner });
    await expect(guarded.scan(scanReq(PAGE))).rejects.toMatchObject({
      name: 'PolicyDeniedError',
      code: 'REDIRECT_NOT_ALLOW_LISTED',
    });
  });
});

describe('guard: edit, read, reset', () => {
  it('delegates an allowed edit', async () => {
    const { guarded, editor } = setup();
    const result = await guarded.edit(editReq());
    expect(result.branch).toBe(WORKING_BRANCH);
    expect(editor.applyCalls).toHaveLength(1);
  });

  it.each(['main', 'refs/heads/main', 'MAIN', 'origin/main'])('never lets an edit reach the raw editor on branch %j', async (branch) => {
    const { guarded, rawCallCount } = setup();
    await expect(guarded.edit(editReq({ branch }))).rejects.toMatchObject({ code: 'BRANCH_PROTECTED' });
    expect(rawCallCount()).toBe(0);
  });

  it('denies a read of a secrets file', async () => {
    const { guarded, rawCallCount } = setup();
    await expect(
      guarded.read({ sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, path: '.env' }),
    ).rejects.toMatchObject({ code: 'PATH_NOT_ALLOWED' });
    expect(rawCallCount()).toBe(0);
  });

  it('reads the diff of the working branch in this sandbox, and nothing else', async () => {
    const { guarded, editor } = setup();
    await guarded.currentDiff();
    expect(editor.currentDiffCalls).toEqual([{ sandboxId: SANDBOX_ID, branch: WORKING_BRANCH }]);
  });

  it('lets the loop reset only the working branch', async () => {
    const { guarded, editor } = setup();
    await guarded.reset({ sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, toCommit: 'base0' });
    expect(editor.resetCalls).toHaveLength(1);
  });

  it.each([
    ['main', 'BRANCH_PROTECTED'],
    ['a11yproof/other-run', 'BRANCH_NOT_ALLOWED'],
  ])('refuses to reset %s', async (branch, code) => {
    const { guarded, rawCallCount } = setup();
    await expect(guarded.reset({ sandboxId: SANDBOX_ID, branch, toCommit: 'base0' })).rejects.toMatchObject({ code });
    expect(rawCallCount()).toBe(0);
  });
});

describe('guard: open a pull request', () => {
  it('refuses a PR without an approval and never calls the raw PR opener', async () => {
    const { guarded, prOpener } = setup();
    const { approval: _omitted, ...noApproval } = prArgs();
    await expect(guarded.openPr(noApproval)).rejects.toMatchObject({ code: 'PR_APPROVAL_REQUIRED' });
    expect(prOpener.calls).toHaveLength(0);
  });

  it('opens a PR with a valid approval, handing the raw opener a verified request without autoMerge', async () => {
    const { guarded, prOpener, editor } = setup();
    editor.tamperCurrentDiffWith = SAMPLE_DIFF;
    const result = await guarded.openPr(prArgs());
    expect(result.number).toBe(1);
    expect(prOpener.calls).toHaveLength(1);
    expect(prOpener.calls[0]?.diff).toBe(SAMPLE_DIFF);
    expect(prOpener.calls[0]).not.toHaveProperty('autoMerge');
  });

  it('re-reads the branch diff itself and refuses if it is no longer the approved diff', async () => {
    const { guarded, prOpener, editor } = setup();
    editor.tamperCurrentDiffWith = SAMPLE_DIFF.replace('Acme logo', 'Acme logo!');
    await expect(guarded.openPr(prArgs())).rejects.toMatchObject({ code: 'APPROVAL_INVALID' });
    expect(editor.currentDiffCalls).toHaveLength(1);
    expect(prOpener.calls).toHaveLength(0);
  });

  it('reads consumed nonces fresh on every call, so a replay is refused', async () => {
    const used = new Set<string>();
    const { guarded, prOpener, editor } = setup({ ctx: () => makeCtx({ consumedNonces: new Set(used) }) });
    editor.tamperCurrentDiffWith = SAMPLE_DIFF;
    await guarded.openPr(prArgs());
    used.add('nonce_approval_1');
    await expect(guarded.openPr(prArgs())).rejects.toMatchObject({ code: 'APPROVAL_INVALID' });
    expect(prOpener.calls).toHaveLength(1);
  });
});

describe('guard: it remembers the first denial itself', () => {
  it('has no denial before anything is denied', () => {
    expect(setup().guarded.denied()).toBeNull();
  });

  it('keeps the first denial, even if the caller swallowed the rejection', async () => {
    const { guarded } = setup();
    await guarded.edit(editReq({ branch: 'main' })).catch(() => undefined); // swallowed
    await guarded.scan(scanReq('https://evil.test/')).catch(() => undefined); // a later denial
    expect(guarded.denied()).toMatchObject({ name: 'PolicyDeniedError', code: 'BRANCH_PROTECTED' });
  });

  it('does not count a tool failure as a denial', async () => {
    const { guarded } = setup();
    await guarded.edit(editReq());
    expect(guarded.denied()).toBeNull();
  });
});

describe('guard: dispatch of model-proposed calls', () => {
  it('denies an unknown tool without touching any raw tool, and names what was attempted', async () => {
    const { guarded, rawCallCount } = setup();
    const err = await guarded.dispatch({ tool: 'git_push', args: { remote: 'origin', ref: 'main' } }, ['edit']).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(PolicyDeniedError);
    expect(err).toMatchObject({ code: 'UNKNOWN_TOOL', attempted: 'git_push' });
    expect(rawCallCount()).toBe(0);
  });

  it('routes a valid edit call and wraps the result with its tool name', async () => {
    const { guarded, editor } = setup();
    const out = await guarded.dispatch({ tool: 'edit', args: editReq() }, ['edit']);
    expect(out.tool).toBe('edit');
    expect(editor.applyCalls).toHaveLength(1);
  });

  it('asks the raw editor for the current diff before judging an open_pr call, and refuses one without approval', async () => {
    const { guarded, prOpener, editor } = setup();
    const { approval: _omitted, ...noApproval } = prArgs();
    await expect(guarded.dispatch({ tool: 'open_pr', args: noApproval }, ['edit'])).rejects.toMatchObject({
      code: 'PR_APPROVAL_REQUIRED',
    });
    expect(editor.currentDiffCalls).toHaveLength(1);
    expect(prOpener.calls).toHaveLength(0);
  });

  it('judges the policy before the phase: a PR call without approval is a PR denial, not a phase denial', async () => {
    const { guarded } = setup();
    const { approval: _omitted, ...noApproval } = prArgs();
    await expect(guarded.dispatch({ tool: 'open_pr', args: noApproval }, ['edit'])).rejects.toMatchObject({
      code: 'PR_APPROVAL_REQUIRED',
    });
  });

  it('refuses a call the policy allows but the phase does not accept, and never touches the raw tool', async () => {
    const { guarded, rawCallCount } = setup();
    await expect(guarded.dispatch({ tool: 'scan', args: scanReq(PAGE) }, ['edit'])).rejects.toMatchObject({
      code: 'TOOL_NOT_PERMITTED_IN_PHASE',
    });
    expect(rawCallCount()).toBe(0);
  });

  it('denies a call whose arguments carry an undefined key', async () => {
    const { guarded, rawCallCount } = setup();
    await expect(guarded.dispatch({ tool: 'edit', args: { ...editReq(), force: true } }, ['edit'])).rejects.toMatchObject({
      code: 'INVALID_ARGUMENTS',
    });
    expect(rawCallCount()).toBe(0);
  });
});

describe('guard: the scanner can ask whether the allow-list covers a request, without that being a denial (review finding R-02)', () => {
  const ORIGIN = 'http://127.0.0.1:4173';
  const PAGE_URL = `${ORIGIN}/demo/index.html`;
  /** A scan that really ended on the page that was asked for, so the guard's own check of the result passes. */
  const scanOfPage = () => makeScan([V1], { requestedUrl: PAGE_URL, finalUrl: PAGE_URL, redirectChain: [PAGE_URL] });
  function guardWithPrefix(scanner: FakeScanner) {
    const policy = createPermissionPolicy(makeConfig({ allowList: [{ origin: ORIGIN, pathPrefix: '/demo' }], targets: [{ url: `${ORIGIN}/demo/index.html`, viewports: [DESKTOP] }] }));
    return guardTools({ scanner, editor: new FakeEditor(), rescanner: new FakeRescanner(() => makeRescan([])), prOpener: new FakePrOpener() }, policy, () => makeCtx());
  }

  it('hands the scanner an allowsRequest that follows the allow-list path prefix', async () => {
    const answers: Record<string, boolean | undefined> = {};
    const scanner = new FakeScanner((_req, hooks) => {
      for (const u of [`${ORIGIN}/demo/site.css`, `${ORIGIN}/demo`, `${ORIGIN}/secret/data.json`, `${ORIGIN}/demo-evil/x`, `${ORIGIN}/demo/../secret/x`, `${ORIGIN}/demo/..%2fsecret/x`, 'https://evil.test/x']) {
        answers[u] = hooks.allowsRequest?.(u);
      }
      return scanOfPage();
    });
    await guardWithPrefix(scanner).scan(scanReq(`${ORIGIN}/demo/index.html`));
    expect(answers).toEqual({
      [`${ORIGIN}/demo/site.css`]: true,
      [`${ORIGIN}/demo`]: true,
      [`${ORIGIN}/secret/data.json`]: false,
      [`${ORIGIN}/demo-evil/x`]: false,
      [`${ORIGIN}/demo/../secret/x`]: false,
      [`${ORIGIN}/demo/..%2fsecret/x`]: false,
      'https://evil.test/x': false,
    });
  });

  it('does not record a denial when the scanner asks: a page requesting an outside path is not a policy denial', async () => {
    const scanner = new FakeScanner((_req, hooks) => {
      hooks.allowsRequest?.(`${ORIGIN}/secret/data.json`);
      return scanOfPage();
    });
    const guarded = guardWithPrefix(scanner);
    await expect(guarded.scan(scanReq(`${ORIGIN}/demo/index.html`))).resolves.toBeDefined();
    expect(guarded.denied()).toBeNull();
  });

  it('still records a denial when the scanner reports a navigation that is off the allow-list', async () => {
    const scanner = new FakeScanner((_req, hooks) => {
      hooks.checkNavigation(`${ORIGIN}/demo/index.html`, `${ORIGIN}/secret/data.json`);
      return scanOfPage();
    });
    const guarded = guardWithPrefix(scanner);
    await expect(guarded.scan(scanReq(`${ORIGIN}/demo/index.html`))).rejects.toBeInstanceOf(PolicyDeniedError);
    expect(guarded.denied()).toMatchObject({ code: 'REDIRECT_NOT_ALLOW_LISTED' });
  });
});
