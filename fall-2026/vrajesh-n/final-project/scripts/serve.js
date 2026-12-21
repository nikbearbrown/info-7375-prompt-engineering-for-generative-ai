// Serves proxa-web at http://localhost:8080 (npm run serve). Static files only; nothing else runs on the server.
// Port 8080 matters: the extension and the Google client ID allow only this local origin.
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = normalize(fileURLToPath(new URL('../proxa-web/', import.meta.url)));
const PORT = Number(process.env.PORT) || 8080;
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json', '.txt': 'text/plain', '.pdf': 'application/pdf', '.woff2': 'font/woff2', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json', '.jpg': 'image/jpeg', '.webp': 'image/webp' };

createServer(async (req, res) => {
  try {
    let p = normalize(join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
    if (!(p + sep).startsWith(ROOT.endsWith(sep) ? ROOT : ROOT + sep)) throw Object.assign(new Error('outside root'), { status: 403 });
    if ((await stat(p).catch(() => null))?.isDirectory()) p = join(p, 'index.html');
    const body = await readFile(p);
    const type = TYPES[extname(p)] || 'application/octet-stream';
    res.writeHead(200, { 'content-type': /^(text\/|application\/(json|manifest)|image\/svg)/.test(type) ? type + '; charset=utf-8' : type, 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' });
    res.end(body);
  } catch (e) {
    res.writeHead(e.status === 403 ? 403 : 404, { 'content-type': 'text/plain' }); res.end(e.status === 403 ? 'Forbidden' : 'Not found');
  }
}).on('error', e => {
  console.error(e.code === 'EADDRINUSE' ? `Port ${PORT} is already in use. Stop the program using it (Proxa needs this port: the extension and Google sign-in allow only http://localhost:8080), then run npm run serve again.` : e.message);
  process.exit(1);
}).listen(PORT, '127.0.0.1', () => console.log(`Proxa: http://localhost:${PORT}/`));
