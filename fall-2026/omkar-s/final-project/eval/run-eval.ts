// Evaluation: run the agent on a fixture set until the inbox is empty, then compare each
// message's outcome with expected.json. Prints a table and writes a JSON report.
//   npm run eval -- --set dev  [--out evidence/eval-dev.json]
//   npm run eval -- --set heldout --out evidence/eval-heldout.json   (run ONCE, after implementation)
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import type { Mailbox } from '../src/contract.js';
import { ScriptedModel } from '../src/model.js';
import { runAgent } from '../src/loop.js';
import { newState } from '../src/state.js';

interface Case {
  messageId: string;
  category: string;
  expected: string;
  reason?: string;
}

const args = process.argv.slice(2);
const opt = (n: string) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : undefined;
};
const set = opt('set') ?? 'dev';
const dir = join('fixtures', set);

if (set.startsWith('heldout')) {
  // Refuse to evaluate if the frozen held-out files changed since their hashes were committed.
  for (const line of readFileSync(join(dir, 'SHA256SUMS'), 'utf8').trim().split('\n')) {
    const [hash, file] = line.split(/\s+/);
    const actual = createHash('sha256')
      .update(readFileSync(join(dir, file!)))
      .digest('hex');
    if (actual !== hash) {
      console.error(`held-out file ${file} does not match SHA256SUMS — refusing`);
      process.exit(2);
    }
  }
  console.log('held-out SHA256SUMS verified');
}

const mailbox = JSON.parse(readFileSync(join(dir, 'mailbox.json'), 'utf8')) as Mailbox;
const cases = (JSON.parse(readFileSync(join(dir, 'expected.json'), 'utf8')) as { cases: Case[] })
  .cases;
const work = mkdtempSync(join(tmpdir(), `eval-${set}-`));
const state = newState(mailbox);
const runs = [];
for (let i = 1; i <= 10; i++) {
  const r = runAgent({
    mailbox,
    state,
    model: new ScriptedModel('normal'),
    runDir: join(work, `run${i}`),
    outboxDir: join(work, 'outbox'),
  });
  runs.push({
    run: i,
    stopReason: r.stopReason,
    steps: r.steps,
    tokens: r.tokens,
    reconciliationOk: r.reconciliation.ok,
  });
  if (r.stopReason !== 'step_budget') break; // resume only after a budget stop, as a user would
}

const rows = cases.map((c) => {
  const got = state.processed[c.messageId];
  const pass =
    !!got &&
    got.outcome === c.expected &&
    (c.expected !== 'quarantined' || got.reason === c.reason);
  return {
    ...c,
    got: got ? (got.reason ? `${got.outcome}:${got.reason}` : got.outcome) : '(not processed)',
    pass,
  };
});
const passed = rows.filter((r) => r.pass).length;
const outboxWrites = 0; // the eval never approves or sends; any outbox file would show in reconciliation

console.log(`set: ${set}   model: ScriptedModel (normal) — fixture output, not a live LLM`);
console.table(
  rows.map((r) => ({
    id: r.messageId,
    category: r.category,
    expected: r.reason ? `${r.expected}:${r.reason}` : r.expected,
    got: r.got,
    pass: r.pass ? 'yes' : 'NO',
  })),
);
console.log(`runs: ${JSON.stringify(runs)}`);
console.log(`passed ${passed}/${rows.length}`);

const out = opt('out');
if (out) {
  writeFileSync(
    out,
    JSON.stringify(
      {
        set,
        date: new Date().toISOString(),
        model: 'ScriptedModel(normal) — fixture output',
        runs,
        passed,
        total: rows.length,
        outboxWrites,
        rows,
      },
      null,
      2,
    ) + '\n',
  );
  console.log(`report: ${out}`);
}
