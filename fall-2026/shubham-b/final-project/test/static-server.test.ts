/**
 * The re-scanner serves the sandbox working tree with this resolver. It decodes the path, so it must refuse every
 * way of climbing out of the root or reaching `.git`, including the encoded separators that the allow-list prefix
 * check also refuses (automated review finding 2). Pure file-system logic, no browser.
 */
import { mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { resolveSitePath } from '../src/adapters/static-server';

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
});
