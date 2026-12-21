/**
 * Rules for files that hold a secret (the gate's private key, the GitHub App's private key).
 * A secret file must be a regular file, owner-only (no group or other bits), and outside any git work tree,
 * so it cannot be committed by accident. Error messages name the path and the rule, never the content.
 */

import { existsSync, lstatSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

/** Walks up from `path` looking for a `.git` entry. */
export function insideGitWorkTree(path: string): boolean {
  let dir = dirname(resolve(path));
  for (;;) {
    if (existsSync(resolve(dir, '.git'))) return true;
    const parent = dirname(dir);
    if (parent === dir) return false;
    dir = parent;
  }
}

export function assertSecretFileSafe(path: string): void {
  const st = lstatSync(path);
  if (!st.isFile()) throw new Error(`${path}: a secret file must be a regular file (not a link or directory)`);
  if (process.platform !== 'win32' && (st.mode & 0o077) !== 0) {
    throw new Error(`${path}: the file is readable by other users. Run: chmod 600 <file>`);
  }
  if (insideGitWorkTree(path)) throw new Error(`${path}: a secret file must not live inside a git working tree`);
}

export function assertDirOutsideGit(dir: string): void {
  if (insideGitWorkTree(resolve(dir, 'x'))) throw new Error(`${dir}: key files must not be stored inside a git working tree`);
}
