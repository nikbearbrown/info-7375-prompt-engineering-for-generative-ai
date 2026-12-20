// Audit finding F2 (evidence/14), revised by Omkar's decision on 2026-12-18: a human stops a run by
// creating state/STOP. The loop checks it before every step, in scripted and live mode alike.
// These tests run the real CLI in a temporary folder.
import { describe, it, expect } from 'vitest';
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import type { ModelClient, Observation, RawToolCall } from '../src/contract.js';
import { runAgent } from '../src/loop.js';
import { newState } from '../src/state.js';
import { stopRequested } from '../src/cli-stop.js';
import { devSubset, tmp } from './helpers.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');

function cli(cwd: string, ...args: string[]): string {
  return execFileSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
  });
}

describe('audit F2: a human can stop a run with state/STOP', () => {
  it('the CLI does not start a run while state/STOP exists, and says how to resume', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-cli-'));
    mkdirSync(join(cwd, 'state'));
    writeFileSync(join(cwd, 'state', 'STOP'), '');
    const out = cli(cwd, 'run', '--mailbox', join(root, 'fixtures', 'dev'));
    expect(out).toContain('stop: human_stop   steps: 0/20');
    expect(out).toContain('rm state/STOP');
    expect(existsSync(join(cwd, 'outbox'))).toBe(false);
  });

  it('a STOP file created in the middle of a run ends it before the next step', () => {
    const d = tmp();
    const mb = devSubset('d01', 'd02', 'd03');
    let calls = 0;
    // Stands in for a person running `touch state/STOP` while step 2 is in progress.
    const model: ModelClient = {
      decide(obs: Observation): RawToolCall {
        calls += 1;
        if (calls === 2) {
          mkdirSync(dirname(d.statePath), { recursive: true });
          writeFileSync(join(dirname(d.statePath), 'STOP'), '');
        }
        return { tool: 'read_message', args: { id: obs.message.id } };
      },
    };
    const r = runAgent({
      mailbox: mb,
      state: newState(mb),
      model,
      runDir: d.runDir,
      outboxDir: d.outbox,
      shouldStop: () => stopRequested(dirname(d.statePath)),
    });
    expect(r.stopReason).toBe('human_stop');
    expect(r.steps).toBe(2);
  });
});
