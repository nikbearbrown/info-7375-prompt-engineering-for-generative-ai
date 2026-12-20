// An HttpClient that answers from fixture files instead of the network.
// Used by `collect --fixture` and by tests. It runs the same parse,
// validate and write path as live mode; rows are labelled data_origin='fixture'
// and source_ref='fixture://…', so they can never pass as real data.

import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';

import { IngestError } from './errors.ts';
import type { HttpClient, HttpRequest, HttpResponse } from './http.ts';

/** Returns a fixture file name for a request, or null if there is none. */
export type FixtureResolver = (req: HttpRequest) => string | null;

export function createFixtureHttpClient(dir: string, resolve: FixtureResolver): HttpClient {
  let count = 0;
  return {
    get requestCount() {
      return count;
    },
    async request(req: HttpRequest, signal: AbortSignal): Promise<HttpResponse> {
      if (signal.aborted) throw new IngestError('deadline_exceeded', 'Run deadline reached before the request');
      count += 1;
      const file = resolve(req);
      if (!file) throw new IngestError('unsupported_route', `${req.endpoint}: no fixture for this request`);
      let text: string;
      try {
        text = readFileSync(path.join(dir, file), 'utf8');
      } catch {
        throw new IngestError('unsupported_route', `${req.endpoint}: fixture ${file} not found`);
      }
      let json: unknown;
      try {
        json = JSON.parse(text);
      } catch {
        throw new IngestError('invalid_payload', `${req.endpoint}: fixture ${file} is not valid JSON`);
      }
      return {
        status: 200,
        json,
        bodySha256: createHash('sha256').update(text).digest('hex'),
        sanitizedUrl: `fixture://${path.basename(dir)}/${file}`,
      };
    },
  };
}

/**
 * Fixture names: synthetic-<endpoint>.json. When there is no synthetic file,
 * use the newest live-<date>-<endpoint>.json (a recorded real response).
 */
export function endpointFixtureResolver(dir: string, mode: 'read' | 'record' = 'read'): FixtureResolver {
  return (req) => {
    const synthetic = `synthetic-${req.endpoint}.json`;
    // The recorder turns 'synthetic-' into 'live-<date>-'; never give it an old live file to overwrite.
    if (mode === 'record') return synthetic;
    if (existsSync(path.join(dir, synthetic))) return synthetic;
    const live = existsSync(dir)
      ? readdirSync(dir).filter((f) => /^live-\d{8}-/.test(f) && f.replace(/^live-\d{8}-/, '') === `${req.endpoint}.json`).sort().reverse()
      : [];
    return live[0] ?? synthetic;
  };
}
