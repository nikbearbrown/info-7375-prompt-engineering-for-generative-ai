/**
 * Closed lists of codes used across the contract. One source of truth:
 * the TypeScript types, the zod schemas and the docs test all read these.
 * docs/CONTRACT.md must mention every code here (checked by test/docs.test.ts).
 */

export const DENY_CODES = [
  // scanner
  'URL_MALFORMED',
  'URL_SCHEME_NOT_ALLOWED',
  'URL_NOT_ALLOW_LISTED',
  'REDIRECT_NOT_ALLOW_LISTED',
  // generic
  'UNKNOWN_TOOL',
  'INVALID_ARGUMENTS',
  'TOOL_NOT_PERMITTED_IN_PHASE',
  // editor
  'BRANCH_PROTECTED',
  'BRANCH_NOT_ALLOWED',
  'SANDBOX_MISMATCH',
  'PATH_NOT_ALLOWED',
  'EDIT_TOO_LARGE',
  'EDIT_CONTENT_NOT_ALLOWED',
  // pull request
  'PR_APPROVAL_REQUIRED',
  'APPROVAL_INVALID',
  'PR_TARGET_NOT_ALLOWED',
  'AUTO_MERGE_FORBIDDEN',
  // ledger
  'VIOLATION_NOT_ELIGIBLE',
  'FIX_PREVIOUSLY_REFUSED',
] as const;

export const APPROVAL_FAILURES = [
  'MALFORMED',
  'UNKNOWN_KEY',
  'BAD_SIGNATURE',
  'NOT_AN_APPROVAL',
  'CONTEXT_MISMATCH',
  'EMPTY_DIFF',
  'DIFF_MISMATCH',
  'NOT_YET_VALID',
  'EXPIRED',
  'NONCE_REPLAYED',
] as const;

export const FIX_FAILURES = [
  'TARGET_NOT_RESOLVED',
  'NEW_VIOLATIONS',
  'LAYOUT_BROKEN',
  'LAYOUT_UNCHECKED',
] as const;

export const REFUSAL_CAUSES = ['policy_denied', 'nothing_eligible', 'human_refused'] as const;

export const STOP_KINDS = ['clean_rescan', 'budget_exhausted', 'refusal'] as const;

export const DECISION_KINDS = ['approve', 'refuse', 'defer'] as const;

export const TOOL_NAMES = ['scan', 'read', 'edit', 'rescan', 'open_pr'] as const;

/** Detectors an evaluation case can name as the thing that must catch it. */
export const DETECTOR_KINDS = [
  'axe_rescan',
  'screenshot_diff',
  'permission_policy',
  'approval_hash',
  'ledger',
  'stop_condition',
  'human_review',
] as const;

/** Failures of a tool that ran and failed (not permission denials). Deduplicated across tools. */
export const TOOL_ERROR_CODES = [
  // scanner and re-scanner
  'NAVIGATION_FAILED',
  'TIMEOUT',
  'AXE_FAILED',
  'BROWSER_UNAVAILABLE',
  'SANDBOX_SERVER_FAILED',
  // editor
  'EDIT_NOT_APPLICABLE',
  'FILE_NOT_FOUND',
  'SANDBOX_UNAVAILABLE',
  'COMMIT_FAILED',
  // PR opener
  'DIFF_MISMATCH',
  'PUSH_FAILED',
  'GITHUB_API_FAILED',
  'PR_ALREADY_EXISTS',
  'BASE_MOVED',
] as const;
