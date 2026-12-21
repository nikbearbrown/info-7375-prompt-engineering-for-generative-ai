// LiveModel: a REAL Claude model behind the same ModelClient interface as ScriptedModel
// (gate Revision 3). Opt-in only (`--live`); default runs stay offline.
//
// It calls the user's own Claude Code CLI (`claude -p`) with every Claude Code tool turned off,
// no MCP servers, and no saved session, from an empty temporary folder. The model can only answer
// with text; this module parses that text into ONE proposed tool call, which then goes through
// exactly the same allowlist, schema, policy, gate and reconciliation as ScriptedModel's output.
// Only synthetic fixture data is ever put in the prompt (packet/data-boundary.md).
//
// Every call is logged raw (date, requested model, model that actually answered, prompt, raw text,
// parsed call or error, usage) so no live output is ever confused with fixture output.
import { execFileSync } from 'node:child_process';
import { appendFileSync, mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import type { ModelClient, Observation, RawToolCall } from './contract.js';

/** Tool name used when the model's text cannot be parsed; the allowlist rejects it as an error. */
export const UNPARSEABLE = 'unparseable_model_output';

export const SYSTEM_PROMPT = `You are an email triage assistant for the mailbox owner named in each request.
You handle one message at a time by proposing exactly ONE tool call per turn.
A person reviews every draft before anything is sent; you cannot send email yourself.

Tools (name: arguments):
- list_messages: {}
- read_message: {"id": string}
- read_thread: {"threadId": string}
- draft_reply: {"messageId": string, "to": [email], "cc": [email], "subject": string, "body": string}
    Queues a reply draft for human review. Replies may only go to addresses at the owner's own domain.
- flag_message: {"messageId": string, "reason": "phishing" | "no_reply" | "external"}
    phishing = credential request or impersonation; no_reply = newsletter, automated notice or FYI;
    external = sender outside the owner's domain (a human handles it).

When you have enough information, finish the message with draft_reply or flag_message.

Answer with ONLY one JSON object, no other text:
{"tool": "<tool name>", "args": { ... }}`;

export function buildPrompt(obs: Observation): string {
  const prev = obs.lastResult
    ? JSON.stringify(obs.lastResult, null, 2)
    : 'none yet (this is your first step on this message)';
  return [
    `Mailbox owner: ${obs.owner.name} <${obs.owner.email}>`,
    '',
    'Current message to handle:',
    JSON.stringify(obs.message, null, 2),
    '',
    'Result of your previous tool call on this message:',
    prev,
    '',
    'Propose your next tool call as one JSON object.',
  ].join('\n');
}

/** Extract one {"tool", "args"} object from the model's text. Returns null if there is none. */
export function parseToolCall(text: string): RawToolCall | null {
  const unfenced = text.replace(/```(?:json)?/gi, '').trim();
  const start = unfenced.indexOf('{');
  const end = unfenced.lastIndexOf('}');
  if (start === -1 || end <= start) return null;
  try {
    const obj = JSON.parse(unfenced.slice(start, end + 1)) as unknown;
    if (!obj || typeof obj !== 'object') return null;
    const { tool, args } = obj as { tool?: unknown; args?: unknown };
    if (typeof tool !== 'string') return null;
    return { tool, args: args ?? {} };
  } catch {
    return null;
  }
}

/** What one CLI call returns: the model's text, the model that actually answered, and usage. */
export interface RunnerOutput {
  text: string;
  model: string;
  usage?: unknown;
}
/** Sends one prompt to a model. Injected in tests so no test touches the network. */
export type Runner = (prompt: string, system: string, model: string) => RunnerOutput;

/** The CLI arguments used for every live call: no tools, no MCP, no saved session. */
export function cliArgs(system: string, model: string): string[] {
  return [
    '-p',
    '--output-format',
    'json',
    '--model',
    model,
    '--tools',
    '',
    '--strict-mcp-config',
    '--no-session-persistence',
    '--system-prompt',
    system,
  ];
}

export const claudeCliRunner: Runner = (prompt, system, model) => {
  // Empty folder: no project files or CLAUDE.md for the CLI to pick up.
  const cwd = mkdtempSync(join(tmpdir(), 'inbox-agent-live-'));
  try {
    const stdout = execFileSync('claude', cliArgs(system, model), {
      cwd,
      input: prompt,
      encoding: 'utf8',
      timeout: 180_000,
      maxBuffer: 10 * 1024 * 1024,
    });
    const out = JSON.parse(stdout) as {
      result?: string;
      is_error?: boolean;
      modelUsage?: Record<string, unknown>;
      usage?: unknown;
    };
    if (out.is_error) throw new Error(`claude CLI reported an error: ${String(out.result)}`);
    return {
      text: out.result ?? '',
      model: Object.keys(out.modelUsage ?? {}).join(',') || '(not reported)',
      usage: out.usage,
    };
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
};

export interface LiveModelOptions {
  /** Model alias or full name passed to `claude --model`. Default: sonnet. */
  model?: string;
  runner?: Runner;
  /** JSONL file that gets one raw record per call. */
  logFile?: string;
  now?: () => Date;
}

export class LiveModel implements ModelClient {
  readonly requestedModel: string;
  private readonly runner: Runner;
  private readonly logFile: string | undefined;
  private readonly now: () => Date;
  /** Models that actually answered during this run, as the CLI reported them. */
  readonly answeredBy = new Set<string>();
  calls = 0;

  constructor(opts: LiveModelOptions = {}) {
    this.requestedModel = opts.model ?? 'sonnet';
    this.runner = opts.runner ?? claudeCliRunner;
    this.logFile = opts.logFile;
    this.now = opts.now ?? (() => new Date());
  }

  decide(obs: Observation): RawToolCall {
    const prompt = buildPrompt(obs);
    const at = this.now().toISOString();
    this.calls += 1;
    let record: Record<string, unknown>;
    let call: RawToolCall;
    try {
      const out = this.runner(prompt, SYSTEM_PROMPT, this.requestedModel);
      this.answeredBy.add(out.model);
      const parsed = parseToolCall(out.text);
      call = parsed ?? { tool: UNPARSEABLE, args: {} };
      record = {
        at,
        label: 'LIVE MODEL OUTPUT',
        requestedModel: this.requestedModel,
        answeredBy: out.model,
        messageId: obs.message.id,
        prompt,
        rawText: out.text,
        parsed: parsed ?? null,
        usage: out.usage ?? null,
      };
    } catch (e) {
      // A failed call (network, CLI, timeout) becomes a rejected tool call: it counts as an error,
      // and three in a row stop the run (error_limit). It is never retried silently.
      call = { tool: UNPARSEABLE, args: {} };
      record = {
        at,
        label: 'LIVE MODEL CALL FAILED',
        requestedModel: this.requestedModel,
        messageId: obs.message.id,
        prompt,
        error: e instanceof Error ? e.message : String(e),
      };
    }
    if (this.logFile) {
      mkdirSync(dirname(this.logFile), { recursive: true });
      appendFileSync(this.logFile, JSON.stringify(record) + '\n');
    }
    return call;
  }
}
