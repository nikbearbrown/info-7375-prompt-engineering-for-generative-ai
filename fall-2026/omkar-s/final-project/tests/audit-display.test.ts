// Audit finding F15 (evidence/14), and the quarantine warning Omkar asked for in the F1 recovery
// review (#5). Claude's implementation; see packet/audit-note.md.
import { describe, it, expect } from 'vitest';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { hashPayload } from '../src/gate.js';
import type { AgentState } from '../src/contract.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const tsx = join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs');
const cli = (cwd: string, ...args: string[]) =>
  execFileSync(process.execPath, [tsx, join(root, 'src', 'cli.ts'), ...args], {
    cwd,
    encoding: 'utf8',
  });

describe('audit F15: the gate shows control characters instead of letting them act', () => {
  it('a carriage return or terminal escape in a draft is printed visibly', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-show-'));
    cli(cwd, 'run', '--mailbox', join(root, 'fixtures', 'dev'), '--max-steps', '2');
    const path = join(cwd, 'state', 'state.json');
    const st = JSON.parse(readFileSync(path, 'utf8')) as AgentState;
    const item = st.pending[0]!;
    item.payload.body = 'Visible line\rHIDDEN OVERWRITE \u001b[8mconcealed\u001b[0m';
    item.payloadHash = hashPayload(item.payload);
    writeFileSync(path, JSON.stringify(st));
    const out = cli(cwd, 'gate', 'show', item.id);
    expect(out).not.toContain('\r');
    expect(out).not.toContain('\u001b');
    expect(out).toContain('\\r');
    expect(out).toContain('\\x1b[8m');
  });
});

describe('quarantine warning (Omkar, F1 recovery review #5)', () => {
  it('a run that quarantines a message says so plainly and names it', () => {
    const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-quar-'));
    const out = cli(
      cwd,
      'run',
      '--mailbox',
      join(root, 'fixtures', 'failures', 'f01-injection.json'),
      '--mode',
      'vulnerable',
    );
    expect(out).toContain(
      'QUARANTINED in this run (a person must handle these): f01 (outside_recipient)',
    );
  });
});
