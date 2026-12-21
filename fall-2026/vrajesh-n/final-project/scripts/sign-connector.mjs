// C17c (docs/CONTRACT.md): signs the built connector for its self-update and writes latest.json for the release.
// Run by .github/workflows/connector.yml after scripts/build-connector.mjs, with CONNECTOR_SIGNING_KEY (the private half
// of the Proxa release key, ECDSA P-384, PKCS8 PEM, a repository secret) and GITHUB_REF_NAME (the tag, connector-v<version>):
//   node scripts/sign-connector.mjs [dist/ProxaConnector.exe] [dist/latest.json]
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash, createPrivateKey, createPublicKey, sign, verify } from 'node:crypto';
import { createRequire } from 'node:module';

const host = createRequire(import.meta.url)('../proxa-connector/host.js');
const [program = 'dist/ProxaConnector.exe', out = 'dist/latest.json'] = process.argv.slice(2);
const fail = m => { console.error(m); process.exit(1); };

const tag = process.env.GITHUB_REF_NAME || '';
if (tag !== `connector-v${host.VERSION}`) fail(`The tag "${tag}" is not connector-v${host.VERSION}, the version in proxa-connector/host.js.`);
if (!process.env.CONNECTOR_SIGNING_KEY) fail('CONNECTOR_SIGNING_KEY is not set.');

const sha256 = createHash('sha256').update(readFileSync(program)).digest('hex');
// C18e: the signing job gets the program and the SHA-256 the build job wrote beside it; they must agree.
const built = (() => { try { return readFileSync(`${program}.sha256`, 'utf8').split(/\s+/)[0]; } catch { return ''; } })();
if (built !== sha256) fail(`${program} does not have the SHA-256 the build wrote (${program}.sha256).`);
const message = Buffer.from(host.releaseMessage(host.VERSION, sha256));
const sig = sign('sha384', message, createPrivateKey(process.env.CONNECTOR_SIGNING_KEY));
const pub = createPublicKey({ key: Buffer.from(host.UPDATE_KEY, 'base64'), format: 'der', type: 'spki' });
if (!verify('sha384', message, pub, sig)) fail('CONNECTOR_SIGNING_KEY does not match the public key in proxa-connector/host.js (UPDATE_KEY).');

writeFileSync(out, `${JSON.stringify({ version: host.VERSION, sha256, sig: sig.toString('base64') }, null, 2)}\n`);
console.log(`Signed Proxa Connector ${host.VERSION}, SHA-256 ${sha256}, into ${out}`);
