/**
 * One run, end to end: config check, run id, sandbox, tools, loop. See ADR-0012.
 *
 * `executeRun` fixes the awkward hand-off from step 2: the run id is minted once, here, before the sandbox
 * exists. The sandbox, its branch, the PR opener and the loop all get that one id. The loop still asks its
 * `IdSource` for `ids.next('run')`; it is handed a source that returns the reserved id exactly once.
 */

import { randomBytes } from 'node:crypto';
import { assertKeyIdsMatch } from './gate/keys';
import { ConsumedNonces } from './github/opener';
import { consumedNonces } from './ledger';
import { runLoop } from './loop';
import { createPermissionPolicy } from './policy';
import { RunConfigSchema } from './schemas';
import type { Agent, Clock, HumanGate, IdSource, Ledger, RawTools, RunConfig, RunResult } from './types';

/** Production ids: unguessable, safe in branch names and directory names. */
export class RandomIds implements IdSource {
  next(prefix: string): string {
    return `${prefix}_${randomBytes(6).toString('hex')}`;
  }
  nonce(): string {
    return randomBytes(16).toString('hex');
  }
}

export interface ReservedRunId {
  readonly runId: string;
  /** Delegates everything to `ids`, except that `next('run')` returns `runId` once and then throws. */
  readonly ids: IdSource;
  /** True once the loop has taken the id. */
  taken(): boolean;
}

export function reserveRunId(ids: IdSource): ReservedRunId {
  const runId = ids.next('run');
  let taken = false;
  return {
    runId,
    taken: () => taken,
    ids: {
      next(prefix: string): string {
        if (prefix !== 'run') return ids.next(prefix);
        if (taken) throw new Error('the run id was already taken: one run id per run');
        taken = true;
        return runId;
      },
      nonce: () => ids.nonce(),
    },
  };
}

/**
 * The config must say, explicitly, where the agent may look, what it may spend, and which repository it
 * works on. There are no defaults. Errors name the missing part so the owner can fix the file.
 */
export function checkRunConfig(raw: unknown): RunConfig {
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) throw new Error('refusing to start: the run config is not an object');
  const c = raw as Record<string, unknown>;
  const need = (key: string, what: string): void => {
    if (c[key] === undefined || c[key] === null) throw new Error(`refusing to start: the run config has no "${key}" (${what})`);
  };
  need('repo', 'the repository to work on');
  need('allowList', 'the exact origins the scanner may visit');
  need('budget', 'the step and dollar caps');
  const budget = c['budget'] as Record<string, unknown>;
  if (typeof budget !== 'object' || budget['maxSteps'] === undefined) throw new Error('refusing to start: the run config has no "budget.maxSteps"');
  if (budget['maxUsdMicros'] === undefined) throw new Error('refusing to start: the run config has no "budget.maxUsdMicros"');

  const parsed = RunConfigSchema.safeParse(raw);
  if (!parsed.success) {
    const first = parsed.error.issues[0];
    throw new Error(`refusing to start: the run config is invalid at ${first?.path.join('.') || '(root)'}: ${first?.message}`);
  }
  const config = parsed.data as unknown as RunConfig;
  assertKeyIdsMatch(config.gate.trustedKeys);

  // Every target must be inside the allow-list, or the run would be denied at its first scan.
  const policy = createPermissionPolicy(config);
  for (const t of config.targets) {
    const d = policy.checkScan({ url: t.url, viewport: t.viewports[0]!, wcagTags: config.wcagTags });
    if (!d.allowed) throw new Error(`refusing to start: target ${t.url} is not allowed by the allow-list (${d.code})`);
  }
  return config;
}

export interface SandboxHandle {
  readonly sandboxId: string;
  readonly branch: string;
}

export interface RunPorts<S extends SandboxHandle = SandboxHandle> {
  /** Must create a sandbox whose working branch is `${config.sandbox.branchPrefix}${runId}`. */
  provision(o: { runId: string; config: RunConfig }): Promise<S>;
  /** Builds the raw tools for this sandbox. The loop wraps them in the guard itself. */
  buildTools(o: { runId: string; config: RunConfig; sandbox: S; nonces: ConsumedNonces }): RawTools;
  readonly agent: Agent;
  readonly gate: HumanGate;
  readonly ledger: Ledger;
  readonly clock: Clock;
  readonly ids: IdSource;
}

export async function executeRun<S extends SandboxHandle>(ports: RunPorts<S>, rawConfig: unknown): Promise<RunResult> {
  const config = checkRunConfig(rawConfig); // before anything is created
  const reserved = reserveRunId(ports.ids);
  const sandbox = await ports.provision({ runId: reserved.runId, config });
  const expectedBranch = `${config.sandbox.branchPrefix}${reserved.runId}`;
  if (sandbox.branch !== expectedBranch) {
    throw new Error(`the sandbox is on "${sandbox.branch}" but this run's working branch is "${expectedBranch}"`);
  }
  const nonces = new ConsumedNonces(consumedNonces(await ports.ledger.readAll()));
  const tools = ports.buildTools({ runId: reserved.runId, config, sandbox, nonces });
  const result = await runLoop(
    { tools, agent: ports.agent, gate: ports.gate, ledger: ports.ledger, clock: ports.clock, ids: reserved.ids, sandboxId: sandbox.sandboxId },
    config,
  );
  if (!reserved.taken() || result.runId !== reserved.runId) throw new Error('the loop did not use the reserved run id');
  return result;
}
