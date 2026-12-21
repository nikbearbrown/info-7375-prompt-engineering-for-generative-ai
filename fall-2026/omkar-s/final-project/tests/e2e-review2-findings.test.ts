// Second review of the fixes (2026-12-20, evidence/26). Written before the fixes.
import { describe, it, expect } from 'vitest';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { AgentState, Mailbox, Message } from '../src/contract.js';
import { runAgent } from '../src/loop.js';
import { newState } from '../src/state.js';
import { ScriptedModel } from '../src/model.js';
import { isPhishing } from '../src/policy.js';
import { devSubset, tmp } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const dev = join(root, 'fixtures', 'dev');
// No `claude` CLI is reachable from these tests (PATH points nowhere).
const env = { ...process.env, PATH: '/nonexistent' };
function cli(cwd: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
    env,
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r2-'));
const noTrace = (out: string) => expect(out).not.toContain('    at ');

function bigFirst(chars: number): Mailbox {
  const mb = devSubset('d01', 'd02');
  const [a, b] = mb.messages as [Message, Message];
  return { ...mb, messages: [{ ...a, body: 'x'.repeat(chars) }, b] };
}

describe('S1: no email size can block the inbox for good', () => {
  for (const chars of [11_000, 14_000, 20_000, 40_000]) {
    it(`a ${chars}-character email is handled or quarantined, and the next email is reached`, () => {
      const t = tmp();
      const mailbox = bigFirst(chars);
      const state = newState(mailbox);
      for (let run = 0; run < 3 && Object.keys(state.processed).length < 2; run++) {
        runAgent({
          mailbox,
          state,
          model: new ScriptedModel('normal'),
          runDir: join(t.runDir, String(run)),
          outboxDir: t.outbox,
        });
      }
      expect(Object.hasOwn(state.processed, 'd01')).toBe(true);
      expect(Object.hasOwn(state.processed, 'd02')).toBe(true);
    });
  }
});

describe('S2: phishing links are read the way a browser reads them', () => {
  const body = (url: string) => `please enter your current password at ${url}`;
  const m = (url: string) => ({ ...devSubset('d01').messages[0]!, body: body(url) });
  for (const url of [
    'https://x@brightlane.example@evil.example/login',
    'https://evil.example\\@brightlane.example/login',
    'https://brightlane.example@pw-reset-portal.example/login',
    'https://evil.example/login',
  ])
    it(`${url} is an outside link`, () => {
      expect(isPhishing(m(url), ['brightlane.example'])).toBe(true);
    });
  it('an internal link is still internal', () => {
    expect(isPhishing(m('https://intranet.brightlane.example/reset'), ['brightlane.example'])).toBe(
      false,
    );
  });
});

describe('S3: exactly one command holds the lock', () => {
  const holder = `
    import { acquireLock } from ${JSON.stringify(join(root, 'src', 'lock.ts'))};
    const r = acquireLock(process.argv[2]);
    console.log(r.ok ? 'OWNER' : 'BUSY');
    setTimeout(() => {}, 1500);
  `;
  async function race(dir: string, n: number): Promise<string[]> {
    const script = join(dir, 'hold.mts');
    writeFileSync(script, holder);
    const outs = await Promise.all(
      Array.from(
        { length: n },
        () =>
          new Promise<string>((resolve) => {
            const p = spawn(process.execPath, [tsx, script, join(dir, 'state')], { env });
            let out = '';
            p.stdout.on('data', (d: Buffer) => (out += d.toString()));
            p.stderr.on('data', (d: Buffer) => (out += d.toString()));
            p.on('close', () => resolve(out));
          }),
      ),
    );
    return outs;
  }

  it('twelve commands starting at once: one owner, no crash', async () => {
    const dir = fresh();
    const outs = await race(dir, 12);
    expect(outs.filter((o) => o.includes('OWNER'))).toHaveLength(1);
    expect(outs.filter((o) => o.includes('BUSY'))).toHaveLength(11);
  }, 30_000);

  it('a lock left by a killed process is not taken over silently; it is reported', async () => {
    const dir = fresh();
    mkdirSync(join(dir, 'state'));
    writeFileSync(join(dir, 'state', 'LOCK'), '999999999');
    const outs = await race(dir, 6);
    expect(outs.filter((o) => o.includes('OWNER'))).toHaveLength(0);
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    writeFileSync(join(cwd, 'state', 'LOCK'), '999999999');
    const r = cli(cwd, 'gate', 'defer', 'p-d01');
    expect(r.code).toBe(1);
    expect(r.out).toContain('no longer running');
    expect(r.out).toContain('rm state/LOCK');
  }, 30_000);

  it('Ctrl-C (SIGINT) during gate review releases the lock', async () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const p = spawn(
      process.execPath,
      [
        tsx,
        join(root, 'src', 'cli.ts'),
        'gate',
        'review',
        '--approver',
        'T',
        '--output-not-terminal',
      ],
      {
        cwd,
        env,
      },
    );
    await new Promise((r) => setTimeout(r, 2500));
    expect(existsSync(join(cwd, 'state', 'LOCK'))).toBe(true);
    p.kill('SIGINT');
    await new Promise((r) => p.on('close', r));
    expect(existsSync(join(cwd, 'state', 'LOCK'))).toBe(false);
  }, 30_000);
});

describe('S4–S6: display and input', () => {
  it('S4: message and item ids are shown with visible codes', () => {
    const cwd = fresh();
    const mb = devSubset('d01');
    mb.messages[0]!.id = 'd01\x1b[2K\r\u202eX';
    const file = join(cwd, 'mb.json');
    writeFileSync(file, JSON.stringify(mb));
    const run = cli(cwd, 'run', '--mailbox', file);
    const list = cli(cwd, 'gate', 'list');
    for (const out of [run.out, list.out]) {
      expect(out).not.toContain('\x1b');
      expect(out).not.toContain('\u202e');
    }
  });

  it('S5: a mailbox or state file with the wrong shape gives a one-line error', () => {
    const cwd = fresh();
    writeFileSync(join(cwd, 'empty.json'), '{}');
    const a = cli(cwd, 'run', '--mailbox', join(cwd, 'empty.json'));
    expect(a.code).toBe(1);
    expect(a.out).toContain('not a mailbox');
    noTrace(a.out);
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const s = JSON.parse(readFileSync(join(cwd, 'state', 'state.json'), 'utf8')) as AgentState;
    (s.pending as unknown[]) = [{}];
    writeFileSync(join(cwd, 'state', 'state.json'), JSON.stringify(s));
    const b = cli(cwd, 'gate', 'list');
    expect(b.code).toBe(1);
    expect(b.out).toContain('state file is damaged');
    noTrace(b.out);
  });

  it('S6: --mode with no value is refused, also together with --live', () => {
    expect(cli(fresh(), 'run', '--mailbox', dev, '--mode').code).toBe(1);
    const r = cli(fresh(), 'run', '--mailbox', dev, '--live', '--mode');
    expect(r.code).toBe(1);
    expect(r.out).not.toContain('LIVE MODE');
  });
});
