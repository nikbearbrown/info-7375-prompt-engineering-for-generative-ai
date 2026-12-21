// C15b (docs/CONTRACT.md): builds dist/ProxaConnector.exe, the one-click Proxa Connector for Windows, as a Node single
// executable application: this Node's own program with proxa-connector/host.js inside. Run on Windows with Node 22:
//   node scripts/build-connector.mjs
// The end-to-end test of the self-update (C17) builds test versions from another copy of host.js:
//   node scripts/build-connector.mjs --main <host.js> --out <program.exe>
// The GitHub workflow .github/workflows/connector.yml runs the same script and attaches the result to a release.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { dirname, join, basename } from 'node:path';
import { parseArgs } from 'node:util';

if (process.platform !== 'win32') { console.error('Build the Windows connector on Windows.'); process.exit(1); }
const ROOT = fileURLToPath(new URL('..', import.meta.url));
const { values: opt } = parseArgs({ options: { main: { type: 'string' }, out: { type: 'string' } } });
const MAIN = opt.main || join(ROOT, 'proxa-connector', 'host.js');
const EXE = opt.out || join(ROOT, 'dist', 'ProxaConnector.exe');
const DIST = dirname(EXE), BLOB = join(DIST, 'sea-prep.blob'), CONFIG = join(DIST, 'sea-config.json');
mkdirSync(DIST, { recursive: true });
rmSync(EXE, { force: true });

writeFileSync(CONFIG, JSON.stringify({ main: MAIN, output: BLOB, disableExperimentalSEAWarning: true }));
execFileSync(process.execPath, ['--experimental-sea-config', CONFIG], { stdio: 'inherit' });
copyFileSync(process.execPath, EXE);
// postject puts the script into the copy of node.exe; the fuse is Node's documented sentinel for single executables.
// C18e (review V5): postject comes from package-lock.json (npm ci checks its integrity), never fetched at build time.
const POSTJECT = join(ROOT, 'node_modules', 'postject', 'dist', 'cli.js');
execFileSync(process.execPath, [POSTJECT, EXE, 'NODE_SEA_BLOB', BLOB, '--sentinel-fuse', 'NODE_SEA_FUSE_fce680ab2cc467b6e072b8b5df1996b2'], { stdio: 'inherit' });
rmSync(BLOB, { force: true }); rmSync(CONFIG, { force: true });

const sha = createHash('sha256').update(readFileSync(EXE)).digest('hex');
writeFileSync(`${EXE}.sha256`, `${sha}  ${basename(EXE)}\n`);
console.log(`Built ${EXE} (Node ${process.version})\nSHA-256 ${sha}`);
