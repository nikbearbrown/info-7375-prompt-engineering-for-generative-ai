// Structural packet check (Chapter 15's validate_packet idea) plus a link check.
// It checks presence, non-trivial length, no escaping symlinks, and that every relative link
// points at a file that exists. It CANNOT check that a link's target says what the link claims —
// that is a human check (open the target and read it).
//   npm run check:packet
import { existsSync, lstatSync, readFileSync, readdirSync, realpathSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';

const ROOT = resolve('.');
const STEMS = [
  'brief',
  'data-boundary',
  'action-surface-map',
  'plan',
  'gates',
  'pre-mortem',
  'evidence',
  'artifact',
  'audit-note',
  'transfer-reflection',
];
const problems: string[] = [];

for (const stem of STEMS) {
  const f = join(ROOT, 'packet', `${stem}.md`);
  if (!existsSync(f)) {
    problems.push(`missing packet/${stem}.md`);
    continue;
  }
  if (lstatSync(f).isSymbolicLink() && !realpathSync(f).startsWith(join(ROOT, 'packet'))) {
    problems.push(`packet/${stem}.md is a symlink escaping the packet`);
  }
  if (readFileSync(f, 'utf8').replace(/\s/g, '').length < 40)
    problems.push(`packet/${stem}.md has < 40 non-whitespace characters`);
}

const docs = [
  'README.md',
  'SOURCES.md',
  'FRICTIONAL.md',
  'STRANGER-RUN.md',
  ...readdirSync(join(ROOT, 'packet'))
    .filter((f) => f.endsWith('.md'))
    .map((f) => `packet/${f}`),
  ...readdirSync(join(ROOT, 'gate'))
    .filter((f) => f.endsWith('.md'))
    .map((f) => `gate/${f}`),
].filter((f) => existsSync(join(ROOT, f)));

let links = 0;
for (const doc of docs) {
  const text = readFileSync(join(ROOT, doc), 'utf8');
  for (const m of text.matchAll(/\]\(([^)\s]+)\)/g)) {
    const target = m[1]!;
    if (/^(https?:|mailto:|#)/.test(target)) continue;
    links += 1;
    const path = resolve(dirname(join(ROOT, doc)), target.split('#')[0]!.replace(/:\d+$/, ''));
    if (!existsSync(path)) problems.push(`${doc}: broken link -> ${target}`);
    else if (!path.startsWith(ROOT))
      problems.push(`${doc}: link leaves the project -> ${relative(ROOT, path)}`);
  }
}

console.log(
  `checked ${STEMS.length} packet files and ${links} relative links in ${docs.length} documents`,
);
if (problems.length) {
  for (const p of problems) console.log(`  - ${p}`);
  process.exitCode = 1;
} else
  console.log(
    'OK (structure and link targets only; whether each target says what the link claims is checked by hand)',
  );
