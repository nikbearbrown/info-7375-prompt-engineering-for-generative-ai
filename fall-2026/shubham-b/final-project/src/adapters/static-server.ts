/**
 * A tiny static file server for the sandbox working tree, bound to 127.0.0.1 on an ephemeral port.
 * The re-scanner uses it so that it serves the sandbox branch and never the live site.
 * No directory listings, no `.git`, no symlinks, no path outside the root.
 */

import { createServer, type Server } from 'node:http';
import { lstatSync, readFileSync, realpathSync } from 'node:fs';
import { extname, resolve, sep } from 'node:path';

const TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8', '.htm': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif',
  '.webp': 'image/webp', '.ico': 'image/x-icon', '.woff': 'font/woff', '.woff2': 'font/woff2', '.txt': 'text/plain',
};

export function resolveSitePath(root: string, pathname: string): string | null {
  let decoded: string;
  try {
    decoded = decodeURIComponent(pathname);
  } catch {
    return null;
  }
  if (decoded.includes('\0') || decoded.split('/').some((s) => s === '..' || s.toLowerCase() === '.git')) return null;
  const real = realpathSync(root);
  const candidates = decoded.endsWith('/') ? [decoded + 'index.html'] : extname(decoded) ? [decoded] : [decoded + '.html', decoded + '/index.html'];
  for (const c of candidates) {
    const full = resolve(real, '.' + c);
    if (!full.startsWith(real + sep)) continue;
    try {
      const st = lstatSync(full);
      if (!st.isFile() || st.isSymbolicLink()) continue;
      // lstat sees only the last component: a committed directory symlink (site/link -> /elsewhere) still leads out.
      // Serve the resolved path itself, so what was checked is what is read.
      const resolved = realpathSync(full);
      const inside = resolved.startsWith(real + sep) ? resolved.slice(real.length + 1).split(sep) : null;
      if (inside && !inside.some((s) => s.toLowerCase() === '.git')) return resolved;
    } catch {
      /* try the next candidate */
    }
  }
  return null;
}

export interface RunningServer {
  readonly origin: string;
  close(): Promise<void>;
}

export function serveDirectory(root: string): Promise<RunningServer> {
  return new Promise((resolveStart, reject) => {
    const server: Server = createServer((req, res) => {
      const url = new URL(req.url ?? '/', 'http://127.0.0.1');
      const file = req.method === 'GET' || req.method === 'HEAD' ? resolveSitePath(root, url.pathname) : null;
      if (!file) {
        res.writeHead(404, { 'content-type': 'text/plain' }).end('not found');
        return;
      }
      res.writeHead(200, { 'content-type': TYPES[extname(file).toLowerCase()] ?? 'application/octet-stream' });
      res.end(req.method === 'HEAD' ? undefined : readFileSync(file));
    });
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      if (typeof addr !== 'object' || addr === null) return reject(new Error('no address'));
      resolveStart({
        origin: `http://127.0.0.1:${addr.port}`,
        close: () => new Promise((r) => server.close(() => r())),
      });
    });
  });
}
