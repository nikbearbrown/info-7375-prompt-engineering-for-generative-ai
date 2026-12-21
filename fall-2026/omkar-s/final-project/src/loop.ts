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
  let errorsOnCurrent = 0; // consecutive errors on the current message only (deep pass V2)
  let currentId: string | undefined;
  let currentStartedAtZero = false;
  let currentStartedAtStepZero = false;
  let lastResult: ToolResult | undefined;
  let stopReason: StopReason;

  // A message that has used a whole run's budget without being finished is quarantined for a
  // person, so no single message can stop every run before the rest of the inbox (reviews R1, S1,
  // T1, T2; deep pass V2 for the error limit). Any other message that does not fit stops the run; the next run starts it afresh.
  const park = (id: string, reason: 'too_large' | 'too_many_steps' | 'model_errors') => {
    state.processed[id] = { outcome: 'quarantined', reason };
    if (!state.quarantined.includes(id)) state.quarantined.push(id);
    appendFileSync(
      resultsLog,
      JSON.stringify({
        step: steps,
        messageId: id,
        tool: null,
        ok: false,
        refusal: reason,
        outcome: state.processed[id],
      }) + '\n',
    );
    if (statePath) saveState(statePath, state);
  };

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
    const startedHere = next.id === currentId; // this message was started earlier in this run
    if (steps >= budget.maxSteps) {
      if (startedHere && currentStartedAtStepZero) {
        park(next.id, 'too_many_steps');
        continue;
      }
      stopReason = 'step_budget';
      break;
    }
    if (tokens >= budget.maxTokens) {
      if (startedHere && currentStartedAtZero) {
        park(next.id, 'too_large');
        continue;
      }
      stopReason = 'token_budget';
      break;
    }
    if (consecutiveErrors >= budget.maxConsecutiveErrors) {
      // Deep pass V2: if every one of those errors was on this message, a person gets it, so the
      // next run moves on instead of failing on the same message forever. The run still stops.
      if (startedHere && errorsOnCurrent >= budget.maxConsecutiveErrors)
        park(next.id, 'model_errors');
      stopReason = 'error_limit';
      break;
    }

    // ---- observe ----
    if (next.id !== currentId) {
      currentId = next.id;
      currentStartedAtZero = tokens === 0; // this message has this run's whole token budget
      currentStartedAtStepZero = steps === 0; // ... and its whole step budget
      errorsOnCurrent = 0;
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
      park(next.id, 'too_large');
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
    errorsOnCurrent = result.error ? errorsOnCurrent + 1 : 0;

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
