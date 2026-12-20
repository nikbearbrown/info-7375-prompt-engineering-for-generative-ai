/**
 * GitHub App access (ADR-0011). Talks to api.github.com only, with an installation token that is
 * requested for ONE repository and ONLY contents:write + pull_requests:write, and revoked after use.
 *
 * Every request goes through `call()`, which has a fixed allow-list of (method, path) pairs. There is no
 * merge endpoint in it, no branch deletion, no ref update, no workflow or admin endpoint. A bug that tried
 * to call one would throw before anything is sent (test/github.app.test.ts).
 */

import { createPrivateKey, sign as rsaSign } from 'node:crypto';
import { ToolError } from '../errors';
import type { GitHubAccess, GitHubSession, PullRequestRef } from '../github/ports';
import type { Clock, RepoRef } from '../types';

export const GITHUB_API = 'https://api.github.com';
const REQUESTED_PERMISSIONS = { contents: 'write', pull_requests: 'write' } as const;

export interface GitHubAppOptions {
  readonly appId: string;
  readonly installationId: string;
  /** RSA private key of the App, PEM. Read from an owner-only file by the caller. */
  readonly privateKeyPem: string;
  readonly clock: Clock;
  /** Injected so tests need no network. Defaults to the global fetch. */
  readonly fetch?: typeof fetch;
}

const b64url = (b: Buffer | string): string => Buffer.from(b).toString('base64url');

interface Route {
  readonly method: 'GET' | 'POST' | 'DELETE';
  readonly pattern: RegExp;
  readonly auth: 'jwt' | 'installation';
}
const OWNER = '[A-Za-z0-9_.-]{1,100}';
const ROUTES: readonly Route[] = [
  { method: 'POST', pattern: /^\/app\/installations\/\d{1,20}\/access_tokens$/, auth: 'jwt' },
  { method: 'DELETE', pattern: /^\/installation\/token$/, auth: 'installation' },
  { method: 'GET', pattern: new RegExp(`^/repos/${OWNER}/${OWNER}/pulls$`), auth: 'installation' },
  { method: 'POST', pattern: new RegExp(`^/repos/${OWNER}/${OWNER}/pulls$`), auth: 'installation' },
];

export class GitHubAppAccess implements GitHubAccess {
  private readonly key;
  private readonly doFetch: typeof fetch;

  constructor(private readonly o: GitHubAppOptions) {
    if (!/^\d{1,20}$/.test(o.appId) || !/^\d{1,20}$/.test(o.installationId)) throw new Error('appId and installationId must be numeric');
    this.key = createPrivateKey(o.privateKeyPem);
    if (this.key.asymmetricKeyType !== 'rsa') throw new Error('the GitHub App private key must be an RSA key');
    this.doFetch = o.fetch ?? fetch;
  }

  /** RS256 JWT, valid for 9 minutes, backdated 60 s for clock drift. Used only to ask for an installation token. */
  private appJwt(): string {
    const now = Math.floor(this.o.clock.now().getTime() / 1000);
    const head = b64url(JSON.stringify({ alg: 'RS256', typ: 'JWT' }));
    const body = b64url(JSON.stringify({ iat: now - 60, exp: now + 540, iss: this.o.appId }));
    const sig = rsaSign('RSA-SHA256', Buffer.from(`${head}.${body}`), this.key);
    return `${head}.${body}.${b64url(sig)}`;
  }

  private async call(method: Route['method'], path: string, bearer: string, auth: Route['auth'], body?: unknown, query?: URLSearchParams): Promise<{ status: number; json: unknown }> {
    const route = ROUTES.find((r) => r.method === method && r.pattern.test(path) && r.auth === auth);
    if (!route) throw new Error(`refusing a GitHub call that is not on the allow-list: ${method} ${path.slice(0, 80)}`);
    let res: Response;
    try {
      res = await this.doFetch(`${GITHUB_API}${path}${query ? `?${query}` : ''}`, {
        method,
        redirect: 'error',
        headers: {
          accept: 'application/vnd.github+json',
          'x-github-api-version': '2022-11-28',
          'user-agent': 'a11yproof',
          authorization: `Bearer ${bearer}`,
          ...(body !== undefined ? { 'content-type': 'application/json' } : {}),
        },
        ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
      });
    } catch (e) {
      throw new ToolError('open_pr', 'GITHUB_API_FAILED', scrub(`network error calling GitHub: ${(e as Error).message}`, [bearer]), true);
    }
    let json: unknown = null;
    const text = await res.text();
    if (text) {
      try {
        json = JSON.parse(text);
      } catch {
        json = null;
      }
    }
    return { status: res.status, json };
  }

  async openSession(repo: RepoRef): Promise<GitHubSession> {
    const jwt = this.appJwt();
    const tokenRes = await this.call(
      'POST',
      `/app/installations/${this.o.installationId}/access_tokens`,
      jwt,
      'jwt',
      { repositories: [repo.name], permissions: REQUESTED_PERMISSIONS },
    );
    const t = tokenRes.json as { token?: unknown; permissions?: Record<string, string>; repositories?: { name?: string }[] } | null;
    if (tokenRes.status !== 201 || typeof t?.token !== 'string') {
      throw new ToolError('open_pr', 'GITHUB_API_FAILED', `could not get an installation token (HTTP ${tokenRes.status})`, tokenRes.status >= 500);
    }
    const token = t.token;
    const session = new Session(this, token, repo);
    // The token must be no wider than what was asked for. If it is, revoke it and stop.
    const granted = t.permissions ?? {};
    const allowed = new Set(['contents', 'pull_requests', 'metadata']);
    const tooWide =
      Object.keys(granted).some((k) => !allowed.has(k)) ||
      (granted['contents'] !== undefined && granted['contents'] !== 'write') ||
      (granted['pull_requests'] !== undefined && granted['pull_requests'] !== 'write') ||
      (granted['metadata'] !== undefined && granted['metadata'] !== 'read') ||
      (Array.isArray(t.repositories) && (t.repositories.length !== 1 || t.repositories[0]?.name !== repo.name));
    if (tooWide) {
      await session.close();
      throw new ToolError('open_pr', 'GITHUB_API_FAILED', 'the installation token is wider than requested; refusing to use it', false);
    }
    return session;
  }

  /** Used by Session only. */
  async withToken(method: Route['method'], path: string, token: string, body?: unknown, query?: URLSearchParams) {
    return this.call(method, path, token, 'installation', body, query);
  }
}

function scrub(s: string, secrets: readonly string[]): string {
  return secrets.reduce((acc, x) => (x.length > 0 ? acc.split(x).join('[redacted]') : acc), s);
}

function apiFailure(what: string, status: number): never {
  throw new ToolError('open_pr', 'GITHUB_API_FAILED', `${what} (HTTP ${status})`, status >= 500);
}

/**
 * The only object the PR opener gets. State is in JS-private fields, so the generic request method of
 * `GitHubAppAccess` is not reachable from a session object.
 */
class Session implements GitHubSession {
  readonly #app: GitHubAppAccess;
  readonly #repo: RepoRef;
  readonly token: string;

  constructor(app: GitHubAppAccess, token: string, repo: RepoRef) {
    this.#app = app;
    this.token = token;
    this.#repo = repo;
  }

  async findOpenPullRequest(repo: RepoRef, headBranch: string): Promise<PullRequestRef | null> {
    sameRepo(this.#repo, repo);
    const q = new URLSearchParams({ head: `${repo.owner}:${headBranch}`, state: 'open', per_page: '5' });
    const r = await this.#app.withToken('GET', `/repos/${repo.owner}/${repo.name}/pulls`, this.token, undefined, q);
    if (r.status !== 200 || !Array.isArray(r.json)) apiFailure('could not list pull requests', r.status);
    const hit = (r.json as { number?: unknown; html_url?: unknown }[]).find((p) => typeof p.number === 'number' && typeof p.html_url === 'string');
    return hit ? { number: hit.number as number, url: hit.html_url as string } : null;
  }

  async createPullRequest(a: { repo: RepoRef; headBranch: string; baseBranch: string; title: string; body: string }): Promise<PullRequestRef> {
    sameRepo(this.#repo, a.repo);
    const r = await this.#app.withToken('POST', `/repos/${a.repo.owner}/${a.repo.name}/pulls`, this.token, {
      title: a.title,
      head: a.headBranch,
      base: a.baseBranch,
      body: a.body,
      maintainer_can_modify: false,
      draft: false,
    });
    const j = r.json as { number?: unknown; html_url?: unknown; errors?: { message?: string }[] } | null;
    if (r.status === 422 && JSON.stringify(j?.errors ?? []).includes('already exists')) {
      throw new ToolError('open_pr', 'PR_ALREADY_EXISTS', 'a pull request for this branch already exists', false);
    }
    if (r.status !== 201 || typeof j?.number !== 'number' || typeof j?.html_url !== 'string') apiFailure('could not open the pull request', r.status);
    return { number: j.number, url: j.html_url };
  }

  async close(): Promise<void> {
    await this.#app.withToken('DELETE', '/installation/token', this.token).catch(() => undefined);
  }
}

function sameRepo(allowed: RepoRef, repo: RepoRef): void {
  if (repo.owner !== allowed.owner || repo.name !== allowed.name) {
    throw new ToolError('open_pr', 'GITHUB_API_FAILED', 'this session is limited to one repository', false);
  }
}
