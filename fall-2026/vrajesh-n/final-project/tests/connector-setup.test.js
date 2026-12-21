// C15 (docs/CONTRACT.md): the one-click connector and the Web Store package. Written before the code.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, mkdtempSync, rmSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { inflateRawSync } from 'node:zlib';

const host = createRequire(import.meta.url)('../proxa-connector/host.js');
const devId = JSON.parse(readFileSync(new URL('../proxa-connector/extension-id.json', import.meta.url), 'utf8')).id;

test('C15a the connector knows the Proxa extension ids, and only those', () => {
  assert.ok(host.EXTENSION_IDS.includes(devId), 'the unpacked id from extension-id.json');
  for (const id of host.EXTENSION_IDS) assert.match(id, /^[a-p]{32}$/);
  const ids = JSON.parse(readFileSync(new URL('../proxa-connector/extension-id.json', import.meta.url), 'utf8'));
  assert.equal(ids.store, 'dkpfkjfckbebjflkdfmoidmlgdgbhpeg', 'C17e the Chrome Web Store item id');
  assert.deepEqual(host.EXTENSION_IDS, [devId, ids.store], 'C17e the unpacked extension and the store one');
  for (const f of ['install.ps1', 'install.sh']) {
    assert.match(readFileSync(new URL(`../proxa-connector/${f}`, import.meta.url), 'utf8'), /store/, `C17e ${f} allows the store id too`);
  }
});

test('C15a started by Chrome it is the host; opened by the user it installs; --uninstall removes', () => {
  assert.equal(host.modeOf(['chrome-extension://abc/'], true), 'host');
  assert.equal(host.modeOf(['chrome-extension://abc/', '--parent-window=0'], true), 'host');
  assert.equal(host.modeOf([], true), 'install');
  assert.equal(host.modeOf(['--uninstall'], true), 'uninstall');
  assert.equal(host.modeOf(['--install'], true), 'install');
  assert.equal(host.modeOf(['--version'], true), 'help', 'an unknown argument must never install');
  assert.equal(host.modeOf(['--unistall'], true), 'help', 'nor a typo');
  assert.equal(host.modeOf([], false), 'host', 'as a script (install.ps1, install.sh) it is always the host');
  assert.equal(host.modeOf(['--uninstall'], false), 'host');
});

test('C15a the install plan: one folder under LocalAppData, a manifest that allows only Proxa, four browsers, current user', () => {
  const p = host.setupPlan({ localAppData: 'C:\\Users\\someone\\AppData\\Local' });
  assert.equal(p.dir, 'C:\\Users\\someone\\AppData\\Local\\Proxa\\Connector');
  assert.equal(p.exe, `${p.dir}\\proxa-connector.exe`);
  assert.equal(p.manifestPath, `${p.dir}\\com.proxa.connector.json`);
  assert.deepEqual(Object.keys(p.manifest), ['name', 'description', 'path', 'type', 'allowed_origins']);
  assert.equal(p.manifest.name, 'com.proxa.connector');
  assert.equal(p.manifest.path, p.exe);
  assert.equal(p.manifest.type, 'stdio');
  assert.deepEqual(p.manifest.allowed_origins, host.EXTENSION_IDS.map(id => `chrome-extension://${id}/`));
  assert.deepEqual(p.keys, ['Google\\Chrome', 'Microsoft\\Edge', 'BraveSoftware\\Brave-Browser', 'Chromium'].map(b => `HKCU\\Software\\${b}\\NativeMessagingHosts\\com.proxa.connector`));
});

test('C15c the app and the extension point to the same download', async () => {
  const { CONNECTOR_DOWNLOAD } = await import('../proxa-web/js/config.js');
  assert.equal(CONNECTOR_DOWNLOAD, 'https://github.com/Vrajesh-works/agent-proxa/releases/latest/download/ProxaConnector.exe');
  const app = readFileSync(new URL('../proxa-web/js/app.js', import.meta.url), 'utf8');
  assert.ok(/CONNECTOR_DOWNLOAD/.test(app) && /More info/.test(app) && /Run anyway/.test(app), 'Models links the download and says how past SmartScreen');
  for (const f of ['background.js', 'sidepanel.js']) {
    const src = readFileSync(new URL(`../proxa-extension/${f}`, import.meta.url), 'utf8');
    assert.ok(src.includes('releases/latest/download/ProxaConnector.exe'), `${f} links the download`);
    assert.ok(!/install\.ps1/.test(src), `${f} no longer sends people to a PowerShell script`);
  }
});

test('C15d a store install trusts only proxafor.me; the unpacked one also the local run', async () => {
  const stub = new Proxy(function () {}, { get: (t, k) => (k === 'then' ? undefined : stub), apply: () => stub });
  globalThis.chrome ??= stub;
  const { appOrigins } = await import('../proxa-extension/background.js');
  assert.deepEqual(appOrigins(['https://proxafor.me/*']).map(([o]) => o), ['https://proxafor.me']);
  assert.deepEqual(appOrigins(['http://localhost:8080/*', 'https://proxafor.me/*']).map(([o]) => o), ['http://localhost:8080', 'https://proxafor.me']);
  assert.deepEqual(appOrigins(['https://proxafor.me.evil.com/*']), []);
});

test('C15d the Web Store package is the extension without the development key or the local app page', async () => {
  const { storeManifest, packageExtension } = await import('../scripts/package-extension.mjs');
  const m = JSON.parse(readFileSync(new URL('../proxa-extension/manifest.json', import.meta.url), 'utf8'));
  const s = storeManifest(m);
  assert.ok(!('key' in s));
  assert.deepEqual(s.content_scripts.flatMap(c => c.matches), ['https://proxafor.me/app/*']);
  const { key, content_scripts, ...rest } = m;
  const { content_scripts: _, ...sRest } = s;
  assert.deepEqual(sRest, rest, 'nothing else changes');
  const out = mkdtempSync(join(tmpdir(), 'proxa-pkg-'));
  try {
    const { zip, files } = packageExtension(out);
    const buf = readFileSync(zip);
    assert.equal(buf.readUInt32LE(0), 0x04034b50, 'a zip file');
    assert.ok(files.includes('manifest.json') && files.includes('background.js') && files.includes('sidepanel.html'));
    assert.ok(files.every(f => !f.includes('\\')), 'zip paths use forward slashes');
    // The packed manifest is the store manifest.
    let off = 0, packed = null;
    while (buf.readUInt32LE(off) === 0x04034b50) {
      const method = buf.readUInt16LE(off + 8), size = buf.readUInt32LE(off + 18), nameLen = buf.readUInt16LE(off + 26), extra = buf.readUInt16LE(off + 28);
      const name = buf.subarray(off + 30, off + 30 + nameLen).toString('utf8');
      const data = buf.subarray(off + 30 + nameLen + extra, off + 30 + nameLen + extra + size);
      if (name === 'manifest.json') packed = JSON.parse((method === 8 ? inflateRawSync(data) : data).toString('utf8'));
      off += 30 + nameLen + extra + size;
    }
    assert.deepEqual(packed, s);
  } finally { rmSync(out, { recursive: true, force: true }); }
});

test('C15c a connector older than the one this Proxa needs is out of date, with the download button', async () => {
  const { CONNECTOR_MIN, olderThan } = await import('../proxa-web/js/core/models.js');
  const { createRequire } = await import('node:module');
  const hostVersion = createRequire(import.meta.url)('../proxa-connector/host.js');
  assert.equal(CONNECTOR_MIN, '0.8.0', 'connector 0.8.0 is the first that updates itself (C17d), after the sign-in of C16');
  for (const [v, old] of [['0.4.0', true], ['0.6.1', true], ['0.7.0', true], ['0.7.1', true], ['0.8.0', false], ['0.8.10', false], ['0.10.0', false], ['1.0.0', false], ['', true], ['junk', true]]) {
    assert.equal(olderThan(v, CONNECTOR_MIN), old, v);
  }
  assert.ok(hostVersion, 'host.js loads');
  const src = readFileSync(new URL('../proxa-connector/host.js', import.meta.url), 'utf8');
  assert.ok(!olderThan(src.match(/const VERSION = '([\d.]+)'/)[1], CONNECTOR_MIN), 'the connector in this repo is new enough');
  const bg = readFileSync(new URL('../proxa-extension/background.js', import.meta.url), 'utf8');
  assert.match(bg, /olderThan\(connector, CONNECTOR_MIN\)/, 'the extension applies it to the connector it finds');
});
