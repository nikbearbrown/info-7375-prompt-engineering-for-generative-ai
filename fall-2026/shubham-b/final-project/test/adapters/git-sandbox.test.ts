import { mkdirSync, symlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { hashDiff } from '../../src/approval';
import { GitSandboxEditor, provisionSandbox } from '../../src/adapters/git-sandbox';
import { gitIn, makeRepo, tempDir } from './helpers';

const HTML = '<html><body>\n<img src="logo.png">\n</body></html>\n';

async function setup() {
  const source = makeRepo({ 'index.html': HTML });
  const sandbox = await provisionSandbox({ source, baseBranch: 'main', runId: 'run_1', branchPrefix: 'a11yproof/', root: tempDir('sbx') });
  return { source, sandbox, editor: new GitSandboxEditor(sandbox) };
}
const req = (s: { sandboxId: string; branch: string }, over = {}) => ({
  sandboxId: s.sandboxId,
  branch: s.branch,
  summary: 'Add alt text',
  edits: [{ path: 'index.html', find: '<img src="logo.png">', replace: '<img src="logo.png" alt="Acme logo">' }],
  ...over,
});

describe('GitSandboxEditor', () => {
  it('works on a new branch cut from the base, and leaves the source repo and its main alone', async () => {
    const { source, sandbox, editor } = await setup();
    const before = gitIn(source, 'rev-parse', 'main');
    expect(sandbox.branch).toBe('a11yproof/run_1');
    const result = await editor.apply(req(sandbox));
    expect(result.diff).toContain('+<img src="logo.png" alt="Acme logo">');
    expect(result.diffHash).toBe(hashDiff(result.diff));
    expect(result.files).toEqual(['index.html']);
    expect(result.baseCommit).toBe(sandbox.baseCommit);
    expect(gitIn(source, 'rev-parse', 'main')).toBe(before);
    expect(gitIn(sandbox.dir, 'rev-parse', '--abbrev-ref', 'HEAD')).toBe('a11yproof/run_1');
  });

  it('the branch diff accumulates and a reset returns to an earlier commit exactly', async () => {
    const { sandbox, editor } = await setup();
    const first = await editor.apply(req(sandbox));
    const second = await editor.apply(req(sandbox, { edits: [{ path: 'index.html', find: '<body>', replace: '<body class="x">' }] }));
    expect(second.diff).toContain('class="x"');
    expect(second.fixDiff).not.toContain('+<img');
    await editor.reset({ sandboxId: sandbox.sandboxId, branch: sandbox.branch, toCommit: first.commit });
    expect((await editor.currentDiff(sandbox)).diff).toBe(first.diff);
    await editor.reset({ sandboxId: sandbox.sandboxId, branch: sandbox.branch, toCommit: sandbox.baseCommit });
    expect((await editor.currentDiff(sandbox)).diff).toBe('');
  });

  it('applies nothing when one of several edits does not apply', async () => {
    const { sandbox, editor } = await setup();
    await expect(
      editor.apply(req(sandbox, { edits: [
        { path: 'index.html', find: '<body>', replace: '<body id="b">' },
        { path: 'index.html', find: 'does not exist', replace: 'x' },
      ] })),
    ).rejects.toMatchObject({ code: 'EDIT_NOT_APPLICABLE' });
    expect((await editor.currentDiff(sandbox)).diff).toBe('');
  });

  it('refuses a find text that occurs twice', async () => {
    const { sandbox, editor } = await setup();
    await expect(editor.apply(req(sandbox, { edits: [{ path: 'index.html', find: 'body', replace: 'main' }] }))).rejects.toMatchObject({ code: 'EDIT_NOT_APPLICABLE' });
  });

  it('refuses another branch or sandbox even if the guard were bypassed', async () => {
    const { sandbox, editor } = await setup();
    await expect(editor.apply(req(sandbox, { branch: 'main' }))).rejects.toMatchObject({ code: 'SANDBOX_UNAVAILABLE' });
    await expect(editor.apply(req(sandbox, { sandboxId: 'sbx_other' }))).rejects.toMatchObject({ code: 'SANDBOX_UNAVAILABLE' });
    await expect(editor.reset({ sandboxId: sandbox.sandboxId, branch: 'main', toCommit: sandbox.baseCommit })).rejects.toMatchObject({ code: 'SANDBOX_UNAVAILABLE' });
  });

  it('refuses a missing file, a path that escapes the clone, and a symlink', async () => {
    const { sandbox, editor } = await setup();
    mkdirSync(join(sandbox.dir, 'linked'));
    symlinkSync('/etc/hostname', join(sandbox.dir, 'link.html'));
    writeFileSync(join(sandbox.dir, '..', 'outside.html'), 'x');
    for (const path of ['nope.html', '../outside.html', 'link.html']) {
      await expect(editor.apply(req(sandbox, { edits: [{ path, find: 'x', replace: 'y' }] }))).rejects.toMatchObject({ name: 'ToolError' });
    }
    await expect(editor.read({ sandboxId: sandbox.sandboxId, branch: sandbox.branch, path: 'link.html' })).rejects.toMatchObject({ name: 'ToolError' });
  });

  it('reads a file as untrusted text, and refuses to reset to a commit that is not on the branch', async () => {
    const { source, sandbox, editor } = await setup();
    const text = await editor.read({ sandboxId: sandbox.sandboxId, branch: sandbox.branch, path: 'index.html' });
    expect(text).toMatchObject({ kind: 'untrusted_page_text', origin: 'repo:index.html', text: HTML });
    gitIn(source, 'commit', '--allow-empty', '--quiet', '-m', 'elsewhere');
    await expect(
      editor.reset({ sandboxId: sandbox.sandboxId, branch: sandbox.branch, toCommit: gitIn(source, 'rev-parse', 'HEAD') }),
    ).rejects.toMatchObject({ code: 'COMMIT_FAILED' });
  });

  it('does not run hooks from the repository', async () => {
    const source = makeRepo({ 'index.html': HTML });
    writeFileSync(join(source, '.git', 'hooks', 'pre-commit'), '#!/bin/sh\ntouch /tmp/a11yproof-hook-ran\nexit 1\n', { mode: 0o755 });
    const sandbox = await provisionSandbox({ source, baseBranch: 'main', runId: 'run_2', branchPrefix: 'a11yproof/', root: tempDir('sbx') });
    const editor = new GitSandboxEditor(sandbox);
    await expect(editor.apply(req(sandbox))).resolves.toMatchObject({ files: ['index.html'] });
  });
});
