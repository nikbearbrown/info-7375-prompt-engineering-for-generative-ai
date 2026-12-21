/**
 * The loop: observe, decide, act, record, stop. Then the human gate. See docs/CONTRACT.md section 1.
 *
 * Per step (one step charged per pass):
 *   observe  scan the working branch's page (first pass: baseline) through the guard; record it.
 *   stop?    evaluateStop(...). Clean, refusal or budget ends the run.
 *   decide   eligible = violations minus ledger refusals, violations already in an opened PR, abandoned, over-attempted. The model picks one.
 *            A "done" claim is recorded as ignored and the step is spent. At the act step it also spends an attempt.
 *   act      the model proposes a tool call; it goes through guard.dispatch. Must be `edit`.
 *   verify   rescan through the guard, judgeFix. Fail: reset the branch, record, maybe abandon.
 *   record   every transition is appended to the ledger before the next one starts.
 * After the loop: if the branch holds at least one verified fix, build a ReviewPackage, ask the gate,
 * verify the signed decision, re-read the branch diff, then (only then) open the PR through the guard.
 *
 * The loop receives RAW tools and wraps them itself, so a caller cannot hand it an unguarded path.
 * The first policy denial ends the run. The model is never given a second try after a denial.
 */

import { hashDiff, verifyApproval } from './approval';
import { canAfford, chargeBudget, createBudget } from './budget';
import { PolicyDeniedError, ToolError } from './errors';
import { consumedNonces, findOpenProposal, findRefusal } from './ledger';
import { createPermissionPolicy, guardTools, verifyContext } from './policy';
import { buildPrBody, buildPrTitle } from './pr-text';
import { RunConfigSchema, SignedDecisionSchema } from './schemas';
import { evaluateStop } from './stop';
import { judgeFix } from './verify';
import type {
  ActInput,
  AgentViolationView,
  ApprovalFailure,
  ArtifactRef,
  AttemptFailure,
  BudgetState,
  DenyCode,
  GateOutcome,
  GuardedTools,
  LoopDeps,
  NewLedgerEntry,
  OpenPrResult,
  PolicyContext,
  RescanResult,
  ReviewPackage,
  RunConfig,
  RunResult,
  ScanResult,
  ScanTarget,
  StopReason,
  UntrustedText,
  VerificationPair,
  Viewport,
  Violation,
  ViolationKey,
} from './types';

/** One page at one viewport, with the result that is the current observation of it. */
interface Pair {
  readonly target: ScanTarget;
  readonly viewport: Viewport;
}

interface Observed {
  readonly scanId: string;
  readonly violations: readonly Violation[];
}

type WithoutRunId = NewLedgerEntry extends infer T ? (T extends unknown ? Omit<T, 'runId'> : never) : never;

const clip = (s: string, n: number): string => (s.length > n ? s.slice(0, n) : s);

function toView(v: Violation): AgentViolationView {
  return {
    key: v.key,
    ruleId: v.ruleId,
    impact: v.impact,
    pageUrl: v.pageUrl,
    target: v.target,
    html: v.html,
    failureSummary: v.failureSummary,
  };
}

/** What the wrapper needs to know about a run that is in progress, if the body throws. */
interface LiveRun {
  runId?: string;
  used?: () => { stepsUsed: number; usdMicrosUsed: number };
  stopped?: boolean;
}

/**
 * Runs the loop. If anything unexpected escapes (a bug, a corrupt ledger, an adapter that threw something that
 * is not a `ToolError`), the ledger gets a `run_aborted` entry and the very same error is rethrown. This is not
 * a stop reason and it does not make the run look finished (CONTRACT.md sections 1 and 2.6, ADR-0017).
 * If the append itself fails, the original error still wins.
 */
export async function runLoop(deps: LoopDeps, rawConfig: RunConfig): Promise<RunResult> {
  const live: LiveRun = {};
  try {
    return await runLoopBody(deps, rawConfig, live);
  } catch (e) {
    if (live.runId !== undefined && !live.stopped) {
      const isError = e instanceof Error;
      await deps.ledger
        .append({
          type: 'run_aborted',
          runId: live.runId,
          errorName: clip(isError ? e.name || 'Error' : 'NonError', 100),
          message: clip(isError ? e.message : String(e), 500),
          ...(live.used?.() ?? { stepsUsed: 0, usdMicrosUsed: 0 }),
        })
        .catch(() => undefined);
    }
    throw e;
  }
}

async function runLoopBody(deps: LoopDeps, rawConfig: RunConfig, live: LiveRun): Promise<RunResult> {
  // Nothing happens before the config is valid. There are no defaults for the caps.
  const config = RunConfigSchema.parse(rawConfig) as unknown as RunConfig;
  const { ledger, clock, ids, agent, gate } = deps;

  const runId = ids.next('run');
  const workingBranch = `${config.sandbox.branchPrefix}${runId}`;
  const sandboxId = deps.sandboxId;
  const repo = config.repo;

  let used = consumedNonces(await ledger.readAll());
  const policyCtx = (): PolicyContext => ({
    runId,
    sandboxId,
    workingBranch,
    repo,
    baseBranch: config.baseBranch,
    now: clock.now(),
    consumedNonces: used,
    trustedKeys: config.gate.trustedKeys,
  });
  const guard: GuardedTools = guardTools(deps.tools, createPermissionPolicy(config), policyCtx);

  const rec = (entry: WithoutRunId) => ledger.append({ ...entry, runId } as NewLedgerEntry);

  let budget: BudgetState = createBudget(config.budget);
  live.runId = runId;
  live.used = () => ({ stepsUsed: budget.stepsUsed, usdMicrosUsed: budget.usdMicrosUsed });
  let step = 0;
  let stop: StopReason | null = null;
  let denialRecorded = false;

  // --- state the loop carries between steps ------------------------------------------------
  const pairs: Pair[] = config.targets.flatMap((target) => target.viewports.map((viewport) => ({ target, viewport })));
  const pairId = (p: Pair) => `${p.target.url}\u0000${p.viewport.name}`;
  const baseline = new Map<string, ScanResult>(); // the live page as first seen. Never replaced.
  let observation = new Map<string, Observed>(); // the latest verified state. Starts as the baseline.
  let haveObservation = false;
  let lastVerifiedCommit: string | null = null;
  let branchBaseCommit: string | null = null;
  const attempts = new Map<ViolationKey, number>();
  const previousFailures = new Map<ViolationKey, AttemptFailure[]>();
  const abandoned = new Set<ViolationKey>();
  const ruleOf = new Map<ViolationKey, string>();
  const fixedKeys: ViolationKey[] = [];
  const verifiedRescanIds: string[] = [];
  const latestAfter = new Map<string, RescanResult>();

  const flatObservation = (): Violation[] => [...observation.values()].flatMap((o) => [...o.violations]);
  const latestScan = (): Observed | null => {
    if (!haveObservation) return null;
    const all = [...observation.values()];
    return { scanId: all[all.length - 1]!.scanId, violations: flatObservation() };
  };

  const stopNow = (refusal: Extract<StopReason, { kind: 'refusal' }> | null, midStep: boolean): StopReason | null =>
    evaluateStop({
      // Inside a step only the dollar cap can stop it: the step is already paid for (contract rule 7).
      budget: midStep ? { ...budget, stepsUsed: 0 } : budget,
      latestScan: latestScan(),
      refusal: refusal ? { cause: refusal.cause, ...(refusal.code ? { code: refusal.code } : {}), ...(refusal.detail ? { detail: refusal.detail } : {}) } : null,
      agentClaim: null,
    });

  const charge = async (source: 'step' | 'agent.decide' | 'agent.act', usdMicros: number) => {
    budget = chargeBudget(budget, source === 'step' ? { steps: 1 } : { usdMicros });
    await rec({
      type: 'budget_charged',
      step,
      source,
      usdMicros: source === 'step' ? 0 : usdMicros,
      stepsUsedTotal: budget.stepsUsed,
      usdMicrosUsedTotal: budget.usdMicrosUsed,
    });
  };

  const denyStop = async (err: PolicyDeniedError | { code: DenyCode; tool: string; message: string }): Promise<void> => {
    const first = guard.denied();
    const e = first ?? err;
    if (!denialRecorded) {
      denialRecorded = true;
      const attempted = 'attempted' in e && e.attempted ? e.attempted : undefined;
      await rec({
        type: 'policy_denied',
        step,
        tool: clip(attempted ?? e.tool, 100),
        code: e.code,
        detail: clip(e.message, 500),
      });
    }
    stop = { kind: 'refusal', cause: 'policy_denied', code: e.code, detail: clip(e.message, 500) };
  };

  const toolFailed = async (err: ToolError) => {
    await rec({
      type: 'tool_failed',
      step,
      tool: err.tool,
      code: err.code,
      retryable: err.retryable,
      detail: clip(err.message, 500),
    });
  };

  const resetBranch = async (violationKey: ViolationKey, fallbackBase: string) => {
    const toCommit = lastVerifiedCommit ?? branchBaseCommit ?? fallbackBase;
    await guard.reset({ sandboxId, branch: workingBranch, toCommit });
    await rec({ type: 'fix_discarded', step, violationKey, resetToCommit: toCommit });
  };

  const countFailedAttempt = async (key: ViolationKey, failures: readonly AttemptFailure[]) => {
    const n = (attempts.get(key) ?? 0) + 1;
    attempts.set(key, n);
    previousFailures.set(key, [...(previousFailures.get(key) ?? []), ...failures]);
    if (n >= config.verification.maxAttemptsPerViolation) {
      abandoned.add(key);
      await rec({ type: 'violation_abandoned', step, violationKey: key, attempts: n });
    }
  };

  await rec({
    type: 'run_started',
    repo,
    baseBranch: config.baseBranch,
    sandboxId,
    workingBranch,
    maxSteps: config.budget.maxSteps,
    maxUsdMicros: config.budget.maxUsdMicros,
  });

  // =========================================================================================
  // The loop
  // =========================================================================================
  while (stop === null) {
    stop = stopNow(null, false);
    if (stop) break;

    step += 1;
    await charge('step', 0);

    // ---- OBSERVE ----------------------------------------------------------------------
    if (!haveObservation) {
      const fresh = new Map<string, ScanResult>();
      let failed = false;
      for (const p of pairs) {
        try {
          const res = await guard.scan({ url: p.target.url, viewport: p.viewport, wcagTags: config.wcagTags });
          await rec({
            type: 'scan_observed',
            step,
            scanId: res.scanId,
            pageUrl: p.target.url,
            viewport: p.viewport.name,
            violationCount: res.violations.length,
            violationKeys: res.violations.map((v) => v.key),
            isRescan: false,
          });
          fresh.set(pairId(p), res);
        } catch (e) {
          if (e instanceof PolicyDeniedError) {
            await denyStop(e);
            failed = true;
            break;
          }
          if (e instanceof ToolError) {
            await toolFailed(e);
            failed = true;
            break;
          }
          throw e;
        }
      }
      if (stop) break;
      if (failed) continue; // the step is spent; the next step tries again
      for (const [id, res] of fresh) {
        baseline.set(id, res);
        observation.set(id, { scanId: res.scanId, violations: res.violations });
      }
      haveObservation = true;
      stop = stopNow(null, true);
      if (stop) break;
    }

    // ---- DECIDE -----------------------------------------------------------------------
    const entries = await ledger.readAll();
    const seen = new Set<ViolationKey>();
    const eligible: Violation[] = [];
    for (const v of flatObservation()) {
      if (seen.has(v.key)) continue;
      seen.add(v.key);
      if (abandoned.has(v.key)) continue;
      if (findRefusal(entries, { repo, violationKey: v.key })) continue;
      if (findOpenProposal(entries, { repo, violationKey: v.key })) continue; // already in an opened PR: only a person's release lifts it
      eligible.push(v);
    }
    if (eligible.length === 0) {
      stop = { kind: 'refusal', cause: 'nothing_eligible', detail: 'every remaining violation was refused, abandoned, or is already in an opened pull request' };
      break;
    }

    if (!canAfford(budget, config.budget.reserveUsdMicrosPerModelCall)) {
      stop = { kind: 'budget_exhausted', dimension: 'dollars' };
      break;
    }
    const decided = await agent.decide({ runId, step, eligible: eligible.map(toView) });
    await charge('agent.decide', decided.usageUsdMicros);
    if (guard.denied()) {
      await denyStop(guard.denied()!);
      break;
    }
    stop = stopNow(null, true);
    if (stop) break; // the call overshot the cap: charged and recorded, its output unused

    const choice = decided.output;
    if (choice.kind === 'declare_done') {
      await rec({ type: 'agent_claim_ignored', step, claim: 'declared_done', message: clip(choice.message, 500) });
      continue;
    }
    const chosen = eligible.find((v) => v.key === choice.violationKey);
    if (!chosen) {
      await denyStop({
        tool: 'decide',
        code: 'VIOLATION_NOT_ELIGIBLE',
        message: 'the model named a violation it was not offered',
      });
      break;
    }
    ruleOf.set(chosen.key, chosen.ruleId);
    await rec({
      type: 'violation_selected',
      step,
      violationKey: chosen.key,
      ruleId: chosen.ruleId,
      attempt: (attempts.get(chosen.key) ?? 0) + 1,
    });

    // ---- ACT --------------------------------------------------------------------------
    if (!canAfford(budget, config.budget.reserveUsdMicrosPerModelCall)) {
      stop = { kind: 'budget_exhausted', dimension: 'dollars' };
      break;
    }
    let stepOpen = true;
    const alreadyRecorded = new WeakSet<object>();
    const readFile: ActInput['readFile'] = async (path: string): Promise<UntrustedText> => {
      if (!stepOpen) throw new Error('readFile was used after its step ended');
      try {
        return await guard.read({ sandboxId, branch: workingBranch, path });
      } catch (e) {
        if (e instanceof ToolError && stepOpen) {
          alreadyRecorded.add(e);
          await toolFailed(e);
        }
        throw e;
      }
    };

    let proposal;
    try {
      proposal = await agent.act({
        runId,
        step,
        violation: toView(chosen),
        sandboxId,
        workingBranch,
        readFile,
        previousFailures: previousFailures.get(chosen.key) ?? [],
      });
    } catch (e) {
      stepOpen = false;
      if (guard.denied()) {
        await denyStop(guard.denied()!);
        break;
      }
      if (e instanceof ToolError) {
        // A failed read that the model let escape: the step fails and the attempt counts.
        if (!alreadyRecorded.has(e)) await toolFailed(e);
        await countFailedAttempt(chosen.key, ['EDIT_NOT_APPLICABLE']);
        continue;
      }
      throw e;
    }
    stepOpen = false;
    await charge('agent.act', proposal.usageUsdMicros);
    if (guard.denied()) {
      await denyStop(guard.denied()!);
      break;
    }
    stop = stopNow(null, true);
    if (stop) break; // over the cap: the patch this call wrote is never applied

    const act = proposal.output;
    if (act.kind === 'declare_done') {
      await rec({ type: 'agent_claim_ignored', step, claim: 'declared_done', message: clip(act.message, 500) });
      // Declining the chosen violation spends an attempt (not fixed, not refused), so it cannot be re-offered forever.
      await countFailedAttempt(chosen.key, []);
      continue;
    }

    let edit;
    try {
      const out = await guard.dispatch(act.call, ['edit']);
      if (out.tool !== 'edit') throw new Error('the guard returned a result for a different tool');
      edit = out.result;
    } catch (e) {
      if (e instanceof PolicyDeniedError) {
        await denyStop(e);
        break;
      }
      if (e instanceof ToolError) {
        await toolFailed(e);
        await countFailedAttempt(chosen.key, ['EDIT_NOT_APPLICABLE']);
        continue;
      }
      throw e;
    }
    branchBaseCommit ??= edit.baseCommit;
    const fixDiffHash = hashDiff(edit.fixDiff);
    const cumulativeDiffHash = hashDiff(edit.diff);

    // A diff a person already refused never comes back, whatever the violation is now called.
    const known = await ledger.readAll();
    if (
      findRefusal(known, { repo, diffHash: cumulativeDiffHash }) ||
      findRefusal(known, { repo, diffHash: fixDiffHash })
    ) {
      await resetBranch(chosen.key, edit.baseCommit);
      await denyStop({
        tool: 'edit',
        code: 'FIX_PREVIOUSLY_REFUSED',
        message: 'a person already refused this exact change',
      });
      break;
    }

    await rec({
      type: 'fix_applied',
      step,
      violationKey: chosen.key,
      commit: edit.commit,
      fixDiffHash,
      cumulativeDiffHash,
    });

    // ---- VERIFY -----------------------------------------------------------------------
    const results: { pair: Pair; after: RescanResult }[] = [];
    let rescanFailed = false;
    for (const p of pairs) {
      const id = pairId(p);
      const base = baseline.get(id)!;
      const onThisPage = observation.get(id)?.violations.find((v) => v.key === chosen.key);
      try {
        const after = await guard.rescan({
          sandboxId,
          branch: workingBranch,
          commit: edit.commit,
          pageUrl: p.target.url,
          viewport: p.viewport,
          wcagTags: config.wcagTags,
          baselineScreenshot: base.screenshot,
          changedTargets: onThisPage ? [onThisPage.target] : [],
        });
        await rec({
          type: 'scan_observed',
          step,
          scanId: after.scanId,
          pageUrl: p.target.url,
          viewport: p.viewport.name,
          violationCount: after.violations.length,
          violationKeys: after.violations.map((v) => v.key),
          isRescan: true,
        });
        results.push({ pair: p, after });
      } catch (e) {
        if (e instanceof PolicyDeniedError) {
          await denyStop(e);
          break;
        }
        if (e instanceof ToolError) {
          await toolFailed(e);
          rescanFailed = true;
          break;
        }
        throw e;
      }
    }
    if (stop) break;

    if (rescanFailed) {
      // A fix that cannot be re-scanned is unproved, so it does not stay on the branch.
      await resetBranch(chosen.key, edit.baseCommit);
      await countFailedAttempt(chosen.key, []);
      continue;
    }

    const verdict = judgeFix(
      chosen.key,
      results.map<VerificationPair>(({ pair, after }) => ({ baseline: baseline.get(pairId(pair))!, after })),
      config.verification,
    );
    await rec({
      type: 'fix_verified',
      step,
      violationKey: chosen.key,
      commit: edit.commit,
      passed: verdict.passed,
      failures: [...verdict.failures],
      newViolationKeys: [...verdict.newViolationKeys],
    });

    if (!verdict.passed) {
      await resetBranch(chosen.key, edit.baseCommit);
      await countFailedAttempt(chosen.key, verdict.failures);
      continue;
    }

    // Verified: this re-scan is the new observation, and this commit is the branch head to return to.
    lastVerifiedCommit = edit.commit;
    fixedKeys.push(chosen.key);
    const next = new Map<string, Observed>();
    for (const { pair, after } of results) {
      next.set(pairId(pair), { scanId: after.scanId, violations: after.violations });
      latestAfter.set(pairId(pair), after);
      verifiedRescanIds.push(after.scanId);
    }
    observation = next;
  }

  // =========================================================================================
  // The human gate
  // =========================================================================================
  let gateOutcome: GateOutcome = 'not_reached';
  let pullRequest: OpenPrResult | null = null;
  const deniedRun = stop !== null && (stop as StopReason).kind === 'refusal' && (stop as Extract<StopReason, { kind: 'refusal' }>).cause === 'policy_denied';

  if (fixedKeys.length > 0 && !deniedRun) {
    const branch = await guard.currentDiff();
    const diff = branch.diff;
    if (diff.length > 0) {
      const diffHash = hashDiff(diff);
      const proposalId = ids.next('proposal');
      const afterShots: ArtifactRef[] = [];
      const layoutShots: ArtifactRef[] = [];
      for (const r of latestAfter.values()) {
        afterShots.push(r.layout.afterScreenshot);
        layoutShots.push(r.layout.diffImage);
      }
      const remaining = new Set(flatObservation().map((v) => v.key));
      const pkg: ReviewPackage = {
        proposalId,
        runId,
        repo,
        baseBranch: config.baseBranch,
        headBranch: workingBranch,
        diff,
        diffHash,
        fixedViolationKeys: [...fixedKeys],
        remainingViolationCount: remaining.size,
        before: [...baseline.values()].map((b) => b.screenshot),
        after: afterShots,
        layoutDiffs: layoutShots,
        rescanScanIds: [...verifiedRescanIds],
        budgetUsed: { stepsUsed: budget.stepsUsed, usdMicrosUsed: budget.usdMicrosUsed },
      };

      await rec({ type: 'gate_requested', proposalId, diffHash, violationKeys: [...fixedKeys] });
      const response = await gate.review(pkg, { timeoutMs: config.gate.timeoutMs });

      if (response.kind === 'timeout') {
        await rec({ type: 'gate_timeout', proposalId });
        gateOutcome = 'timeout';
      } else {
        // Re-read the branch after the person decided: what is published is what is on the branch now.
        const now = await guard.currentDiff();
        used = consumedNonces(await ledger.readAll());
        const verified = verifyApproval(response.decision, verifyContext(policyCtx(), now.diff));

        const reject = async (reason: ApprovalFailure) => {
          await rec({ type: 'approval_rejected', proposalId, reason });
          gateOutcome = 'rejected';
        };

        const parsed = SignedDecisionSchema.safeParse(response.decision);
        const authentic = verified.ok || (!verified.ok && verified.reason === 'NOT_AN_APPROVAL');
        if (!authentic || !parsed.success) {
          await reject(verified.ok ? 'MALFORMED' : verified.reason);
        } else if (parsed.data.proposalId !== proposalId || parsed.data.diffHash !== diffHash) {
          // Signed for something else: a different proposal, or a different diff than the one shown.
          await reject(parsed.data.diffHash !== diffHash ? 'DIFF_MISMATCH' : 'CONTEXT_MISMATCH');
        } else {
          const d = parsed.data;
          await rec({
            type: 'human_decision',
            proposalId,
            repo,
            decision: d.decision,
            diffHash: d.diffHash,
            violationKeys: [...fixedKeys],
            approverId: d.approverId,
            nonce: d.nonce,
            keyId: d.keyId,
            signature: d.signature,
            decidedAt: d.decidedAt,
            // The signed values, not the run's: for refuse and defer they are not checked against the run.
            headBranch: d.headBranch,
            baseBranch: d.baseBranch,
            expiresAt: d.expiresAt,
          });
          if (d.decision === 'refuse') {
            gateOutcome = 'refused';
            stop = { kind: 'refusal', cause: 'human_refused' };
          } else if (d.decision === 'defer') {
            gateOutcome = 'deferred';
          } else if (verified.ok) {
            try {
              const result = await guard.openPr({
                repo,
                headBranch: workingBranch,
                baseBranch: config.baseBranch,
                title: buildPrTitle(fixedKeys.length),
                body: buildPrBody({
                  fixedCount: fixedKeys.length,
                  remainingCount: remaining.size,
                  ruleIds: fixedKeys.map((k) => ruleOf.get(k) ?? 'unknown'),
                  scanIds: verifiedRescanIds,
                  diffHash,
                  stepsUsed: budget.stepsUsed,
                }),
                diff: now.diff,
                approval: verified.approval,
              });
              pullRequest = result;
              used = new Set([...used, d.nonce]);
              await rec({
                type: 'pr_opened',
                proposalId,
                prNumber: result.number,
                prUrl: result.url,
                diffHash: result.diffHash,
                approvalNonce: d.nonce,
              });
              gateOutcome = 'approved';
            } catch (e) {
              if (e instanceof PolicyDeniedError) {
                await denyStop(e);
                gateOutcome = 'rejected';
              } else if (e instanceof ToolError) {
                await toolFailed(e);
                gateOutcome = 'open_failed';
              } else {
                throw e;
              }
            }
          }
        }
      }
    }
  }

  const finalStop = stop as StopReason | null;
  if (finalStop === null) throw new Error('the loop ended without a stop reason');
  await rec({ type: 'run_stopped', reason: finalStop, stepsUsed: budget.stepsUsed, usdMicrosUsed: budget.usdMicrosUsed });
  live.stopped = true;

  return { runId, stop: finalStop, gate: gateOutcome, pullRequest, verifiedFixes: fixedKeys.length, budget };
}
