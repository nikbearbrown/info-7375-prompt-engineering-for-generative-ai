import type { DenyCode, ToolErrorCode, ToolName } from './types';

/** Thrown by the guard before any raw tool is touched. The loop turns it into a `refusal` stop. */
export class PolicyDeniedError extends Error {
  override readonly name = 'PolicyDeniedError';
  constructor(
    readonly tool: ToolName | 'unknown',
    readonly code: DenyCode,
    message: string,
    /** The raw tool name or text that was refused, for the ledger. */
    readonly attempted?: string,
  ) {
    super(message);
  }
}

/** Thrown by a raw tool when it ran and failed. Never used for permission denials. */
export class ToolError extends Error {
  override readonly name = 'ToolError';
  constructor(
    readonly tool: ToolName,
    readonly code: ToolErrorCode,
    message: string,
    /** True if the same call could succeed later (timeout). Policy denials are never retryable. */
    readonly retryable: boolean,
  ) {
    super(message);
  }
}

