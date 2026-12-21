/**
 * The re-scanner serves the sandbox working tree with this resolver. It decodes the path, so it must refuse every
 * way of climbing out of the root or reaching `.git`, including the encoded separators that the allow-list prefix
 * check also refuses (automated review finding 2). Pure file-system logic, no browser.
 */
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { resolveSitePath, serveDirectory } from '../src/adapters/static-server';

function site(): string {
  const root = mkdtempSync(join(tmpdir(), 'a11yproof-static-'));
  mkdirSync(join(root, 'demo'), { recursive: true });
  mkdirSync(join(root, 'secret'), { recursive: true });
  mkdirSync(join(root, '.git'), { recursive: true });
  writeFileSync(join(root, 'demo', 'index.html'), '<p>demo</p>');
  writeFileSync(join(root, 'demo', 'a b.css'), 'a{}');
  writeFileSync(join(root, 'secret', 'data.json'), '{}');
  writeFileSync(join(root, '.git', 'config'), '[core]');
  writeFileSync(join(root, 'package.json'), '{}');
  return root;
}

describe('resolveSitePath', () => {
  const root = site();

  it.each(['/demo/index.html', '/demo/', '/demo/a%20b.css', '/secret/data.json'])('serves %s', (path) => {
    expect(resolveSitePath(root, path)).not.toBeNull();
  });

  it.each([
    '/demo/../secret/data.json',
    '/demo/..%2fsecret/data.json',
    '/demo/..%2Fsecret/data.json',
    '/%2e%2e/package.json',
    '/demo/%2e%2e%2fsecret/data.json',
    '/..%2fpackage.json',
    '/demo/..%5csecret/data.json',
    '/.git/config',
    '/%2egit/config',
    '/demo/..%2f.git/config',
    '/demo/a%00b',
    '/demo/%',
    '/demo/%zz',
  ])('refuses %s', (path) => {
    const found = resolveSitePath(root, path);
    // `..%5c` decodes to a backslash, which on this file system is an ordinary character: it must not resolve to a real file.
    expect(found === null || !found.includes('secret')).toBe(true);
    expect(found === null || !found.endsWith('package.json')).toBe(true);
    expect(found === null || !found.includes('.git')).toBe(true);
  });

  it('refuses a symlink that points outside the root', () => {
    const r = site();
    const outside = mkdtempSync(join(tmpdir(), 'a11yproof-outside-'));
    writeFileSync(join(outside, 'x.txt'), 'x');
    symlinkSync(join(outside, 'x.txt'), join(r, 'link.txt'));
    expect(resolveSitePath(r, '/link.txt')).toBeNull();
  });

  it('serves a normal file by its real path, inside the root', () => {
    const r = site();
    expect(resolveSitePath(r, '/demo/index.html')).toBe(join(realpathSync(r), 'demo', 'index.html'));
  });
});

/**
 * Audit finding A-1 (2026-12-20): lstat checked only the last path component, so a committed DIRECTORY symlink
 * (site/link -> a folder outside the clone) let the re-scan server read files outside the sandbox. The resolved
 * real path must now stay inside the root, and is what gets read.
 */
describe('resolveSitePath: directory symlinks cannot lead out of the root (A-1)', () => {
  function withOutside() {
    const r = site();
    mkdirSync(join(r, 'docs', 'guide', 'deep'), { recursive: true });
    writeFileSync(join(r, 'docs', 'guide', 'deep', 'page.html'), '<p>deep</p>');
    const outside = mkdtempSync(join(tmpdir(), 'a11yproof-outside-'));
    writeFileSync(join(outside, 'key.txt'), 'SECRET');
    writeFileSync(join(outside, 'id_ed25519.pub'), 'ssh-ed25519 AAAA');
    writeFileSync(join(outside, '.env.production'), 'API_KEY=x');
    writeFileSync(join(outside, 'index.html'), '<p>outside</p>');
    symlinkSync(outside, join(r, 'link'));
    symlinkSync(join(outside, '..'), join(r, 'demo', 'up'));
    return { r, outside };
  }

  it.each(['/link/key.txt', '/link/id_ed25519.pub', '/link/.env.production', '/link/index.html', '/link/', '/link', '/demo/up/' ])(
    'refuses %s, which resolves outside the root through a directory symlink',
    (path) => {
      const { r } = withOutside();
      expect(resolveSitePath(r, path)).toBeNull();
    },
  );

  it('still serves normal files and nested directories inside the root', () => {
    const { r } = withOutside();
    expect(resolveSitePath(r, '/docs/guide/deep/page.html')).toBe(join(realpathSync(r), 'docs', 'guide', 'deep', 'page.html'));
    expect(resolveSitePath(r, '/docs/guide/deep/page')).toBe(join(realpathSync(r), 'docs', 'guide', 'deep', 'page.html'));
    expect(resolveSitePath(r, '/demo/')).toBe(join(realpathSync(r), 'demo', 'index.html'));
  });

  it('a directory symlink that stays inside the root is followed, but never into .git', () => {
    const r = site();
    symlinkSync(join(r, 'demo'), join(r, 'alias'));
    symlinkSync(join(r, '.git'), join(r, 'g'));
    expect(resolveSitePath(r, '/alias/index.html')).toBe(join(realpathSync(r), 'demo', 'index.html'));
    expect(resolveSitePath(r, '/g/config')).toBeNull();
  });

  it('traversal through a symlink combined with dot segments or encoded separators is refused', () => {
    const { r } = withOutside();
    for (const p of ['/link/../link/key.txt', '/link/..%2fkey.txt', '/demo/up/..%2f..%2fetc/hosts', '/%2e%2e/link/key.txt']) {
      const found = resolveSitePath(r, p);
      expect(found === null || found.startsWith(realpathSync(r) + '/')).toBe(true);
    }
  });

  it('over HTTP: the outside files are 404 and the inside page is 200 with its own bytes', async () => {
    const { r } = withOutside();
    const server = await serveDirectory(r);
    try {
      const get = async (p: string) => {
        const res = await fetch(server.origin + p);
        return { status: res.status, text: await res.text() };
      };
      for (const p of ['/link/key.txt', '/link/id_ed25519.pub', '/link/.env.production', '/demo/up/']) {
        const res = await get(p);
        expect(res.status).toBe(404);
        expect(res.text).not.toContain('SECRET');
      }
      expect(await get('/demo/index.html')).toEqual({ status: 200, text: readFileSync(join(r, 'demo', 'index.html'), 'utf8') });
    } finally {
      await server.close();
    }
  });
});
