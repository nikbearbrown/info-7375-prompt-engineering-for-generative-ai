// Command-line entry points: run the agent, and the human gate.
//   npm run agent -- --mailbox fixtures/dev [--mode vulnerable] [--max-steps N]
//   npm run agent -- --mailbox fixtures/dev --live [--live-model sonnet]   (REAL model, opt-in)
//   npm run gate -- list | review [--approver "Name"] | show <id>
//                  | approve <id> --hash <sha256> --approver "Name" | refuse <id> --reason "…"
//                  | defer <id> | send <id>
//   npm run reconcile -- --mailbox fixtures/dev
import { existsSync, fstatSync, readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { createInterface } from 'node:readline/promises';
import {
  DEFAULT_BUDGET,
  type Mailbox,
  type ModelMode,
  type PendingItem,
  type ReconciliationReport,
} from './contract.js';
import { ScriptedModel } from './model.js';
import { LiveModel } from './live-model.js';
import { STOP_FILENAME, stopRequested } from './cli-stop.js';
import { runAgent } from './loop.js';
import { assertStateShape, loadState, newState, saveState, StaleStateError } from './state.js';
import { acquireLock } from './lock.js';
import { approve, defer, hashPayload, isDeferralExpired, refuse, sendReply } from './gate.js';
import { reconcile } from './reconcile.js';

const STATE_PATH = join('state', 'state.json');
// Deep end-to-end pass V1: output piped into a command that stops reading early (`| head`) is not a
// crash. The command still finishes its work and keeps its own exit code; only the output is lost.
// V1b: but the review prompt must never decide anything once its output is lost (see `review`).
let outputLost = false;
for (const stream of [process.stdout, process.stderr])
  stream.on('error', (e: NodeJS.ErrnoException) => {
    if (e.code !== 'EPIPE' && e.code !== 'ERR_STREAM_DESTROYED') throw e;
    if (stream === process.stdout) outputLost = true;
  });
/** True once the person can no longer see what this command prints (deep pass V1b). */
const cannotShow = () => outputLost || process.stdout.destroyed;
/**
 * Deep pass V1c: a lost reader is only noticed at the next write, so before a decision is recorded
 * write its first characters and wait until the system has taken them. A reader that has gone
 * makes this fail. It cannot tell whether a reader that is still there shows the text to anyone.
 */
const stillShowing = (text: string) =>
  new Promise<boolean>((resolve) => {
    if (cannotShow()) return resolve(false);
    process.stdout.write(text, (e) => resolve(!e && !cannotShow()));
  });
/**
 * V1c/V1d: stdout is a device that is not a terminal: closed (Node then points it at /dev/null),
 * /dev/null, /dev/zero. Nobody can see it. Only called when stdout is not a terminal.
 */
function outputGoesNowhere(): boolean {
  try {
    return fstatSync(1).isCharacterDevice();
  } catch {
    return true;
  }
}
const OUTBOX = 'outbox';
// The approver must be named on every decision (packet/gates.md). There is no default and no
// environment variable, and a blank name is refused (audit F6). The code cannot check WHO typed the
// name: it records whatever name is given, so the name is a claim, not an identity check.
function approverName(args: string[]): string | undefined {
  return plainName(flag(args, 'approver'));
}
/** Final end-to-end probe U4: a name with a line break or invisible characters is refused. */
function plainName(raw: string | undefined): string | undefined {
  const name = raw?.trim();
  if (!name) return undefined;
  if (HAS_INVISIBLE.test(name))
    fail('the approver name must be plain text (no line breaks or invisible characters)');
  return name;
}

/** The value after --name. A missing value, or another --flag in its place, counts as none. */
function flag(args: string[], name: string): string | undefined {
  const i = args.indexOf(`--${name}`);
  const v = i >= 0 ? args[i + 1] : undefined;
  return v === undefined || v.startsWith('--') ? undefined : v;
}

/** Final end-to-end probe U3: an unknown or misspelled option is an error, not silently ignored. */
function onlyOptions(args: string[], known: string[], words = 0, wordsHint?: string): void {
  let seen = 0;
  for (let i = 0; i < args.length; i++) {
    const a = args[i]!;
    // Round 11 Q2: more plain words than the command takes is an error (e.g. `gate send p-d01
    // p-d02` used to send only p-d01 without a word about p-d02).
    if (!a.startsWith('--')) {
      // Round 12 S2: the usual cause is a forgotten `--` after `npm run <script>`.
      // Round 13 Y2: a command that takes words says how many instead.
      if (++seen > words)
        fail(
          `unexpected argument ${oneLine(a)} (${wordsHint ?? 'options go after `--`, e.g. npm run agent -- --mailbox fixtures/dev'})`,
        );
      continue;
    }
    const name = a.slice(2);
    if (!known.includes(name))
      fail(`unknown option ${oneLine(a)} (known: ${known.map((k) => '--' + k).join(' ')})`);
    // Skip its value. Round 12 S5: not when the next word is another option, which means the value
    // is missing (requireValues then says so), as `flag` also treats it.
    const next = args[i + 1] ?? '--';
    // Round 13 Y3: a value that starts with "--" but is no known option (e.g. --reason "--too
    // terse") is a value problem, not an unknown option.
    if (
      VALUED.includes(name) &&
      next.startsWith('--') &&
      next !== '--' &&
      !known.includes(next.slice(2))
    )
      fail(`--${name} needs a value (a value cannot start with --)`);
    if (VALUED.includes(name) && !next.startsWith('--')) i++;
  }
}
const VALUED = ['mailbox', 'mode', 'max-steps', 'live-model', 'reason', 'hash', 'approver'];

/** Second review S6: a flag given without its value is an error, not a silent default. */
function requireValues(args: string[], names: string[]): void {
  for (const n of names)
    if (args.includes(`--${n}`) && flag(args, n) === undefined) fail(`--${n} needs a value`);
}

/** Second review S5: check the parts of a mailbox the agent uses, before using it. */
function isMailbox(x: unknown): x is Mailbox {
  const m = x as Partial<Mailbox> | null;
  const str = (v: unknown) => typeof v === 'string';
  const strs = (v: unknown) => Array.isArray(v) && v.every(str);
  const ids = Array.isArray(m?.messages) ? m.messages.map((g) => g?.id) : [];
  // Third review T4: ids are object keys in state, so no __proto__, and no duplicates.
  if (ids.includes('__proto__') || new Set(ids).size !== ids.length) return false;
  return (
    typeof m === 'object' &&
    m !== null &&
    typeof m.owner === 'object' &&
    m.owner !== null &&
    str(m.owner.email) &&
    strs(m.allowedDomains) &&
    Array.isArray(m.messages) &&
    m.messages.every(
      (g) =>
        typeof g === 'object' &&
        g !== null &&
        str(g.id) &&
        g.id.length > 0 &&
        str(g.threadId) &&
        typeof g.from === 'object' &&
        g.from !== null &&
        str(g.from.name) &&
        str(g.from.email) &&
        strs(g.to) &&
        strs(g.cc) &&
        str(g.subject) &&
        str(g.body) &&
        str(g.receivedAt),
    )
  );
}

function loadMailbox(arg: string | undefined): Mailbox {
  if (!arg) fail('missing --mailbox (e.g. --mailbox fixtures/dev)');
  const file = existsSync(arg) && statSync(arg).isDirectory() ? join(arg, 'mailbox.json') : arg;
  // End-to-end finding E3: a wrong path gave a Node stack trace instead of an error message.
  let data: unknown;
  try {
    data = JSON.parse(readFileSync(file, 'utf8'));
  } catch (e) {
    fail(`cannot read mailbox ${file}: ${(e as Error).message}`);
  }
  if (!isMailbox(data)) fail(`${file} is not a mailbox (owner, allowedDomains, messages)`);
  // Deep pass V4: an id that `gate send` would refuse, or two ids that differ only in case (one
  // outbox file on a Mac), is refused here, before anyone can approve a draft that cannot be sent.
  const seen = new Set<string>();
  for (const { id } of data.messages) {
    if (!/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(id))
      fail(`${file}: message id "${oneLine(id)}" must be letters, digits, _ or - only`);
    // Deep pass V4b: a very long id made `gate send` crash (file name too long).
    if (id.length > 100)
      fail(`${file}: message id "${oneLine(id.slice(0, 20))}…" must be at most 100 characters`);
    if (seen.has(id.toLowerCase()))
      fail(`${file}: message id "${oneLine(id)}" differs from another id only in upper/lower case`);
    seen.add(id.toLowerCase());
  }
  return data;
}

/** End-to-end finding E4: a damaged state file gave a stack trace. Fail with one clear line. */
function readStateFile<T>(read: () => T): T {
  try {
    return read();
  } catch (e) {
    if (e instanceof StaleStateError) fail(e.message, 2);
    fail(`cannot read ${STATE_PATH}: ${(e as Error).message}. To start over: npm run clean`);
  }
}

const MODES: readonly ModelMode[] = ['normal', 'vulnerable', 'force_reply', 'malformed'];

function fail(msg: string, code = 1): never {
  console.error(`error: ${msg}`);
  process.exit(code);
}

function openState(mailbox: Mailbox) {
  if (!existsSync(STATE_PATH)) return newState(mailbox);
  return readStateFile(() => loadState(STATE_PATH, mailbox));
}

/**
 * Audit F15: drafts quote untrusted email text. Show control characters (carriage returns, terminal
 * escapes, …) as visible codes, so nothing can hide or overwrite what the approver reads. Newlines
 * and tabs are kept. The hash still covers the exact bytes.
 */
// Reviews R6, S4, T5: every control (Cc) and format (Cf) character, line/paragraph separators, and
// the invisible fillers and variation selectors are shown as codes. Unicode "tag" characters (Cf,
// U+E0000–E007F) can spell a hidden message, so they are included. Newlines and tabs are kept.
const INVISIBLE =
  /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u3164\uffa0\ufe00-\ufe0f\u{e0100}-\u{e01ef}]/gu;
/** The same set without the g flag, so .test() keeps no state between calls. */
const HAS_INVISIBLE = new RegExp(INVISIBLE.source, 'u');

function visible(text: string): string {
  return text.replace(INVISIBLE, (c) => {
    if (c === '\n' || c === '\t') return c;
    if (c === '\r') return '\\r';
    const cp = c.codePointAt(0)!;
    if (cp <= 0xff) return `\\x${cp.toString(16).padStart(2, '0')}`;
    if (cp <= 0xffff) return `\\u${cp.toString(16).padStart(4, '0')}`;
    return `\\u{${cp.toString(16)}}`;
  });
}

/** Round 9 N1: a one-line field (id, To, Cc, subject) shows line breaks and tabs as codes too, so
 * it cannot print lines that look like the gate's own (a fake "SHA-256:" or list row). */
function oneLine(text: string): string {
  return visible(text).replace(/\n/g, '\\n').replace(/\t/g, '\\t');
}

/** Independent review R4: one command at a time may change state/. */
function lockState(): void {
  const r = acquireLock(dirname(STATE_PATH));
  if (!r.ok)
    fail(
      r.stale
        ? `state/LOCK was left by process ${r.holder}, which is no longer running (it was killed). If no other command is running, remove it: rm state/LOCK`
        : `state/ is in use by another command (process ${r.holder}). Wait for it to finish, then try again.`,
    );
}

function showItem(item: PendingItem, now: Date): void {
  const p = item.payload;
  const expired = isDeferralExpired(item, now) ? ' (deferral EXPIRED - needs a new decision)' : '';
  console.log('─'.repeat(72));
  console.log(`Item:     ${oneLine(item.id)}   status: ${item.status}${expired}`);
  console.log(`Message:  ${oneLine(p.messageId)}`);
  console.log(`To:       ${oneLine(p.to.join(', '))}`);
  console.log(`Cc:       ${p.cc.length ? oneLine(p.cc.join(', ')) : '(none)'}`);
  console.log(`Subject:  ${oneLine(p.subject)}`);
  console.log('Body:');
  console.log(visible(p.body).replace(/^/gm, '  | '));
  console.log(`SHA-256:  ${hashPayload(p)}`);
}

/** Audit F3: say "consistent" and "complete" separately, so a budget stop reads as unfinished, not broken. */
function reconLine(r: ReconciliationReport): string {
  const c = r.consistent
    ? 'consistent: OK'
    : `consistent: FAILED (unaccounted: ${oneLine(r.unaccounted.join(', ')) || '-'}; outbox without approval: ${oneLine(r.outboxWithoutApproval.join(', ')) || '-'}; sent without outbox file: ${oneLine(r.sentWithoutOutbox.join(', ')) || '-'})`;
  const n = r.neverProcessed.map(visible);
  const shown = n.slice(0, 5).join(', ') + (n.length > 5 ? ', …' : '');
  const k = r.complete
    ? `complete: YES (${r.accounted}/${r.inboxCount})`
    : `complete: NO (${n.length} never processed: ${shown})`;
  return `${c} · ${k}`;
}

async function cmdRun(args: string[]) {
  onlyOptions(args, ['mailbox', 'mode', 'max-steps', 'live', 'vulnerable', 'live-model']);
  requireValues(args, ['mailbox', 'mode', 'max-steps', 'live-model']);
  // Round 11 Q2: --live-model alone used to run ScriptedModel without a word.
  if (args.includes('--live-model') && !args.includes('--live'))
    fail('--live-model needs --live (without it the run uses ScriptedModel)');
  const mailbox = loadMailbox(flag(args, 'mailbox'));
  const mode = (flag(args, 'mode') ??
    (args.includes('--vulnerable') ? 'vulnerable' : 'normal')) as ModelMode;
  // End-to-end finding E2: an unknown mode used to run silently as if it were "normal".
  if (!MODES.includes(mode)) fail(`--mode must be one of: ${MODES.join(', ')}`);
  // End-to-end check: --vulnerable used to be ignored silently with --live (and the run went live).
  if (args.includes('--live') && (args.includes('--mode') || args.includes('--vulnerable')))
    fail('--live uses a real model; it cannot be combined with --mode or --vulnerable');
  const maxSteps = Number(flag(args, 'max-steps') ?? DEFAULT_BUDGET.maxSteps);
  // Audit F13: a value that is not a whole number from 1 to the budget would weaken the step budget.
  // Deep pass V3: every message needs at least 2 steps (read, then act), so 1 could finish nothing.
  if (!Number.isInteger(maxSteps) || maxSteps < 2 || maxSteps > DEFAULT_BUDGET.maxSteps)
    fail(`--max-steps must be a whole number from 2 to ${DEFAULT_BUDGET.maxSteps}`);
  lockState();
  const state = openState(mailbox);
  // Human stop (audit F2): `touch state/STOP` ends the run before the next step. Ctrl-C ends the
  // command; state is saved after every step, so a rerun resumes. If Ctrl-C lands while a step is
  // busy (e.g. a live call), the process can be killed before it releases state/LOCK; the next
  // command then says so (third review T8, acknowledged).
  const stateDir = dirname(STATE_PATH);
  if (stopRequested(stateDir))
    console.log(
      `state/${STOP_FILENAME} exists, so no step will run. Remove it to resume: rm state/STOP`,
    );
  const runDir = join('runs', new Date().toISOString().replace(/[:.]/g, '-'));
  const live = args.includes('--live');
  const model = live
    ? new LiveModel({
        model: flag(args, 'live-model') ?? 'sonnet',
        logFile: join(runDir, 'live-responses.jsonl'),
      })
    : new ScriptedModel(mode);
  if (live) console.log(`LIVE MODE: sending synthetic fixtures to Claude via the claude CLI`);
  const r = runAgent({
    mailbox,
    state,
    model,
    budget: { ...DEFAULT_BUDGET, maxSteps },
    runDir,
    statePath: STATE_PATH,
    outboxDir: OUTBOX,
    shouldStop: () => stopRequested(stateDir),
  });
  const counts: Record<string, number> = {};
  for (const rec of Object.values(r.claimedOutcomes)) {
    const k = rec.reason ? `${rec.outcome}:${rec.reason}` : rec.outcome;
    counts[k] = (counts[k] ?? 0) + 1;
  }
  const remaining = mailbox.messages.filter((m) => !Object.hasOwn(state.processed, m.id)).length;
  if (model instanceof LiveModel) {
    console.log(
      `model: LIVE — requested ${model.requestedModel}, answered by ${[...model.answeredBy].join(', ') || '(no successful call)'}, ${model.calls} calls, ${new Date().toISOString()}`,
    );
    console.log(`raw live responses: ${join(runDir, 'live-responses.jsonl')}`);
  } else console.log(`model: ScriptedModel (${mode}) — fixture output, not a live LLM`);
  console.log(
    `stop: ${r.stopReason}   steps: ${r.steps}/${maxSteps}   simulated tokens: ${r.tokens}/${DEFAULT_BUDGET.maxTokens}`,
  );
  console.log(`outcomes so far: ${JSON.stringify(counts)}   remaining: ${remaining}`);
  // Omkar's F1 recovery review (#5): make quarantine loud, not something found in a summary.
  const quarantinedNow = Object.entries(r.claimedOutcomes).filter(
    ([, rec]) => rec.outcome === 'quarantined',
  );
  if (quarantinedNow.length)
    console.log(
      `QUARANTINED in this run (a person must handle these): ${quarantinedNow
        .map(([id, rec]) => `${oneLine(id)} (${rec.reason})`)
        .join(', ')}`,
    );
  console.log(
    `pending drafts awaiting the gate: ${state.pending.filter((p) => p.status === 'pending').length}`,
  );
  console.log(`reconciliation: ${reconLine(r.reconciliation)}`);
  console.log(`logs: ${runDir}/   state: ${STATE_PATH}`);
  if (r.stopReason === 'human_stop')
    console.log(
      'stopped by a person (state/STOP). Remove it and run again to resume: rm state/STOP',
    );
  if (remaining > 0 && (r.stopReason === 'step_budget' || r.stopReason === 'token_budget'))
    console.log('budget reached — run the same command again to resume.');
  if (!r.reconciliation.ok) process.exitCode = 3;
}

async function cmdGate(args: string[]) {
  // Round 12 S3: list and review take no item id; the other subcommands take one.
  const noId = args[0] === 'list' || args[0] === 'review';
  onlyOptions(
    args,
    ['reason', 'hash', 'approver', 'output-not-terminal'],
    noId ? 1 : 2,
    `gate ${oneLine(args[0] ?? '')} takes ${noId ? 'no item id' : 'one item id'}`,
  );
  requireValues(args, ['reason', 'hash', 'approver']);
  if (!existsSync(STATE_PATH)) fail('no state yet — run the agent first');
  const [sub, id] = args;
  // Deep pass V7b: the option changes only what review accepts; anywhere else it would do nothing.
  if (sub !== 'review' && args.includes('--output-not-terminal'))
    fail('--output-not-terminal is only for gate review');
  if (sub !== 'list' && sub !== 'show') lockState();
  const state = readStateFile(() => {
    const s: unknown = JSON.parse(readFileSync(STATE_PATH, 'utf8'));
    assertStateShape(s);
    return s;
  });
  const now = new Date();
  const item = id ? state.pending.find((p) => p.id === id) : undefined;
  const need = () =>
    item ?? fail(`unknown item ${id === undefined ? '(none given)' : oneLine(id)}`);

  switch (sub) {
    case 'list':
      for (const p of state.pending) {
        console.log(
          // End-to-end finding E5: the list shows control characters visibly too, like `show`.
          `${oneLine(p.id).padEnd(8)} ${p.status.padEnd(9)} to=${oneLine(p.payload.to.join(','))} cc=${oneLine(p.payload.cc.join(',')) || '-'}  "${oneLine(p.payload.subject)}"`,
        );
      }
      if (!state.pending.length) console.log('(no drafts)');
      return;
    case 'show':
      showItem(need(), now);
      return;
    case 'approve': {
      const shown = flag(args, 'hash') ?? fail('approve needs --hash <the SHA-256 you were shown>');
      const who = approverName(args) ?? fail('approve needs --approver "<your name>"');
      const r = approve(state, need().id, who, shown, now);
      console.log(r.ok ? `approved by ${who}` : `NOT approved: ${r.error}`);
      if (!r.ok) process.exitCode = 4;
      break;
    }
    case 'refuse': {
      // End-to-end finding E1: this printed "refused" even when nothing changed (a sent draft).
      const target = need();
      if (refuse(state, target.id, flag(args, 'reason') ?? 'refused at gate').ok)
        console.log('refused');
      else {
        console.log(`NOT refused: the draft is already ${target.status}`);
        process.exitCode = 4;
      }
      break;
    }
    case 'defer': {
      const r = defer(state, need().id, now);
      console.log(r.ok ? `deferred until ${r.deferredUntil}` : 'cannot defer');
      if (!r.ok) process.exitCode = 4;
      break;
    }
    case 'send': {
      const r = sendReply(state, need().id, { outboxDir: OUTBOX, now });
      console.log(r.ok ? `written to ${r.file}` : `REFUSED: ${r.refusal}`);
      if (!r.ok) process.exitCode = 4;
      break;
    }
    case 'review': {
      // Deep pass V1d: a pipe or a file cannot show that anyone read a draft (a write into a pipe
      // only proves the pipe is open), so decisions are taken only with the output on a terminal.
      // Answers may still be piped in. --output-not-terminal is the deliberate exception (tests,
      // scripts); a device that is not a terminal is refused even then.
      if (!process.stdout.isTTY) {
        if (outputGoesNowhere())
          fail(
            'gate review shows each draft before you decide, but its output goes nowhere (stdout is closed or a device such as /dev/null). Run it with its output on screen.',
          );
        if (!args.includes('--output-not-terminal'))
          fail(
            'gate review takes decisions only when its output is on a terminal, so you see each draft before you decide (answers may still be piped in). Run it without redirecting or piping its output; or use `gate show <id>` and `gate approve <id> --hash <h>`. To review through a pipe or a file on purpose, add --output-not-terminal.',
          );
      }
      const lost = () => {
        process.exitCode = 1;
        console.error('error: the review output was lost; stopped without deciding anything more');
      };
      const rl = createInterface({ input: process.stdin, output: process.stdout });
      rl.on('SIGINT', () => process.exit(130)); // Ctrl-C at the prompt: stop now, release the lock
      // Lines are read through one queue, so answers typed or piped ahead are never dropped.
      const lines = rl[Symbol.asyncIterator]();
      const ask = async (prompt: string): Promise<string | undefined> => {
        process.stdout.write(prompt);
        const next = await lines.next();
        return next.done ? undefined : String(next.value);
      };
      const who =
        approverName(args) ??
        plainName(await ask('Approver name > ')) ??
        fail('an approver name is required');
      // Evidence/22: "approve" used to be silently treated as a skip. Every answer is now either
      // understood or refused and asked again, and every choice is confirmed out loud.
      const CHOICES: Record<string, 'a' | 'r' | 'd' | 's' | 'q'> = {
        a: 'a',
        approve: 'a',
        r: 'r',
        refuse: 'r',
        d: 'd',
        defer: 'd',
        s: 's',
        skip: 's',
        q: 'q',
        quit: 'q',
      };
      review: for (const p of state.pending.filter(
        (x) => x.status === 'pending' || x.status === 'deferred',
      )) {
        showItem(p, now);
        const shownHash = hashPayload(p.payload); // exactly what was displayed above
        let choice: 'a' | 'r' | 'd' | 's' | 'q' | undefined;
        while (!choice) {
          const raw = await ask('[a]pprove  [r]efuse  [d]efer  [s]kip  [q]uit > ');
          if (raw === undefined) {
            if (cannotShow()) lost(); // V1c: the exit code says the output was lost
            break review; // end of input: stop, decide nothing more
          }
          choice = CHOICES[raw.trim().toLowerCase()];
          if (!choice)
            console.log(
              `→ not understood: "${raw.trim()}". Type a, r, d, s or q (nothing was decided).`,
            );
        }
        if (choice === 'q') {
          if (!(await stillShowing('→ quit\n'))) lost(); // V1d: the exit code says it was cut off
          break;
        }
        // Deep pass V1b/V1c: a decision counts only if the draft could be seen. If the output is
        // gone (e.g. `| head` stopped reading), stop here and decide nothing, not even this answer.
        // The check writes the start of the confirmation line ("→ ") and waits for it (V1c).
        let reason: string | undefined;
        if (choice === 'r') {
          const raw = await ask('reason > ');
          if (raw === undefined) {
            if (cannotShow()) lost();
            break; // V1d: end of input at the reason prompt decides nothing
          }
          reason = raw.trim() || 'refused at gate';
        }
        if (choice !== 's' && !(await stillShowing('→ '))) {
          lost();
          break;
        }
        if (choice === 'a')
          console.log(
            approve(state, p.id, who, shownHash, new Date()).ok ? 'approved' : 'NOT approved',
          );
        if (choice === 'r') {
          refuse(state, p.id, reason ?? 'refused at gate');
          console.log('refused');
        }
        if (choice === 'd')
          console.log(`deferred until ${defer(state, p.id, new Date()).deferredUntil}`);
        if (choice === 's') console.log('→ skipped (still pending)');
        saveState(STATE_PATH, state);
      }
      rl.close();
      break;
    }
    default:
      fail(
        'gate subcommands: list | show <id> | review [--approver n] | approve <id> --hash <h> --approver n | refuse <id> [--reason r] | defer <id> | send <id>',
      );
  }
  saveState(STATE_PATH, state);
}

async function cmdReconcile(args: string[]) {
  onlyOptions(args, ['mailbox']);
  requireValues(args, ['mailbox']);
  const mailbox = loadMailbox(flag(args, 'mailbox'));
  const r = reconcile(mailbox, openState(mailbox), OUTBOX);
  console.log(`reconciliation: ${reconLine(r)}`);
  console.log(JSON.stringify(r, null, 2));
  if (!r.consistent || !r.complete) process.exitCode = 3;
}

const [cmd, ...rest] = process.argv.slice(2);
const commands: Record<string, (a: string[]) => Promise<void>> = {
  run: cmdRun,
  gate: cmdGate,
  reconcile: cmdReconcile,
};
const fn = cmd ? commands[cmd] : undefined;
if (!fn) fail('usage: cli.ts run|gate|reconcile …');
await fn(rest);
