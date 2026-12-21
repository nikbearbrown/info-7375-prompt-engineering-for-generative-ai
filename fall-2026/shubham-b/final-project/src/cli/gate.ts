#!/usr/bin/env -S npx tsx
/**
 * The human gate, run by the person (never by the agent).
 *
 *   gate keygen --dir <keydir>                       make a signing key; prints the PUBLIC key as JSON
 *   gate keys   --dir <keydir>                       list keys and whether each is revoked
 *   gate revoke --dir <keydir> --key <gk_...>        stop this gate from signing with a key
 *   gate serve  --dir <keydir> --key <gk_...> --approver <name> --artifacts <dir> [--port 4173]
 *
 * The private key stays in <keydir> (owner-only, outside any git work tree). `serve` prints a one-time
 * link for the person's browser. It listens on 127.0.0.1 only.
 */

import { randomBytes } from 'node:crypto';
import { resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { DirEvidenceSource, startGateServer } from '../adapters/gate-server';
import { createGateKeyFiles, listGateKeys, loadGateSigner, revokeGateKey } from '../adapters/key-files';
import { GateService } from '../gate/service';

const { positionals, values: a } = parseArgs({
  allowPositionals: true,
  options: {
    dir: { type: 'string' },
    key: { type: 'string' },
    approver: { type: 'string' },
    artifacts: { type: 'string' },
    port: { type: 'string', default: '4173' },
  },
  strict: true,
});

const die = (m: string): never => {
  console.error(m);
  process.exit(1);
};
const cmd = positionals[0];
const dir = a.dir ? resolve(a.dir) : die('--dir <key directory> is required');

try {
  if (cmd === 'keygen') {
    const pub = createGateKeyFiles(dir);
    console.log(`Created key ${pub.keyId} in ${dir}. The private key was written to <keyId>.key.pem (mode 0600) and was not printed.`);
    console.log('Put this public key in the run config under gate.trustedKeys:\n');
    console.log(JSON.stringify(pub, null, 2));
  } else if (cmd === 'keys') {
    for (const k of listGateKeys(dir)) console.log(`${k.keyId}  ${k.revoked ? 'REVOKED' : 'active '}`);
  } else if (cmd === 'revoke') {
    revokeGateKey(dir, a.key ?? die('--key is required'));
    console.log(`Revoked ${a.key} on this gate. Also remove it from gate.trustedKeys in every run config.`);
  } else if (cmd === 'serve') {
    const signer = loadGateSigner(dir, a.key ?? die('--key is required'));
    const artifacts = a.artifacts ?? die('--artifacts <directory the agent writes screenshots to> is required');
    const submitToken = process.env['A11YPROOF_GATE_SUBMIT_TOKEN'] ?? randomBytes(24).toString('hex');
    const uiToken = randomBytes(24).toString('hex');
    const service = new GateService({
      signer,
      clock: { now: () => new Date() },
      approverId: a.approver ?? die('--approver <your handle> is required'),
      evidence: new DirEvidenceSource(artifacts),
    });
    const gate = await startGateServer({ service, evidence: new DirEvidenceSource(artifacts), submitToken, uiToken, port: Number(a.port) });
    console.log(`Gate listening on http://127.0.0.1:${gate.port} with key ${signer.keyId}`);
    console.log(`Open this link in your browser (it signs you in once):\n  http://127.0.0.1:${gate.port}/?token=${uiToken}`);
    if (!process.env['A11YPROOF_GATE_SUBMIT_TOKEN']) console.log(`The agent needs this submit token:\n  A11YPROOF_GATE_SUBMIT_TOKEN=${submitToken}`);
  } else {
    die('usage: gate <keygen|keys|revoke|serve> --dir <keydir> ...');
  }
} catch (e) {
  die(`gate: ${(e as Error).message}`);
}
