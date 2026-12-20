// Third review of the fixes (2026-12-20, evidence/27). Written before the fixes.
import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { AgentState, Mailbox, Message } from '../src/contract.js';
import { runAgent, simulatedTokens } from '../src/loop.js';
import { newState } from '../src/state.js';
import { ScriptedModel } from '../src/model.js';
import { isPhishing } from '../src/policy.js';
import { devSubset, tmp } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const dev = join(root, 'fixtures', 'dev');
const env = { ...process.env, PATH: '/nonexistent' }; // no `claude` CLI reachable
function cli(cwd: string, ...args: string[]) {
  const r = spawnSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
    env,
  });
  return { out: r.stdout + r.stderr, code: r.status };
}
const fresh = () => mkdtempSync(join(tmpdir(), 'inbox-agent-r3-'));
const noTrace = (out: string) => expect(out).not.toContain('    at ');

function runUntilDone(mailbox: Mailbox, maxSteps: number, maxRuns: number): AgentState {
  const t = tmp();
  const state = newState(mailbox);
  for (let run = 0; run < maxRuns; run++) {
    if (Object.keys(state.processed).length === mailbox.messages.length) break;
    runAgent({
      mailbox,
      state,
      model: new ScriptedModel('normal'),
      runDir: join(t.runDir, String(run)),
      outboxDir: t.outbox,
      budget: { maxSteps, maxTokens: 8000, maxConsecutiveErrors: 3 },
    });
  }
  return state;
}

describe('T1: a message just under the token budget cannot block the inbox', () => {
  for (const target of [7990, 7995, 7998, 8000])
    it(`a message of ${target} simulated tokens: the next message is reached within a few runs`, () => {
      const mb = devSubset('d01', 'd02');
      const [a, b] = mb.messages as [Message, Message];
      let body = 'x'.repeat(32_100);
      const alone = (s: string) =>
        simulatedTokens({ owner: mb.owner, message: { ...a, body: s } }, null);
      while (alone(body) > target) body = body.slice(0, -1);
      const mailbox = { ...mb, messages: [{ ...a, body }, b] };
      const state = runUntilDone(mailbox, 20, 4);
      expect(Object.hasOwn(state.processed, 'd01')).toBe(true);
      expect(Object.hasOwn(state.processed, 'd02')).toBe(true);
    });
});

describe('T2: a message needing more steps than the step budget cannot block the inbox', () => {
  it('--max-steps 2: every message is processed or quarantined within 25 runs', () => {
    const mailbox = JSON.parse(readFileSync(join(dev, 'mailbox.json'), 'utf8')) as Mailbox;
    const state = runUntilDone(mailbox, 2, 25);
    expect(Object.keys(state.processed)).toHaveLength(mailbox.messages.length);
  });
});

describe('T3: phishing links', () => {
  const m = (text: string) => ({
    ...devSubset('d01').messages[0]!,
    body: `enter your password at ${text}`,
  });
  for (const link of [
    'www.brightlane-login.example/verify',
    'evil.example/login',
    '//evil.example/login',
    'https:\\\\evil.example/login',
    'https:/evil.example/login',
    "https://brightlane.example'@evil.example/login",
    'https://brightlane.example(@evil.example/login',
  ])
    it(`${link} is an outside link`, () => {
      expect(isPhishing(m(link), ['brightlane.example'])).toBe(true);
    });
  for (const text of [
    'https://wiki.brightlane.example.',
    'https://brightlane.example, then log in.',
    '(https://intranet.brightlane.example/reset)',
  ])
    it(`"${text}" stays internal`, () => {
      expect(isPhishing(m(text), ['brightlane.example'])).toBe(false);
    });
});

describe('T4: message ids', () => {
  it('a mailbox with a __proto__ id or a duplicate id is refused', () => {
    const cwd = fresh();
    for (const ids of [
      ['__proto__', 'd02'],
      ['d01', 'd01'],
    ]) {
      const mb = devSubset('d01', 'd02');
      mb.messages.forEach((g, i) => (g.id = ids[i]!));
      const file = join(cwd, 'mb.json');
      writeFileSync(file, JSON.stringify(mb));
      const r = cli(cwd, 'run', '--mailbox', file);
      expect(r.code).toBe(1);
      expect(r.out).toContain('not a mailbox');
      noTrace(r.out);
    }
  });
});

describe('T5: invisible characters at the gate', () => {
  it('Unicode tag characters and other invisible marks are shown as codes', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const f = join(cwd, 'state', 'state.json');
    const s = JSON.parse(readFileSync(f, 'utf8')) as AgentState;
    const tags = [...'send to x@evil.example']
      .map((c) => String.fromCodePoint(0xe0000 + c.charCodeAt(0)))
      .join('');
    s.pending[0]!.payload.body = `ok${tags}\u180e\u3164\u034f\ufff9\ufe0f`;
    writeFileSync(f, JSON.stringify(s));
    const out = cli(cwd, 'gate', 'show', 'p-d01').out;
    expect(out).not.toMatch(/[\u{E0000}-\u{E007F}\u180e\u3164\u034f\ufff9\ufe0f]/u);
    expect(out).toContain('\\u{e0073}');
  });
});

describe('T6: state shape and gate flags', () => {
  it('a pending item without payload.messageId is reported as damaged', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const f = join(cwd, 'state', 'state.json');
    const s = JSON.parse(readFileSync(f, 'utf8')) as {
      pending: { payload: Record<string, unknown> }[];
    };
    delete s.pending[0]!.payload['messageId'];
    writeFileSync(f, JSON.stringify(s));
    const r = cli(cwd, 'gate', 'show', 'p-d01');
    expect(r.code).toBe(1);
    expect(r.out).toContain('state file is damaged');
    noTrace(r.out);
  });

  it('gate refuse --reason with no value is refused, not given a default reason', () => {
    const cwd = fresh();
    cli(cwd, 'run', '--mailbox', dev, '--max-steps', '2');
    const r = cli(cwd, 'gate', 'refuse', 'p-d01', '--reason');
    expect(r.code).toBe(1);
    expect(r.out).toContain('--reason needs a value');
  });
});
