// Pure parsing and fee arithmetic. Integer base units use BigInt; native
// amounts use decimal.js. No float math touches a fee.

import { Decimal } from '../../core/decimal.ts';
import { IngestError } from '../../core/errors.ts';
import { ARBITRUM_USDC, ERC20_TRANSFER_CALLDATA } from './chains.ts';

export const NETWORK_FEE_PARSER_VERSION = 'network-fees-1';

const D = Decimal.clone({ precision: 80 });

function record(v: unknown): Record<string, unknown> {
  return v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {};
}

/** Reads a JSON-RPC 2.0 reply. An error object → provider_error. */
export function rpcResult(json: unknown, endpoint: string): unknown {
  const j = record(json);
  if (j.error !== undefined) {
    const msg = typeof record(j.error).message === 'string' ? String(record(j.error).message) : 'rpc error';
    throw new IngestError('provider_error', `${endpoint}: ${msg.slice(0, 120)}`);
  }
  if (j.result === undefined || j.result === null) throw new IngestError('invalid_payload', `${endpoint}: no result`);
  return j.result;
}

export function hexToBigInt(v: unknown, endpoint: string): bigint {
  if (typeof v !== 'string' || !/^0x[0-9a-f]+$/i.test(v)) throw new IngestError('invalid_payload', `${endpoint}: not a hex quantity`);
  return BigInt(v);
}

/** The first 32-byte word of an eth_call return value (Arbitrum gasEstimateForL1). */
export function firstWord(v: unknown, endpoint: string): bigint {
  if (typeof v !== 'string' || !/^0x[0-9a-f]{64,}$/i.test(v)) throw new IngestError('invalid_payload', `${endpoint}: short eth_call result`);
  return BigInt(`0x${v.slice(2, 66)}`);
}

export function toNative(baseUnits: bigint, decimals: number): string {
  return new D(baseUnits.toString()).div(new D(10).pow(decimals)).toFixed(); // toFixed: never exponent notation
}

/** ABI: getL1Fee(bytes): selector, offset word, length word, data padded to 32 bytes. */
export function opStackL1FeeCalldata(): string {
  const payload = ERC20_TRANSFER_CALLDATA.slice(2);
  const padded = payload.padEnd(Math.ceil(payload.length / 64) * 64, '0');
  return `0x49948e0e${(32).toString(16).padStart(64, '0')}${(payload.length / 2).toString(16).padStart(64, '0')}${padded}`;
}

/** ABI: gasEstimateL1Component(address to, bool contractCreation, bytes data). */
export function arbitrumL1GasCalldata(): string {
  const payload = ERC20_TRANSFER_CALLDATA.slice(2);
  const padded = payload.padEnd(Math.ceil(payload.length / 64) * 64, '0');
  return (
    '0x77d488a2' + ARBITRUM_USDC.slice(2).toLowerCase().padStart(64, '0') + '0'.repeat(64) +
    (96).toString(16).padStart(64, '0') + (payload.length / 2).toString(16).padStart(64, '0') + padded
  );
}

/** Median of the recent prioritization fees (microLamports per CU), as Money Map. Empty → 0. */
export function solanaMedianPriority(result: unknown, endpoint: string): bigint {
  if (!Array.isArray(result)) throw new IngestError('invalid_payload', `${endpoint}: result is not an array`);
  const values = result
    .map((r) => record(r).prioritizationFee)
    .filter((n): n is number => typeof n === 'number' && Number.isInteger(n) && n >= 0)
    .map((n) => BigInt(n))
    .sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  return values[Math.floor(values.length / 2)] ?? 0n;
}

/** Priority lamports = ceil(microLamports/CU × CU / 1e6). */
export function solanaPriorityLamports(microLamportsPerCu: bigint, cu: number): bigint {
  const n = microLamportsPerCu * BigInt(cu);
  return (n + 999_999n) / 1_000_000n;
}

export function tronEnergyFee(json: unknown, endpoint: string): bigint {
  const list = record(json).chainParameter;
  if (!Array.isArray(list)) throw new IngestError('invalid_payload', `${endpoint}: no chainParameter list`);
  const v = list.map(record).find((p) => p.key === 'getEnergyFee')?.value;
  if (typeof v !== 'number' || !Number.isInteger(v) || v <= 0) throw new IngestError('invalid_payload', `${endpoint}: getEnergyFee missing`);
  return BigInt(v);
}

/** mempool.space halfHourFee in sat/vB (may be fractional). */
export function btcHalfHourFee(json: unknown, endpoint: string): Decimal {
  const v = record(json).halfHourFee;
  if (typeof v !== 'number' || !Number.isFinite(v) || v <= 0) throw new IngestError('invalid_payload', `${endpoint}: no halfHourFee`);
  return new D(String(v));
}
