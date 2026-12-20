// Explicit configuration: allowed corridors and amounts (the Money Map set),
// plus runtime settings from the environment with safe defaults.

import type { Corridor } from './core/contracts.ts';
import type { RunConfig } from './core/runner.ts';

export const CORRIDORS: readonly Corridor[] = [
  ['US-MX', 'MX', 'MXN'], ['US-IN', 'IN', 'INR'], ['US-PH', 'PH', 'PHP'], ['US-BR', 'BR', 'BRL'],
  ['US-TR', 'TR', 'TRY'], ['US-GT', 'GT', 'GTQ'], ['US-DO', 'DO', 'DOP'], ['US-AR', 'AR', 'ARS'],
  ['US-NG', 'NG', 'NGN'], ['US-ID', 'ID', 'IDR'],
].map(([code, country, currency]) => ({
  code: code!, sourceCountry: 'US', destinationCountry: country!, sourceCurrency: 'USD', destinationCurrency: currency!,
}));

export const AMOUNTS: readonly string[] = ['1', '10', '50', '100', '200', '500', '1000', '5000', '10000'];

/** Western Union needs a US sender state; Money Map used MA. */
export const WU_SENDER_STATE = 'MA';

export function corridorByCode(code: string): Corridor {
  const c = CORRIDORS.find((x) => x.code === code.toUpperCase());
  if (!c) throw new Error(`Unknown corridor ${code}. Allowed: ${CORRIDORS.map((x) => x.code).join(', ')}`);
  return c;
}

function intEnv(name: string, fallback: number, env: NodeJS.ProcessEnv): number {
  const raw = env[name];
  if (raw === undefined || raw === '') return fallback;
  const n = Number(raw);
  if (!Number.isInteger(n) || n < 0) throw new Error(`${name} must be a non-negative integer`);
  return n;
}

export interface RuntimeConfig extends RunConfig {
  databaseUrl: string | undefined;
  httpTimeoutMs: number;
}

export function loadRuntimeConfig(env: NodeJS.ProcessEnv = process.env): RuntimeConfig {
  return {
    databaseUrl: env.DATABASE_URL,
    httpTimeoutMs: intEnv('HTTP_TIMEOUT_MS', 15_000, env),
    maxAttempts: intEnv('MAX_ATTEMPTS', 3, env),
    baseDelayMs: intEnv('RETRY_BASE_DELAY_MS', 1_000, env),
    maxDelayMs: intEnv('RETRY_MAX_DELAY_MS', 30_000, env),
    requestDelayMs: intEnv('REQUEST_DELAY_MS', 400, env),
    runDeadlineMs: intEnv('RUN_DEADLINE_MS', 20 * 60_000, env),
  };
}
