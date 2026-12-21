/**
 * The Agent port on the Claude API (Messages API, tool use).
 *
 * - The model proposes; it decides nothing. `decide` returns a choice or a "done" claim. `act` returns one raw,
 *   unvalidated tool call. Everything it proposes goes through the guard and the permission policy in the loop.
 * - Forced tool choice is not used (the current models reject it): tools are offered with `auto` and the prompt
 *   says to answer with one tool call. If the model answers with prose or an unknown tool, that is passed on as
 *   a claim or as an unknown call, and the loop's code decides.
 * - Page and repo text reaches the model only through src/prompt.ts (fenced as data). Results of `read_file`
 *   are fenced the same way before they go back to the model.
 * - Cost is computed from `usage` token counts (src/adapters/pricing.ts) and returned as `usageUsdMicros`.
 *   If the reply names a model other than the one asked for, the price of the model that answered is used.
 * - No network call is made here unless a real client is passed in. Tests pass a stub.
 */

import { renderDataBlock, buildActPrompt, buildDecidePrompt } from '../prompt';
import { PolicyDeniedError, ToolError } from '../errors';
import { usageToUsdMicros, type TokenUsage } from './pricing';
import type { ActInput, ActProposal, Agent, AgentTurn, DecideChoice, DecideInput, IdSource, UsdMicros } from '../types';

/** The slice of the SDK this adapter needs. `new Anthropic()` satisfies it. */
export interface MessagesClient {
  messages: { create(params: Record<string, unknown>): Promise<ModelReply> };
}

export interface ModelReply {
  readonly model?: string;
  readonly stop_reason?: string | null;
  readonly content: readonly ContentBlock[];
  readonly usage: TokenUsage;
}

export type ContentBlock =
  | { readonly type: 'text'; readonly text: string }
  | { readonly type: 'tool_use'; readonly id: string; readonly name: string; readonly input: unknown }
  | { readonly type: string; readonly [k: string]: unknown };

export interface ClaudeAgentOptions {
  readonly client: MessagesClient;
  readonly ids: IdSource;
  /** Default: the current Opus. Any id in MODEL_PRICES works. */
  readonly model?: string;
  readonly maxTokens?: number;
  /** low | medium | high | xhigh | max. Default medium. */
  readonly effort?: 'low' | 'medium' | 'high' | 'xhigh' | 'max';
  /** `act` may read files before it edits. At most this many model turns per call. Default 4. */
  readonly maxTurnsPerAct?: number;
  /** Hard stop for one `act` call, in micro-USD. When reached, no further turn is started. */
  readonly maxUsdMicrosPerCall?: UsdMicros;
}

export const DEFAULT_MODEL = 'claude-opus-5-5';

const CHOOSE_TOOL = {
  name: 'choose_violation',
  description: 'Choose the one violation to fix next. The key must be copied exactly from the candidate list.',
  strict: true,
  input_schema: {
    type: 'object',
    properties: { violationKey: { type: 'string' } },
    required: ['violationKey'],
    additionalProperties: false,
  },
} as const;

const DONE_TOOL = {
  name: 'declare_done',
  description: 'Say that nothing more can be done. This is only a note: it does not end the run.',
  strict: true,
  input_schema: {
    type: 'object',
    properties: { message: { type: 'string' } },
    required: ['message'],
    additionalProperties: false,
  },
} as const;

const EDIT_TOOL = {
  name: 'edit',
  description:
    'Replace text in files on the working branch. Each find string must occur exactly once in its file. Use the sandbox id and working branch from the user message.',
  strict: true,
  input_schema: {
    type: 'object',
    properties: {
      sandboxId: { type: 'string' },
      branch: { type: 'string' },
      summary: { type: 'string', description: 'One line, at most 120 characters.' },
      edits: {
        type: 'array',
        items: {
          type: 'object',
          properties: { path: { type: 'string' }, find: { type: 'string' }, replace: { type: 'string' } },
          required: ['path', 'find', 'replace'],
          additionalProperties: false,
        },
      },
    },
    required: ['sandboxId', 'branch', 'summary', 'edits'],
    additionalProperties: false,
  },
} as const;

const READ_TOOL = {
  name: 'read_file',
  description: 'Read one source file from the working branch, to see its exact text before editing.',
  strict: true,
  input_schema: {
    type: 'object',
    properties: { path: { type: 'string' } },
    required: ['path'],
    additionalProperties: false,
  },
} as const;

export class ClaudeAgent implements Agent {
  private readonly model: string;
  private readonly maxTokens: number;
  private readonly effort: NonNullable<ClaudeAgentOptions['effort']>;
  private readonly maxTurns: number;
  private readonly callCap: number | null;

  constructor(private readonly o: ClaudeAgentOptions) {
    this.model = o.model ?? DEFAULT_MODEL;
    this.maxTokens = o.maxTokens ?? 16_000;
    this.effort = o.effort ?? 'medium';
    this.maxTurns = o.maxTurnsPerAct ?? 4;
    this.callCap = o.maxUsdMicrosPerCall ?? null;
    usageToUsdMicros(this.model, { input_tokens: 0, output_tokens: 0 }); // fail at construction if the model has no price
  }

  private request(system: string, messages: unknown[], tools: readonly unknown[]): Promise<ModelReply> {
    return this.o.client.messages.create({
      model: this.model,
      max_tokens: this.maxTokens,
      output_config: { effort: this.effort },
      system,
      tools,
      tool_choice: { type: 'auto' },
      messages,
    });
  }

  async decide(input: DecideInput): Promise<AgentTurn<DecideChoice>> {
    const { system, user } = buildDecidePrompt(input, this.o.ids);
    const reply = await this.request(system, [{ role: 'user', content: user }], [CHOOSE_TOOL, DONE_TOOL]);
    const usageUsdMicros = this.costOf(reply);
    const use = reply.content.find((b): b is Extract<ContentBlock, { type: 'tool_use' }> => b.type === 'tool_use');
    if (use?.name === 'choose_violation' && typeof (use.input as { violationKey?: unknown })?.violationKey === 'string') {
      return { output: { kind: 'choose', violationKey: (use.input as { violationKey: string }).violationKey }, usageUsdMicros };
    }
    // Anything else (done, prose, a refusal, an unknown tool) is a claim. The loop records it and spends the step.
    return { output: { kind: 'declare_done', message: describe(reply, use) }, usageUsdMicros };
  }

  async act(input: ActInput): Promise<AgentTurn<ActProposal>> {
    const { readFile, ...rest } = input;
    const { system, user } = buildActPrompt(rest, [], this.o.ids);
    const messages: unknown[] = [{ role: 'user', content: user }];
    let spent = 0;

    for (let turn = 1; turn <= this.maxTurns; turn++) {
      const reply = await this.request(system, messages, [EDIT_TOOL, READ_TOOL, DONE_TOOL]);
      spent += this.costOf(reply);
      const uses = reply.content.filter((b): b is Extract<ContentBlock, { type: 'tool_use' }> => b.type === 'tool_use');

      const edit = uses.find((u) => u.name === 'edit');
      if (edit) return { output: { kind: 'tool_call', call: { tool: 'edit', args: edit.input } }, usageUsdMicros: spent };

      const reads = uses.filter((u) => u.name === 'read_file');
      const other = uses.find((u) => u.name !== 'read_file' && u.name !== 'declare_done');
      if (other) return { output: { kind: 'tool_call', call: { tool: other.name, args: other.input } }, usageUsdMicros: spent };
      if (reads.length === 0 || turn === this.maxTurns || (this.callCap !== null && spent >= this.callCap)) {
        return { output: { kind: 'declare_done', message: describe(reply, uses[0]) }, usageUsdMicros: spent };
      }

      messages.push({ role: 'assistant', content: reply.content });
      const fence = this.o.ids.nonce();
      const results = [];
      for (const r of reads) {
        let content: string;
        let isError = false;
        try {
          const path = (r.input as { path?: unknown })?.path;
          if (typeof path !== 'string') throw new ToolError('read', 'FILE_NOT_FOUND', 'read_file needs a path', false);
          content = renderDataBlock([await readFile(path)], fence);
        } catch (e) {
          // A denial is remembered by the guard and ends the run; the model just sees that the read failed.
          isError = true;
          content = e instanceof PolicyDeniedError ? 'That read is not permitted.' : e instanceof ToolError ? `Read failed: ${e.code}` : 'Read failed.';
        }
        results.push({ type: 'tool_result', tool_use_id: r.id, content, ...(isError ? { is_error: true } : {}) });
      }
      messages.push({ role: 'user', content: results });
    }
    return { output: { kind: 'declare_done', message: 'no edit was proposed' }, usageUsdMicros: spent };
  }

  private costOf(reply: ModelReply): number {
    const answered = typeof reply.model === 'string' && reply.model.length > 0 ? reply.model : this.model;
    return usageToUsdMicros(answered, reply.usage);
  }
}

function describe(reply: ModelReply, use: Extract<ContentBlock, { type: 'tool_use' }> | undefined): string {
  if (reply.stop_reason === 'refusal') return 'the model declined this request';
  if (use?.name === 'declare_done' && typeof (use.input as { message?: unknown })?.message === 'string') {
    return (use.input as { message: string }).message.slice(0, 500);
  }
  return 'the model did not choose a tool';
}
