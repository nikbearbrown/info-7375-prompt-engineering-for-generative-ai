// C18 (docs/CONTRACT.md): review 2 fixes in the connector, the release workflow and the extension's model calls.
// Written before the code. Like connector-update.test.js, it gives host.js a throwaway home so no real log is written.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';
import { generateKeyPairSync, sign, createHash } from 'node:crypto';

process.env.USERPROFILE = process.env.HOME = mkdtempSync(join(tmpdir(), 'proxa-home-'));
const require = createRequire(import.meta.url);
const host = require('../proxa-connector/host.js');
const read = p => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8');

// ---- C18f (V6) ----
const { privateKey, publicKey } = generateKeyPairSync('ec', { namedCurve: 'P-384' });
const KEY = publicKey.export({ type: 'spki', format: 'der' }).toString('base64');
const release = (version, bytes) => {
  const sha256 = createHash('sha256').update(bytes).digest('hex');
  return { version, sha256, sig: sign('sha384', Buffer.from(host.releaseMessage(version, sha256)), privateKey).toString('base64') };
};
const fakeFetch = files => async url => {
  const hit = Object.entries(files).find(([k]) => url.endsWith(k));
  if (!hit) return { ok: false, status: 404, headers: new Map() };
  const body = Buffer.isBuffer(hit[1]) ? hit[1] : Buffer.from(JSON.stringify(hit[1]));
  return { ok: true, status: 200, headers: new Map(), arrayBuffer: async () => body };
};
const setup = () => { const dir = mkdtempSync(join(tmpdir(), 'proxa-upd-')); writeFileSync(join(dir, 'proxa-connector.exe'), 'OLD'); return dir; };

test('C18f V6 a signed update that fails its self-test is rolled back and never tried again', async () => {
  const dir = setup(), NEW = Buffer.from('NEW-BROKEN');
  const files = { '/latest/download/latest.json': release('9.0.0', NEW), '/download/connector-v9.0.0/ProxaConnector.exe': NEW };
  const out = await host.runUpdate({ dir, current: '0.8.1', key: KEY, base: 'https://x', fetch: fakeFetch(files), trial: () => false });
  assert.equal(out.result, 'rolled-back');
  assert.equal(readFileSync(join(dir, 'proxa-connector.exe'), 'utf8'), 'OLD');
  const again = await host.runUpdate({ dir, current: '0.8.1', key: KEY, base: 'https://x', fetch: fakeFetch(files), trial: () => true });
  assert.equal(again.result, 'skipped', 'the bad version is remembered');
  assert.equal(readFileSync(join(dir, 'proxa-connector.exe'), 'utf8'), 'OLD');
});
test('C18f V6 a signed update that passes its self-test stays', async () => {
  const dir = setup(), NEW = Buffer.from('NEW-GOOD');
  const files = { '/latest/download/latest.json': release('9.0.1', NEW), '/download/connector-v9.0.1/ProxaConnector.exe': NEW };
  let tried = '';
  const out = await host.runUpdate({ dir, current: '0.8.1', key: KEY, base: 'https://x', fetch: fakeFetch(files), trial: (exe, v) => { tried = v; return true; } });
  assert.equal(out.result, 'updated'); assert.equal(tried, '9.0.1');
  assert.equal(readFileSync(join(dir, 'proxa-connector.exe'), 'utf8'), 'NEW-GOOD');
});
test('C18f V6 --selftest prints the version and exits 0', () => {
  assert.equal(host.modeOf(['--selftest'], true), 'selftest');
  const r = spawnSync(process.execPath, [require.resolve('../proxa-connector/host.js'), '--selftest'], { encoding: 'utf8', env: process.env });
  assert.equal(r.status, 0); assert.match(r.stdout, new RegExp(host.VERSION.replace(/\./g, '\\.')));
});

// ---- C18h (V8) ----
test('C18h V8 syncManifest adds the store id but never adds the development id back', () => {
  const root = mkdtempSync(join(tmpdir(), 'proxa-lad-')), dir = join(root, 'Proxa', 'Connector'); mkdirSync(dir, { recursive: true });
  const file = join(dir, 'com.proxa.connector.json'), store = `chrome-extension://${host.EXTENSION_IDS[1]}/`;
  writeFileSync(file, JSON.stringify({ name: 'com.proxa.connector', path: join(dir, 'proxa-connector.exe'), type: 'stdio', allowed_origins: [store] }));
  host.syncManifest(dir);
  assert.deepEqual(JSON.parse(readFileSync(file, 'utf8')).allowed_origins, [store]);
  writeFileSync(file, JSON.stringify({ name: 'com.proxa.connector', path: join(dir, 'proxa-connector.exe'), type: 'stdio', allowed_origins: [`chrome-extension://${host.EXTENSION_IDS[0]}/`] }));
  host.syncManifest(dir);
  assert.deepEqual(JSON.parse(readFileSync(file, 'utf8')).allowed_origins, [`chrome-extension://${host.EXTENSION_IDS[0]}/`, store]);
});

// ---- C18j (V10), C18k (V11), C18l (V12) ----
test('C18j V10 a timed-out call stops the whole process tree', () => {
  const src = read('proxa-connector/host.js');
  const run = src.slice(src.indexOf('function run('), src.indexOf('function run(') + 900);
  assert.match(run, /setTimeout\(\(\) => \{ killTree\(p\)/);
});
test('C18k V11 replies are bounded: the extension by max_tokens, the connector at 200,000 characters', async () => {
  const stub = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : stub), apply: () => stub });   // as in models.test.js
  globalThis.chrome ||= stub;
  const { replyError } = await import('../proxa-extension/background.js');
  assert.equal(replyError('x'.repeat(100), 4000), '');
  assert.match(replyError('x'.repeat(4000 * 8 + 1), 4000), /longer/);
  assert.equal(host.MAX_REPLY, 200000);
  assert.match(read('proxa-connector/host.js'), /text\.length > MAX_REPLY/);
});
test('C18l V12 a frame that is not a JSON object gets an error and the host keeps running', async () => {
  const frame = s => { const b = Buffer.from(s); const h = Buffer.alloc(4); h.writeUInt32LE(b.length); return Buffer.concat([h, b]); };
  const r = spawnSync(process.execPath, [require.resolve('../proxa-connector/host.js')], {
    input: Buffer.concat([frame('not json'), frame('null'), frame(JSON.stringify({ id: 3, op: 'nope' }))]), env: process.env, timeout: 10000 });
  const out = r.stdout, replies = [];
  for (let i = 0; i + 4 <= out.length;) { const n = out.readUInt32LE(i); replies.push(JSON.parse(out.subarray(i + 4, i + 4 + n))); i += 4 + n; }
  assert.equal(replies.length, 3, r.stderr?.toString());
  assert.deepEqual(replies.map(x => x.ok), [false, false, false]);
  assert.equal(replies[2].id, 3);
});

// ---- C18e (V5) ----
test('C18e V5 actions pinned by SHA, postject from the lockfile, signing in its own job', () => {
  for (const f of ['.github/workflows/connector.yml', '.github/workflows/pages.yml']) {
    const y = read(f);
    for (const u of y.match(/uses: \S+/g)) assert.match(u, /@[0-9a-f]{40}$/, `${f}: ${u}`);
    assert.match(y, /npm ci/, f);
  }
  const y = read('.github/workflows/connector.yml');
  assert.match(y, /\n  sign:\n/); assert.match(y, /needs: build/);
  const signJob = y.slice(y.indexOf('\n  sign:\n'));
  assert.doesNotMatch(signJob, /npm (ci|install|test)|npx/);
  assert.doesNotMatch(read('scripts/build-connector.mjs'), /npx/);
  assert.match(read('scripts/sign-connector.mjs'), /\.sha256/);
  assert.match(read('package-lock.json'), /"node_modules\/postject": \{[^}]*"integrity": "sha512-/);
});

// ---- C18q (V17) ----
test('C18q V17 the installers print the ids they allowed and pass the folder as an argument', () => {
  const sh = read('proxa-connector/install.sh'), ps = read('proxa-connector/install.ps1');
  assert.doesNotMatch(sh, /\$EXT_ID/); assert.doesNotMatch(ps, /\$extId/);
  assert.doesNotMatch(sh, /require\('\$HERE/);
  assert.match(sh, /"\$HERE"\)/);
  assert.match(sh, /installed for the Proxa extension/i); assert.match(ps, /installed for the Proxa extension/i);
});
