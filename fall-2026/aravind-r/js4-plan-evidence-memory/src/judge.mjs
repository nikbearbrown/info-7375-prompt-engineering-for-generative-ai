// The ONLY module that starts a process (FILTER.md §4, W12): one tool-less `claude -p` call.
// Fresh empty temp folder as cwd; no built-in tools (--tools ""); no MCP servers
// (--strict-mcp-config with no --mcp-config); no session saved (--no-session-persistence).
// Not imported by the filter, the normalizer, the evidence checker, or the MCP server.
import { spawnSync } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

export const CLAUDE_ARGS = ['--tools', '', '--strict-mcp-config', '--no-session-persistence', '--output-format', 'json'];

// JS4 fix 4f (review #4): a per-call cap, and never longer than the wall time left in the run.
export const CLAUDE_MAX_MS = 120_000;

export function callClaude(prompt, { model, runner = spawnSync, bin = 'claude', deadline, now = Date.now, maxMs = CLAUDE_MAX_MS } = {}) {
  if (!Number.isFinite(deadline)) throw new Error('callClaude: a deadline (epoch ms) is required; there is no untimed claude call');
  const at = new Date(now()).toISOString();
  const remaining = deadline - now();
  if (remaining <= 0) {
    return { at, skipped: true, timed_out: false, timeout_ms: 0, exit_code: null, error: 'budget: wall-clock (no time left; claude not started)', text: null, models: [], session_id: null, envelope: null };
  }
  const timeoutMs = Math.min(maxMs, remaining);
  const cwd = mkdtempSync(join(tmpdir(), 'js4-claude-'));
  const args = ['-p', prompt, ...CLAUDE_ARGS, ...(model ? ['--model', model] : [])];
  const r = runner(bin, args, { cwd, encoding: 'utf8', maxBuffer: 1 << 24, timeout: timeoutMs, killSignal: 'SIGKILL' });
  const timedOut = r.error?.code === 'ETIMEDOUT' || (r.signal != null && r.status === null);
  let envelope = null;
  try { envelope = JSON.parse(r.stdout); } catch { /* recorded below */ }
  const error = timedOut ? `timeout after ${timeoutMs} ms`
    : envelope ? (envelope.is_error ? String(envelope.result) : null)
    : `could not parse claude output: ${String(r.stderr || r.stdout || r.error || '').slice(0, 300)}`;
  return {
    at, cwd, args_without_prompt: args.slice(2), exit_code: r.status ?? null, skipped: false, timed_out: timedOut, timeout_ms: timeoutMs,
    error,
    text: !timedOut && envelope && !envelope.is_error ? envelope.result : null,
    models: envelope?.modelUsage ? Object.keys(envelope.modelUsage) : [],
    session_id: envelope?.session_id ?? null,
    envelope,
  };
}
