// reminx ingestion CLI.
//
//   node src/cli.ts migrate
//   node src/cli.ts collect --job remittance:wise --fixture
//   node src/cli.ts collect --job remittance:western_union --live --corridor US-IN --amount 100
//   node src/cli.ts collect --job fx --fixture
//   node src/cli.ts collect --job network-fees --fixture
//   add --record to a live run to save each response as test/fixtures/<dir>/live-<date>-*.json
//
// Exit codes: 0 success, 2 partial, 1 failed, 3 skipped (lock held), 64 usage error.

import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { createWesternUnionAdapter, wuFixtureFile } from './adapters/western-union/index.ts';
import { createWiseAdapter, wiseFixtureFile } from './adapters/wise/index.ts';
import { FX_JOB_KEY, fxTasks } from './adapters/fx-job.ts';
import { NETWORK_FEES_JOB_KEY, networkFeeTasks } from './adapters/network-fees/index.ts';
import { AMOUNTS, CORRIDORS, WU_SENDER_STATE, corridorByCode, loadRuntimeConfig } from './config.ts';
import type { QuoteTask, RemittanceAdapter } from './core/contracts.ts';
import { normalizeAmount } from './core/decimal.ts';
import { createFixtureHttpClient, endpointFixtureResolver, type FixtureResolver } from './core/fixture-http.ts';
import { createHttpClient } from './core/http.ts';
import { createRecordingHttpClient } from './core/recording-http.ts';
import { runJob, runRemittanceJob, type JobInput, type RunSummary } from './core/runner.ts';
import { createPgDb, type Db } from './storage/db.ts';
import { migrate } from './storage/migrate.ts';

const EXIT = { success: 0, failed: 1, partial: 2, skipped: 3, usage: 64 } as const;
const FIXTURES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../test/fixtures');

type Common = Omit<JobInput, 'jobKey' | 'tasks'>;

interface JobDef {
  fixtureDir: string;
  resolver: (dir: string, mode: 'read' | 'record') => FixtureResolver;
  /** true: the job takes --corridor and --amount. */
  remittance: boolean;
  run(common: Common, tasks: QuoteTask[]): Promise<RunSummary>;
}

const remittanceJob = (adapter: () => RemittanceAdapter, fixtureDir: string, resolver: FixtureResolver): JobDef => ({
  fixtureDir,
  resolver: () => resolver,
  remittance: true,
  run: (common, tasks) => runRemittanceJob({ ...common, adapter: adapter(), tasks }),
});

const JOBS: Record<string, JobDef> = {
  'remittance:wise': remittanceJob(createWiseAdapter, 'wise', wiseFixtureFile),
  'remittance:western_union': remittanceJob(() => createWesternUnionAdapter({ senderState: WU_SENDER_STATE }), 'western-union', wuFixtureFile),
  [FX_JOB_KEY]: {
    fixtureDir: 'fx',
    resolver: endpointFixtureResolver,
    remittance: false,
    run: (common) => runJob({ ...common, jobKey: FX_JOB_KEY, tasks: fxTasks() }),
  },
  [NETWORK_FEES_JOB_KEY]: {
    fixtureDir: 'network-fees',
    resolver: endpointFixtureResolver,
    remittance: false,
    run: (common) => runJob({ ...common, jobKey: NETWORK_FEES_JOB_KEY, tasks: networkFeeTasks() }),
  },
};

class UsageError extends Error {}

function codeVersion(): string {
  const sha = process.env.RAILWAY_GIT_COMMIT_SHA ?? process.env.GIT_COMMIT_SHA;
  return `ingestion-0.1.0${sha ? `+${sha.slice(0, 12)}` : '+local'}`;
}

function maskUrl(url: string): string {
  try {
    const u = new URL(url);
    if (u.password) u.password = '***';
    return u.toString();
  } catch {
    return '<invalid DATABASE_URL>';
  }
}

function openDb(databaseUrl: string | undefined): Db {
  if (!databaseUrl) throw new UsageError('DATABASE_URL is not set (put it in ingestion/.env or the environment)');
  console.log(`database: ${maskUrl(databaseUrl)}`);
  return createPgDb(databaseUrl);
}

async function cmdMigrate(): Promise<number> {
  const db = openDb(loadRuntimeConfig().databaseUrl);
  try {
    const r = await migrate(db);
    console.log(`applied: ${r.applied.join(', ') || '(none)'}`);
    console.log(`already applied: ${r.skipped.length}`);
    return EXIT.success;
  } finally {
    await db.close();
  }
}

function buildTasks(corridorArg: string | undefined, amountArg: string | undefined, fixture: boolean): QuoteTask[] {
  // Fixture mode defaults to the slice we have fixtures for.
  const corridors = corridorArg
    ? corridorArg.split(',').map((c) => corridorByCode(c.trim()))
    : fixture ? [corridorByCode('US-IN')] : [...CORRIDORS];
  const amounts = amountArg ? amountArg.split(',').map((a) => a.trim()) : fixture ? ['100'] : [...AMOUNTS];
  for (const a of amounts) {
    if (!AMOUNTS.includes(a)) throw new UsageError(`Amount ${a} is not allowed. Allowed: ${AMOUNTS.join(', ')}`);
    normalizeAmount(a);
  }
  return corridors.flatMap((corridor) => amounts.map((amount) => ({ corridor, amount })));
}

async function cmdCollect(args: string[]): Promise<number> {
  const { values } = parseArgs({
    args,
    options: {
      job: { type: 'string' },
      live: { type: 'boolean', default: false },
      fixture: { type: 'boolean', default: false },
      corridor: { type: 'string' },
      amount: { type: 'string' },
      'run-id': { type: 'string' },
      record: { type: 'boolean', default: false },
    },
    strict: true,
  });
  const job = values.job ? JOBS[values.job] : undefined;
  if (!job) throw new UsageError(`--job must be one of: ${Object.keys(JOBS).join(', ')}`);
  if (values.live === values.fixture) throw new UsageError('Choose exactly one of --live or --fixture');
  const runId = values['run-id'];
  if (runId && !/^[0-9a-f-]{36}$/i.test(runId)) throw new UsageError('--run-id must be a UUID');

  const config = loadRuntimeConfig();
  if (!job.remittance && (values.corridor || values.amount)) throw new UsageError(`--corridor and --amount do not apply to ${values.job}`);
  const tasks = job.remittance ? buildTasks(values.corridor, values.amount, values.fixture) : [];
  if (values.record && values.fixture) throw new UsageError('--record works only with --live');
  const dir = path.join(FIXTURES, job.fixtureDir);
  const live = createHttpClient({ timeoutMs: config.httpTimeoutMs });
  const http = values.fixture
    ? createFixtureHttpClient(dir, job.resolver(dir, 'read'))
    : values.record
      ? createRecordingHttpClient(live, dir, job.resolver(dir, 'record'))
      : live;

  console.log(`job: ${values.job} | mode: ${values.fixture ? 'FIXTURE (not real data)' : 'LIVE'}${job.remittance ? ` | tasks: ${tasks.length}` : ''}`);
  const db = openDb(config.databaseUrl);
  try {
    const s = await job.run(
      { db, http, config, dataOrigin: values.fixture ? 'fixture' : 'live', codeVersion: codeVersion(), runId, log: (l) => console.log(`  ${l}`) },
      tasks,
    );
    console.log(
      `run ${s.runId ?? '-'}: ${s.status} | requests ${s.counters.requestsMade} | stored ${s.counters.quotesStored} | ` +
        `rejected ${s.counters.quotesRejected} | errors ${s.counters.errorsCount}`,
    );
    if (s.status === 'skipped_locked') return EXIT.skipped;
    return EXIT[s.status === 'running' ? 'failed' : s.status];
  } finally {
    await db.close();
  }
}

async function main(argv: string[]): Promise<number> {
  const [command, ...rest] = argv;
  try {
    if (command === 'migrate') return await cmdMigrate();
    if (command === 'collect') return await cmdCollect(rest);
    throw new UsageError('Usage: cli.ts <migrate|collect> [options]');
  } catch (err) {
    if (err instanceof UsageError || (err instanceof TypeError && 'code' in err && String(err.code).startsWith('ERR_PARSE_ARGS'))) {
      console.error(`usage error: ${err.message}`);
      return EXIT.usage;
    }
    console.error(`fatal: ${err instanceof Error ? err.message : String(err)}`);
    return EXIT.failed;
  }
}

if (import.meta.main) {
  process.exitCode = await main(process.argv.slice(2));
}

export { main };
