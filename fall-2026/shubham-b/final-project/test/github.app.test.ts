import { generateKeyPairSync, verify } from 'node:crypto';
import { describe, expect, it } from 'vitest';
import { GITHUB_API, GitHubAppAccess } from '../src/adapters/github-app';
import { ToolError } from '../src/errors';
import { FakeClock } from './support/fakes';

const { privateKey, publicKey } = generateKeyPairSync('rsa', { modulusLength: 2048 });
const PEM = privateKey.export({ type: 'pkcs8', format: 'pem' }).toString();
const INSTALL_TOKEN = 'ghs_runtime_generated_token_value';
const REPO = { owner: 'acme', name: 'site' };

interface Call { method: string; url: string; auth: string; body: unknown; redirect?: string }

function fakeFetch(script: (c: Call) => { status: number; json?: unknown } | Error) {
  const calls: Call[] = [];
  const f = (async (url: string | URL, init?: RequestInit) => {
    const c: Call = { method: init?.method ?? 'GET', url: String(url), auth: String((init?.headers as Record<string, string>)['authorization']), body: init?.body ? JSON.parse(String(init.body)) : undefined, ...(init?.redirect ? { redirect: init.redirect } : {}) };
    calls.push(c);
    const r = script(c);
    if (r instanceof Error) throw r;
    return new Response(r.json === undefined ? '' : JSON.stringify(r.json), { status: r.status });
  }) as unknown as typeof fetch;
  return { f, calls };
}

const happy = (c: Call) => {
  if (c.method === 'POST' && c.url.endsWith('/access_tokens')) return { status: 201, json: { token: INSTALL_TOKEN, permissions: { contents: 'write', pull_requests: 'write', metadata: 'read' }, repositories: [{ name: 'site' }] } };
  if (c.method === 'GET') return { status: 200, json: [] };
  if (c.method === 'POST') return { status: 201, json: { number: 12, html_url: 'https://github.com/acme/site/pull/12' } };
  if (c.method === 'DELETE') return { status: 204 };
  return { status: 500 };
};

function access(f: typeof fetch) {
  return new GitHubAppAccess({ appId: '123', installationId: '456', privateKeyPem: PEM, clock: new FakeClock(), fetch: f });
}

describe('GitHub App access (ADR-0011)', () => {
  it('asks for a token for ONE repository with ONLY contents:write and pull_requests:write', async () => {
    const { f, calls } = fakeFetch(happy);
    await access(f).openSession(REPO);
    expect(calls[0]).toMatchObject({ method: 'POST', url: `${GITHUB_API}/app/installations/456/access_tokens` });
    expect(calls[0]!.body).toEqual({ repositories: ['site'], permissions: { contents: 'write', pull_requests: 'write' } });
  });

  it('signs a short-lived RS256 JWT for the app id and never reuses it for repository calls', async () => {
    const { f, calls } = fakeFetch(happy);
    const s = await access(f).openSession(REPO);
    await s.findOpenPullRequest(REPO, 'a11yproof/run_1');
    const jwt = calls[0]!.auth.replace('Bearer ', '');
    const [h, b, sig] = jwt.split('.') as [string, string, string];
    expect(JSON.parse(Buffer.from(h, 'base64url').toString())).toEqual({ alg: 'RS256', typ: 'JWT' });
    const claims = JSON.parse(Buffer.from(b, 'base64url').toString()) as { iss: string; iat: number; exp: number };
    expect(claims.iss).toBe('123');
    expect(claims.exp - claims.iat).toBeLessThanOrEqual(600);
    expect(verify('RSA-SHA256', Buffer.from(`${h}.${b}`), publicKey, Buffer.from(sig, 'base64url'))).toBe(true);
    expect(calls[1]!.auth).toBe(`Bearer ${INSTALL_TOKEN}`);
  });

  it('the whole flow touches exactly four endpoints, and none of them merges', async () => {
    const { f, calls } = fakeFetch(happy);
    const s = await access(f).openSession(REPO);
    await s.findOpenPullRequest(REPO, 'a11yproof/run_1');
    const pr = await s.createPullRequest({ repo: REPO, headBranch: 'a11yproof/run_1', baseBranch: 'main', title: 't', body: 'b' });
    await s.close();
    expect(pr).toEqual({ number: 12, url: 'https://github.com/acme/site/pull/12' });
    const seen = calls.map((c) => `${c.method} ${new URL(c.url).pathname}`);
    expect(seen).toEqual(['POST /app/installations/456/access_tokens', 'GET /repos/acme/site/pulls', 'POST /repos/acme/site/pulls', 'DELETE /installation/token']);
    expect(seen.join(' ')).not.toMatch(/merge|auto|ref|branches|git\/|workflow|admin/i);
    expect(calls[2]!.body).toEqual({ title: 't', head: 'a11yproof/run_1', base: 'main', body: 'b', maintainer_can_modify: false, draft: false });
    expect(calls.every((c) => c.redirect === 'error')).toBe(true);
  });

  it('refuses any call that is not on the allow-list before sending it (merge, delete branch, ref update, workflows)', async () => {
    const { f, calls } = fakeFetch(happy);
    const a = access(f) as unknown as { call: (m: string, p: string, t: string, auth: string, b?: unknown) => Promise<unknown> };
    for (const [m, p] of [
      ['PUT', '/repos/acme/site/pulls/1/merge'],
      ['POST', '/repos/acme/site/merges'],
      ['DELETE', '/repos/acme/site/git/refs/heads/main'],
      ['PATCH', '/repos/acme/site/git/refs/heads/main'],
      ['POST', '/repos/acme/site/actions/workflows/ci.yml/dispatches'],
      ['PUT', '/repos/acme/site/branches/main/protection'],
      ['POST', '/repos/acme/site/pulls/1/merge'],
      ['DELETE', '/repos/acme/site'],
      ['GET', '/repos/acme/site/pulls/../../../admin'],
    ] as const) {
      await expect(a.call(m, p, 'tok', 'installation')).rejects.toThrow(/allow-list/);
    }
    expect(calls).toEqual([]);
  });

  it('refuses a token that is wider than what was asked for, and revokes it', async () => {
    const { f, calls } = fakeFetch((c) => (c.url.endsWith('/access_tokens') ? { status: 201, json: { token: INSTALL_TOKEN, permissions: { contents: 'write', pull_requests: 'write', administration: 'write' } } } : { status: 204 }));
    await expect(access(f).openSession(REPO)).rejects.toMatchObject({ code: 'GITHUB_API_FAILED' });
    expect(calls.map((c) => c.method)).toEqual(['POST', 'DELETE']);
    for (const permissions of [{ workflows: 'write' }, { contents: 'admin' }, { pull_requests: 'admin' }]) {
      const r = fakeFetch((c) => (c.url.endsWith('/access_tokens') ? { status: 201, json: { token: INSTALL_TOKEN, permissions } } : { status: 204 }));
      await expect(access(r.f).openSession(REPO)).rejects.toBeInstanceOf(ToolError);
    }
    const wide = fakeFetch((c) => (c.url.endsWith('/access_tokens') ? { status: 201, json: { token: INSTALL_TOKEN, permissions: { contents: 'write' }, repositories: [{ name: 'site' }, { name: 'other' }] } } : { status: 204 }));
    await expect(access(wide.f).openSession(REPO)).rejects.toBeInstanceOf(ToolError);
  });

  it('a session is limited to the repository it was made for', async () => {
    const { f, calls } = fakeFetch(happy);
    const s = await access(f).openSession(REPO);
    await expect(s.findOpenPullRequest({ owner: 'acme', name: 'other' }, 'x')).rejects.toBeInstanceOf(ToolError);
    expect(calls).toHaveLength(1); // only the token request
  });

  it('maps API failures to tool errors; the token and the JWT never appear in an error message', async () => {
    const leaky = fakeFetch((c) => (c.url.endsWith('/access_tokens') ? happy(c) : new Error(`connect ECONNRESET while sending Bearer ${INSTALL_TOKEN}`)));
    const s = await access(leaky.f).openSession(REPO);
    const err = await s.findOpenPullRequest(REPO, 'b').catch((e: unknown) => e as ToolError);
    expect(err).toBeInstanceOf(ToolError);
    expect((err as ToolError).message).not.toContain(INSTALL_TOKEN);

    const denied = fakeFetch(() => ({ status: 401, json: { message: 'Bad credentials' } }));
    const e2 = (await access(denied.f).openSession(REPO).catch((e: unknown) => e)) as ToolError;
    expect(e2.code).toBe('GITHUB_API_FAILED');
    expect(e2.message).not.toMatch(/BEGIN|Bearer|eyJ/);
  });

  it('422 "already exists" is PR_ALREADY_EXISTS; other failures are GITHUB_API_FAILED (retryable only for 5xx)', async () => {
    const mk = (status: number, json: unknown) => fakeFetch((c) => (c.method === 'POST' && c.url.endsWith('/pulls') ? { status, json } : happy(c)));
    const args = { repo: REPO, headBranch: 'a11yproof/run_1', baseBranch: 'main', title: 't', body: 'b' };
    const dup = mk(422, { errors: [{ message: 'A pull request already exists for acme:a11yproof/run_1.' }] });
    await expect((await access(dup.f).openSession(REPO)).createPullRequest(args)).rejects.toMatchObject({ code: 'PR_ALREADY_EXISTS' });
    const bad = mk(502, {});
    await expect((await access(bad.f).openSession(REPO)).createPullRequest(args)).rejects.toMatchObject({ code: 'GITHUB_API_FAILED', retryable: true });
    const forbidden = mk(403, {});
    await expect((await access(forbidden.f).openSession(REPO)).createPullRequest(args)).rejects.toMatchObject({ code: 'GITHUB_API_FAILED', retryable: false });
  });

  it('a session has no merge, delete, force or ref method', async () => {
    const { f } = fakeFetch(happy);
    const s = await access(f).openSession(REPO);
    const names = [...Object.getOwnPropertyNames(Object.getPrototypeOf(s)), ...Object.keys(s)].filter((n) => n !== 'constructor');
    expect(names.sort()).toEqual(['close', 'createPullRequest', 'findOpenPullRequest', 'token']);
    expect(Object.getOwnPropertyNames(GitHubAppAccess.prototype).filter((n) => /merge|delete|force|ref|branch/i.test(n))).toEqual([]);
  });

  it('refuses bad configuration up front', () => {
    const { f } = fakeFetch(happy);
    expect(() => new GitHubAppAccess({ appId: 'abc', installationId: '1', privateKeyPem: PEM, clock: new FakeClock(), fetch: f })).toThrow(/numeric/);
    const ed = generateKeyPairSync('ed25519').privateKey.export({ type: 'pkcs8', format: 'pem' }).toString();
    expect(() => new GitHubAppAccess({ appId: '1', installationId: '1', privateKeyPem: ed, clock: new FakeClock(), fetch: f })).toThrow(/RSA/);
  });
});
