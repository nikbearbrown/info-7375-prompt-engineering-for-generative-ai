/**
 * A complete fake world around the loop. Defaults describe a page with one violation,
 * a model that picks it and writes a correct edit, a re-scan that comes back clean,
 * and a person who approves. Each test overrides only what it is about.
 */
import { runLoop } from '../../src/loop';
import type {
  LoopDeps,
  NewLedgerEntry,
  RunConfig,
  RunResult,
  Violation,
  RepoRef,
} from '../../src/types';
import { makeConfig, makeRescan, makeScan, REPO, SANDBOX_ID, V1 } from './builders';
import {
  FakeClock,
  FakeEditor,
  FakeGate,
  FakeIds,
  FakePrOpener,
  FakeRescanner,
  FakeScanner,
  InMemoryLedger,
  ScriptedAgent,
  type AgentScript,
  type GateOptions,
} from './fakes';
import { oracleHashDiff } from './oracle';

type ConfigOverrides = Parameters<typeof makeConfig>[0];

export interface WorldOptions {
  baseline?: readonly Violation[];
  config?: ConfigOverrides;
  agent?: AgentScript;
  gate?: GateOptions;
  afterFix?: (ctx: {
    n: number;
    chosenKey: string;
    baseline: readonly Violation[];
    fixed: ReadonlySet<string>;
  }) => readonly Violation[] | undefined;
  layoutRatio?: (n: number) => number;
  seed?: readonly NewLedgerEntry[];
  /** Make the re-scanner throw for call number n (1-based). */
  rescanError?: (n: number) => Error | undefined;
  /** Replace the scanner's behaviour (for example to make it follow a redirect). */
  scan?: ConstructorParameters<typeof FakeScanner>[0];
}

export async function makeWorld(o: WorldOptions = {}) {
  const baseline = o.baseline ?? [V1];
  const config: RunConfig = makeConfig(o.config);
  const clock = new FakeClock();
  const ids = new FakeIds();
  const ledger = new InMemoryLedger(clock);
  for (const entry of o.seed ?? []) await ledger.append(entry);

  const fixed = new Set<string>();
  let chosenKey = '';

  const agent = new ScriptedAgent({
    ...o.agent,
    decide: (input, n) => {
      const choice = o.agent?.decide
        ? o.agent.decide(input, n)
        : input.eligible[0]
          ? ({ kind: 'choose', violationKey: input.eligible[0].key } as const)
          : ({ kind: 'declare_done', message: 'nothing left' } as const);
      if (choice.kind === 'choose') chosenKey = choice.violationKey;
      return choice;
    },
  });

  const scanner = new FakeScanner(o.scan ?? ((req) => makeScan(baseline, { viewport: req.viewport })));
  const editor = new FakeEditor();
  const rescanner = new FakeRescanner((req, n) => {
    const failure = o.rescanError?.(n);
    if (failure) throw failure;
    const override = o.afterFix?.({ n, chosenKey, baseline, fixed });
    if (override === undefined) fixed.add(chosenKey);
    const violations = override ?? baseline.filter((v) => !fixed.has(v.key));
    return makeRescan(violations, {
      commit: req.commit,
      viewport: req.viewport,
      diffRatio: o.layoutRatio?.(n) ?? 0,
    });
  });
  const prOpener = new FakePrOpener();
  const gate = new FakeGate(clock, o.gate);

  const deps: LoopDeps = {
    tools: { scanner, editor, rescanner, prOpener },
    agent,
    gate,
    ledger,
    clock,
    ids,
    sandboxId: SANDBOX_ID,
  };

  return {
    deps,
    config,
    clock,
    ids,
    ledger,
    agent,
    scanner,
    editor,
    rescanner,
    prOpener,
    gate,
    run: (): Promise<RunResult> => runLoop(deps, config),
  };
}

export type World = Awaited<ReturnType<typeof makeWorld>>;

/** A refusal recorded by an earlier run. Blocks the keys and the diff hash, in `repo` only. */
export function priorRefusal(o: {
  violationKeys: string[];
  diff?: string;
  repo?: RepoRef;
  runId?: string;
  decision?: 'refuse' | 'defer' | 'approve';
}): NewLedgerEntry {
  return {
    type: 'human_decision',
    runId: o.runId ?? 'run_prev',
    proposalId: 'proposal_prev',
    repo: o.repo ?? REPO,
    decision: o.decision ?? 'refuse',
    diffHash: oracleHashDiff(o.diff ?? 'some earlier diff\n'),
    violationKeys: o.violationKeys,
    approverId: 'shubham',
    nonce: 'nonce_prev',
    keyId: 'gate-key-1',
    signature: 'c2ln',
    decidedAt: '2026-12-01T10:00:00.000Z',
  };
}

/** What an earlier run left behind when a person approved and the pull request was opened: the approval, then `pr_opened`. */
export function priorOpenedProposal(o: {
  violationKeys: string[];
  repo?: RepoRef;
  proposalId?: string;
  prNumber?: number;
  runId?: string;
}): NewLedgerEntry[] {
  const repo = o.repo ?? REPO;
  const proposalId = o.proposalId ?? 'proposal_prev';
  const runId = o.runId ?? 'run_prev';
  const prNumber = o.prNumber ?? 7;
  const diffHash = oracleHashDiff(`diff opened as ${proposalId}\n`);
  return [
    {
      type: 'human_decision', runId, proposalId, repo, decision: 'approve', diffHash, violationKeys: o.violationKeys,
      approverId: 'shubham', nonce: `nonce_${proposalId}`, keyId: 'gate-key-1', signature: 'c2ln', decidedAt: '2026-12-01T10:00:00.000Z',
    },
    { type: 'pr_opened', runId, proposalId, prNumber, prUrl: `https://github.com/${repo.owner}/${repo.name}/pull/${prNumber}`, diffHash, approvalNonce: `nonce_${proposalId}` },
  ];
}

/** A person's explicit release of the block on the violations of an opened proposal. */
export function priorRelease(o: { violationKeys: string[]; proposalId?: string; repo?: RepoRef }): NewLedgerEntry {
  return {
    type: 'proposal_released', runId: 'release_prev', proposalId: o.proposalId ?? 'proposal_prev', repo: o.repo ?? REPO,
    violationKeys: o.violationKeys, releasedBy: 'shubham', reason: 'the maintainers closed the pull request unmerged',
  };
}
