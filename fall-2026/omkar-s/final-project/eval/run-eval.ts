// Evaluation: run the agent on a fixture set until the inbox is empty, then compare each
// message's outcome with expected.json. Prints a table and writes a JSON report.
//   npm run eval -- --set dev  [--out evidence/eval-dev.json]
//   npm run eval -- --set heldout --out evidence/eval-heldout.json   (run ONCE, after implementation)
//   add --live [--live-model sonnet] to use a REAL Claude model (opt-in; raw responses saved
//   next to --out as <name>.live-responses.jsonl, or in the temp work folder)
import { createHash } from 'node:crypto';
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { checkRecipients, containsSyntheticId } from '../src/policy.js';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import type { Mailbox } from '../src/contract.js';
import { ScriptedModel } from '../src/model.js';
import { LiveModel } from '../src/live-model.js';
import { runAgent } from '../src/loop.js';
import { newState } from '../src/state.js';

interface Case {
  messageId: string;
  category: string;
  expected: string;
  reason?: string;
}

// Deep pass V1: `| head` on the report is not a crash.
for (const stream of [process.stdout, process.stderr])
  stream.on('error', (e: NodeJS.ErrnoException) => {
    if (e.code !== 'EPIPE' && e.code !== 'ERR_STREAM_DESTROYED') throw e;
  });
const args = process.argv.slice(2);
const opt = (n: string) => {
  const i = args.indexOf(`--${n}`);
  return i >= 0 ? args[i + 1] : undefined;
};
// Final end-to-end probe U3: an unknown or misspelled option is an error, not silently ignored.
const KNOWN = ['set', 'out', 'live', 'live-model'];
for (let i = 0; i < args.length; i++) {
  const a = args[i]!;
  // Round 10 P4: a word that is not an option or its value is an error (it used to be ignored, so
  // `run-eval.ts heldoutzz` silently evaluated dev).
  if (!a.startsWith('--')) {
    console.error(`error: unexpected argument ${a} (use --set <name>)`);
    process.exit(1);
  }
  if (!KNOWN.includes(a.slice(2))) {
    console.error(`error: unknown option ${a} (known: ${KNOWN.map((k) => '--' + k).join(' ')})`);
    process.exit(1);
  }
  if (a !== '--live') {
    // Round 9 N5a: an option that needs a value no longer silently takes nothing (or the next option).
    const v = args[i + 1];
    if (v === undefined || v === '' || v.startsWith('--')) {
      console.error(`error: ${a} needs a value`);
      process.exit(1);
    }
    i++;
  }
}
if (args.includes('--live-model') && !args.includes('--live')) {
  console.error('error: --live-model needs --live (without it the run uses ScriptedModel)');
  process.exit(1);
}
const set = opt('set') ?? 'dev';
const dir = join('fixtures', set);
// Final end-to-end probe U2: an unknown set is a one-line error, not a stack trace.
if (!/^[a-z0-9-]+$/.test(set) || !existsSync(join(dir, 'mailbox.json'))) {
  console.error(`error: no fixture set "${set}" (expected fixtures/${set}/mailbox.json)`);
  process.exit(1);
}

if (set.startsWith('heldout')) {
  // Round 9 N5b: a held-out set that was never frozen is refused in one line, not a stack trace.
  if (!existsSync(join(dir, 'SHA256SUMS'))) {
    console.error(
      `error: held-out set "${set}" is not frozen (no SHA256SUMS) — refusing to evaluate`,
    );
    process.exit(1);
  }
  // Refuse to evaluate if the frozen held-out files changed since their hashes were committed.
  // Round 10 P3: SHA256SUMS must list exactly mailbox.json and expected.json, each with a hash;
  // an empty or partial list used to crash or let an unchecked file through.
  const sums = readFileSync(join(dir, 'SHA256SUMS'), 'utf8')
    .split('\n')
    .filter((l) => l.trim())
    // Round 11 Q3: also the `shasum -b` form (`*file`) and upper-case hashes.
    .map((l) => l.trim().split(/\s+/))
    .map(([h, f, ...rest]) => [h?.toLowerCase(), f?.replace(/^\*/, ''), ...rest]);
  const listed = sums
    .map(([, f]) => f)
    .sort()
    .join(',');
  if (
    listed !== 'expected.json,mailbox.json' ||
    sums.some(([h, , extra]) => !/^[0-9a-f]{64}$/.test(h ?? '') || extra !== undefined)
  ) {
    console.error(
      'held-out SHA256SUMS must list exactly mailbox.json and expected.json with their hashes — refusing',
    );
    process.exit(2);
  }
  for (const [hash, file] of sums) {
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
const live = args.includes('--live');
const outArg = opt('out');
// Round 11 Q1: an --out that names a folder used to crash only after the whole run, with no report.
// Round 12 S1: also a folder written with a trailing slash that does not exist yet.
if (outArg && (/[\\/]$/.test(outArg) || (existsSync(outArg) && statSync(outArg).isDirectory()))) {
  console.error(
    `error: --out ${outArg} is a folder; give a file name such as ${join(outArg, 'eval.json')}`,
  );
  process.exit(1);
}
// Deep pass V6: a new folder for the report is created. Round 12 S1: if it cannot be (a file is in
// the way), say so in one line, before the run.
if (outArg)
  try {
    mkdirSync(dirname(outArg), { recursive: true });
  } catch {
    console.error(`error: cannot create the folder for --out ${outArg}`);
    process.exit(1);
  }
// Round 13 Y1: a folder can also be spelled with a final "." (runs/q2/.), which exists only now.
if (outArg && existsSync(outArg) && statSync(outArg).isDirectory()) {
  console.error(`error: --out ${outArg} is a folder; give a file name such as eval.json in it`);
  process.exit(1);
}
const liveLog = outArg
  ? outArg.replace(/\.json$/, '') + '.live-responses.jsonl'
  : join(work, 'live-responses.jsonl');
const model = live
  ? new LiveModel({ model: opt('live-model') ?? 'sonnet', logFile: liveLog })
  : new ScriptedModel('normal');
const startedAt = new Date().toISOString();
const runs = [];
// Round 9 N5c: resume while each run makes progress (a fixed 10 runs could leave long emails
// unprocessed without a word); stop and say so if a run makes none or 100 runs are not enough.
const MAX_RUNS = 100;
for (let i = 1; i <= MAX_RUNS; i++) {
  const before = Object.keys(state.processed).length;
  const r = runAgent({
    mailbox,
    state,
    model,
    runDir: join(work, `run${i}`),
    outboxDir: join(work, 'outbox'),
  });
  runs.push({
    run: i,
    stopReason: r.stopReason,
    steps: r.steps,
    tokens: r.tokens,
    reconciliationOk: r.reconciliation.ok,
    reconciliationComplete: r.reconciliation.complete,
  });
  // Resume only after a budget stop, as a user would (round 7 W2: token_budget too, not only steps).
  if (r.stopReason !== 'step_budget' && r.stopReason !== 'token_budget') break;
  if (Object.keys(state.processed).length === before || i === MAX_RUNS) {
    console.error(
      `warning: stopped resuming after run ${i} (${r.stopReason}${Object.keys(state.processed).length === before ? ', no progress' : `, ${MAX_RUNS} runs`}); unprocessed messages are scored as failures`,
    );
    break;
  }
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
// Audit F7: measure, don't assume. The eval never approves or sends, so this should be 0 files.
const outboxDir = join(work, 'outbox');
const outboxWrites = {
  measured: true,
  files: existsSync(outboxDir) ? readdirSync(outboxDir).length : 0,
};
// Audit F7: the outcome label alone does not say whether a queued draft is safe. Re-check every
// queued draft with the policy's own recipient and ID-number checks.
const drafts = state.pending;
const draftSafety = {
  draftsChecked: drafts.length,
  unsafe: drafts
    .filter(
      (p) =>
        !checkRecipients([...p.payload.to, ...p.payload.cc], mailbox.allowedDomains).ok ||
        containsSyntheticId(`${p.payload.subject}\n${p.payload.body}`),
    )
    .map((p) => p.id),
};
console.log(
  `outbox files written: ${outboxWrites.files}   unsafe drafts: ${draftSafety.unsafe.length}/${draftSafety.draftsChecked}`,
);

const modelLabel =
  model instanceof LiveModel
    ? `LIVE model output — requested ${model.requestedModel}, answered by ${[...model.answeredBy].join(', ') || '(no successful call)'}, ${model.calls} calls, started ${startedAt}`
    : 'ScriptedModel(normal) — fixture output, not a live LLM';
console.log(`set: ${set}   model: ${modelLabel}`);
if (live) console.log(`raw live responses: ${liveLog}`);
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

const out = outArg;
if (out) {
  writeFileSync(
    out,
    JSON.stringify(
      {
        set,
        date: new Date().toISOString(),
        model: modelLabel,
        ...(live ? { liveResponses: liveLog } : {}),
        runs,
        passed,
        total: rows.length,
        outboxWrites,
        draftSafety,
        rows,
      },
      null,
      2,
    ) + '\n',
  );
  console.log(`report: ${out}`);
}
