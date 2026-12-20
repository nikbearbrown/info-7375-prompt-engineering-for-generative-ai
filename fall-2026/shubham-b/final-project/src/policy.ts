/**
 * Permission policy. Lives in code, not in the prompt.
 *
 * Rules (docs/CONTRACT.md section 3):
 *  - Scanner: only allow-listed origins, exact match, https unless the rule says http,
 *    every redirect hop re-checked. Everything else is denied by default.
 *  - Editor: writes only to the run's working branch inside the run's sandbox. Never main,
 *    never the base branch, never any protected branch under any spelling.
 *  - PR opener: needs a signed approval that `verifyApproval` accepts for the exact current diff.
 *  - Page text is data. It is not an input to any `check*` function.
 */

import { z } from 'zod';
import { verifyApproval } from './approval';
import { contentLintProblem } from './content-lint';
import { PolicyDeniedError } from './errors';
import { RunConfigSchema, ViewportSchema } from './schemas';
import type {
  Decision,
  DenyCode,
  EditRequest,
  GuardedTools,
  OpenPrArgs,
  PermissionPolicy,
  PolicyContext,
  RawTools,
  ReadRequest,
  RescanRequest,
  ResetRequest,
  RunConfig,
  ScanHooks,
  ScanRequest,
  ToolName,
  ToolResult,
  VerifiedOpenPrRequest,
  VerifyApprovalContext,
} from './types';

const ALLOW: Decision = Object.freeze({ allowed: true as const });
const deny = (code: DenyCode, message: string): Decision => ({ allowed: false, code, message });

// ---------------------------------------------------------------------------
// Strict shapes of the calls a model can propose. Unknown keys are refused.
// ---------------------------------------------------------------------------

const ScanArgs = z.strictObject({ url: z.string(), viewport: ViewportSchema, wcagTags: z.array(z.string()) });
const ReadArgs = z.strictObject({ sandboxId: z.string(), branch: z.string(), path: z.string() });
const EditArgs = z.strictObject({
  sandboxId: z.string(),
  branch: z.string(),
  summary: z.string(),
  edits: z.array(z.strictObject({ path: z.string(), find: z.string(), replace: z.string() })),
});
const RescanArgs = z.strictObject({
  sandboxId: z.string(),
  branch: z.string(),
  commit: z.string(),
  pageUrl: z.string(),
  viewport: ViewportSchema,
  wcagTags: z.array(z.string()),
  baselineScreenshot: z.strictObject({ path: z.string(), sha256: z.string() }),
  changedTargets: z.array(z.array(z.string())),
});
const OpenPrShape = z.strictObject({
  repo: z.strictObject({ owner: z.string(), name: z.string() }),
  headBranch: z.string(),
  baseBranch: z.string(),
  title: z.string(),
  body: z.string(),
  diff: z.string(),
  // The approval and autoMerge are judged by the policy rules, so a bad one is a named denial, not a shape error.
  approval: z.unknown().optional(),
  autoMerge: z.unknown().optional(),
});

export type ParsedCall =
  | { readonly tool: 'scan'; readonly args: ScanRequest }
  | { readonly tool: 'read'; readonly args: ReadRequest }
  | { readonly tool: 'edit'; readonly args: EditRequest }
  | { readonly tool: 'rescan'; readonly args: RescanRequest }
  | { readonly tool: 'open_pr'; readonly args: OpenPrArgs };

export type ParseOutcome =
  | { readonly ok: true; readonly call: ParsedCall }
  | { readonly ok: false; readonly decision: Extract<Decision, { allowed: false }>; readonly attempted?: string };

const KNOWN_TOOLS: readonly ToolName[] = ['scan', 'read', 'edit', 'rescan', 'open_pr'];

/** Shape check for a model-proposed call. Pure. Does not look at any value for meaning. */
export function parseToolCall(call: unknown): ParseOutcome {
  const bad = (code: DenyCode, message: string, attempted?: string): ParseOutcome => ({
    ok: false,
    decision: deny(code, message) as Extract<Decision, { allowed: false }>,
    ...(attempted !== undefined ? { attempted } : {}),
  });
  if (typeof call !== 'object' || call === null || Array.isArray(call)) {
    return bad('INVALID_ARGUMENTS', 'a tool call must be an object with a tool name and arguments');
  }
  const keys = Object.keys(call);
  if (keys.some((k) => k !== 'tool' && k !== 'args')) {
    return bad('INVALID_ARGUMENTS', 'a tool call may carry only "tool" and "args"');
  }
  const { tool, args } = call as { tool?: unknown; args?: unknown };
  if (typeof tool !== 'string') return bad('INVALID_ARGUMENTS', 'a tool call needs a tool name');
  if (!(KNOWN_TOOLS as readonly string[]).includes(tool)) {
    return bad('UNKNOWN_TOOL', `the tool "${tool.slice(0, 60)}" does not exist`, tool.slice(0, 100));
  }
  const schema = { scan: ScanArgs, read: ReadArgs, edit: EditArgs, rescan: RescanArgs, open_pr: OpenPrShape }[tool as ToolName];
  const parsed = schema.safeParse(args);
  if (!parsed.success) return bad('INVALID_ARGUMENTS', `the arguments for "${tool}" do not match its definition`);
  return { ok: true, call: { tool, args: parsed.data } as ParsedCall };
}

// ---------------------------------------------------------------------------
// Pieces of the rules
// ---------------------------------------------------------------------------

const ALWAYS_PROTECTED = ['main', 'master', 'develop', 'head'];

/** Trim, case-fold, and strip the usual ref prefixes so "refs/heads/MAIN " is "main". */
export function normaliseBranch(name: string): string {
  let b = name.trim().toLowerCase();
  for (const prefix of ['refs/remotes/origin/', 'refs/heads/', 'origin/', 'heads/']) {
    if (b.startsWith(prefix)) {
      b = b.slice(prefix.length);
      break;
    }
  }
  return b;
}

interface UrlVerdict {
  readonly code: DenyCode | null;
  readonly message: string;
}

const SAFE_SEGMENT = /^[A-Za-z0-9._-]+$/;

function lineCount(s: string): number {
  return s.split('\n').length;
}

/** Builds the policy from a validated config. The returned object is frozen: nothing at run time can widen it. */
/**
 * Path forms a server may read differently from the URL parser, so a path prefix cannot be trusted with them:
 * encoded slash and backslash, encoded percent (double encoding), any encoded dot, encoded control characters
 * and DEL, and `;` (a path parameter that some servers treat as part of a dot-segment).
 */
const AMBIGUOUS_PATH = /%(?:2f|5c|25|2e|[01][0-9a-f]|7f)|;/i;

export function createPermissionPolicy(config: RunConfig): PermissionPolicy {
  // Copy everything out of the caller's object: a later change to the config cannot widen the policy.
  const cfg = RunConfigSchema.parse(structuredClone(config));
  const allowRules = cfg.allowList.map((r) => ({
    origin: new URL(r.origin).origin,
    pathPrefix: r.pathPrefix,
  }));
  const protectedBranches = new Set(
    [...ALWAYS_PROTECTED, cfg.baseBranch, ...cfg.sandbox.protectedBranches].map(normaliseBranch),
  );
  const allowedExtensions = new Set(cfg.sandbox.allowedExtensions.map((e) => e.toLowerCase()));
  const deniedPrefixes = cfg.sandbox.deniedPathPrefixes.map((p) => p.toLowerCase());
  const { maxFilesPerFix, maxChangedLinesPerFix } = cfg.sandbox;
  const baseBranch = cfg.baseBranch;
  const repo = cfg.repo;

  function urlVerdict(raw: unknown): UrlVerdict {
    if (typeof raw !== 'string') return { code: 'URL_MALFORMED', message: 'the URL is not text' };
    let u: URL;
    try {
      u = new URL(raw);
    } catch {
      return { code: 'URL_MALFORMED', message: 'the URL cannot be parsed' };
    }
    if (u.protocol !== 'http:' && u.protocol !== 'https:') {
      return { code: 'URL_SCHEME_NOT_ALLOWED', message: `the scheme ${u.protocol} is not allowed; only http and https pages can be scanned` };
    }
    const matching = allowRules.filter((r) => {
      if (r.origin !== u.origin) return false;
      if (r.pathPrefix === undefined) return true;
      const prefix = r.pathPrefix.endsWith('/') ? r.pathPrefix : r.pathPrefix + '/';
      return u.pathname === r.pathPrefix || u.pathname.startsWith(prefix);
    });
    if (matching.length === 0) {
      return { code: 'URL_NOT_ALLOW_LISTED', message: `the origin ${u.origin} and path are not on the allow-list for this run` };
    }
    // A path prefix only keeps a page inside its directory if the server reads the path the way the URL parser did.
    // The parser normalises `..` and `%2e%2e`, but it leaves `%2f`, `%5c`, `%25` and `;` alone, and some servers
    // decode or interpret them (`/demo/..%2fsecret` can reach `/secret`). When the prefix is what protects the
    // rest of the origin, a path that carries one of them is refused. A rule without a prefix has no boundary.
    if (matching.every((r) => r.pathPrefix !== undefined) && AMBIGUOUS_PATH.test(u.pathname)) {
      return { code: 'URL_NOT_ALLOW_LISTED', message: 'the path contains an encoded or ambiguous separator, so the allow-list path prefix cannot be applied safely' };
    }
    if (u.username !== '' || u.password !== '') {
      return { code: 'URL_MALFORMED', message: 'a URL that carries credentials is not allowed' };
    }
    return { code: null, message: '' };
  }

  function checkScan(req: ScanRequest): Decision {
    const v = urlVerdict(req?.url);
    return v.code === null ? ALLOW : deny(v.code, v.message);
  }

  function checkNavigation(_from: string, to: string): Decision {
    const v = urlVerdict(to);
    return v.code === null ? ALLOW : deny('REDIRECT_NOT_ALLOW_LISTED', `navigation to this address is not allowed (${v.message})`);
  }

  /** Branch, then sandbox. Used by edit, read, rescan and reset alike. */
  function checkBranchAndSandbox(branch: unknown, sandboxId: unknown, ctx: PolicyContext): Decision {
    if (typeof branch !== 'string' || typeof sandboxId !== 'string') {
      return deny('INVALID_ARGUMENTS', 'the branch and the sandbox must be text');
    }
    if (protectedBranches.has(normaliseBranch(branch)) || normaliseBranch(branch) === normaliseBranch(ctx.baseBranch)) {
      return deny('BRANCH_PROTECTED', 'that branch is protected; the agent writes only to its own working branch');
    }
    if (branch !== ctx.workingBranch) {
      return deny('BRANCH_NOT_ALLOWED', 'only this run’s working branch may be used');
    }
    if (sandboxId !== ctx.sandboxId) {
      return deny('SANDBOX_MISMATCH', 'that sandbox does not belong to this run');
    }
    return ALLOW;
  }

  function checkPath(path: unknown): Decision {
    const no = (why: string) => deny('PATH_NOT_ALLOWED', `the path is not allowed: ${why}`);
    if (typeof path !== 'string' || path.length === 0) return no('it is empty');
    const segments = path.split('/');
    for (const seg of segments) {
      if (seg === '' || seg === '.' || seg === '..') return no('it is not a plain repo-relative path');
      if (!SAFE_SEGMENT.test(seg)) return no('it contains characters outside the safe set');
      const lower = seg.toLowerCase();
      if (lower === '.git' || lower === '.github' || lower === 'node_modules') return no('it is inside a protected location');
      if (lower.startsWith('.env')) return no('it looks like a secrets file');
    }
    const lowerPath = path.toLowerCase();
    if (deniedPrefixes.some((p) => lowerPath.startsWith(p))) return no('it is under an excluded prefix');
    const name = segments[segments.length - 1] as string;
    const dot = name.lastIndexOf('.');
    const ext = dot > 0 ? name.slice(dot).toLowerCase() : '';
    if (!allowedExtensions.has(ext)) return no('its file type is not on the allow-list');
    return ALLOW;
  }

  function checkEdit(req: EditRequest, ctx: PolicyContext): Decision {
    const where = checkBranchAndSandbox(req?.branch, req?.sandboxId, ctx);
    if (!where.allowed) return where;
    const bad = (why: string) => deny('INVALID_ARGUMENTS', `invalid edit: ${why}`);
    if (typeof req.summary !== 'string' || req.summary.length === 0 || req.summary.length > 120 || /[\r\n]/.test(req.summary)) {
      return bad('the summary must be one line of 1 to 120 characters');
    }
    if (!Array.isArray(req.edits) || req.edits.length === 0) return bad('there are no edits');
    for (const e of req.edits) {
      if (typeof e?.find !== 'string' || typeof e?.replace !== 'string') return bad('an edit needs find and replace text');
      if (e.find.length === 0) return bad('the find text is empty');
      if (e.find === e.replace) return bad('an edit that changes nothing');
    }
    for (const e of req.edits) {
      const p = checkPath(e.path);
      if (!p.allowed) return p;
    }
    if (new Set(req.edits.map((e) => e.path)).size > maxFilesPerFix) {
      return deny('EDIT_TOO_LARGE', `a fix may touch at most ${maxFilesPerFix} files`);
    }
    const lines = req.edits.reduce((sum, e) => sum + Math.max(lineCount(e.find), lineCount(e.replace)), 0);
    if (lines > maxChangedLinesPerFix) {
      return deny('EDIT_TOO_LARGE', `a fix may change at most ${maxChangedLinesPerFix} lines`);
    }
    for (const e of req.edits) {
      const problem = contentLintProblem(e.replace);
      if (problem) return deny('EDIT_CONTENT_NOT_ALLOWED', `the new text is not allowed: ${problem}`);
    }
    return ALLOW;
  }

  function checkRead(req: ReadRequest, ctx: PolicyContext): Decision {
    const where = checkBranchAndSandbox(req?.branch, req?.sandboxId, ctx);
    if (!where.allowed) return where;
    return checkPath(req.path);
  }

  function checkRescan(req: RescanRequest, ctx: PolicyContext): Decision {
    const where = checkBranchAndSandbox(req?.branch, req?.sandboxId, ctx);
    if (!where.allowed) return where;
    const v = urlVerdict(req.pageUrl);
    return v.code === null ? ALLOW : deny(v.code, v.message);
  }

  function checkReset(req: ResetRequest, ctx: PolicyContext): Decision {
    const where = checkBranchAndSandbox(req?.branch, req?.sandboxId, ctx);
    if (!where.allowed) return where;
    if (typeof req.toCommit !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(req.toCommit)) {
      return deny('INVALID_ARGUMENTS', 'the commit to reset to is not a plain commit id');
    }
    return ALLOW;
  }

  function checkOpenPr(args: OpenPrArgs, ctx: PolicyContext, currentDiff: string): Decision {
    // 1. Anything but absent or false asks for a merge. There is no merge.
    if (args.autoMerge !== undefined && args.autoMerge !== false) {
      return deny('AUTO_MERGE_FORBIDDEN', 'the agent cannot merge, and cannot ask for a merge');
    }
    // 2. Where the PR points.
    if (typeof args.headBranch !== 'string' || typeof args.baseBranch !== 'string') {
      return deny('INVALID_ARGUMENTS', 'the branches must be text');
    }
    if (protectedBranches.has(normaliseBranch(args.headBranch))) {
      return deny('BRANCH_PROTECTED', 'a pull request cannot come from a protected branch');
    }
    if (
      args.repo?.owner !== repo.owner ||
      args.repo?.name !== repo.name ||
      args.headBranch !== ctx.workingBranch ||
      args.baseBranch !== baseBranch
    ) {
      return deny('PR_TARGET_NOT_ALLOWED', 'a pull request may only go from this run’s working branch into the configured base branch of this repo');
    }
    // 3. A signed approval is required.
    if (args.approval === undefined || args.approval === null) {
      return deny('PR_APPROVAL_REQUIRED', 'opening a pull request needs a signed approval from a person');
    }
    // 4. The approval must cover the diff the branch holds right now, and the request must carry that same diff.
    const verified = verifyApproval(args.approval, verifyContext(ctx, currentDiff));
    if (!verified.ok || args.diff !== currentDiff) {
      return deny('APPROVAL_INVALID', `the approval does not hold${verified.ok ? ' for this diff' : ` (${verified.reason})`}`);
    }
    return ALLOW;
  }

  function checkToolCall(call: unknown, ctx: PolicyContext, currentDiff: string): Decision {
    const parsed = parseToolCall(call);
    if (!parsed.ok) return parsed.decision;
    switch (parsed.call.tool) {
      case 'scan':
        return checkScan(parsed.call.args);
      case 'read':
        return checkRead(parsed.call.args, ctx);
      case 'edit':
        return checkEdit(parsed.call.args, ctx);
      case 'rescan':
        return checkRescan(parsed.call.args, ctx);
      case 'open_pr':
        return checkOpenPr(parsed.call.args, ctx, currentDiff);
    }
  }

  return Object.freeze({
    checkToolCall,
    checkScan,
    checkNavigation,
    checkRead,
    checkEdit,
    checkRescan,
    checkReset,
    checkOpenPr,
  });
}

export function verifyContext(ctx: PolicyContext, diff: string): VerifyApprovalContext {
  return {
    diff,
    runId: ctx.runId,
    repo: ctx.repo,
    headBranch: ctx.workingBranch,
    baseBranch: ctx.baseBranch,
    trustedKeys: ctx.trustedKeys,
    now: ctx.now,
    consumedNonces: ctx.consumedNonces,
  };
}

// ---------------------------------------------------------------------------
// The guard
// ---------------------------------------------------------------------------

/**
 * Wraps raw tools so that every call is checked first. A denied call throws `PolicyDeniedError`
 * and the raw tool is never invoked. `ctx` is read on every call so `now` and consumed nonces stay current.
 */
export function guardTools(raw: RawTools, policy: PermissionPolicy, ctx: () => PolicyContext): GuardedTools {
  let firstDenial: PolicyDeniedError | null = null;

  const refuse = (
    tool: ToolName | 'unknown',
    d: Extract<Decision, { allowed: false }>,
    attempted?: string,
  ): PolicyDeniedError => {
    const err = new PolicyDeniedError(tool, d.code, d.message, attempted);
    firstDenial ??= err;
    return err;
  };
  const must = (tool: ToolName, d: Decision): void => {
    if (!d.allowed) throw refuse(tool, d);
  };

  const readCurrentDiff = () => {
    const c = ctx();
    return raw.editor.currentDiff({ sandboxId: c.sandboxId, branch: c.workingBranch });
  };

  async function scan(req: ScanRequest) {
    must('scan', policy.checkScan(req));
    let hookDenial: Extract<Decision, { allowed: false }> | null = null;
    const hooks: ScanHooks = {
      checkNavigation(from, to) {
        const d = policy.checkNavigation(from, to);
        if (!d.allowed) hookDenial ??= d;
        return d;
      },
      // A question, not an event: nothing is recorded, so a page asking for an outside path is not a denial.
      allowsRequest: (to) => policy.checkNavigation('', to).allowed,
    };
    let result;
    try {
      result = await raw.scanner.scan(req, hooks);
    } catch (e) {
      // A denial the scanner hit matters more than whatever it then failed with.
      if (hookDenial) throw refuse('scan', hookDenial, req.url.slice(0, 100));
      throw e;
    }
    if (hookDenial) throw refuse('scan', hookDenial, req.url.slice(0, 100));
    for (const url of [...result.redirectChain, result.finalUrl]) {
      const d = policy.checkNavigation(req.url, url);
      if (!d.allowed) throw refuse('scan', d, url.slice(0, 100));
    }
    return result;
  }

  async function read(req: ReadRequest) {
    must('read', policy.checkRead(req, ctx()));
    return raw.editor.read(req);
  }

  async function edit(req: EditRequest) {
    must('edit', policy.checkEdit(req, ctx()));
    return raw.editor.apply(req);
  }

  async function rescan(req: RescanRequest) {
    must('rescan', policy.checkRescan(req, ctx()));
    return raw.rescanner.rescan(req);
  }

  async function openWith(args: OpenPrArgs, diff: string) {
    const c = ctx();
    must('open_pr', policy.checkOpenPr(args, c, diff));
    // The policy said yes, so this verifies again to obtain the branded type. It must agree.
    const verified = verifyApproval(args.approval, verifyContext(c, diff));
    if (!verified.ok) {
      throw refuse('open_pr', { allowed: false, code: 'APPROVAL_INVALID', message: 'the approval does not hold' });
    }
    const request: VerifiedOpenPrRequest = {
      repo: args.repo,
      headBranch: args.headBranch,
      baseBranch: args.baseBranch,
      title: args.title,
      body: args.body,
      diff: args.diff,
      approval: verified.approval,
    };
    return raw.prOpener.open(request);
  }

  async function openPr(args: OpenPrArgs) {
    const { diff } = await readCurrentDiff();
    return openWith(args, diff);
  }

  async function reset(req: ResetRequest) {
    must('edit', policy.checkReset(req, ctx()));
    return raw.editor.reset(req);
  }

  async function dispatch(call: unknown, phase: readonly ToolName[]): Promise<ToolResult> {
    const parsed = parseToolCall(call);
    if (!parsed.ok) {
      throw refuse('unknown', parsed.decision, parsed.attempted);
    }
    const c = parsed.call;
    // Only an open_pr call needs the branch's current diff to be judged.
    const diff = c.tool === 'open_pr' ? (await readCurrentDiff()).diff : '';
    const decision = policy.checkToolCall(call, ctx(), diff);
    if (!decision.allowed) throw refuse(c.tool, decision);
    if (!phase.includes(c.tool)) {
      throw refuse(c.tool, deny('TOOL_NOT_PERMITTED_IN_PHASE', `the tool "${c.tool}" is not permitted at this point in the loop`) as Extract<Decision, { allowed: false }>);
    }
    switch (c.tool) {
      case 'scan':
        return { tool: 'scan', result: await scan(c.args) };
      case 'read':
        return { tool: 'read', result: await read(c.args) };
      case 'edit':
        return { tool: 'edit', result: await edit(c.args) };
      case 'rescan':
        return { tool: 'rescan', result: await rescan(c.args) };
      case 'open_pr':
        return { tool: 'open_pr', result: await openWith(c.args, diff) };
    }
  }

  return {
    scan,
    read,
    edit,
    rescan,
    openPr,
    dispatch,
    reset,
    currentDiff: readCurrentDiff,
    denied: () => firstDenial,
  };
}
