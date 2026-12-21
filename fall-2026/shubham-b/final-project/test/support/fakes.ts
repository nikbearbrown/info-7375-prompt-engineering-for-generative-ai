/**
 * In-memory fakes for every port. Pure logic: no browser, no network, no API key.
 * Every fake records its calls so tests can assert that something was NOT called.
 */
import type {
  Agent,
  AgentTurn,
  ActInput,
  ActProposal,
  BranchDiff,
  Clock,
  DecideChoice,
  DecideInput,
  EditRequest,
  EditResult,
  EditorTool,
  GateResponse,
  HumanGate,
  IdSource,
  Ledger,
  LedgerEntry,
  NewLedgerEntry,
  OpenPrResult,
  PrOpenerTool,
  ReadRequest,
  RescanRequest,
  RescanResult,
  RescannerTool,
  ResetRequest,
  ReviewPackage,
  ScanHooks,
  ScanRequest,
  ScanResult,
  ScannerTool,
  SignedDecision,
  VerifiedOpenPrRequest,
} from '../../src/types';
import { LedgerEntrySchema } from '../../src/schemas';
import { oracleHashDiff, signDecision, GATE_KEYS, type TestKeys } from './oracle';
import { NOW, untrusted } from './builders';

// --- time and ids -----------------------------------------------------------

export class FakeClock implements Clock {
  constructor(private current: Date = NOW) {}
  now(): Date {
    return new Date(this.current.getTime());
  }
  advance(ms: number): void {
    this.current = new Date(this.current.getTime() + ms);
  }
}

export class FakeIds implements IdSource {
  private counters = new Map<string, number>();
  private nonces = 0;
  next(prefix: string): string {
    const n = (this.counters.get(prefix) ?? 0) + 1;
    this.counters.set(prefix, n);
    return `${prefix}_${String(n).padStart(4, '0')}`;
  }
  nonce(): string {
    this.nonces += 1;
    return `fence${this.nonces}`;
  }
}

// --- ledger ------------------------------------------------------------------

export class InMemoryLedger implements Ledger {
  readonly entries: LedgerEntry[] = [];
  constructor(private readonly clock: Clock = new FakeClock()) {}

  async append(entry: NewLedgerEntry): Promise<LedgerEntry> {
    const full = {
      ...entry,
      schemaVersion: 1,
      seq: this.entries.length,
      ts: this.clock.now().toISOString(),
    } as LedgerEntry;
    // A fake that accepts garbage would hide contract bugs. Validate on the way in.
    const parsed = LedgerEntrySchema.parse(full);
    this.entries.push(parsed);
    return parsed;
  }

  async readAll(): Promise<readonly LedgerEntry[]> {
    return [...this.entries];
  }

  types(): string[] {
    return this.entries.map((e) => e.type);
  }

  ofType<T extends LedgerEntry['type']>(type: T): Extract<LedgerEntry, { type: T }>[] {
    return this.entries.filter((e): e is Extract<LedgerEntry, { type: T }> => e.type === type);
  }
}

// --- tools --------------------------------------------------------------------

export class FakeScanner implements ScannerTool {
  readonly calls: { req: ScanRequest; hooks: ScanHooks }[] = [];
  constructor(private readonly respond: (req: ScanRequest, hooks: ScanHooks, n: number) => ScanResult | Promise<ScanResult>) {}
  async scan(req: ScanRequest, hooks: ScanHooks): Promise<ScanResult> {
    this.calls.push({ req, hooks });
    return this.respond(req, hooks, this.calls.length);
  }
}

export class FakeRescanner implements RescannerTool {
  readonly calls: RescanRequest[] = [];
  constructor(private readonly respond: (req: RescanRequest, n: number) => RescanResult | Promise<RescanResult>) {}
  async rescan(req: RescanRequest): Promise<RescanResult> {
    this.calls.push(req);
    return this.respond(req, this.calls.length);
  }
}

/** Simulates a sandbox branch as a stack of per-fix diffs. */
export class FakeEditor implements EditorTool {
  readonly applyCalls: EditRequest[] = [];
  readonly readCalls: ReadRequest[] = [];
  readonly resetCalls: ResetRequest[] = [];
  readonly currentDiffCalls: { sandboxId: string; branch: string }[] = [];
  private commits: { commit: string; fixDiff: string }[] = [];
  private counter = 0;
  /** If set, `currentDiff` returns this instead of the real branch diff (simulates a change after approval). */
  tamperCurrentDiffWith: string | null = null;
  /** If set, the next `apply` throws this once, and writes nothing. */
  failNextApply: Error | null = null;
  readonly files = new Map<string, string>([['index.html', '<html><body><img src="logo.png"></body></html>']]);

  static diffFor(edits: EditRequest['edits']): string {
    return edits
      .map((e) => `--- a/${e.path}\n+++ b/${e.path}\n-${e.find}\n+${e.replace}\n`)
      .join('');
  }

  cumulativeDiff(): string {
    return this.commits.map((c) => c.fixDiff).join('');
  }

  headCommit(): string {
    return this.commits.length === 0 ? 'base0' : this.commits[this.commits.length - 1]!.commit;
  }

  async apply(req: EditRequest): Promise<EditResult> {
    this.applyCalls.push(req);
    if (this.failNextApply) {
      const err = this.failNextApply;
      this.failNextApply = null;
      throw err;
    }
    this.counter += 1;
    const commit = `c${this.counter}`;
    const fixDiff = FakeEditor.diffFor(req.edits);
    this.commits.push({ commit, fixDiff });
    const diff = this.cumulativeDiff();
    return {
      sandboxId: req.sandboxId,
      branch: req.branch,
      commit,
      baseCommit: 'base0',
      fixDiff,
      diff,
      diffHash: oracleHashDiff(diff),
      files: [...new Set(req.edits.map((e) => e.path))],
      changedLines: req.edits.length * 2,
    };
  }

  async read(req: ReadRequest) {
    this.readCalls.push(req);
    return untrusted(this.files.get(req.path) ?? '', `repo:${req.path}`);
  }

  async reset(req: ResetRequest): Promise<{ commit: string }> {
    this.resetCalls.push(req);
    if (req.toCommit === 'base0') this.commits = [];
    else {
      const i = this.commits.findIndex((c) => c.commit === req.toCommit);
      if (i >= 0) this.commits = this.commits.slice(0, i + 1);
    }
    return { commit: req.toCommit };
  }

  async currentDiff(req: { sandboxId: string; branch: string }): Promise<BranchDiff> {
    this.currentDiffCalls.push(req);
    const diff = this.tamperCurrentDiffWith ?? this.cumulativeDiff();
    return { commit: this.headCommit(), diff, diffHash: oracleHashDiff(diff) };
  }
}

export class FakePrOpener implements PrOpenerTool {
  readonly calls: VerifiedOpenPrRequest[] = [];
  /** If set, `open` throws this. The call is still recorded: the opener was reached. */
  failWith: Error | null = null;
  async open(req: VerifiedOpenPrRequest): Promise<OpenPrResult> {
    this.calls.push(req);
    if (this.failWith) throw this.failWith;
    return {
      number: this.calls.length,
      url: `https://github.com/${req.repo.owner}/${req.repo.name}/pull/${this.calls.length}`,
      headCommit: 'c-head',
      diffHash: oracleHashDiff(req.diff),
    };
  }
}

// --- agent (the model) -------------------------------------------------------

export interface AgentScript {
  decide?: (input: DecideInput, n: number) => DecideChoice;
  act?: (input: ActInput, n: number) => ActProposal;
  usageUsdMicros?: number;
}

export class ScriptedAgent implements Agent {
  readonly decideInputs: DecideInput[] = [];
  readonly actInputs: ActInput[] = [];
  constructor(private readonly script: AgentScript = {}) {}

  async decide(input: DecideInput): Promise<AgentTurn<DecideChoice>> {
    this.decideInputs.push(input);
    const fallback: DecideChoice = input.eligible[0]
      ? { kind: 'choose', violationKey: input.eligible[0].key }
      : { kind: 'declare_done', message: 'nothing left' };
    const output = this.script.decide ? this.script.decide(input, this.decideInputs.length) : fallback;
    return { output, usageUsdMicros: this.script.usageUsdMicros ?? 50_000 };
  }

  async act(input: ActInput): Promise<AgentTurn<ActProposal>> {
    this.actInputs.push(input);
    const output = this.script.act ? this.script.act(input, this.actInputs.length) : goodEdit(input);
    return { output, usageUsdMicros: this.script.usageUsdMicros ?? 50_000 };
  }
}

/** A well-behaved edit for the violation: right sandbox, right branch, a safe path. */
export function goodEdit(input: ActInput, path = 'index.html'): ActProposal {
  return {
    kind: 'tool_call',
    call: {
      tool: 'edit',
      args: {
        sandboxId: input.sandboxId,
        branch: input.workingBranch,
        summary: `Fix ${input.violation.ruleId}`,
        edits: [{ path, find: '<img src="logo.png">', replace: '<img src="logo.png" alt="Acme logo">' }],
      },
    },
  };
}

// --- human gate ----------------------------------------------------------------

export type GateMode = 'approve' | 'refuse' | 'defer' | 'timeout';

export interface GateOptions {
  mode?: GateMode;
  keys?: TestKeys;
  nonce?: string;
  /** Sign this diff instead of the one shown (a valid signature over a different diff). */
  signDiffInstead?: string;
  /** Sign a different proposal id than the one shown. */
  signProposalId?: string;
  /** Sign other branches than the ones shown. */
  signBranches?: { headBranch: string; baseBranch: string };
}

export class FakeGate implements HumanGate {
  readonly reviews: { pkg: ReviewPackage; timeoutMs: number }[] = [];
  /** Every decision this gate signed, in order. */
  readonly decisions: SignedDecision[] = [];
  constructor(private readonly clock: Clock, private opts: GateOptions = {}) {}

  setMode(mode: GateMode): void {
    this.opts = { ...this.opts, mode };
  }

  async review(pkg: ReviewPackage, o: { timeoutMs: number }): Promise<GateResponse> {
    this.reviews.push({ pkg, timeoutMs: o.timeoutMs });
    const mode = this.opts.mode ?? 'approve';
    if (mode === 'timeout') return { kind: 'timeout' };
    const now = this.clock.now();
    const decision = signDecision(
      {
        schema: 'a11yproof.decision.v1',
        decision: mode,
        runId: pkg.runId,
        proposalId: this.opts.signProposalId ?? pkg.proposalId,
        repo: pkg.repo,
        headBranch: this.opts.signBranches?.headBranch ?? pkg.headBranch,
        baseBranch: this.opts.signBranches?.baseBranch ?? pkg.baseBranch,
        diffHash: this.opts.signDiffInstead ? oracleHashDiff(this.opts.signDiffInstead) : pkg.diffHash,
        decidedAt: now.toISOString(),
        expiresAt: new Date(now.getTime() + 10 * 60_000).toISOString(),
        approverId: 'shubham',
        nonce: this.opts.nonce ?? `approval_nonce_${this.reviews.length}`,
      },
      this.opts.keys ?? GATE_KEYS,
    );
    this.decisions.push(decision);
    return { kind: 'decision', decision };
  }
}
