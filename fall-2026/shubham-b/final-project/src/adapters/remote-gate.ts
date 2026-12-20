/**
 * The agent's side of the gate: a `HumanGate` that sends the review package to the gate process on
 * loopback and waits for the signed decision. It holds a submit token and nothing else: it cannot decide,
 * and it has no private key. If the gate cannot be reached, or nobody answers in time, the answer is
 * `timeout`, which is never an approval.
 */

import { setTimeout as sleep } from 'node:timers/promises';
import type { Clock, GateResponse, HumanGate, ReviewPackage } from '../types';

export interface RemoteGateOptions {
  /** For example http://127.0.0.1:4173. Must be a loopback address. */
  readonly gateUrl: string;
  readonly submitToken: string;
  readonly clock: Clock;
  readonly pollMs?: number;
  readonly fetch?: typeof fetch;
  /** Injected by tests so no real time passes. */
  readonly sleep?: (ms: number) => Promise<void>;
  readonly onNotice?: (message: string) => void;
}

export function assertLoopbackUrl(raw: string): URL {
  const u = new URL(raw);
  if (u.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(u.hostname)) {
    throw new Error('the gate must be on a loopback address (http://127.0.0.1:<port>)');
  }
  return u;
}

export class RemoteHumanGate implements HumanGate {
  private readonly base: URL;
  private readonly doFetch: typeof fetch;
  private readonly wait: (ms: number) => Promise<void>;

  constructor(private readonly o: RemoteGateOptions) {
    this.base = assertLoopbackUrl(o.gateUrl);
    if (o.submitToken.length < 32) throw new Error('the gate submit token must be at least 32 characters');
    this.doFetch = o.fetch ?? fetch;
    this.wait = o.sleep ?? ((ms) => sleep(ms));
  }

  private headers(): Record<string, string> {
    return { authorization: `Bearer ${this.o.submitToken}`, 'content-type': 'application/json' };
  }

  async review(pkg: ReviewPackage, opts: { readonly timeoutMs: number }): Promise<GateResponse> {
    const deadline = this.o.clock.now().getTime() + opts.timeoutMs;
    try {
      const sent = await this.doFetch(new URL('/api/proposals', this.base), { method: 'POST', headers: this.headers(), body: JSON.stringify(pkg), redirect: 'error' });
      if (sent.status !== 201) {
        this.o.onNotice?.(`the gate refused the review package (HTTP ${sent.status})`);
        return { kind: 'timeout' };
      }
      const pollUrl = new URL(`/api/proposals/${encodeURIComponent(pkg.proposalId)}/decision`, this.base);
      while (this.o.clock.now().getTime() < deadline) {
        const r = await this.doFetch(pollUrl, { method: 'GET', headers: this.headers(), redirect: 'error' });
        if (r.status === 200) {
          const j = (await r.json()) as { status?: string; decision?: unknown };
          // Shape is checked by verifyApproval in the loop. Here it is passed on untouched.
          if (j.status === 'decided' && j.decision !== undefined) return { kind: 'decision', decision: j.decision as never };
        }
        await this.wait(this.o.pollMs ?? 1000);
      }
    } catch (e) {
      this.o.onNotice?.(`the gate could not be reached: ${(e as Error).message.slice(0, 120)}`);
    }
    return { kind: 'timeout' };
  }
}
