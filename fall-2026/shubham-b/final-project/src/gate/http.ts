/**
 * The gate's HTTP surface as a pure function: request in, response out. No sockets here, so every rule is
 * tested without a network. `src/adapters/gate-server.ts` binds it to 127.0.0.1.
 *
 * Two different secrets, two different jobs:
 *  - submit token: the agent uses it to send a review package and to poll for the decision. It cannot decide.
 *  - UI token: only the person has it (printed in the gate's own terminal). It is needed to see a proposal
 *    and to decide. The agent never gets it.
 * Defences for the local page: Host must be loopback with the gate's own port (DNS rebinding), Origin on a
 * POST must be present and be the gate itself (the review page sends `Referrer-Policy: same-origin` so that a
 * browser sends it), the cookie is SameSite=Strict, the form carries a per-proposal CSRF token,
 * and a strict Content-Security-Policy forbids scripts and outside resources.
 */

import { createHmac, timingSafeEqual } from 'node:crypto';
import type { ArtifactRef } from '../types';
import { escapeHtml, type EvidenceItem } from './render';
import { GateError, type EvidenceChecker, type GateService } from './service';

export interface EvidenceSource extends EvidenceChecker {
  /** The bytes of a verified artifact. Throws if it cannot be read or does not match its hash. */
  read(ref: ArtifactRef): Buffer;
}

export interface GateHttpRequest {
  readonly method: string;
  /** Path and query, as received. */
  readonly url: string;
  /** Lower-cased header names. */
  readonly headers: Readonly<Record<string, string | undefined>>;
  readonly body: string;
}

export interface GateHttpResponse {
  readonly status: number;
  readonly headers: Readonly<Record<string, string>>;
  readonly body: string | Buffer;
}

export interface GateHandlerOptions {
  readonly service: GateService;
  readonly evidence: EvidenceSource;
  readonly submitToken: string;
  readonly uiToken: string;
  /** Host header values that are this gate, for example ["127.0.0.1:4173", "localhost:4173"]. */
  readonly allowedHosts: () => readonly string[];
}

const SECURITY_HEADERS = {
  'cache-control': 'no-store',
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'no-referrer',
  'content-security-policy': "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
  'x-frame-options': 'DENY',
} as const;

const COOKIE = 'a11yproof_gate';

function same(a: string, b: string): boolean {
  const x = Buffer.from(a);
  const y = Buffer.from(b);
  return x.length === y.length && timingSafeEqual(x, y);
}

const html = (status: number, body: string, extra: Record<string, string> = {}): GateHttpResponse => ({
  status,
  headers: { ...SECURITY_HEADERS, 'content-type': 'text/html; charset=utf-8', ...extra },
  body,
});
const json = (status: number, value: unknown): GateHttpResponse => ({
  status,
  headers: { ...SECURITY_HEADERS, 'content-type': 'application/json; charset=utf-8' },
  body: JSON.stringify(value),
});
const page = (status: number, title: string, text: string, extra: Record<string, string> = {}) =>
  html(status, `<!doctype html><html lang="en"><meta charset="utf-8"><title>${escapeHtml(title)}</title><body><main><h1>${escapeHtml(title)}</h1><p>${escapeHtml(text)}</p></main></body></html>`, extra);

export function csrfTokenFor(uiToken: string, proposalId: string): string {
  return createHmac('sha256', uiToken).update(`csrf|${proposalId}`).digest('hex');
}

function cookies(header: string | undefined): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of (header ?? '').split(';')) {
    const i = part.indexOf('=');
    if (i > 0) out[part.slice(0, i).trim()] = part.slice(i + 1).trim();
  }
  return out;
}

function bearer(header: string | undefined): string {
  const m = /^Bearer (.+)$/.exec(header ?? '');
  return m?.[1] ?? '';
}

export function createGateHandler(o: GateHandlerOptions): (req: GateHttpRequest) => Promise<GateHttpResponse> {
  const { service } = o;

  const isPerson = (req: GateHttpRequest): boolean => same(cookies(req.headers['cookie'])[COOKIE] ?? '', o.uiToken);
  const isAgent = (req: GateHttpRequest): boolean => same(bearer(req.headers['authorization']), o.submitToken);

  return async function handle(req) {
    try {
      const host = req.headers['host'];
      if (host === undefined || !o.allowedHosts().includes(host)) return page(421, 'Wrong host', 'This gate only answers on its own loopback address.');

      const url = new URL(req.url, 'http://gate.invalid');
      const path = url.pathname;
      const method = req.method.toUpperCase();

      // --- agent side -----------------------------------------------------------------------
      if (path === '/api/proposals' && method === 'POST') {
        if (!isAgent(req)) return json(401, { error: 'unauthorized' });
        let raw: unknown;
        try {
          raw = JSON.parse(req.body);
        } catch {
          return json(400, { error: 'not JSON' });
        }
        return json(201, service.submit(raw));
      }
      const poll = /^\/api\/proposals\/([A-Za-z0-9_-]{1,80})\/decision$/.exec(path);
      if (poll && method === 'GET') {
        if (!isAgent(req)) return json(401, { error: 'unauthorized' });
        const id = poll[1]!;
        if (!service.has(id)) return json(404, { error: 'unknown proposal' });
        const decision = service.decisionFor(id);
        return json(200, decision ? { status: 'decided', decision } : { status: 'pending' });
      }

      // --- person side: token exchange, then cookie -----------------------------------------
      if (path === '/' && method === 'GET' && url.searchParams.has('token')) {
        if (!same(url.searchParams.get('token') ?? '', o.uiToken)) return page(401, 'Not allowed', 'That link is not valid.');
        return page(200, 'Signed in', 'You can close this tab and open the gate home page.', {
          'set-cookie': `${COOKIE}=${o.uiToken}; HttpOnly; SameSite=Strict; Path=/`,
          refresh: '0; url=/',
        });
      }
      if (!isPerson(req)) return page(401, 'Not allowed', 'Open the link printed in the gate terminal.');

      if (path === '/' && method === 'GET') {
        const items = service.pending().map((p) => `<li><a href="/p/${encodeURIComponent(p.proposalId)}">${escapeHtml(p.proposalId)}</a> ${escapeHtml(p.repo)} <code>${escapeHtml(p.diffHash)}</code></li>`);
        return html(200, `<!doctype html><html lang="en"><meta charset="utf-8"><title>A11yProof gate</title><body><main><h1>Waiting for a decision</h1><ul>${items.join('') || '<li>nothing is waiting</li>'}</ul></main></body></html>`);
      }

      const review = /^\/p\/([A-Za-z0-9_-]{1,80})$/.exec(path);
      if (review && method === 'GET') {
        const id = review[1]!;
        const shown = service.present(id, {
          csrfToken: csrfTokenFor(o.uiToken, id),
          action: `/p/${id}/decide`,
          evidenceUrl: (item) => `/evidence/${id}/${item.kind}/${item.index}`,
        });
        // The decision form lives here. Under `no-referrer` a browser sends `Origin: null` with the form's POST,
        // which the origin check below must refuse; `same-origin` sends the gate's own origin, and still sends
        // nothing to any other origin (ADR-0022).
        return html(200, shown.html, { 'referrer-policy': 'same-origin' });
      }

      const ev = /^\/evidence\/([A-Za-z0-9_-]{1,80})\/(before|after|layout)\/(\d{1,4})$/.exec(path);
      if (ev && method === 'GET') {
        const item = service.evidenceItems(ev[1]!).find((e) => e.kind === ev[2] && e.index === Number(ev[3]));
        if (!item || !item.verified) return page(404, 'Not found', 'No such evidence, or it does not match its hash.');
        return { status: 200, headers: { ...SECURITY_HEADERS, 'content-type': 'image/png' }, body: o.evidence.read(item.ref) };
      }

      const decide = /^\/p\/([A-Za-z0-9_-]{1,80})\/decide$/.exec(path);
      if (decide && method === 'POST') {
        const id = decide[1]!;
        const origin = req.headers['origin'];
        // Browsers send Origin on every POST, so a missing one means the request did not come from the gate page.
        if (origin === undefined || !o.allowedHosts().some((h) => origin === `http://${h}`)) {
          return page(403, 'Refused', 'The request did not come from the gate page.');
        }
        const form = new URLSearchParams(req.body);
        if (!same(form.get('csrf') ?? '', csrfTokenFor(o.uiToken, id))) return page(403, 'Refused', 'The form token is not valid. Reload the review page.');
        const signed = service.decide(id, { decision: form.get('decision'), confirmedDiffHash: form.get('diffHash') });
        return page(200, 'Decision signed', `${signed.decision} for ${signed.diffHash}. The agent will pick it up. You can close this tab.`);
      }

      return page(404, 'Not found', 'Nothing here.');
    } catch (e) {
      if (e instanceof GateError) {
        const status = e.code === 'UNKNOWN_PROPOSAL' ? 404 : e.code === 'ALREADY_DECIDED' || e.code === 'DUPLICATE_PROPOSAL' ? 409 : 400;
        return page(status, 'Not signed', `${e.code}: ${e.message}`);
      }
      // Anything else is a bug. Say nothing about it to the caller.
      return page(500, 'Gate error', 'The gate could not handle this request. Nothing was signed.');
    }
  };
}
