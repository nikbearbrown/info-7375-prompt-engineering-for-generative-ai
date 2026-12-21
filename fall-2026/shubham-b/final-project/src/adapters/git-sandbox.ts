/**
 * Sandbox and EditorTool on plain git.
 *
 * A sandbox is a fresh clone of the repo in its own directory with one branch, `a11yproof/<runId>`, cut from
 * the base branch. The editor works only in that clone and only on that branch. Nothing here pushes: opening
 * a pull request (step 3) is the only code that sends a branch anywhere, and only after a signed approval.
 *
 * Defence in depth: the permission policy already refused anything but the working branch before this code
 * runs. This adapter checks again, so a bug in the guard cannot turn into a write to the base branch.
 *
 * Untrusted repos: git hooks are disabled (core.hooksPath), no shell is used, file paths are resolved with
 * realpath and must stay inside the clone, and symlinks are never followed for reads or writes.
 */

import { execFile } from 'node:child_process';
import { lstatSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve, sep } from 'node:path';
import { promisify } from 'node:util';
import { hashDiff } from '../approval';
import { ToolError } from '../errors';
import type { BranchDiff, EditRequest, EditResult, EditorTool, ReadRequest, ResetRequest, UntrustedText } from '../types';

const run = promisify(execFile);

const SAFE_GIT = [
  '-c', 'core.hooksPath=/dev/null',
  '-c', 'commit.gpgsign=false',
  '-c', 'core.fsmonitor=false',
  '-c', 'protocol.ext.allow=never',
  '-c', 'core.quotepath=false',
] as const;

const MAX_READ_BYTES = 200_000;

/** The diff flags. One definition, so the editor and the PR opener produce byte-identical diffs. */
export const DIFF_FLAGS = ['--text', '--no-color', '--no-ext-diff', '--no-textconv', '--no-renames', '--src-prefix=a/', '--dst-prefix=b/'] as const;

/** The diff of a commit against the base commit, exactly as the editor produces it. */
export function diffAgainstBase(dir: string, baseCommit: string, commit: string): Promise<string> {
  return git(dir, ['diff', ...DIFF_FLAGS, baseCommit, commit]);
}

export async function git(cwd: string, args: readonly string[], input?: string): Promise<string> {
  try {
    const { stdout } = await run('git', [...SAFE_GIT, ...args], {
      cwd,
      maxBuffer: 64 * 1024 * 1024,
      env: { ...process.env, GIT_TERMINAL_PROMPT: '0', GIT_CONFIG_NOSYSTEM: '1', GIT_OPTIONAL_LOCKS: '0' },
      ...(input !== undefined ? { input } : {}),
    } as never);
    return String(stdout);
  } catch (e) {
    throw new Error(`git ${args[0]} failed: ${String((e as { stderr?: unknown }).stderr ?? e).slice(0, 300)}`);
  }
}

export interface SandboxInfo {
  readonly sandboxId: string;
  readonly dir: string;
  readonly branch: string;
  readonly baseBranch: string;
  readonly baseCommit: string;
}

export interface ProvisionOptions {
  /** A local path or URL git can clone. Cloned with --no-local semantics off: a local path is cloned by copy. */
  readonly source: string;
  readonly baseBranch: string;
  readonly runId: string;
  readonly branchPrefix: string;
  /** Parent directory for sandboxes. */
  readonly root: string;
  readonly sandboxId?: string;
}

export async function provisionSandbox(o: ProvisionOptions): Promise<SandboxInfo> {
  const sandboxId = o.sandboxId ?? `sbx_${o.runId}`;
  if (!/^[A-Za-z0-9_-]+$/.test(sandboxId)) throw new ToolError('edit', 'SANDBOX_UNAVAILABLE', 'unsafe sandbox id', false);
  mkdirSync(o.root, { recursive: true });
  const dir = join(resolve(o.root), sandboxId);
  const branch = `${o.branchPrefix}${o.runId}`;
  try {
    await git(o.root, ['clone', '--quiet', '--no-tags', '--branch', o.baseBranch, '--single-branch', '--', o.source, dir]);
    await git(dir, ['checkout', '--quiet', '-b', branch]);
    const baseCommit = (await git(dir, ['rev-parse', 'HEAD'])).trim();
    return { sandboxId, dir, branch, baseBranch: o.baseBranch, baseCommit };
  } catch (e) {
    throw new ToolError('edit', 'SANDBOX_UNAVAILABLE', (e as Error).message, false);
  }
}

export interface CommitIdentity {
  readonly name: string;
  readonly email: string;
}

export class GitSandboxEditor implements EditorTool {
  private chain: Promise<unknown> = Promise.resolve();

  constructor(
    private readonly sandbox: SandboxInfo,
    private readonly author: CommitIdentity = { name: 'A11yProof', email: 'a11yproof@invalid' },
  ) {}

  /** One operation at a time per sandbox. */
  private serial<T>(fn: () => Promise<T>): Promise<T> {
    const next = this.chain.then(fn, fn);
    this.chain = next.catch(() => undefined);
    return next;
  }

  private assertTarget(sandboxId: string, branch: string): void {
    if (sandboxId !== this.sandbox.sandboxId || branch !== this.sandbox.branch) {
      throw new ToolError('edit', 'SANDBOX_UNAVAILABLE', 'this editor serves exactly one sandbox and one working branch', false);
    }
  }

  /** Resolve a repo-relative path inside the clone, refusing symlinks and anything that escapes it. */
  private resolveFile(path: string): string {
    const root = realpathSync(this.sandbox.dir);
    const full = resolve(root, path);
    if (!full.startsWith(root + sep)) throw new ToolError('edit', 'FILE_NOT_FOUND', 'path escapes the sandbox', false);
    let cursor = full;
    while (cursor !== root) {
      try {
        if (lstatSync(cursor).isSymbolicLink()) throw new ToolError('edit', 'FILE_NOT_FOUND', 'symbolic links are not followed', false);
      } catch (e) {
        if (e instanceof ToolError) throw e;
        if ((e as NodeJS.ErrnoException).code !== 'ENOENT') throw e;
      }
      cursor = dirname(cursor);
    }
    return full;
  }

  private async currentBranchIsWorkingBranch(): Promise<void> {
    const head = (await git(this.sandbox.dir, ['rev-parse', '--abbrev-ref', 'HEAD'])).trim();
    if (head !== this.sandbox.branch) {
      throw new ToolError('edit', 'SANDBOX_UNAVAILABLE', 'the sandbox is not on its working branch', false);
    }
  }

  apply(req: EditRequest): Promise<EditResult> {
    return this.serial(async () => {
      this.assertTarget(req.sandboxId, req.branch);
      await this.currentBranchIsWorkingBranch();

      // Validate everything first and write nothing until every edit applies.
      const contents = new Map<string, string>();
      for (const e of req.edits) {
        const file = this.resolveFile(e.path);
        let text = contents.get(file);
        if (text === undefined) {
          try {
            text = readFileSync(file, 'utf8');
          } catch {
            throw new ToolError('edit', 'FILE_NOT_FOUND', `file not found: ${e.path}`, false);
          }
        }
        const first = text.indexOf(e.find);
        if (first === -1) throw new ToolError('edit', 'EDIT_NOT_APPLICABLE', `find text not found in ${e.path}`, false);
        if (text.indexOf(e.find, first + 1) !== -1) {
          throw new ToolError('edit', 'EDIT_NOT_APPLICABLE', `find text occurs more than once in ${e.path}`, false);
        }
        contents.set(file, text.slice(0, first) + e.replace + text.slice(first + e.find.length));
      }

      const paths = [...new Set(req.edits.map((e) => e.path))];
      try {
        for (const [file, text] of contents) writeFileSync(file, text, 'utf8');
        await git(this.sandbox.dir, ['add', '--', ...paths]);
        await git(this.sandbox.dir, [
          '-c', `user.name=${this.author.name}`,
          '-c', `user.email=${this.author.email}`,
          'commit', '--quiet', '--no-verify', '-m', req.summary,
        ]);
      } catch (e) {
        // Leave the branch exactly as it was.
        await git(this.sandbox.dir, ['reset', '--hard', '--quiet', 'HEAD']).catch(() => undefined);
        throw new ToolError('edit', 'COMMIT_FAILED', (e as Error).message, false);
      }

      const commit = (await git(this.sandbox.dir, ['rev-parse', 'HEAD'])).trim();
      const fixDiff = await this.diffArgs(['show', '--format=', commit]);
      const diff = await this.branchDiff();
      return {
        sandboxId: this.sandbox.sandboxId,
        branch: this.sandbox.branch,
        commit,
        baseCommit: this.sandbox.baseCommit,
        fixDiff,
        diff,
        diffHash: hashDiff(diff),
        files: paths,
        changedLines: countChangedLines(fixDiff),
      };
    });
  }

  private async diffArgs(args: readonly string[]): Promise<string> {
    const [cmd, ...rest] = args;
    return git(this.sandbox.dir, [cmd as string, ...DIFF_FLAGS, ...rest]);
  }

  private branchDiff(): Promise<string> {
    return this.diffArgs(['diff', this.sandbox.baseCommit, 'HEAD']);
  }

  read(req: ReadRequest): Promise<UntrustedText> {
    return this.serial(async () => {
      this.assertTarget(req.sandboxId, req.branch);
      const file = this.resolveFile(req.path);
      let bytes: Buffer;
      try {
        bytes = readFileSync(file);
      } catch {
        throw new ToolError('read', 'FILE_NOT_FOUND', `file not found: ${req.path}`, false);
      }
      if (bytes.length > MAX_READ_BYTES) throw new ToolError('read', 'FILE_NOT_FOUND', 'file is too large to read', false);
      return { kind: 'untrusted_page_text' as const, origin: `repo:${req.path}`, text: bytes.toString('utf8') };
    });
  }

  reset(req: ResetRequest): Promise<{ commit: string }> {
    return this.serial(async () => {
      this.assertTarget(req.sandboxId, req.branch);
      await this.currentBranchIsWorkingBranch();
      if (!/^[0-9a-f]{7,64}$/.test(req.toCommit)) throw new ToolError('edit', 'COMMIT_FAILED', 'not a commit id', false);
      // Only a commit that is already on this branch's history (or its base) is a valid target.
      try {
        await git(this.sandbox.dir, ['merge-base', '--is-ancestor', req.toCommit, 'HEAD']);
      } catch {
        throw new ToolError('edit', 'COMMIT_FAILED', 'that commit is not on the working branch', false);
      }
      await git(this.sandbox.dir, ['reset', '--hard', '--quiet', req.toCommit]);
      return { commit: (await git(this.sandbox.dir, ['rev-parse', 'HEAD'])).trim() };
    });
  }

  currentDiff(req: { sandboxId: string; branch: string }): Promise<BranchDiff> {
    return this.serial(async () => {
      this.assertTarget(req.sandboxId, req.branch);
      const diff = await this.branchDiff();
      return { commit: (await git(this.sandbox.dir, ['rev-parse', 'HEAD'])).trim(), diff, diffHash: hashDiff(diff) };
    });
  }
}

function countChangedLines(diff: string): number {
  return diff.split('\n').filter((l) => (l.startsWith('+') || l.startsWith('-')) && !l.startsWith('+++') && !l.startsWith('---')).length;
}
