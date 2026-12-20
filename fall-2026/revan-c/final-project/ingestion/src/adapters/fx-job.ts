// The fx job: the interbank task first, then the exchange-bid tasks.
// Runs under the advisory lock 'fx'.

import { CORRIDORS } from '../config.ts';
import { endpointFixtureResolver } from '../core/fixture-http.ts';
import type { JobTask } from '../core/runner.ts';
import { exchangeBidTasks } from './exchanges/index.ts';
import { interbankTask } from './interbank/index.ts';

export const FX_JOB_KEY = 'fx';

/** The 10 corridor currencies. */
export const FX_CURRENCIES: readonly string[] = [...new Set(CORRIDORS.map((c) => c.destinationCurrency))];

export function fxTasks(): JobTask[] {
  return [interbankTask(FX_CURRENCIES), ...exchangeBidTasks()];
}

/** Kept for callers of step 6; the resolver now lives in core. */
export const fxFixtureResolver = endpointFixtureResolver;
