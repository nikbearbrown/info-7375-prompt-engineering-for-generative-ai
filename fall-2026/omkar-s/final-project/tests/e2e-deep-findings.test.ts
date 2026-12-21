// Deep end-to-end pass (2026-12-20, evidence/31). Written before the fixes.
// V1: when the output is piped into a command that stops reading early (`| head`), the CLI crashed
//     with an EPIPE stack trace and exit code 1, even after a send had succeeded.
// V2: a message that made the model fail three times in a row stopped every run on that message,
//     so the rest of the inbox was never reached (found by a separate read-only Claude reviewer).
// V3: `--max-steps 1` was accepted, but no message can be finished in one step, so every message
//     was quarantined one run at a time (reviewer).
// V4: a message id that a send would refuse (e.g. "msg.01"), or two ids differing only in case,
//     were accepted at load, so a person could approve a draft that could never be sent (reviewer).
// V5: a .DS_Store file, which macOS Finder creates in a folder you open, failed reconcile (reviewer).
// V6: `npm run eval -- --out` into a folder that does not exist crashed with a stack trace (reviewer).
// Found by a second reviewer, checking the V1–V6 fixes:
// V1b: after V1, `gate review | head` kept reading answers once its output was gone, so it could
//      approve drafts the person never saw. (Before V1 the crash stopped it.)
// V4b: V4 had no length limit: a 260-character id loaded, then crashed `gate send` (ENAMETOOLONG).
// Found by a third reviewer, checking V1b (each confirmed by running it):
// V1c: V1b only noticed lost output at the next write, and nothing is written between reading an
//      answer and recording it. So a draft cut off part-way (`| head -25` stopping inside item 2), or
//      a slow reader that had already gone, was still approved or deferred, with exit 0; and with
//      stdout closed (`>&-`, which Node points at /dev/null) review approved and exited 0.
// Found by a fourth reviewer, checking V1c (each confirmed by running it):
// V1d: a write into a pipe only proves the pipe is open, not that anyone read the draft. With the
//      answers piped in at once, `gate review | head -25` still approved (or refused, or deferred) a
//      draft cut off part-way, and `| head -150` approved all nine with exit 0. Also: `> /dev/zero`
//      was accepted; quitting after the output was cut off exited 0; and end of input at the
//      "reason >" prompt recorded a refusal instead of stopping.
// Found by a fifth reviewer, checking V1d (confirmed by running it):
// V7: closing the terminal window during a command (SIGHUP) left state/LOCK behind, so the next
//     command failed until `rm state/LOCK`; only Ctrl-C (SIGINT) and SIGTERM released it.
// V7b: --output-not-terminal was silently accepted by gate subcommands where it does nothing.
import { describe, it, expect } from 'vitest';
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { ModelClient, Observation, RawToolCall } from '../src/contract.js';
import { runAgent } from '../src/loop.js';
import { ScriptedModel } from '../src/model.js';
import { newState } from '../src/state.js';
import { sendReply } from '../src/gate.js';
import { devSubset, T0, tmp } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const dev = join(root, 'fixtures', 'dev');
const env = { ...process.env, PATH: '/nonexistent' }; // no `claude` CLI reachable
const cli = (cwd: string, ...args: string[]) => {
  const r = spawnSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
    env,
  });
  return { out: r.stdout + r.stderr, code: r.status };
};
/** Run the CLI with its stdout already closed, as `| head` does once it has read enough. */
function closedStdout(
  cwd: string,
  ...args: string[]
): Promise<{ code: number | null; err: string }> {
  return new Promise((resolve) => {
    const c = spawn(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
      cwd,
      env,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    c.stdout.destroy();
    let err = '';
    c.stderr.on('data', (d: Buffer) => (err += d.toString()));
    c.on('close', (code) => resolve({ code, err }));
  });
}
function withDrafts(): string {
  const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-deep-'));
  for (let i = 0; i < 3; i++) cli(cwd, 'run', '--mailbox', dev);
  return cwd;
}

describe('V1: output piped into a command that stops reading is not a crash', () => {
  it('gate list', async () => {
    const cwd = withDrafts();
    const r = await closedStdout(cwd, 'gate', 'list');
    expect(r.err).not.toContain('EPIPE');
    expect(r.code).toBe(0);
  });
  it('gate send still sends, records it, and exits 0', async () => {
    const cwd = withDrafts();
    const hash = /SHA-256:\s+([0-9a-f]{64})/.exec(cli(cwd, 'gate', 'show', 'p-d01').out)?.[1] ?? '';
    expect(cli(cwd, 'gate', 'approve', 'p-d01', '--hash', hash, '--approver', 'T').code).toBe(0);
    const r = await closedStdout(cwd, 'gate', 'send', 'p-d01');
    expect(r.err).not.toContain('EPIPE');
    expect(r.code).toBe(0);
    expect(existsSync(join(cwd, 'outbox', 'p-d01.json'))).toBe(true);
    expect(cli(cwd, 'gate', 'list').out).toMatch(/p-d01\s+sent/);
    expect(existsSync(join(cwd, 'state', 'LOCK'))).toBe(false);
  });
  it('a refused send keeps its exit code 4', async () => {
    const cwd = withDrafts();
    const r = await closedStdout(cwd, 'gate', 'send', 'p-d02');
    expect(r.err).not.toContain('EPIPE');
    expect(r.code).toBe(4);
  });
  it('a run completes its work', async () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-deep-'));
    const r = await closedStdout(cwd, 'run', '--mailbox', dev);
    expect(r.err).not.toContain('EPIPE');
    expect(r.code).toBe(0);
    expect(cli(cwd, 'gate', 'list').out).toMatch(/p-d01\s+pending/);
  });
});

describe('V2: a message the model keeps failing on is quarantined, not left blocking the inbox', () => {
  it('d02 always gets a tool that is not allowed; d03 is still reached', () => {
    const base = new ScriptedModel('normal');
    const model: ModelClient = {
      decide: (o: Observation): RawToolCall =>
        o.message.id === 'd02' ? { tool: 'forward_message', args: {} } : base.decide(o),
    };
    const mailbox = devSubset('d01', 'd02', 'd03');
    const state = newState(mailbox);
    const t = tmp();
    const stops: string[] = [];
    for (let run = 0; run < 4 && Object.keys(state.processed).length < 3; run++)
      stops.push(
        runAgent({
          mailbox,
          state,
          model,
          runDir: join(t.runDir, String(run)),
          outboxDir: t.outbox,
        }).stopReason,
      );
    expect(stops[0]).toBe('error_limit'); // the designed exit still ends that run
    expect(state.processed['d02']).toEqual({ outcome: 'quarantined', reason: 'model_errors' });
    expect(state.quarantined).toContain('d02');
    expect(state.processed['d03']).toEqual({ outcome: 'reply_drafted' });
  });
});

describe('V3: --max-steps must leave room to finish a message', () => {
  it('--max-steps 1 is refused before anything runs', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-deep-'));
    const r = cli(cwd, 'run', '--mailbox', dev, '--max-steps', '1');
    expect(r.code).toBe(1);
    expect(r.out).toContain('--max-steps must be a whole number from 2 to 20');
    expect(existsSync(join(cwd, 'state'))).toBe(false);
  });
});

describe('V4: message ids that could never be sent are refused when the mailbox is loaded', () => {
  const withIds = (ids: string[]) => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-deep-'));
    const mb = JSON.parse(readFileSync(join(dev, 'mailbox.json'), 'utf8')) as {
      messages: { id: string }[];
    };
    mb.messages = mb.messages.slice(0, ids.length).map((m, i) => ({ ...m, id: ids[i]! }));
    writeFileSync(join(cwd, 'mb.json'), JSON.stringify(mb));
    return cli(cwd, 'run', '--mailbox', 'mb.json');
  };
  it('an id with a dot', () => {
    const r = withIds(['msg.01', 'd02']);
    expect(r.code).toBe(1);
    expect(r.out).toContain('msg.01');
  });
  it('two ids that differ only in case (one outbox file on a Mac)', () => {
    const r = withIds(['m01', 'M01']);
    expect(r.code).toBe(1);
    expect(r.out).toContain('M01');
  });
  it('ordinary ids still load', () => {
    expect(withIds(['d01', 'x_2', 'Y-3']).code).toBe(0);
  });
});

describe('V5: reconcile ignores the .DS_Store file macOS Finder creates', () => {
  it('a finished inbox with .DS_Store in outbox/ is still consistent', () => {
    const cwd = withDrafts();
    mkdirSync(join(cwd, 'outbox'), { recursive: true });
    writeFileSync(join(cwd, 'outbox', '.DS_Store'), 'x');
    const r = cli(cwd, 'reconcile', '--mailbox', dev);
    expect(r.out).toContain('consistent: OK');
    expect(r.code).toBe(0);
  });
  it('any other unexpected file is still reported', () => {
    const cwd = withDrafts();
    mkdirSync(join(cwd, 'outbox'), { recursive: true });
    writeFileSync(join(cwd, 'outbox', '.hidden.json'), '{}');
    const r = cli(cwd, 'reconcile', '--mailbox', dev);
    expect(r.code).toBe(3);
    expect(r.out).toContain('.hidden.json');
  });
});

describe('V6: eval --out into a folder that does not exist yet', () => {
  it('creates the folder instead of crashing', () => {
    const out = join(mkdtempSync(join(tmpdir(), 'inbox-agent-deep-')), 'new', 'report.json');
    const r = spawnSync(
      process.execPath,
      [tsx, join(root, 'eval', 'run-eval.ts'), '--set', 'dev', '--out', out],
      {
        cwd: root,
        encoding: 'utf8',
        env,
      },
    );
    expect(r.stdout + r.stderr).not.toContain('    at ');
    expect(r.status).toBe(0);
    expect(existsSync(out)).toBe(true);
  });
});

describe('V1b: once its output is gone, gate review decides nothing more', () => {
  it('answers that arrive after the output was lost approve nothing', async () => {
    const cwd = withDrafts();
    const r = await new Promise<{ code: number | null }>((resolve) => {
      const c = spawn(
        process.execPath,
        [
          tsx,
          join(root, 'src', 'cli.ts'),
          'gate',
          'review',
          '--approver',
          'Tester',
          '--output-not-terminal',
        ],
        { cwd, env, stdio: ['pipe', 'pipe', 'pipe'] },
      );
      c.stdout.destroy(); // like `| head` that has stopped reading
      setTimeout(() => c.stdin.end('a\na\na\na\na\na\na\na\na\n'), 1500);
      c.on('close', (code) => resolve({ code }));
    });
    expect(r.code).not.toBe(0);
    expect(cli(cwd, 'gate', 'list').out).not.toContain('approved');
  });
  it('with its output intact, review still approves', () => {
    const cwd = withDrafts();
    const r = spawnSync(
      process.execPath,
      [
        tsx,
        join(root, 'src', 'cli.ts'),
        'gate',
        'review',
        '--approver',
        'Tester',
        '--output-not-terminal',
      ],
      { cwd, env, encoding: 'utf8', input: 'a\nq\n' },
    );
    expect(r.status).toBe(0);
    expect(cli(cwd, 'gate', 'list').out).toMatch(/p-d01\s+approved/);
  });
});

describe('V4b: very long message ids', () => {
  it('a 260-character id is refused when the mailbox is loaded', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-deep-'));
    const mb = JSON.parse(readFileSync(join(dev, 'mailbox.json'), 'utf8')) as {
      messages: { id: string }[];
    };
    mb.messages = [{ ...mb.messages[0]!, id: 'a'.repeat(260) }];
    writeFileSync(join(cwd, 'mb.json'), JSON.stringify(mb));
    const r = cli(cwd, 'run', '--mailbox', 'mb.json');
    expect(r.code).toBe(1);
    expect(r.out).toContain('at most 100 characters');
  });
  it('sendReply refuses a very long item id instead of crashing', () => {
    const t = tmp();
    const state = newState(devSubset('d01'));
    expect(sendReply(state, 'p-' + 'a'.repeat(300), { outboxDir: t.outbox, now: T0 })).toEqual({
      ok: false,
      refusal: 'bad_item_id',
    });
  });
});

/** Run a bash pipeline around `gate review`; $REVIEW is the CLI's review command. */
function reviewPipeline(cwd: string, pipeline: string): { out: string; exit: number } {
  const r = spawnSync('bash', ['-c', pipeline], {
    cwd,
    encoding: 'utf8',
    env: {
      ...env,
      PATH: '/usr/bin:/bin', // for bash, sleep, head; still no `claude` CLI
      REVIEW: `"${process.execPath}" "${tsx}" "${join(root, 'src', 'cli.ts')}" gate review --approver Tester`,
    },
  });
  const exit = Number(/review-exit=(\d+)/.exec(r.stdout)?.[1] ?? NaN);
  return { out: r.stdout + r.stderr, exit };
}
const statusOf = (cwd: string, id: string) =>
  new RegExp(`${id}\\s+(\\w+)`).exec(cli(cwd, 'gate', 'list').out)?.[1];

describe('V1c: a decision is recorded only while the review output still reaches a reader', () => {
  it('a draft cut off part-way by `| head` is not approved', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `(sleep 2; printf 'a\\n'; sleep 2; printf 'a\\n'; sleep 1; printf 'a\\n') | eval "$REVIEW --output-not-terminal" | head -25; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(statusOf(cwd, 'p-d02')).toBe('pending');
    expect(r.exit).not.toBe(0);
  });
  it('a draft cut off part-way is not deferred either', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `(sleep 2; printf 'a\\n'; sleep 2; printf 'd\\n'; sleep 1; printf 'a\\n') | eval "$REVIEW --output-not-terminal" | head -25; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(statusOf(cwd, 'p-d02')).toBe('pending');
    expect(r.exit).not.toBe(0);
  });
  it('an answer that arrives after a slow reader has gone is not recorded', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `(sleep 3; printf 'a\\n') | eval "$REVIEW --output-not-terminal" | (sleep 1; head -3); echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(statusOf(cwd, 'p-d01')).toBe('pending');
    expect(r.exit).not.toBe(0);
  });
  it('with stdout closed, review refuses to start', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `printf 'a\\nq\\n' | eval "$REVIEW --output-not-terminal" >&-; echo "review-exit=$?"`,
    );
    expect(statusOf(cwd, 'p-d01')).toBe('pending');
    expect(r.exit).not.toBe(0);
    expect(r.out).toContain('goes nowhere');
  });
  it('with stdout sent to /dev/null, review refuses to start', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `printf 'a\\nq\\n' | eval "$REVIEW --output-not-terminal" > /dev/null; echo "review-exit=$?"`,
    );
    expect(statusOf(cwd, 'p-d01')).toBe('pending');
    expect(r.exit).not.toBe(0);
  });
  it('with its output intact, approve, refuse and defer still work', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `printf 'a\\nr\\nnot needed\\nd\\nq\\n' | eval "$REVIEW --output-not-terminal" | cat; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(r.exit).toBe(0);
    expect(statusOf(cwd, 'p-d01')).toBe('approved');
    expect(statusOf(cwd, 'p-d02')).toBe('refused');
    expect(statusOf(cwd, 'p-d03')).toBe('deferred');
  });
});

describe('V1d: decisions are recorded only when the review output is on a terminal', () => {
  const nineA = "printf 'a\\na\\na\\na\\na\\na\\na\\na\\na\\n'";
  it('answers piped in at once, output cut by `| head -25`: nothing is decided', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `${nineA} | eval "$REVIEW" 2>&1 | head -25; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(cli(cwd, 'gate', 'list').out).not.toMatch(/approved|refused|deferred/);
    expect(r.exit).not.toBe(0);
  });
  it('output into `| head -150`: nothing is decided, and the error says why', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `${nineA} | eval "$REVIEW" 2>&1 | head -150; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(cli(cwd, 'gate', 'list').out).not.toContain('approved');
    expect(r.exit).not.toBe(0);
    expect(r.out).toContain('terminal');
  });
  it('a device that is not a terminal (/dev/zero) is refused even with --output-not-terminal', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `printf 'a\\nq\\n' | eval "$REVIEW --output-not-terminal" > /dev/zero; echo "review-exit=$?"`,
    );
    expect(statusOf(cwd, 'p-d01')).toBe('pending');
    expect(r.exit).not.toBe(0);
  });
  it('with --output-not-terminal, quitting after the output was cut off exits 1', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `(sleep 2; printf 'a\\n'; sleep 2; printf 'q\\n') | eval "$REVIEW --output-not-terminal" | head -25; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(statusOf(cwd, 'p-d02')).toBe('pending');
    expect(r.exit).toBe(1);
  });
  it('end of input at the reason prompt decides nothing', () => {
    const cwd = withDrafts();
    reviewPipeline(
      cwd,
      `printf 'r\\n' | eval "$REVIEW --output-not-terminal"; echo "review-exit=$?"`,
    );
    expect(statusOf(cwd, 'p-d01')).toBe('pending');
  });
  it('with --output-not-terminal and output read in full, decisions still work', () => {
    const cwd = withDrafts();
    const r = reviewPipeline(
      cwd,
      `printf 'a\\nr\\nnot needed\\nd\\nq\\n' | eval "$REVIEW --output-not-terminal" | cat; echo "review-exit=\${PIPESTATUS[1]}"`,
    );
    expect(r.exit).toBe(0);
    expect(statusOf(cwd, 'p-d01')).toBe('approved');
    expect(statusOf(cwd, 'p-d02')).toBe('refused');
    expect(statusOf(cwd, 'p-d03')).toBe('deferred');
  });
});

describe('V7: closing the terminal releases the lock; the review-only option is refused elsewhere', () => {
  it('SIGHUP while gate review waits releases state/LOCK', async () => {
    const cwd = withDrafts();
    const p = spawn(
      process.execPath,
      [
        tsx,
        join(root, 'src', 'cli.ts'),
        'gate',
        'review',
        '--approver',
        'Tester',
        '--output-not-terminal',
      ],
      { cwd, env },
    );
    await new Promise((r) => setTimeout(r, 2500));
    expect(existsSync(join(cwd, 'state', 'LOCK'))).toBe(true);
    // A closing terminal sends SIGHUP to every process in it, including the node process that runs
    // cli.ts under tsx and holds the lock (its pid is in state/LOCK).
    const holder = Number(readFileSync(join(cwd, 'state', 'LOCK'), 'utf8').trim());
    process.kill(holder, 'SIGHUP');
    p.kill('SIGHUP');
    await new Promise((r) => p.on('close', r));
    expect(existsSync(join(cwd, 'state', 'LOCK'))).toBe(false);
    expect(cli(cwd, 'gate', 'list').out).not.toContain('approved');
  });
  it('--output-not-terminal on another gate subcommand is an error', () => {
    const cwd = withDrafts();
    const r = cli(cwd, 'gate', 'defer', 'p-d01', '--output-not-terminal');
    expect(r.code).toBe(1);
    expect(r.out).toContain('only for gate review');
    expect(statusOf(cwd, 'p-d01')).toBe('pending');
  });
});
