// Round 13 of the end-to-end pass (2026-12-20, evidence/44). Written before the fixes; found by a
// separate read-only Claude reviewer of the round 12 fixes, who found no bug on the README's path and
// no refusal of legitimate use, only these three cosmetic ones (each confirmed by running it):
// Y1: `eval --out runs/q2/.` (a folder spelled with a final ".") still ran and then crashed.
// Y2: an extra word after a gate subcommand got the hint about `--`, which is about another mistake.
// Y3: a --reason text starting with "--" was reported as an unknown option, not as a value problem.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const env = { ...process.env, PATH: '/nonexistent' };
const dev = join(root, 'fixtures', 'dev');
function run(cwd: string, script: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, script), ...args], {
    cwd,
    encoding: 'utf8',
    env,
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r13-'));

describe('Y1: a folder spelled with a final "." is refused before the run', () => {
  it('--out <new folder>/.', () => {
    const r = run(root, 'eval/run-eval.ts', '--out', `${fresh()}/q2/.`);
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/is a folder/);
    expect(r.out).not.toContain('passed');
  });
});

describe('Y2: an extra word after a gate subcommand says what the subcommand takes', () => {
  it('gate show with two ids, gate list with one', () => {
    const cwd = fresh();
    run(cwd, 'src/cli.ts', 'run', '--mailbox', dev, '--max-steps', '2');
    const show = run(cwd, 'src/cli.ts', 'gate', 'show', 'p-d01', 'p-d02');
    expect(show.out).toMatch(/unexpected argument p-d02 \(gate show takes one item id\)/);
    const list = run(cwd, 'src/cli.ts', 'gate', 'list', 'extra');
    expect(list.out).toMatch(/unexpected argument extra \(gate list takes no item id\)/);
    expect(show.code).toBe(1);
    expect(list.code).toBe(1);
  });
});

describe('Y3: an option value starting with "--" is reported as a value problem', () => {
  it('gate refuse --reason "--too terse"', () => {
    const cwd = fresh();
    run(cwd, 'src/cli.ts', 'run', '--mailbox', dev, '--max-steps', '2');
    const r = run(cwd, 'src/cli.ts', 'gate', 'refuse', 'p-d01', '--reason', '--too terse');
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/--reason needs a value \(a value cannot start with --\)/);
  });
});
