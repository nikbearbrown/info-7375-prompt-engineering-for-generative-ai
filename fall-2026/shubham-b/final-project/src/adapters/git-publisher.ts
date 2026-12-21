/**
 * Git side of the PR opener: re-derives the diff from the sandbox branch and pushes one commit to one branch.
 *
 * - `inspect` reads the branch tip and diffs it against the base commit with the editor's own diff flags,
 *   so the bytes equal what the editor hashed.
 * - `remoteBaseHead` reads the tip of the base branch with `git ls-remote` (read-only; same token header as push).
 * - `push` sends exactly `<commit>:refs/heads/<workingBranch>` to `https://github.com/<owner>/<name>.git`
 *   (built from the run's repo, never read from the clone's own remote config). No force, no tags, no other
 *   ref, no deletion. The token goes in through the environment (an http extraheader), never on the command
 *   line, and is scrubbed from any error text.
 */

import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { ToolError } from '../errors';
import type { BranchPublisher, BranchSnapshot } from '../github/ports';
import type { RepoRef } from '../types';
import { diffAgainstBase, git, type SandboxInfo } from './git-sandbox';

const run = promisify(execFile);
const BRANCH = /^[a-z0-9][a-z0-9._-]*\/[A-Za-z0-9._-]+$/;
const COMMIT = /^[0-9a-f]{40,64}$/;
const BASE_BRANCH = /^[A-Za-z0-9][A-Za-z0-9._/-]*$/;

export interface GitSandboxPublisherOptions {
  readonly sandbox: SandboxInfo;
  /** Where to push. Default: https://github.com/<owner>/<name>.git. Tests point it at a local bare repository. */
  readonly remoteUrl?: (repo: RepoRef) => string;
}

export class GitSandboxPublisher implements BranchPublisher {
  constructor(private readonly o: GitSandboxPublisherOptions) {}

  private assertBranch(branch: string): void {
    if (branch !== this.o.sandbox.branch || !BRANCH.test(branch)) {
      throw new ToolError('open_pr', 'PUSH_FAILED', 'this publisher serves exactly one working branch', false);
    }
  }

  async inspect(branch: string): Promise<BranchSnapshot> {
    this.assertBranch(branch);
    try {
      const commit = (await git(this.o.sandbox.dir, ['rev-parse', '--verify', `refs/heads/${branch}^{commit}`])).trim();
      const diff = await diffAgainstBase(this.o.sandbox.dir, this.o.sandbox.baseCommit, commit);
      return { commit, baseCommit: this.o.sandbox.baseCommit, diff };
    } catch (e) {
      throw new ToolError('open_pr', 'DIFF_MISMATCH', `could not re-derive the diff from the branch: ${(e as Error).message.slice(0, 200)}`, false);
    }
  }

  private remoteUrl(repo: RepoRef): string {
    return this.o.remoteUrl ? this.o.remoteUrl(repo) : `https://github.com/${repo.owner}/${repo.name}.git`;
  }

  /** The token goes in through the environment as an http extraheader, never on the command line. */
  private authEnv(token: string): { env: NodeJS.ProcessEnv; basic: string } {
    const basic = Buffer.from(`x-access-token:${token}`).toString('base64');
    const env: NodeJS.ProcessEnv = {
      ...process.env,
      GIT_TERMINAL_PROMPT: '0',
      GIT_CONFIG_NOSYSTEM: '1',
      GIT_ASKPASS: '',
      GIT_CONFIG_COUNT: '1',
      GIT_CONFIG_KEY_0: 'http.https://github.com/.extraheader',
      GIT_CONFIG_VALUE_0: `AUTHORIZATION: basic ${basic}`,
    };
    return { env, basic };
  }

  async remoteBaseHead(a: { repo: RepoRef; baseBranch: string; token: string }): Promise<string> {
    const b = a.baseBranch;
    if (!BASE_BRANCH.test(b) || b.includes('..') || b.endsWith('/') || b.endsWith('.lock')) {
      throw new ToolError('open_pr', 'PUSH_FAILED', 'the base branch is not a plain branch name', false);
    }
    const { env, basic } = this.authEnv(a.token);
    let out: string;
    try {
      const r = await run(
        'git',
        ['-c', 'core.hooksPath=/dev/null', '-c', 'credential.helper=', '-c', 'protocol.ext.allow=never', 'ls-remote', '--heads', '--', this.remoteUrl(a.repo), `refs/heads/${b}`],
        { cwd: this.o.sandbox.dir, env, maxBuffer: 1024 * 1024 } as never,
      );
      out = String((r as { stdout: unknown }).stdout);
    } catch (e) {
      const raw = String((e as { stderr?: unknown }).stderr ?? (e as Error).message ?? e);
      const safe = [a.token, basic].reduce((acc, x) => acc.split(x).join('[redacted]'), raw).slice(0, 300);
      throw new ToolError('open_pr', 'PUSH_FAILED', `could not read the base branch on the remote: ${safe}`, true);
    }
    const line = out.split('\n').map((l) => l.split('\t')).find(([, ref]) => ref === `refs/heads/${b}`);
    const sha = line?.[0] ?? '';
    if (!COMMIT.test(sha)) throw new ToolError('open_pr', 'PUSH_FAILED', `the base branch ${b} was not found on the remote`, false);
    return sha;
  }

  async push(a: { repo: RepoRef; branch: string; commit: string; token: string }): Promise<void> {
    this.assertBranch(a.branch);
    if (!COMMIT.test(a.commit)) throw new ToolError('open_pr', 'PUSH_FAILED', 'not a commit id', false);
    const url = this.remoteUrl(a.repo);
    const { env, basic } = this.authEnv(a.token);
    try {
      await run(
        'git',
        [
          '-c', 'core.hooksPath=/dev/null',
          '-c', 'credential.helper=',
          '-c', 'protocol.ext.allow=never',
          'push', '--porcelain', '--no-follow-tags', '--no-verify', '--', url, `${a.commit}:refs/heads/${a.branch}`,
        ],
        { cwd: this.o.sandbox.dir, env, maxBuffer: 8 * 1024 * 1024 } as never,
      );
    } catch (e) {
      const raw = String((e as { stderr?: unknown }).stderr ?? (e as Error).message ?? e);
      const safe = [a.token, basic].reduce((acc, x) => acc.split(x).join('[redacted]'), raw).slice(0, 300);
      throw new ToolError('open_pr', 'PUSH_FAILED', `git push failed: ${safe}`, true);
    }
  }
}
