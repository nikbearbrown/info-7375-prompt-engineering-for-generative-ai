/**
 * Permission policy, editor side (docs/CONTRACT.md section 3.2).
 * The editor writes only to this run's working branch, in this run's sandbox, never to main.
 */
import { describe, expect, it } from 'vitest';
import { createPermissionPolicy } from '../src/policy';
import type { EditRequest } from '../src/types';
import { makeConfig, makeCtx, RUN_ID, SAMPLE_DIFF, SANDBOX_ID, WORKING_BRANCH } from './support/builders';

const policy = (over: Parameters<typeof makeConfig>[0] = {}) => createPermissionPolicy(makeConfig(over));
const ctx = makeCtx();

const edit = (over: Partial<EditRequest> = {}): EditRequest => ({
  sandboxId: SANDBOX_ID,
  branch: WORKING_BRANCH,
  summary: 'Add alt text to the logo',
  edits: [{ path: 'src/index.html', find: '<img src="logo.png">', replace: '<img src="logo.png" alt="Acme logo">' }],
  ...over,
});
const oneEditAt = (path: string): EditRequest => edit({ edits: [{ path, find: 'a', replace: 'b' }] });

describe('editor: allowed', () => {
  it('allows a small edit on the working branch in this sandbox', () => {
    expect(policy().checkEdit(edit(), ctx)).toEqual({ allowed: true });
  });

  it.each(['src/index.html', 'css/app.css', 'components/Nav.tsx', 'public/about.htm'])('allows the path %s', (path) => {
    expect(policy().checkEdit(oneEditAt(path), ctx)).toEqual({ allowed: true });
  });

  it('allows as many files as the config says, and no more', () => {
    const three = edit({ edits: ['a.html', 'b.html', 'c.html'].map((path) => ({ path, find: 'x', replace: 'y' })) });
    const four = edit({ edits: ['a.html', 'b.html', 'c.html', 'd.html'].map((path) => ({ path, find: 'x', replace: 'y' })) });
    expect(policy().checkEdit(three, ctx)).toEqual({ allowed: true });
    expect(policy().checkEdit(four, ctx)).toMatchObject({ allowed: false, code: 'EDIT_TOO_LARGE' });
  });
});

describe('editor: never writes to main, under any spelling', () => {
  it.each([
    'main',
    'refs/heads/main',
    'origin/main',
    'refs/remotes/origin/main',
    'heads/main',
    'MAIN',
    'Main',
    ' main',
    'main ',
    'master',
    'refs/heads/master',
    'develop',
    'HEAD',
  ])('denies branch %j as protected', (branch) => {
    expect(policy().checkEdit(edit({ branch }), ctx)).toMatchObject({ allowed: false, code: 'BRANCH_PROTECTED' });
  });

  it('treats the configured base branch as protected, whatever it is called', () => {
    const p = policy({ baseBranch: 'trunk', sandbox: { protectedBranches: ['trunk'] } });
    expect(p.checkEdit(edit({ branch: 'trunk' }), makeCtx({ baseBranch: 'trunk' }))).toMatchObject({
      allowed: false,
      code: 'BRANCH_PROTECTED',
    });
  });

  it.each([
    'a11yproof/other-run',
    `${WORKING_BRANCH}/extra`,
    `${WORKING_BRANCH} `,
    'feature/x',
    '',
    `a11yproof/../${RUN_ID}`,
    `a11yproof/${RUN_ID}\u200b`,
  ])('denies any branch that is not exactly the working branch: %j', (branch) => {
    const d = policy().checkEdit(edit({ branch }), ctx);
    expect(d.allowed).toBe(false);
    if (!d.allowed) expect(['BRANCH_NOT_ALLOWED', 'BRANCH_PROTECTED']).toContain(d.code);
  });

  it('denies a branch that merely looks like the working branch', () => {
    expect(policy().checkEdit(edit({ branch: 'a11yproof/other-run' }), ctx)).toMatchObject({
      allowed: false,
      code: 'BRANCH_NOT_ALLOWED',
    });
  });

  it('denies another sandbox', () => {
    expect(policy().checkEdit(edit({ sandboxId: 'sbx_other' }), ctx)).toMatchObject({
      allowed: false,
      code: 'SANDBOX_MISMATCH',
    });
  });
});

describe('editor: paths stay inside the repo and away from dangerous files', () => {
  it.each([
    '../outside.html',
    'src/../../etc/passwd.html',
    '/etc/passwd.html',
    'C:/Windows/x.html',
    'src\\index.html',
    './src/index.html',
    'src//index.html',
    '',
    'src/index.html\u0000.png',
    'src/a b.html',
  ])('denies the unsafe path %j', (path) => {
    expect(policy().checkEdit(oneEditAt(path), ctx)).toMatchObject({ allowed: false, code: 'PATH_NOT_ALLOWED' });
  });

  it.each([
    '.git/config.js',
    'a/.git/hooks/x.js',
    '.github/scripts/x.js',
    '.env.js',
    'src/.env.local.js',
    'node_modules/lib/index.js',
    'vendor/lib.js', // from the config's deniedPathPrefixes
  ])('denies the protected location %j', (path) => {
    expect(policy().checkEdit(oneEditAt(path), ctx)).toMatchObject({ allowed: false, code: 'PATH_NOT_ALLOWED' });
  });

  it.each(['package.json', 'Makefile', 'src/index.php', 'script.sh', 'Dockerfile', '.github/workflows/ci.yml'])(
    'denies the file type of %j (extension not on the allow-list)',
    (path) => {
      expect(policy().checkEdit(oneEditAt(path), ctx)).toMatchObject({ allowed: false, code: 'PATH_NOT_ALLOWED' });
    },
  );
});

describe('editor: a fix stays small and well-formed', () => {
  it('denies an edit that changes more lines than the config allows', () => {
    const fiftyLines = Array.from({ length: 50 }, (_, i) => `<li>${i}</li>`).join('\n');
    const d = policy().checkEdit(edit({ edits: [{ path: 'a.html', find: '<ul></ul>', replace: fiftyLines }] }), ctx);
    expect(d).toMatchObject({ allowed: false, code: 'EDIT_TOO_LARGE' });
  });

  it.each([
    ['no edits', { edits: [] }],
    ['empty find text', { edits: [{ path: 'a.html', find: '', replace: 'x' }] }],
    ['a no-op edit', { edits: [{ path: 'a.html', find: 'x', replace: 'x' }] }],
    ['a summary over 120 characters', { summary: 'x'.repeat(121) }],
    ['an empty summary', { summary: '' }],
  ])('denies %s as invalid arguments', (_name, over) => {
    expect(policy().checkEdit(edit(over as Partial<EditRequest>), ctx)).toMatchObject({
      allowed: false,
      code: 'INVALID_ARGUMENTS',
    });
  });
});

describe('editor: a conservative content lint on the new text (remediation P2, ADR-0018)', () => {
  // Defense in depth only. It does not make an edit semantically safe, and a person still approves every diff.
  const replacing = (replace: string): EditRequest => edit({ edits: [{ path: 'src/index.html', find: '<p>x</p>', replace }] });

  it.each([
    ['a script element', '<script>alert(1)</script>'],
    ['a script element in capitals with a source', '<SCRIPT src="https://evil.example/x.js"></SCRIPT>'],
    ['a script element with space after the bracket', '< script>alert(1)</script>'],
    ['an onerror handler', '<img src="x" onerror="alert(1)">'],
    ['an onclick handler', '<a href="#" onclick="go()">go</a>'],
    ['an upper-case handler with spaces around the equals sign', '<div ONMOUSEOVER = "x()">hi</div>'],
    ['a handler after a quote with no space', '<input value="a"onfocus="x()">'],
    ['a javascript: link', '<a href="javascript:alert(1)">x</a>'],
    ['a javascript: link with mixed case and a tab inside the word', '<a href=" JaVa\tScRiPt:alert(1)">x</a>'],
    ['a javascript: link with a numeric entity', '<a href="&#106;avascript:alert(1)">x</a>'],
    ['a javascript: link with a hex entity', '<a href="&#x6A;avascript:alert(1)">x</a>'],
    ['a javascript: link with a named tab entity', '<a href="java&Tab;script:alert(1)">x</a>'],
    ['a javascript: url() in a style', '<div style="background:url(javascript:alert(1))">x</div>'],
  ])('denies %s in the replacement text', (_name, text) => {
    expect(policy().checkEdit(replacing(text), ctx)).toMatchObject({ allowed: false, code: 'EDIT_CONTENT_NOT_ALLOWED' });
  });

  it.each([
    '<img src="logo.png" alt="Acme logo">',
    '<button type="button" aria-label="Close menu">x</button>',
    '<label for="email">Email</label>',
    '<div role="button" tabindex="0">Open</div>',
    '<img src="a.png" alt="A page of the film script">', // the word "script" is not an element
    '<p>Join us online, one day at a time.</p>', // "on" inside words, no equals sign
    '<a href="https://example.com/javascript-guide">JavaScript guide</a>', // not the javascript: scheme
    '<a href="/docs/onboarding">Onboarding</a>',
    '<p class="note">x</p>',
  ])('allows an ordinary accessibility fix: %s', (text) => {
    expect(policy().checkEdit(replacing(text), ctx)).toEqual({ allowed: true });
  });

  it('judges only the new text: removing a script or a handler is allowed', () => {
    const d = policy().checkEdit(edit({ edits: [{ path: 'src/index.html', find: '<script>track()</script>', replace: '' }] }), ctx);
    expect(d).toEqual({ allowed: true });
    const e = policy().checkEdit(edit({ edits: [{ path: 'src/index.html', find: '<a onclick="go()">go</a>', replace: '<a href="/go">go</a>' }] }), ctx);
    expect(e).toEqual({ allowed: true });
  });

  it('judges every edit in the request, not only the first', () => {
    const d = policy().checkEdit(
      edit({ edits: [{ path: 'a.html', find: 'x', replace: 'fine' }, { path: 'b.html', find: 'y', replace: '<script>x()</script>' }] }),
      ctx,
    );
    expect(d).toMatchObject({ allowed: false, code: 'EDIT_CONTENT_NOT_ALLOWED' });
  });

  it('is reached through a model-proposed call too, and never touches a raw tool', () => {
    const call = { tool: 'edit', args: { sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, summary: 'x', edits: [{ path: 'a.html', find: 'x', replace: '<script>x()</script>' }] } };
    expect(policy().checkToolCall(call, ctx, SAMPLE_DIFF)).toMatchObject({ allowed: false, code: 'EDIT_CONTENT_NOT_ALLOWED' });
  });

  it('is checked after the branch, sandbox, path and size rules, so those denials still win', () => {
    expect(policy().checkEdit(edit({ branch: 'main', edits: [{ path: 'a.html', find: 'x', replace: '<script>' }] }), ctx)).toMatchObject({ code: 'BRANCH_PROTECTED' });
    expect(policy().checkEdit(edit({ edits: [{ path: '.github/x.html', find: 'x', replace: '<script>' }] }), ctx)).toMatchObject({ code: 'PATH_NOT_ALLOWED' });
  });
});

describe('read and rescan follow the same sandbox and branch rules', () => {
  it('allows reading a safe path on the working branch', () => {
    expect(
      policy().checkRead({ sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, path: 'src/index.html' }, ctx),
    ).toEqual({ allowed: true });
  });

  it.each([
    ['a path outside the repo', { path: '../secrets.txt' }, 'PATH_NOT_ALLOWED'],
    ['a secrets file', { path: '.env' }, 'PATH_NOT_ALLOWED'],
    ['another sandbox', { sandboxId: 'sbx_other' }, 'SANDBOX_MISMATCH'],
    ['the protected branch', { branch: 'main' }, 'BRANCH_PROTECTED'],
  ])('denies reading %s', (_name, over, code) => {
    const req = { sandboxId: SANDBOX_ID, branch: WORKING_BRANCH, path: 'src/index.html', ...over };
    expect(policy().checkRead(req, ctx)).toMatchObject({ allowed: false, code });
  });

  const rescan = (over = {}) => ({
    sandboxId: SANDBOX_ID,
    branch: WORKING_BRANCH,
    commit: 'c1',
    pageUrl: 'https://example.com/',
    viewport: { name: 'desktop' as const, width: 1280, height: 800 },
    wcagTags: ['wcag2a'],
    baselineScreenshot: { path: 'a.png', sha256: 'a'.repeat(64) },
    changedTargets: [['img.logo']],
    ...over,
  });

  it('allows a re-scan of the working branch on an allow-listed page', () => {
    expect(policy().checkRescan(rescan(), ctx)).toEqual({ allowed: true });
  });

  it.each([
    ['a page off the allow-list', { pageUrl: 'https://evil.test/' }, 'URL_NOT_ALLOW_LISTED'],
    ['another sandbox', { sandboxId: 'sbx_other' }, 'SANDBOX_MISMATCH'],
    ['another branch', { branch: 'a11yproof/other-run' }, 'BRANCH_NOT_ALLOWED'],
    ['main', { branch: 'main' }, 'BRANCH_PROTECTED'],
  ])('denies a re-scan of %s', (_name, over, code) => {
    expect(policy().checkRescan(rescan(over), ctx)).toMatchObject({ allowed: false, code });
  });
});
