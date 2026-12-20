/** Content-addressed storage for screenshots and diff images. A ref is a path under the root plus a sha256. */

import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve, sep } from 'node:path';
import type { ArtifactRef } from '../types';

export class ArtifactStore {
  private readonly root: string;
  constructor(root: string) {
    this.root = resolve(root);
    mkdirSync(this.root, { recursive: true });
  }

  put(name: string, bytes: Buffer): ArtifactRef {
    const sha256 = createHash('sha256').update(bytes).digest('hex');
    const safe = name.replace(/[^A-Za-z0-9._-]/g, '_');
    const path = `${safe}`;
    writeFileSync(join(this.root, path), bytes);
    return { path, sha256 };
  }

  /** Reads a stored artifact and refuses it if the bytes no longer match the hash in the ref. */
  read(ref: ArtifactRef): Buffer {
    const full = resolve(this.root, ref.path);
    if (!full.startsWith(this.root + sep)) throw new Error('artifact path escapes the store');
    const bytes = readFileSync(full);
    if (createHash('sha256').update(bytes).digest('hex') !== ref.sha256) throw new Error('artifact hash mismatch');
    return bytes;
  }
}
