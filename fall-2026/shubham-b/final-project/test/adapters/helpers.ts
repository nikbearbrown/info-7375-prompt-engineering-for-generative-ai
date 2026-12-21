import { execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export function tempDir(prefix: string): string {
  return mkdtempSync(join(tmpdir(), `a11yproof-${prefix}-`));
}

const GIT_ENV = {
  ...process.env,
  GIT_AUTHOR_NAME: 'Fixture',
  GIT_AUTHOR_EMAIL: 'fixture@invalid',
  GIT_COMMITTER_NAME: 'Fixture',
  GIT_COMMITTER_EMAIL: 'fixture@invalid',
};

/** A throwaway repo on branch `main` with the given files. */
export function makeRepo(files: Record<string, string>): string {
  const dir = tempDir('repo');
  const g = (...a: string[]) => execFileSync('git', a, { cwd: dir, env: GIT_ENV, stdio: 'pipe' }).toString().trim();
  g('init', '--quiet', '-b', 'main');
  for (const [path, text] of Object.entries(files)) {
    const full = join(dir, path);
    mkdirSync(join(full, '..'), { recursive: true });
    writeFileSync(full, text);
  }
  g('add', '.');
  g('commit', '--quiet', '-m', 'initial');
  return dir;
}

export const gitIn = (dir: string, ...a: string[]): string =>
  execFileSync('git', a, { cwd: dir, env: GIT_ENV, stdio: 'pipe' }).toString().trim();

export const BROWSER_TESTS = process.env['A11YPROOF_ADAPTER_BROWSER'] === '1';
