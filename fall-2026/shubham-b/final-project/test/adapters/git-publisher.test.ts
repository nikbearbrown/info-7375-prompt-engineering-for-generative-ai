/**
 * Real git, local only: the "remote" is a bare repository on disk. No network, no token that means anything.
 */
import { execFileSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { GitSandboxEditor, provisionSandbox } from '../../src/adapters/git-sandbox';
import { GitSandboxPublisher } from '../../src/adapters/git-publisher';
import { ToolError } from '../../src/errors';
import { gitIn, makeRepo, tempDir } from './helpers';

/** Moves `main` on the bare remote forward by one commit, the way someone else's merge would. */
function advanceRemoteMain(remote: string): string {
  const work = tempDir('mover');
  execFileSync('git', ['clone', '--quiet', remote, work]);
  gitIn(work, 'commit', '--quiet', '--allow-empty', '-m', 'someone else merged');
  gitIn(work, 'push', '--quiet', 'origin', 'main');
  return gitIn(remote, 'rev-parse', 'main');
}

const HTML = '<html><body>\n<img src="logo.png">\n</body></html>\n';
const REPO = { owner: 'acme', name: 'site' };

async function setup() {
  const source = makeRepo({ 'index.html': HTML });
  const remote = tempDir('remote');
  execFileSync('git', ['clone', '--bare', '--quiet', source, remote]);
  const sandbox = await provisionSandbox({ source: remote, baseBranch: 'main', runId: 'run_1', branchPrefix: 'a11yproof/', root: tempDir('sbx') });
  const editor = new GitSandboxEditor(sandbox);
  const publisher = new GitSandboxPublisher({ sandbox, remoteUrl: () => remote });
  const edit = () => editor.apply({ sandboxId: sandbox.sandboxId, branch: sandbox.branch, summary: 'Add alt', edits: [{ path: 'index.html', find: '<img src="logo.png">', replace: '<img src="logo.png" alt="Acme">' }] });
  return { source, remote, sandbox, editor, publisher, edit };
}

describe('GitSandboxPublisher', () => {
  it('re-derives the very same diff bytes the editor produced', async () => {
    const t = await setup();
    const applied = await t.edit();
    const snap = await t.publisher.inspect(t.sandbox.branch);
    expect(snap.diff).toBe(applied.diff);
    expect(snap.commit).toBe(applied.commit);
  });

  it('pushes the one commit to the one working branch, and main is untouched', async () => {
    const t = await setup();
    const mainBefore = gitIn(t.remote, 'rev-parse', 'main');
    const applied = await t.edit();
    await t.publisher.push({ repo: REPO, branch: t.sandbox.branch, commit: applied.commit, token: 'unused' });
    expect(gitIn(t.remote, 'rev-parse', t.sandbox.branch)).toBe(applied.commit);
    expect(gitIn(t.remote, 'rev-parse', 'main')).toBe(mainBefore);
    expect(gitIn(t.remote, 'for-each-ref', '--format=%(refname)').split('\n').sort()).toEqual([`refs/heads/${t.sandbox.branch}`, 'refs/heads/main']);
  });

  it('refuses any other branch, and a commit that is not a plain id', async () => {
    const t = await setup();
    const applied = await t.edit();
    for (const branch of ['main', 'a11yproof/run_2', 'refs/heads/main', '../x']) {
      await expect(t.publisher.inspect(branch)).rejects.toBeInstanceOf(ToolError);
      await expect(t.publisher.push({ repo: REPO, branch, commit: applied.commit, token: 't' })).rejects.toMatchObject({ code: 'PUSH_FAILED' });
    }
    for (const commit of ['main', '--force', 'HEAD', '', applied.commit + ' --force']) {
      await expect(t.publisher.push({ repo: REPO, branch: t.sandbox.branch, commit, token: 't' })).rejects.toMatchObject({ code: 'PUSH_FAILED' });
    }
    expect(gitIn(t.remote, 'for-each-ref', '--format=%(refname)')).toBe('refs/heads/main');
  });

  it('never forces: a remote branch that moved on is a failure, not an overwrite', async () => {
    const t = await setup();
    const first = await t.edit();
    await t.publisher.push({ repo: REPO, branch: t.sandbox.branch, commit: first.commit, token: 'x' });
    // Someone else pushes a different commit to the same branch name.
    const other = await provisionSandbox({ source: t.remote, baseBranch: 'main', runId: 'run_1', branchPrefix: 'a11yproof/', root: tempDir('sbx2'), sandboxId: 'sbx_other' });
    const otherEditor = new GitSandboxEditor(other);
    const theirs = await otherEditor.apply({ sandboxId: 'sbx_other', branch: other.branch, summary: 'Theirs', edits: [{ path: 'index.html', find: '<body>', replace: '<body class="t">' }] });
    // Reset our branch to base and make a different commit, then try to push over theirs.
    await t.editor.reset({ sandboxId: t.sandbox.sandboxId, branch: t.sandbox.branch, toCommit: t.sandbox.baseCommit });
    const ours = await t.editor.apply({ sandboxId: t.sandbox.sandboxId, branch: t.sandbox.branch, summary: 'Ours', edits: [{ path: 'index.html', find: '<body>', replace: '<body class="o">' }] });
    const otherPub = new GitSandboxPublisher({ sandbox: other, remoteUrl: () => t.remote });
    await otherPub.push({ repo: REPO, branch: other.branch, commit: theirs.commit, token: 'x' }).catch(() => undefined);
    await expect(t.publisher.push({ repo: REPO, branch: t.sandbox.branch, commit: ours.commit, token: 'x' })).rejects.toMatchObject({ code: 'PUSH_FAILED' });
    expect(gitIn(t.remote, 'rev-parse', t.sandbox.branch)).not.toBe(ours.commit);
  });

  it('reports the commit the sandbox was cut from, and reads the tip of the base branch on the remote (remediation A5)', async () => {
    const t = await setup();
    await t.edit();
    const snap = await t.publisher.inspect(t.sandbox.branch);
    expect(snap.baseCommit).toBe(t.sandbox.baseCommit);
    expect(await t.publisher.remoteBaseHead({ repo: REPO, baseBranch: 'main', token: 'unused' })).toBe(t.sandbox.baseCommit);
  });

  it('sees the base branch move on the remote', async () => {
    const t = await setup();
    const moved = advanceRemoteMain(t.remote);
    const tip = await t.publisher.remoteBaseHead({ repo: REPO, baseBranch: 'main', token: 'unused' });
    expect(tip).toBe(moved);
    expect(tip).not.toBe(t.sandbox.baseCommit);
  });

  it('refuses a base branch that is not a plain branch name, and one that does not exist on the remote', async () => {
    const t = await setup();
    for (const baseBranch of ['--upload-pack=x', '-x', 'a..b', '', 'main ', 'ma in', '/main']) {
      await expect(t.publisher.remoteBaseHead({ repo: REPO, baseBranch, token: 't' })).rejects.toMatchObject({ code: 'PUSH_FAILED' });
    }
    await expect(t.publisher.remoteBaseHead({ repo: REPO, baseBranch: 'no-such-branch', token: 't' })).rejects.toMatchObject({ code: 'PUSH_FAILED' });
  });

  it('a failed read of the remote base does not leak the token in its message', async () => {
    const t = await setup();
    const p = new GitSandboxPublisher({ sandbox: t.sandbox, remoteUrl: () => '/nonexistent/x.git' });
    const err = (await p.remoteBaseHead({ repo: REPO, baseBranch: 'main', token: 'ghs_SECRET_TOKEN_VALUE' }).catch((e: unknown) => e)) as ToolError;
    expect(err.code).toBe('PUSH_FAILED');
    expect(err.message).not.toContain('ghs_SECRET_TOKEN_VALUE');
  });

  it('a failed push does not leak the token in its message', async () => {
    const t = await setup();
    const applied = await t.edit();
    const p = new GitSandboxPublisher({ sandbox: t.sandbox, remoteUrl: () => `/nonexistent/${'x'.repeat(5)}.git` });
    const err = (await p.push({ repo: REPO, branch: t.sandbox.branch, commit: applied.commit, token: 'ghs_SECRET_TOKEN_VALUE' }).catch((e: unknown) => e)) as ToolError;
    expect(err.code).toBe('PUSH_FAILED');
    expect(err.message).not.toContain('ghs_SECRET_TOKEN_VALUE');
    expect(err.message).not.toContain(Buffer.from('x-access-token:ghs_SECRET_TOKEN_VALUE').toString('base64'));
  });
});
