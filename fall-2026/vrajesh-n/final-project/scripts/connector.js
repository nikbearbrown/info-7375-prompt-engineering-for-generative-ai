// Talks to the real Proxa connector (proxa-connector/host.js: the user's own Claude Code, tools off) the way Chrome
// does: one native-messaging round trip, 4-byte little-endian length + JSON. Used by the eval and the controlled failure.
import path from 'node:path';
import { spawn } from 'node:child_process';

const HOST = path.resolve(import.meta.dirname, '../proxa-connector/host.js');

export function ask(req, model = 'sonnet') {
  return new Promise((resolve, reject) => {
    const p = spawn(process.execPath, [HOST], { stdio: ['pipe', 'pipe', 'inherit'] });
    let buf = Buffer.alloc(0);
    p.stdout.on('data', d => {
      buf = Buffer.concat([buf, d]);
      if (buf.length < 4 || buf.length < 4 + buf.readUInt32LE(0)) return;
      const m = JSON.parse(buf.subarray(4, 4 + buf.readUInt32LE(0)).toString('utf8'));
      p.stdin.end();
      m.ok ? resolve(m.data) : reject(new Error(m.error));
    });
    p.on('error', reject);
    p.on('close', code => reject(new Error(`connector exited (${code}) without a reply`)));   // ignored once settled
    const b = Buffer.from(JSON.stringify({ id: 1, op: 'ask', payload: { system: req.system, user: req.user, model } }), 'utf8');
    const h = Buffer.alloc(4); h.writeUInt32LE(b.length, 0);
    p.stdin.write(Buffer.concat([h, b]));
  });
}
