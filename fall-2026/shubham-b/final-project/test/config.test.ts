/**
 * Run configuration (real today): unsafe configs are rejected before a run can start.
 * There are no defaults for the allow-list, the caps or the trusted keys.
 */
import { describe, expect, it } from 'vitest';
import { AllowRuleSchema, RunConfigSchema } from '../src/schemas';
import { GATE_KEYS } from './support/oracle';
import { makeConfig } from './support/builders';

const ok = () => structuredClone(makeConfig()) as unknown as Record<string, unknown>;
const without = (key: string) => {
  const c = ok();
  delete c[key];
  return c;
};

describe('RunConfigSchema', () => {
  it('accepts a complete, safe config', () => {
    expect(RunConfigSchema.safeParse(makeConfig()).success).toBe(true);
  });

  it.each(['allowList', 'budget', 'gate', 'sandbox', 'verification', 'repo', 'baseBranch', 'targets'])(
    'rejects a config with no %s (nothing is defaulted)',
    (key) => {
      expect(RunConfigSchema.safeParse(without(key)).success).toBe(false);
    },
  );

  it('rejects unknown keys, so a typo cannot silently drop a safety setting', () => {
    expect(RunConfigSchema.safeParse({ ...makeConfig(), allowlist: [{ origin: 'https://example.com' }] }).success).toBe(false);
  });

  it('rejects an empty allow-list', () => {
    expect(RunConfigSchema.safeParse({ ...makeConfig(), allowList: [] }).success).toBe(false);
  });

  it('rejects an empty trusted-key list, because no approval could ever be checked', () => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, gate: { ...c.gate, trustedKeys: [] } }).success).toBe(false);
  });

  it('rejects a base branch that is not protected', () => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, sandbox: { ...c.sandbox, protectedBranches: ['develop'] } }).success).toBe(false);
  });

  it.each(['', 'main', 'a11yproof', '/', 'A11y/', 'a11yproof//', '../'])('rejects the branch prefix %j', (branchPrefix) => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, sandbox: { ...c.sandbox, branchPrefix } }).success).toBe(false);
  });

  it.each([1, 1.0, 1.0001])('rejects a layout tolerance of %s, because 1 would switch the layout check off', (maxLayoutDiffRatio) => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, verification: { ...c.verification, maxLayoutDiffRatio } }).success).toBe(false);
  });

  it.each([0, 0.0005, 0.5, 0.999])('still accepts a layout tolerance of %s', (maxLayoutDiffRatio) => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, verification: { ...c.verification, maxLayoutDiffRatio } }).success).toBe(true);
  });

  it('rejects a layout tolerance outside 0..1', () => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, verification: { ...c.verification, maxLayoutDiffRatio: 1.5 } }).success).toBe(false);
  });

  it('rejects a source extension without its dot', () => {
    const c = makeConfig();
    expect(RunConfigSchema.safeParse({ ...c, sandbox: { ...c.sandbox, allowedExtensions: ['html'] } }).success).toBe(false);
  });

  it('trusts the gate key it is given and nothing else', () => {
    expect(makeConfig().gate.trustedKeys).toEqual([GATE_KEYS.trusted]);
  });
});

describe('AllowRuleSchema: exact origins only', () => {
  it.each(['https://example.com', 'http://example.com', 'https://example.com:8443', 'http://localhost:4173', 'https://docs.example.org'])(
    'accepts %s',
    (origin) => {
      expect(AllowRuleSchema.safeParse({ origin }).success).toBe(true);
    },
  );

  it.each([
    'https://*.example.com',
    '*',
    'https://example.com/',
    'https://example.com/path',
    'https://user@example.com',
    'https://user:pw@example.com',
    'ftp://example.com',
    'example.com',
    '',
    'https://',
    'https://example.com:99999999',
  ])('rejects %j', (origin) => {
    expect(AllowRuleSchema.safeParse({ origin }).success).toBe(false);
  });

  it('requires a path prefix, when given, to start with a slash', () => {
    expect(AllowRuleSchema.safeParse({ origin: 'https://example.com', pathPrefix: 'guide/' }).success).toBe(false);
    expect(AllowRuleSchema.safeParse({ origin: 'https://example.com', pathPrefix: '/guide/' }).success).toBe(true);
  });
});
