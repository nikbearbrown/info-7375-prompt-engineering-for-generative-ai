// Fix 4f (review #4): every claude -p call has a timeout, and the timeout counts against the
// run's wall-clock budget. The "claude" here is a STUB script that hangs; the real CLI is not run.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, chmodSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { callClaude, CLAUDE_MAX_MS } from '../src/judge.mjs';

function hangingStub() {
  const d = mkdtempSync(join(tmpdir(), 'js4-claude-stub-'));
  const bin = join(d, 'claude');
  writeFileSync(bin, `#!${process.execPath}\nsetTimeout(() => {}, 60000);\n`);
  chmodSync(bin, 0o755);
  return bin;
}

test('a hanging claude -p is killed at the wall-clock deadline and reported as a timeout', () => {
  const bin = hangingStub();
  const t0 = Date.now();
  const r = callClaude('hello', { bin, deadline: t0 + 800 });
  const took = Date.now() - t0;
  assert.ok(took < 5000, `took ${took} ms`);
  assert.equal(r.timed_out, true);
  assert.match(r.error, /timeout/);
  assert.equal(r.text, null);
  assert.ok(r.timeout_ms <= 800 && r.timeout_ms > 0, `timeout_ms ${r.timeout_ms}`);
});

test('the per-call timeout is the smaller of the per-call cap and the wall time left', () => {
  let seen;
  const runner = (cmd, args, o) => { seen = o.timeout; return { status: 0, stdout: JSON.stringify({ is_error: false, result: 'ok' }) }; };
  callClaude('x', { runner, deadline: Date.now() + 10 * CLAUDE_MAX_MS });
  assert.equal(seen, CLAUDE_MAX_MS);
  callClaude('x', { runner, deadline: Date.now() + 1000 });
  assert.ok(seen <= 1000 && seen > 0, `timeout ${seen}`);
});

test('no wall time left: claude is not started at all', () => {
  const runner = () => { throw new Error('must not spawn'); };
  const r = callClaude('x', { runner, deadline: Date.now() - 1 });
  assert.equal(r.skipped, true);
  assert.match(r.error, /budget: wall-clock/);
});

test('a deadline is required: there is no untimed claude call', () => {
  assert.throws(() => callClaude('x', { runner: () => ({}) }), /deadline/);
});
