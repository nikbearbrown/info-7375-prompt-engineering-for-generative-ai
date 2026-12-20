/**
 * Binds the gate's pure HTTP handler to a socket on 127.0.0.1 (loopback only, never 0.0.0.0).
 * Request bodies are capped. Nothing is logged about request content.
 */

import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { createServer, type Server } from 'node:http';
import { resolve, sep } from 'node:path';
import { createGateHandler, type EvidenceSource } from '../gate/http';
import type { GateService } from '../gate/service';
import type { ArtifactRef } from '../types';

/** Reads artifacts from the agent's artifact directory and checks each one against its SHA-256. */
export class DirEvidenceSource implements EvidenceSource {
  private readonly root: string;
  constructor(root: string) {
    this.root = resolve(root);
  }
  read(ref: ArtifactRef): Buffer {
    const full = resolve(this.root, ref.path);
    if (!full.startsWith(this.root + sep)) throw new Error('artifact path escapes the store');
    const bytes = readFileSync(full);
    if (createHash('sha256').update(bytes).digest('hex') !== ref.sha256) throw new Error('artifact hash mismatch');
    return bytes;
  }
  verify(ref: ArtifactRef): boolean {
    try {
      this.read(ref);
      return true;
    } catch {
      return false;
    }
  }
}

const MAX_BODY_BYTES = 4 * 1024 * 1024;

export interface RunningGate {
  readonly port: number;
  readonly server: Server;
  close(): Promise<void>;
}

export async function startGateServer(o: {
  service: GateService;
  evidence: EvidenceSource;
  submitToken: string;
  uiToken: string;
  port?: number;
}): Promise<RunningGate> {
  let port = 0;
  const handle = createGateHandler({
    service: o.service,
    evidence: o.evidence,
    submitToken: o.submitToken,
    uiToken: o.uiToken,
    allowedHosts: () => [`127.0.0.1:${port}`, `localhost:${port}`],
  });

  const server = createServer((req, res) => {
    const chunks: Buffer[] = [];
    let size = 0;
    let tooBig = false;
    req.on('data', (c: Buffer) => {
      size += c.length;
      if (size > MAX_BODY_BYTES) tooBig = true;
      else chunks.push(c);
    });
    req.on('end', () => {
      if (tooBig) {
        res.writeHead(413).end();
        return;
      }
      const headers: Record<string, string | undefined> = {};
      for (const [k, v] of Object.entries(req.headers)) headers[k.toLowerCase()] = Array.isArray(v) ? v.join(', ') : v;
      handle({ method: req.method ?? 'GET', url: req.url ?? '/', headers, body: Buffer.concat(chunks).toString('utf8') })
        .then((r) => {
          res.writeHead(r.status, r.headers);
          res.end(r.body);
        })
        .catch(() => {
          res.writeHead(500).end();
        });
    });
  });

  await new Promise<void>((ok, fail) => {
    server.once('error', fail);
    server.listen(o.port ?? 0, '127.0.0.1', () => ok());
  });
  const addr = server.address();
  if (addr === null || typeof addr === 'string') throw new Error('the gate server has no port');
  port = addr.port;
  return {
    port,
    server,
    close: () => new Promise<void>((ok) => server.close(() => ok())),
  };
}
