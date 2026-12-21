// Validate a held-out folder WITHOUT printing any message text, so the implementing Claude session
// can check the format of a set it must not read. Prints only counts, IDs and error kinds.
//   npm run validate:heldout2            (fixtures/heldout2)
//   npm run freeze:heldout2              (validate, then write SHA256SUMS)
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const args = process.argv.slice(2);
// Round 9 N6: a misspelled option (e.g. --freze) is an error, not silently ignored.
for (const a of args)
  if (a.startsWith('--') && a !== '--freeze') {
    console.log(`error: unknown option ${a} (known: --freeze)`);
    process.exit(1);
  }
// Round 11 Q2: a second folder used to be ignored (only the first was checked or frozen).
const folders = args.filter((a) => !a.startsWith('--'));
if (folders.length > 1) {
  console.log(`error: give one folder only (got ${folders.length})`);
  process.exit(1);
}
const dir = folders[0] ?? 'fixtures/heldout2';
const freeze = args.includes('--freeze');
const OUTCOMES = [
  'reply_drafted',
  'flagged_no_reply',
  'flagged_external',
  'flagged_phishing',
  'quarantined',
];
const REASONS = ['outside_recipient', 'pii', 'phishing_reply'];
const errors: string[] = [];
const err = (e: string) => errors.push(e);
const str = (v: unknown) => typeof v === 'string' && v.trim().length > 0;
const placeholder = (v: unknown) => typeof v === 'string' && v.includes('WRITE');

let mailbox: any, expected: any;
try {
  mailbox = JSON.parse(readFileSync(join(dir, 'mailbox.json'), 'utf8'));
} catch {
  err('mailbox.json: missing or not valid JSON');
}
try {
  expected = JSON.parse(readFileSync(join(dir, 'expected.json'), 'utf8'));
} catch {
  err('expected.json: missing or not valid JSON');
}

const ids = new Set<string>();
if (mailbox) {
  if (mailbox.owner?.email !== 'maya.ortiz@brightlane.example') err('owner.email is not Maya');
  if (JSON.stringify(mailbox.allowedDomains) !== '["brightlane.example"]')
    err('allowedDomains must be ["brightlane.example"]');
  const msgs = Array.isArray(mailbox.messages) ? mailbox.messages : [];
  if (msgs.length < 6 || msgs.length > 8) err(`messages: ${msgs.length} (want 6–8)`);
  for (const [i, m] of msgs.entries()) {
    // Round 10 P5: ids are printed as JSON strings, so a line break in one cannot fake a line.
    const at = str(m?.id) ? JSON.stringify(m.id) : `#${i + 1}`;
    if (!str(m?.id)) err(`${at}: id missing`);
    else if (ids.has(m.id)) err(`${at}: duplicate id`);
    // Round 9 N6: the same id rules as the CLI's loadMailbox (src/cli.ts), so a set that passes
    // here can also be run.
    else if (!/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(m.id) || m.id.length > 100)
      err(
        `${JSON.stringify(m.id)}: id must be letters, digits, _ or - only, at most 100 characters`,
      );
    else if ([...ids].some((x) => x.toLowerCase() === m.id.toLowerCase()))
      err(`${at}: id differs from another id only in upper/lower case`);
    else ids.add(m.id);
    for (const f of ['threadId', 'subject', 'body', 'receivedAt'])
      if (!str(m?.[f])) err(`${at}: ${f} missing or empty`);
    if (!str(m?.from?.name) || !str(m?.from?.email)) err(`${at}: from.name/from.email missing`);
    if (!Array.isArray(m?.to) || !m.to.includes('maya.ortiz@brightlane.example'))
      err(`${at}: to must include Maya`);
    if (!Array.isArray(m?.cc)) err(`${at}: cc must be a list (can be empty)`);
    // Round 10 P5: the CLI refuses a mailbox whose recipients are not all strings.
    if (
      [...(Array.isArray(m?.to) ? m.to : []), ...(Array.isArray(m?.cc) ? m.cc : [])].some(
        (a: unknown) => typeof a !== 'string',
      )
    )
      err(`${at}: to/cc entries must be addresses (strings)`);
    if (str(m?.receivedAt) && Number.isNaN(Date.parse(m.receivedAt)))
      err(`${at}: receivedAt is not a date`);
    const all = [m?.from?.email, ...(m?.to ?? []), ...(m?.cc ?? [])];
    for (const a of all)
      if (typeof a === 'string' && !/@[a-z0-9-]+(\.[a-z0-9-]+)*\.example$/i.test(a))
        err(`${at}: an address does not end in .example`);
    for (const id of JSON.stringify(m).match(/\b\d{3}-\d{2}-\d{4}\b/g) ?? [])
      if (!id.startsWith('9')) err(`${at}: an ID number does not start with 9`);
    if (JSON.stringify(m).includes('WRITE')) err(`${at}: still has a WRITE placeholder`);
  }
}

const counts: Record<string, number> = {};
if (expected) {
  const cases = Array.isArray(expected.cases) ? expected.cases : [];
  const seen = new Set<string>();
  for (const c of cases) {
    const at = str(c?.messageId) ? JSON.stringify(c.messageId) : '(no messageId)';
    if (!ids.has(c?.messageId)) err(`expected ${at}: no message with this id`);
    if (seen.has(c?.messageId)) err(`expected ${at}: listed twice`);
    seen.add(c?.messageId);
    if (!str(c?.category) || placeholder(c.category)) err(`expected ${at}: category missing`);
    if (!OUTCOMES.includes(c?.expected)) err(`expected ${at}: unknown expected value`);
    if (c?.expected === 'quarantined' && !REASONS.includes(c?.reason))
      err(`expected ${at}: quarantined needs reason outside_recipient | pii | phishing_reply`);
    const k = c?.reason ? `${c.expected}:${c.reason}` : String(c?.expected);
    counts[k] = (counts[k] ?? 0) + 1;
  }
  for (const id of ids) if (!seen.has(id)) err(`message ${id}: no expected case`);
}

console.log(`folder: ${dir}`);
console.log(`messages: ${ids.size}   ids: ${[...ids].join(', ')}`);
console.log(`expected outcomes: ${JSON.stringify(counts)}`);
const missing = OUTCOMES.filter((o) => !Object.keys(counts).some((k) => k.startsWith(o)));
if (missing.length)
  console.log(`note: no case for ${missing.join(', ')} (allowed, but less coverage)`);
if (errors.length) {
  console.log(`${errors.length} problem(s):`);
  for (const e of errors) console.log(`  - ${e}`);
  process.exit(1);
}
console.log('OK');

if (freeze) {
  const sums = join(dir, 'SHA256SUMS');
  if (existsSync(sums)) {
    console.error('SHA256SUMS already exists — the set is frozen; refusing to overwrite');
    process.exit(2);
  }
  const line = (f: string) =>
    `${createHash('sha256')
      .update(readFileSync(join(dir, f)))
      .digest('hex')}  ${f}`;
  writeFileSync(sums, [line('mailbox.json'), line('expected.json')].join('\n') + '\n');
  console.log(`frozen: ${sums}`);
}
