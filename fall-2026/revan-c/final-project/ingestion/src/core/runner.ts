// Runs one ingestion job: lock → run row → for each task: collect →
// validate → write (one transaction per task) → finish the run.
//
// The runner knows nothing about a provider. A job is a list of tasks; each
// task does its own requests and writes through ctx.write. Rules:
//   - `blocked` skips the remaining tasks of the same group only.
//   - `deadline_exceeded` and `db_error` stop the whole run.
//   - any other failure costs that task only.

import { randomUUID } from 'node:crypto';

import type { Db, Queryable } from '../storage/db.ts';
import { createRepository, type ErrorRecord, type Repository, type RunCounters, type RunStatus } from '../storage/repository.ts';
import type { DataOrigin, QuoteTask, RemittanceAdapter } from './contracts.ts';
import { IngestError, toIngestError } from './errors.ts';
import type { HttpClient } from './http.ts';
import { requestKey } from './keys.ts';
import { defaultSleep, withRetry } from './retry.ts';
import { validateQuote } from './validate.ts';

export interface RunConfig {
  maxAttempts: number;
  baseDelayMs: number;
  maxDelayMs: number;
  /** Pause between tasks, to stay gentle with the provider. */
  requestDelayMs: number;
  runDeadlineMs: number;
}

export interface TaskContext {
  http: HttpClient;
  signal: AbortSignal;
  now: () => Date;
  /** Wraps one HTTP call with bounded retry. */
  retry: <T>(fn: () => Promise<T>) => Promise<T>;
  runId: string;
  dataOrigin: DataOrigin;
  repo: Repository;
  /** Runs fn in one transaction. Any failure becomes `db_error`. Look up IDs before, not inside. */
  write: <T>(fn: (tx: Queryable) => Promise<T>) => Promise<T>;
}

export interface TaskOutcome {
  /** New rows written (0 when a retry of the same run finds them already there). */
  stored: number;
  /** Valid rows the task produced, stored now or before. > 0 means the task has data. */
  accepted: number;
  /** Rows dropped by validation; the task records them itself. */
  rejected: number;
  /** Failures that did not stop the task; the runner records them. */
  warnings: IngestError[];
}

export interface JobTask {
  /** For logs, e.g. 'bitso USDT-MXN'. */
  label: string;
  /** A block skips the remaining tasks of the same group. */
  group: string;
  /** providers.slug used in error rows. */
  providerSlug: string;
  requestKey: string;
  run(ctx: TaskContext): Promise<TaskOutcome>;
}

export interface JobInput {
  db: Db;
  jobKey: string;
  tasks: JobTask[];
  http: HttpClient;
  config: RunConfig;
  dataOrigin: DataOrigin;
  codeVersion: string;
  /** Reuse a run ID to retry the same run without duplicating rows. */
  runId?: string;
  now?: () => Date;
  sleep?: (ms: number) => Promise<void>;
  log?: (line: string) => void;
}

export interface RunSummary {
  runId: string | null;
  jobKey: string;
  status: RunStatus | 'skipped_locked';
  counters: RunCounters;
  errors: ErrorRecord[];
}

export async function runJob(input: JobInput): Promise<RunSummary> {
  const { jobKey } = input;
  const locked = await input.db.withAdvisoryLock(jobKey, () => runLocked(input));
  if (!locked.acquired) {
    input.log?.(`${jobKey}: another run holds the lock; nothing done`);
    return { runId: null, jobKey, status: 'skipped_locked', counters: emptyCounters(), errors: [] };
  }
  return locked.value;
}

async function runLocked(input: JobInput): Promise<RunSummary> {
  const { db, http, config, jobKey } = input;
  const repo = createRepository(db);
  const now = input.now ?? (() => new Date());
  const sleep = input.sleep ?? defaultSleep;
  const log = input.log ?? (() => {});
  const runId = input.runId ?? randomUUID();
  const counters = emptyCounters();
  const errors: ErrorRecord[] = [];
  const requestsBefore = http.requestCount;

  await repo.startRun({ runId, jobKey, dataOrigin: input.dataOrigin, codeVersion: input.codeVersion });

  const deadline = Date.now() + config.runDeadlineMs;
  const runAbort = AbortSignal.timeout(config.runDeadlineMs);
  const blockedGroups = new Map<string, { err: IngestError; skipped: number }>();
  let tasksWithData = 0;
  let tasksFailed = 0;
  let stopped: IngestError | null = null;
  let attempted = 0;

  const recordError = async (e: ErrorRecord) => {
    errors.push(e);
    counters.errorsCount += 1;
    try {
      await repo.insertError(runId, e);
    } catch (dbErr) {
      log(`could not record error: ${toIngestError(dbErr).message}`);
    }
  };

  const ctx: TaskContext = {
    http,
    signal: runAbort,
    now,
    retry: async (fn) =>
      (await withRetry(fn, { maxAttempts: config.maxAttempts, baseDelayMs: config.baseDelayMs, maxDelayMs: config.maxDelayMs, deadline, sleep })).value,
    runId,
    dataOrigin: input.dataOrigin,
    repo,
    write: (fn) =>
      db.transaction(fn).catch((err: unknown) => {
        throw new IngestError('db_error', `write failed: ${toIngestError(err).message}`, { cause: err });
      }),
  };

  for (const task of input.tasks) {
    if (stopped) break;
    const block = blockedGroups.get(task.group);
    if (block) {
      block.skipped += 1;
      log(`${task.label}: skipped (group ${task.group} is blocked)`);
      continue;
    }
    if (attempted > 0 && config.requestDelayMs > 0) await sleep(config.requestDelayMs);
    attempted += 1;

    try {
      const out = await task.run(ctx);
      for (const w of out.warnings) {
        await recordError({ providerSlug: task.providerSlug, requestKey: task.requestKey, variantKey: null, category: w.category, message: w.message, attempt: w.attempts });
      }
      counters.quotesStored += out.stored;
      counters.quotesRejected += out.rejected;
      if (out.accepted > 0) tasksWithData += 1;
      log(`${task.label}: ${out.stored} stored, ${out.rejected} rejected`);
    } catch (raw) {
      const err = toIngestError(raw);
      tasksFailed += 1;
      await recordError({ providerSlug: task.providerSlug, requestKey: task.requestKey, variantKey: null, category: err.category, message: err.message, attempt: err.attempts });
      log(`${task.label}: FAILED ${err.category}: ${err.message}`);
      if (err.category === 'deadline_exceeded' || err.category === 'db_error') {
        stopped = err;
        log(`${jobKey}: stopping this run (${err.category})`);
      } else if (err.category === 'blocked') {
        blockedGroups.set(task.group, { err, skipped: 0 });
        log(`${task.group}: blocked; no more requests to this group in this run`);
      }
    }
  }

  counters.requestsMade = http.requestCount - requestsBefore;
  const groupSkipped = [...blockedGroups.values()].reduce((n, b) => n + b.skipped, 0);
  const notAttempted = input.tasks.length - attempted;
  const status: RunStatus =
    tasksWithData === 0 ? 'failed' : tasksFailed > 0 || stopped || notAttempted > 0 || errors.length > 0 ? 'partial' : 'success';

  const parts: string[] = [];
  if (stopped) parts.push(`stopped: ${stopped.category}: ${stopped.message}`);
  for (const [group, b] of blockedGroups) {
    parts.push(`stopped: blocked: ${b.err.message} (group ${group}; ${b.skipped} task(s) skipped)`);
  }
  if (parts.length === 0 && errors.length > 0) parts.push(`${errors.length} error(s); first: ${errors[0]?.category}: ${errors[0]?.message}`);
  const summary = parts.length > 0 ? parts.join(' | ') : null;
  if (notAttempted - groupSkipped > 0 && stopped) log(`${notAttempted - groupSkipped} task(s) not attempted`);

  try {
    await repo.finishRun(runId, status, counters, summary);
  } catch (err) {
    log(`could not finish run row: ${toIngestError(err).message}`);
    return { runId, jobKey, status: 'failed', counters, errors };
  }
  return { runId, jobKey, status, counters, errors };
}

function emptyCounters(): RunCounters {
  return { requestsMade: 0, quotesStored: 0, quotesRejected: 0, errorsCount: 0 };
}

// ---------------------------------------------------------------------------
// Remittance jobs: a thin wrapper that turns (adapter, corridor × amount) into tasks.

export interface RunJobInput {
  db: Db;
  adapter: RemittanceAdapter;
  tasks: QuoteTask[];
  http: HttpClient;
  config: RunConfig;
  dataOrigin: DataOrigin;
  codeVersion: string;
  runId?: string;
  now?: () => Date;
  sleep?: (ms: number) => Promise<void>;
  log?: (line: string) => void;
}

export function jobKeyFor(adapter: RemittanceAdapter): string {
  return `remittance:${adapter.providerSlug}`;
}

export function remittanceTasks(adapter: RemittanceAdapter, tasks: QuoteTask[]): JobTask[] {
  return tasks.map((task) => {
    const rKey = requestKey({ provider: adapter.providerSlug, corridor: task.corridor.code, amount: task.amount, amountBasis: adapter.amountBasis });
    return {
      label: `${adapter.providerSlug} ${task.corridor.code} ${task.amount}`,
      group: adapter.providerSlug,
      providerSlug: adapter.providerSlug,
      requestKey: rKey,
      async run(ctx) {
        const result = await adapter.collect(task, ctx);

        const accepted: Array<{ quote: (typeof result.quotes)[number]; quality: 'ok' | 'unverified_arithmetic' }> = [];
        const rejected = [...result.rejections];
        for (const q of result.quotes) {
          const v = validateQuote(q, task);
          if (v.kind === 'accept') accepted.push({ quote: q, quality: v.quality });
          else rejected.push({ variantKey: q.variantKey, reason: v.reason });
        }

        // Look up IDs first: a second connection inside the transaction deadlocks on PGlite.
        const ids = await ctx.repo.lookupIds(adapter.providerSlug, task.corridor.code);
        // All rows of one task commit together, or none do.
        const stored = await ctx.write(async (tx) => {
          const n = await ctx.repo.insertQuotes(
            tx,
            { runId: ctx.runId, providerId: ids.providerId, corridorId: ids.corridorId, dataOrigin: ctx.dataOrigin, requestKey: rKey, parserVersion: adapter.parserVersion },
            accepted,
          );
          for (const r of rejected) {
            await ctx.repo.insertError(
              ctx.runId,
              { providerSlug: adapter.providerSlug, requestKey: rKey, variantKey: r.variantKey, category: 'validation_rejected', message: r.reason, attempt: 1 },
              tx,
            );
          }
          return n;
        });
        return { stored, accepted: accepted.length, rejected: rejected.length, warnings: result.warnings };
      },
    };
  });
}

export function runRemittanceJob(input: RunJobInput): Promise<RunSummary> {
  const { adapter, tasks, ...rest } = input;
  return runJob({ ...rest, jobKey: jobKeyFor(adapter), tasks: remittanceTasks(adapter, tasks) });
}
