// C15d (docs/CONTRACT.md): the Chrome Web Store upload. Zips proxa-extension/ without the development "key" (the store
// assigns the item its own id) and without the localhost:8080 app page (a store install trusts only proxafor.me);
// nothing else changes. Node only, no dependencies.
// Run: node scripts/package-extension.mjs  ->  dist/proxa-extension-<version>.zip
import { readFileSync, readdirSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { crc32, deflateRawSync } from 'node:zlib';

const SRC = fileURLToPath(new URL('../proxa-extension/', import.meta.url));

export function storeManifest(m) {
  const { key, ...rest } = m;
  return { ...rest, content_scripts: rest.content_scripts.map(c => ({ ...c, matches: c.matches.filter(u => !u.startsWith('http://localhost')) })) };
}

const walk = dir => readdirSync(dir, { withFileTypes: true }).flatMap(e => (e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)])).sort();

// A plain zip: one local header and one central directory entry per file, deflated, fixed 1980-01-01 dates so the
// same source always gives the same bytes.
function zip(entries) {
  const locals = [], centrals = [];
  let offset = 0;
  for (const { name, data } of entries) {
    const n = Buffer.from(name, 'utf8'), body = deflateRawSync(data, { level: 9 }), crc = crc32(data);
    const h = Buffer.alloc(30);
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(20, 4); h.writeUInt16LE(0x0800, 6); h.writeUInt16LE(8, 8);
    h.writeUInt16LE(0, 10); h.writeUInt16LE(0x21, 12); h.writeUInt32LE(crc, 14); h.writeUInt32LE(body.length, 18);
    h.writeUInt32LE(data.length, 22); h.writeUInt16LE(n.length, 26); h.writeUInt16LE(0, 28);
    const c = Buffer.alloc(46);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(20, 4); c.writeUInt16LE(20, 6); c.writeUInt16LE(0x0800, 8); c.writeUInt16LE(8, 10);
    c.writeUInt16LE(0, 12); c.writeUInt16LE(0x21, 14); c.writeUInt32LE(crc, 16); c.writeUInt32LE(body.length, 20); c.writeUInt32LE(data.length, 24);
    c.writeUInt16LE(n.length, 28); c.writeUInt32LE(offset, 42);
    locals.push(h, n, body); centrals.push(c, n);
    offset += 30 + n.length + body.length;
  }
  const cd = Buffer.concat(centrals), end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(entries.length, 8); end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(cd.length, 12); end.writeUInt32LE(offset, 16);
  return Buffer.concat([...locals, cd, end]);
}

export function packageExtension(outDir = fileURLToPath(new URL('../dist/', import.meta.url))) {
  const manifest = JSON.parse(readFileSync(join(SRC, 'manifest.json'), 'utf8'));
  const entries = walk(SRC).map(f => {
    const name = relative(SRC, f).split(sep).join('/');
    return { name, data: name === 'manifest.json' ? Buffer.from(`${JSON.stringify(storeManifest(manifest), null, 2)}\n`) : readFileSync(f) };
  });
  mkdirSync(outDir, { recursive: true });
  const out = join(outDir, `proxa-extension-${manifest.version}.zip`);
  writeFileSync(out, zip(entries));
  return { zip: out, files: entries.map(e => e.name), version: manifest.version };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const { zip: out, files, version } = packageExtension();
  console.log(`Proxa extension ${version}: ${files.length} files -> ${out}`);
}
