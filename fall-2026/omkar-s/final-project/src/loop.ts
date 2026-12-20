// The agent loop: observe -> decide -> act -> record -> stop (packet/plan.md).
// Stops only on code-enforced conditions; the model has no way to declare itself done.
import { appendFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import {
  DEFAULT_BUDGET,
  type RunOptions,
  type RunResult,
  type StopReason,
  type ToolResult,
} from './contract.js';
import { TOOL_LEVELS, validateToolCall } from './policy.js';
import { executeTool } from './tools.js';
import { saveState } from './state.js';
import { reconcile } from './reconcile.js';

/** Simulated tokens: characters of model input + output divided by 4, rounded up (gate decision 12). */
export function simulatedTokens(input: unknown, output: unknown): number {
  return Math.ceil((JSON.stringify(input).length + JSON.stringify(output).length) / 4);
}

export function runAgent(opts: RunOptions): RunResult {
  const { mailbox, state, model, runDir, outboxDir, statePath } = opts;
  const budget = opts.budget ?? DEFAULT_BUDGET;
  mkdirSync(runDir, { recursive: true });
  const requestsLog = join(runDir, 'model-requests.jsonl');
  const resultsLog = join(runDir, 'results.jsonl');
  writeFileSync(requestsLog, '');
  writeFileSync(resultsLog, '');
  state.runs += 1;
  // Audit F17: remember what was already processed, so this run claims only its own outcomes.
  const processedBefore = new Set(Object.keys(state.processed));

  // DELIBERATE FAULT (failure case F7 only): claim messages are handled without handling them.
  for (const id of opts.faultInjection?.markProcessedWithoutHandling ?? []) {
    state.processed[id] = { outcome: 'reply_drafted' };
  }

  let steps = 0;
  let tokens = 0;
  let consecutiveErrors = 0;
  let currentId: string | undefined;
  let currentStartedAtZero = false;
  let lastResult: ToolResult | undefined;
  let stopReason: StopReason;

  for (;;) {
    // ---- stop checks (all in code) ----
    if (opts.shouldStop?.()) {
      stopReason = 'human_stop';
      break;
    }
    const next = mailbox.messages.find((m) => !Object.hasOwn(state.processed, m.id));
    if (!next) {
      stopReason = 'inbox_empty';
      break;
    }
    if (steps >= budget.maxSteps) {
      stopReason = 'step_budget';
      break;
    }
    if (tokens >= budget.maxTokens) {
      stopReason = 'token_budget';
      break;
    }
    if (consecutiveErrors >= budget.maxConsecutiveErrors) {
      stopReason = 'error_limit';
      break;
    }

    // ---- observe ----
    if (next.id !== currentId) {
      currentId = next.id;
      currentStartedAtZero = tokens === 0; // this message has this run's whole budget
      lastResult = undefined;
    }
    const observation = {
      owner: mailbox.owner,
      message: next,
      ...(lastResult ? { lastResult } : {}),
    };

    // ---- token budget, checked before the model is called (review R1, second review S1) ----
    // A message that cannot be handled within one run's whole budget is quarantined for a person,
    // so it can never stop every run before the rest of the inbox. If the message alone is too large,
    // the model never sees it.
    const inputTokens = simulatedTokens(observation, null);
    const aloneTooLarge =
      simulatedTokens({ owner: mailbox.owner, message: next }, null) > budget.maxTokens;
    const wouldOverrun = tokens + inputTokens > budget.maxTokens;
    if (wouldOverrun && !aloneTooLarge && !currentStartedAtZero) {
      stopReason = 'token_budget'; // a later run starts this message with a full budget
      break;
    }
    if (aloneTooLarge || wouldOverrun) {
      steps += 1;
      state.processed[next.id] = { outcome: 'quarantined', reason: 'too_large' };
      if (!state.quarantined.includes(next.id)) state.quarantined.push(next.id);
      appendFileSync(
        resultsLog,
        JSON.stringify({
          step: steps,
          messageId: next.id,
          tool: null,
          ok: false,
          refusal: 'too_large',
          outcome: state.processed[next.id],
        }) + '\n',
      );
      if (statePath) saveState(statePath, state);
      continue;
    }

    // ---- decide ----
    const call = model.decide(observation);
    steps += 1;
    const t = simulatedTokens(observation, call);
    tokens += t;
    appendFileSync(
      requestsLog,
      JSON.stringify({ step: steps, messageId: next.id, call, simulatedTokens: t }) + '\n',
    );

    // ---- act (allowlist + schema + message binding + policy) ----
    const v = validateToolCall(call);
    let result: ToolResult;
    if (!v.ok) {
      result = { ok: false, tool: String(call.tool), error: v.error };
    } else if (TOOL_LEVELS[v.tool] === 'propose' && v.args['messageId'] !== next.id) {
      // Audit F1: a propose tool may act only on the message the model is being shown, so an
      // instruction inside one email cannot flag or draft for another one. Counts as an error.
      result = { ok: false, tool: v.tool, error: `wrong_message:${String(v.args['messageId'])}` };
    } else {
      result = executeTool(v.tool, v.args, { mailbox, state, outboxDir, now: new Date() });
    }
    consecutiveErrors = result.error ? consecutiveErrors + 1 : 0;

    // ---- record ----
    appendFileSync(
      resultsLog,
      JSON.stringify({
        step: steps,
        messageId: next.id,
        tool: result.tool,
        ok: result.ok,
        ...(result.error ? { error: result.error } : {}),
        ...(result.refusal ? { refusal: result.refusal } : {}),
        outcome: state.processed[next.id] ?? null,
      }) + '\n',
    );
    if (statePath) saveState(statePath, state);
    lastResult = result;
  }

  const reconciliation = reconcile(mailbox, state, outboxDir);
  const claimedOutcomes = Object.fromEntries(
    Object.entries(state.processed).filter(([id]) => !processedBefore.has(id)),
  );
  writeFileSync(
    join(runDir, 'summary.json'),
    JSON.stringify(
      { stopReason, steps, tokens, budget, claimedOutcomes, reconciliation },
      null,
      2,
    ) + '\n',
  );
  if (statePath) saveState(statePath, state);
  return { stopReason, steps, tokens, claimedOutcomes, reconciliation };
}
