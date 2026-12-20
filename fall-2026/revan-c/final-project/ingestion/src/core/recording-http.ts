// Wraps an HttpClient and saves each JSON response to a file, so a live run
// can become a real fixture without sending any extra request.
// Files are named like the synthetic fixtures, with "live-<date>-" instead of
// "synthetic-", and carry a _fixture label so they are never mistaken for
// synthetic data (or for a fresh quote).

import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import type { FixtureResolver } from './fixture-http.ts';
import type { HttpClient } from './http.ts';

export function createRecordingHttpClient(inner: HttpClient, dir: string, resolve: FixtureResolver, now: () => Date = () => new Date()): HttpClient {
  mkdirSync(dir, { recursive: true });
  return {
    get requestCount() {
      return inner.requestCount;
    },
    async request(req, signal) {
      const res = await inner.request(req, signal);
      const name = resolve(req);
      if (name) {
        const stamp = now().toISOString();
        const file = name.replace(/^synthetic-/, `live-${stamp.slice(0, 10).replaceAll('-', '')}-`);
        const label = { kind: 'live', capturedAt: stamp, endpoint: req.endpoint, url: res.sanitizedUrl, bodySha256: res.bodySha256 };
        const body = res.json && typeof res.json === 'object' && !Array.isArray(res.json) ? { _fixture: label, ...res.json } : { _fixture: label, body: res.json };
        writeFileSync(path.join(dir, file), `${JSON.stringify(body, null, 2)}\n`);
      }
      return res;
    },
  };
}
