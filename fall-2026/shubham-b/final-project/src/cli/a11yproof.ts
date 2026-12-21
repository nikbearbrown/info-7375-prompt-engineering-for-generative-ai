#!/usr/bin/env -S npx tsx
/**
 * The `a11yproof` entry point: composes config, ledger, scanner, editor, agent, gate and PR opener, and
 * runs one run.
 *
 *   npm run a11yproof -- --config run.json                 check only (default): validates, prints the plan
 *   npm run a11yproof -- --config run.json --run           really runs (browser, model API, GitHub)
 *
 * It refuses to start without a config that names the repository, an explicit allow-list and both budget
 * caps. Check-only mode makes no network call and spends nothing. Secrets come from the environment or
 * from owner-only files and are never printed.
 */

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { parseArgs } from 'node:util';
import Anthropic from '@anthropic-ai/sdk';
import { ClaudeAgent } from '../adapters/claude-agent';
import { composeRealPorts } from '../adapters/compose';
import { FileLedger } from '../adapters/file-ledger';
import { RemoteHumanGate } from '../adapters/remote-gate';
import { closeBrowser } from '../adapters/browser-common';
import { assertSecretFileSafe } from '../adapters/secure-file';
import { RandomIds, checkRunConfig, executeRun } from '../run';
import type { Clock } from '../types';
import { reportRun, runThenClose } from './finish';

const clock: Clock = { now: () => new Date() };

const { values: a } = parseArgs({
  options: {
    config: { type: 'string' },
    run: { type: 'boolean', default: false },
    source: { type: 'string' },
    'sandbox-root': { type: 'string', default: '.a11yproof/sandboxes' },
    artifacts: { type: 'string', default: '.a11yproof/artifacts' },
    ledger: { type: 'string', default: '.a11yproof/ledger.jsonl' },
    'gate-url': { type: 'string', default: 'http://127.0.0.1:4173' },
    model: { type: 'string' },
    'commit-name': { type: 'string' },
    'commit-email': { type: 'string' },
  },
  strict: true,
});

function fail(message: string): never {
  console.error(message);
  process.exit(1);
}

if (!a.config) fail('usage: a11yproof --config <run.json> [--run]\nThe config is required: it holds the repository, the allow-list and the budget.');

let config;
try {
  config = checkRunConfig(JSON.parse(readFileSync(a.config, 'utf8')));
} catch (e) {
  fail((e as Error).message);
}

const env = process.env;
const needed = ['A11YPROOF_GATE_SUBMIT_TOKEN', 'A11YPROOF_GITHUB_APP_ID', 'A11YPROOF_GITHUB_INSTALLATION_ID', 'A11YPROOF_GITHUB_APP_KEY_FILE', 'ANTHROPIC_API_KEY'];
const missing = needed.filter((k) => !env[k]);

console.log('A11yProof run plan');
console.log(`  repository      ${config.repo.owner}/${config.repo.name} (base ${config.baseBranch})`);
console.log(`  allow-list      ${config.allowList.map((r) => r.origin + (r.pathPrefix ?? '')).join(', ')}`);
console.log(`  targets         ${config.targets.map((t) => t.url).join(', ')}`);
console.log(`  budget          ${config.budget.maxSteps} steps, ${(config.budget.maxUsdMicros / 1_000_000).toFixed(2)} USD`);
console.log(`  trusted keys    ${config.gate.trustedKeys.map((k) => k.keyId).join(', ')}`);
console.log(`  gate            ${a['gate-url']}`);
console.log(`  environment     ${missing.length === 0 ? 'all required variables are set' : `missing: ${missing.join(', ')}`}`);

if (!a.run) {
  console.log('\nCheck only. Nothing was scanned, no model was called, nothing was pushed. Add --run to run.');
  process.exit(0);
}
if (missing.length > 0) fail(`refusing to run: set ${missing.join(', ')}`);

const keyFile = resolve(env['A11YPROOF_GITHUB_APP_KEY_FILE']!);
try {
  assertSecretFileSafe(keyFile);
} catch (e) {
  fail((e as Error).message);
}

const ids = new RandomIds();
const ports = composeRealPorts({
  ...(a.source ? { source: a.source } : {}),
  sandboxRoot: resolve(a['sandbox-root']!),
  artifactDir: resolve(a.artifacts!),
  ...(a['commit-name'] && a['commit-email'] ? { commitIdentity: { name: a['commit-name'], email: a['commit-email'] } } : {}),
  github: {
    appId: env['A11YPROOF_GITHUB_APP_ID']!,
    installationId: env['A11YPROOF_GITHUB_INSTALLATION_ID']!,
    privateKeyPem: readFileSync(keyFile, 'utf8'),
  },
  // One act may take several model turns after one budget check: once they have spent the reserve, no further turn starts (CONTRACT 5.1).
  agent: new ClaudeAgent({ client: new Anthropic() as never, ids, maxUsdMicrosPerCall: config.budget.reserveUsdMicrosPerModelCall, ...(a.model ? { model: a.model } : {}) }),
  gate: new RemoteHumanGate({
    gateUrl: a['gate-url']!,
    submitToken: env['A11YPROOF_GATE_SUBMIT_TOKEN']!,
    clock,
    onNotice: (m) => console.error(`gate: ${m}`),
  }),
  ledger: new FileLedger({ path: resolve(a.ledger!), clock }),
  clock,
  ids,
});

// The scanner's shared browser would otherwise keep this process alive after the run ends, also after an error.
// A run that throws (a model API 401, a bug) is reported in one line with exit status 1, not as a stack trace.
process.exitCode = await reportRun(runThenClose(() => executeRun(ports, config), closeBrowser, (m) => console.error(m)), console, [
  env['ANTHROPIC_API_KEY'],
  env['A11YPROOF_GATE_SUBMIT_TOKEN'],
]);
