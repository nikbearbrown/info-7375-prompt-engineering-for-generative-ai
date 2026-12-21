// Browser modules that run in Node 22 too: Google token claims (auth.js) and the DOCX reader (upload.js).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deflateRawSync, crc32 } from 'node:zlib';
import { decodeJwt, claimsError } from '../proxa-web/js/auth.js';
import { docxText } from '../proxa-web/js/upload.js';

const CID = '123.apps.googleusercontent.com';
const jwt = p => ['e30', Buffer.from(JSON.stringify(p)).toString('base64url'), 'sig'].join('.');
const good = { aud: CID, iss: 'https://accounts.google.com', exp: Date.now() / 1000 + 600, sub: '42', email: 'a@example.com', email_verified: true, name: 'Zoë' };

test('a Google ID token is decoded, including non-ASCII names', () => {
  assert.equal(decodeJwt(jwt(good)).name, 'Zoë');
  assert.throws(() => decodeJwt('not-a-token'), /Not a Google sign-in token/);
});
test('token claims are checked: client id, issuer, expiry, account id, verified email', () => {
  assert.equal(claimsError(good, CID), '');
  assert.match(claimsError(good, ''), /not set up/);
  assert.match(claimsError({ ...good, aud: 'other' }, CID), /different app/);
  assert.match(claimsError({ ...good, iss: 'evil.com' }, CID), /not issued by Google/);
  assert.match(claimsError({ ...good, exp: Date.now() / 1000 - 1 }, CID), /expired/);
  assert.match(claimsError({ ...good, sub: '' }, CID), /no account id/);
  assert.match(claimsError({ ...good, email_verified: false }, CID), /not verified/);
});

// A minimal one-file zip (deflate), the way Word stores word/document.xml.
function zip(name, text) {
  const raw = Buffer.from(text), data = deflateRawSync(raw), n = Buffer.from(name);
  const local = Buffer.alloc(30); local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(8, 8); local.writeUInt32LE(crc32(raw), 14);
  local.writeUInt32LE(data.length, 18); local.writeUInt32LE(raw.length, 22); local.writeUInt16LE(n.length, 26);
  const central = Buffer.alloc(46); central.writeUInt32LE(0x02014b50, 0); central.writeUInt16LE(8, 10); central.writeUInt32LE(crc32(raw), 16);
  central.writeUInt32LE(data.length, 20); central.writeUInt32LE(raw.length, 24); central.writeUInt16LE(n.length, 28); central.writeUInt32LE(0, 42);
  const cdStart = 30 + n.length + data.length, end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(1, 8); end.writeUInt16LE(1, 10); end.writeUInt32LE(46 + n.length, 12); end.writeUInt32LE(cdStart, 16);
  const b = Buffer.concat([local, n, data, central, n, end]);
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
}
test('DOCX text is read with the browser\'s own DecompressionStream: paragraphs, tabs and entities', async () => {
  const xml = '<w:document><w:body><w:p><w:r><w:t>Alex Rivera</w:t></w:r></w:p><w:p><w:r><w:t>Python</w:t><w:tab/><w:t>R&amp;D &lt;team&gt;</w:t></w:r></w:p></w:body></w:document>';
  assert.equal(await docxText(zip('word/document.xml', xml)), 'Alex Rivera\nPython\tR&D <team>');
  await assert.rejects(docxText(zip('other.xml', xml)), /not a Word document/);
  await assert.rejects(docxText(new ArrayBuffer(10)), /damaged/);
});
