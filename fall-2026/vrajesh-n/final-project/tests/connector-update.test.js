// C17 (docs/CONTRACT.md): the connector updates itself. Written before the code.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, utimesSync, writeFileSync } from 'node:fs';
import { createHash, createPublicKey, generateKeyPairSync, sign } from 'node:crypto';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

// The connector logs to ~/.proxa-connector.log; this test process gets its own home so it never writes to the real one.
process.env.USERPROFILE = process.env.HOME = mkdtempSync(join(tmpdir(), 'proxa-home-'));
const host = createRequire(import.meta.url)('../proxa-connector/host.js');
const ROOT = fileURLToPath(new URL('..', import.meta.url));

// A test release key; the real private half is only in the repository secret.
const P384 = { namedCurve: 'secp384r1' };
const { publicKey, privateKey } = generateKeyPairSync('ec', P384);
const KEY = publicKey.export({ type: 'spki', format: 'der' }).toString('base64');
const other = generateKeyPairSync('ec', P384);
const sha = buf => createHash('sha256').update(buf).digest('hex');
const signed = (version, bytes, key = privateKey) => {
  const sha256 = sha(bytes);
  return { version, sha256, sig: sign('sha384', Buffer.from(host.releaseMessage(version, sha256)), key).toString('base64') };
};
const BASE = 'https://example.test/releases';
const NOW = Date.parse('2026-12-21T12:00:00Z');

function fakeFetch(files) {
  const calls = [];
  const fn = async url => {
    calls.push(url);
    if (!(url in files)) return { ok: false, status: 404, headers: new Map(), arrayBuffer: async () => new ArrayBuffer(0) };
    const v = files[url];
    if (v instanceof Error) throw v;
    const buf = Buffer.isBuffer(v) ? v : Buffer.from(JSON.stringify(v));
    return { ok: true, status: 200, headers: new Map([['content-length', String(buf.length)]]), arrayBuffer: async () => buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length) };
  };
  fn.calls = calls;
  return fn;
}
function installDir() {
  const dir = mkdtempSync(join(tmpdir(), 'proxa-upd-'));
  writeFileSync(join(dir, 'proxa-connector.exe'), 'old program');
  return dir;
}
const exeOf = dir => readFileSync(join(dir, 'proxa-connector.exe'), 'utf8');

test('C17a only the installed Windows program updates, from Chrome as the host or with --update', () => {
  assert.equal(host.modeOf(['--update'], true), 'update');
  assert.equal(host.modeOf(['--update'], false), 'host', 'a script copy never updates itself');
  assert.equal(host.installedDir('C:\\Users\\someone\\AppData\\Local\\Proxa\\Connector\\proxa-connector.exe'), 'C:\\Users\\someone\\AppData\\Local\\Proxa\\Connector');
  assert.equal(host.installedDir('C:\\Users\\someone\\AppData\\Local\\proxa\\connector\\PROXA-CONNECTOR.EXE'), 'C:\\Users\\someone\\AppData\\Local\\proxa\\connector');
  assert.equal(host.installedDir('C:\\Users\\someone\\Downloads\\ProxaConnector.exe'), '', 'the downloaded file is not the installed copy');
  assert.equal(host.installedDir('C:\\Program Files\\nodejs\\node.exe'), '', 'nor node running host.js');
});

test('C17a it checks at most once every 6 hours, recorded beside the program', () => {
  const dir = installDir();
  try {
    assert.equal(host.updateDue(dir, NOW), true, 'never checked');
    host.markChecked(dir, NOW - 3600e3, 'current');
    assert.equal(host.updateDue(dir, NOW), false, 'an hour ago');
    host.markChecked(dir, NOW - 7 * 3600e3, 'current');
    assert.equal(host.updateDue(dir, NOW), true, 'seven hours ago');
    host.markChecked(dir, NOW + 3600e3, 'current');
    assert.equal(host.updateDue(dir, NOW), true, 'a time in the future (clock changed) does not stop checks');
    writeFileSync(join(dir, 'update.json'), 'junk');
    assert.equal(host.updateDue(dir, NOW), true, 'an unreadable record');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17a the host starts a hidden --update copy of itself when due, and never otherwise', () => {
  const dir = installDir();
  const exe = join(dir, 'proxa-connector.exe');
  try {
    const spawned = [];
    const spawnImpl = (cmd, args, opts) => { spawned.push({ cmd, args, opts }); return { unref() {}, on() {} }; };
    assert.equal(host.maybeStartUpdate({ execPath: 'C:\\Users\\x\\Downloads\\ProxaConnector.exe', now: NOW, spawnImpl, dirOf: () => '' }), false);
    assert.equal(host.maybeStartUpdate({ execPath: exe, now: NOW, spawnImpl, dirOf: () => dir }), true);
    assert.deepEqual(spawned.map(s => [s.cmd, s.args]), [[exe, ['--update']]]);
    assert.equal(spawned[0].opts.detached, true);
    assert.equal(spawned[0].opts.windowsHide, true);
    assert.equal(spawned[0].opts.stdio, 'ignore');
    assert.equal(host.maybeStartUpdate({ execPath: exe, now: NOW + 60e3, spawnImpl, dirOf: () => dir }), false, 'the start is recorded, so a second host a minute later does not start another');
    assert.equal(spawned.length, 1);
    const throwing = () => { throw new Error('spawn failed'); };
    host.markChecked(dir, 0, 'current');
    assert.equal(host.maybeStartUpdate({ execPath: exe, now: NOW, spawnImpl: throwing, dirOf: () => dir }), false, 'a failed start never breaks the host');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17a on start the host removes the copy a previous update moved aside', () => {
  const dir = installDir();
  try {
    writeFileSync(join(dir, 'proxa-connector.exe.old'), 'older');
    host.cleanupOld(dir);
    assert.equal(existsSync(join(dir, 'proxa-connector.exe.old')), false);
    assert.equal(exeOf(dir), 'old program');
    host.cleanupOld(dir);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17b versions compare by number, and only a newer one counts', () => {
  for (const [a, b, n] of [['0.8.1', '0.8.0', true], ['0.10.0', '0.9.9', true], ['1.0.0', '0.99.0', true], ['0.8.0', '0.8.0', false],
    ['0.7.9', '0.8.0', false], ['0.8', '0.8.0', false], ['0.8.0.1', '0.8.0', true], ['', '0.8.0', false], ['junk', '0.8.0', false], ['1.0.0-beta', '0.8.0', false]]) {
    assert.equal(host.newer(a, b), n, `${a} vs ${b}`);
  }
});

test('C17b a release counts only with a valid signature by the Proxa key over its version and SHA-256', () => {
  const bytes = Buffer.from('new program');
  const rel = signed('0.9.0', bytes);
  assert.equal(host.releaseMessage('0.9.0', rel.sha256), `proxa-connector\n0.9.0\n${rel.sha256}`);
  assert.deepEqual(host.checkRelease(rel, { current: '0.8.0', key: KEY }), { version: '0.9.0', sha256: rel.sha256 });
  assert.equal(host.checkRelease(rel, { current: '0.9.0', key: KEY }), null, 'the same version: nothing to do');
  assert.equal(host.checkRelease(signed('0.7.0', bytes), { current: '0.8.0', key: KEY }), null, 'never a downgrade');
  assert.throws(() => host.checkRelease(signed('0.9.0', bytes, other.privateKey), { current: '0.8.0', key: KEY }), /signature/i, 'another key');
  assert.throws(() => host.checkRelease({ ...rel, version: '0.9.1' }, { current: '0.8.0', key: KEY }), /signature/i, 'a version the signature does not cover');
  assert.throws(() => host.checkRelease({ ...rel, sha256: sha(Buffer.from('evil')) }, { current: '0.8.0', key: KEY }), /signature/i, 'a hash the signature does not cover');
  assert.throws(() => host.checkRelease({ ...rel, sig: '' }, { current: '0.8.0', key: KEY }), /signature/i);
  assert.throws(() => host.checkRelease({ ...rel, sha256: 'ZZ' }, { current: '0.8.0', key: KEY }), /release/i);
  assert.throws(() => host.checkRelease({ version: '9.9.9' }, { current: '0.8.0', key: KEY }), /release/i);
  assert.throws(() => host.checkRelease(null, { current: '0.8.0', key: KEY }), /release/i);
  const weak = generateKeyPairSync('ec', { namedCurve: 'prime256v1' });
  const wk = weak.publicKey.export({ type: 'spki', format: 'der' }).toString('base64');
  assert.throws(() => host.checkRelease(signed('0.9.0', bytes, weak.privateKey), { current: '0.8.0', key: wk }), /signature/i, 'only a P-384 key counts');
});

test('C17b an update downloads the signed program from its own release, checks it, and swaps it in', async () => {
  const dir = installDir();
  try {
    const bytes = Buffer.from('new program 0.9.0');
    const fetch = fakeFetch({ [`${BASE}/latest/download/latest.json`]: signed('0.9.0', bytes), [`${BASE}/download/connector-v0.9.0/ProxaConnector.exe`]: bytes });
    const r = await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: NOW, trial: () => true });
    assert.equal(r.result, 'updated');
    assert.equal(r.version, '0.9.0');
    assert.deepEqual(fetch.calls, [`${BASE}/latest/download/latest.json`, `${BASE}/download/connector-v0.9.0/ProxaConnector.exe`]);
    assert.equal(exeOf(dir), 'new program 0.9.0', 'the next start runs the new program');
    assert.equal(readFileSync(join(dir, 'proxa-connector.exe.old'), 'utf8'), 'old program', 'the running one is moved aside, not deleted');
    assert.equal(existsSync(join(dir, 'proxa-connector.exe.new')), false);
    assert.equal(existsSync(join(dir, 'update.lock')), false, 'the lock is released');
    assert.equal(host.updateDue(dir, NOW + 60e3), false, 'the check is recorded');
    assert.equal(JSON.parse(readFileSync(join(dir, 'update.json'), 'utf8')).result, 'updated 0.9.0');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17b a program whose SHA-256 does not match the signed one is never installed', async () => {
  const dir = installDir();
  try {
    const fetch = fakeFetch({ [`${BASE}/latest/download/latest.json`]: signed('0.9.0', Buffer.from('the signed program')), [`${BASE}/download/connector-v0.9.0/ProxaConnector.exe`]: Buffer.from('a swapped program') });
    const r = await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: NOW, trial: () => true });
    assert.equal(r.result, 'refused');
    assert.match(r.reason, /SHA-256/);
    assert.equal(exeOf(dir), 'old program');
    for (const f of ['proxa-connector.exe.new', 'proxa-connector.exe.old', 'update.lock']) assert.equal(existsSync(join(dir, f)), false, f);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17b a wrong signature is refused before anything is downloaded', async () => {
  const dir = installDir();
  try {
    const bytes = Buffer.from('new program');
    const fetch = fakeFetch({ [`${BASE}/latest/download/latest.json`]: signed('0.9.0', bytes, other.privateKey), [`${BASE}/download/connector-v0.9.0/ProxaConnector.exe`]: bytes });
    const r = await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: NOW, trial: () => true });
    assert.equal(r.result, 'refused');
    assert.equal(fetch.calls.length, 1);
    assert.equal(exeOf(dir), 'old program');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17b already current, no release file, or no network: nothing changes and the check is recorded', async () => {
  for (const [name, files, result] of [
    ['current', { [`${BASE}/latest/download/latest.json`]: signed('0.8.0', Buffer.from('x')) }, 'current'],
    ['no latest.json', {}, 'failed'],
    ['offline', { [`${BASE}/latest/download/latest.json`]: new Error('getaddrinfo ENOTFOUND') }, 'failed'],
    ['not JSON', { [`${BASE}/latest/download/latest.json`]: Buffer.from('<html>') }, 'failed'],
  ]) {
    const dir = installDir();
    try {
      const fetch = fakeFetch(files);
      const r = await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: NOW, trial: () => true });
      assert.equal(r.result, result, name);
      assert.equal(fetch.calls.length, 1, name);
      assert.equal(exeOf(dir), 'old program', name);
      assert.equal(host.updateDue(dir, NOW + 60e3), false, `${name}: recorded, so it does not retry at once`);
      assert.equal(existsSync(join(dir, 'update.lock')), false, name);
    } finally { rmSync(dir, { recursive: true, force: true }); }
  }
});

test('C17b a failed swap puts the old program back', async () => {
  const dir = installDir();
  try {
    const bytes = Buffer.from('new program');
    const fetch = fakeFetch({ [`${BASE}/latest/download/latest.json`]: signed('0.9.0', bytes), [`${BASE}/download/connector-v0.9.0/ProxaConnector.exe`]: bytes });
    let n = 0;
    const rename = (a, b) => { if (++n === 2) throw new Error('EPERM'); return host._fs.renameSync(a, b); };
    const r = await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: NOW, rename, trial: () => true });
    assert.equal(r.result, 'failed');
    assert.equal(exeOf(dir), 'old program');
    assert.equal(existsSync(join(dir, 'proxa-connector.exe.new')), false);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17b one update at a time: a fresh lock stops a second one, a lock older than 10 minutes does not', async () => {
  const dir = installDir();
  try {
    const bytes = Buffer.from('new program');
    const files = { [`${BASE}/latest/download/latest.json`]: signed('0.9.0', bytes), [`${BASE}/download/connector-v0.9.0/ProxaConnector.exe`]: bytes };
    writeFileSync(join(dir, 'update.lock'), '');
    let fetch = fakeFetch(files);
    assert.equal((await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: Date.now(), trial: () => true })).result, 'busy');
    assert.equal(fetch.calls.length, 0);
    const old = new Date(Date.now() - 11 * 60e3);
    utimesSync(join(dir, 'update.lock'), old, old);
    fetch = fakeFetch(files);
    assert.equal((await host.runUpdate({ dir, current: '0.8.0', key: KEY, base: BASE, fetch, now: Date.now(), trial: () => true })).result, 'updated');
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17b the real program uses the GitHub releases of this repository and a real P-384 key', () => {
  assert.equal(host.RELEASES, 'https://github.com/Vrajesh-works/agent-proxa/releases');
  const k = createPublicKey({ key: Buffer.from(host.UPDATE_KEY, 'base64'), format: 'der', type: 'spki' });
  assert.equal(k.asymmetricKeyType, 'ec');
  assert.equal(k.asymmetricKeyDetails.namedCurve, 'secp384r1');
});

test('C17c the release workflow signs the program and attaches latest.json; the signer refuses a key that does not match', () => {
  const wf = readFileSync(join(ROOT, '.github/workflows/connector.yml'), 'utf8');
  assert.match(wf, /CONNECTOR_SIGNING_KEY: \$\{\{ secrets\.CONNECTOR_SIGNING_KEY \}\}/);
  assert.match(wf, /node scripts\/sign-connector\.mjs/);
  assert.match(wf, /dist\/latest\.json/);
  const dir = mkdtempSync(join(tmpdir(), 'proxa-sign-'));
  try {
    const exe = join(dir, 'ProxaConnector.exe');
    writeFileSync(exe, 'program');
    writeFileSync(`${exe}.sha256`, `${createHash('sha256').update('program').digest('hex')}  ProxaConnector.exe\n`);   // as the build writes it (C18e)
    const env = { ...process.env, CONNECTOR_SIGNING_KEY: privateKey.export({ type: 'pkcs8', format: 'pem' }), GITHUB_REF_NAME: `connector-v${host.VERSION}` };
    const r = spawnSync(process.execPath, [join(ROOT, 'scripts/sign-connector.mjs'), exe, join(dir, 'latest.json')], { env, encoding: 'utf8' });
    assert.notEqual(r.status, 0, 'a test key is not the Proxa release key');
    assert.match(r.stderr, /does not match/);
    assert.equal(existsSync(join(dir, 'latest.json')), false);
    const r2 = spawnSync(process.execPath, [join(ROOT, 'scripts/sign-connector.mjs'), exe, join(dir, 'latest.json')], { env: { ...env, GITHUB_REF_NAME: 'connector-v0.0.1' }, encoding: 'utf8' });
    assert.notEqual(r2.status, 0);
    assert.match(r2.stderr, /tag/);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('C17d the installer says it keeps itself up to date; the privacy page says it checks GitHub', () => {
  const src = readFileSync(join(ROOT, 'proxa-connector/host.js'), 'utf8');
  assert.match(src, /keeps itself up to date/);
  assert.match(readFileSync(join(ROOT, 'proxa-web/privacy.html'), 'utf8'), /checks GitHub for a newer version/);
});

test('C17e the host keeps its manifest\'s allowed ids in step with its own list, so a new id arrives with an update', () => {
  const local = mkdtempSync(join(tmpdir(), 'proxa-local-'));
  try {
    const plan = host.setupPlan({ localAppData: local });
    const dir = join(local, 'Proxa', 'Connector');
    host._fs.mkdirSync(dir, { recursive: true });
    const old = { ...plan.manifest, allowed_origins: ['chrome-extension://hnlbigccpgofefkmdloohacoeoadjnck/'] };
    writeFileSync(join(dir, 'com.proxa.connector.json'), JSON.stringify(old, null, 2));
    assert.equal(host.syncManifest(dir), true, 'an older list is rewritten');
    const now = JSON.parse(readFileSync(join(dir, 'com.proxa.connector.json'), 'utf8'));
    assert.deepEqual(now.allowed_origins, host.EXTENSION_IDS.map(id => `chrome-extension://${id}/`));
    assert.equal(now.path, old.path, 'and still runs the program it ran before');
    assert.equal(host.syncManifest(dir), false, 'the same list is left alone');
    assert.equal(host.syncManifest(join(local, 'nowhere')), false, 'no folder: nothing to do, and no error');
  } finally { rmSync(local, { recursive: true, force: true }); }
});
