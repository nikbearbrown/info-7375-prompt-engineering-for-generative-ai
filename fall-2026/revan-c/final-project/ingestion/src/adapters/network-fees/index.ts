// network-fees job: one task per chain. A task does 1–2 requests and stores
// 1–2 rows (Ethereum also gives the plain ETH transfer). Fees are in native
// units only; there is no USD price in M1 (owner decision, no CoinGecko).

import type { NetworkFeeObservation } from '../../core/contracts.ts';
import { Decimal } from '../../core/decimal.ts';
import { IngestError, toIngestError } from '../../core/errors.ts';
import type { HttpRequest, HttpResponse } from '../../core/http.ts';
import { jobRequestKey } from '../../core/keys.ts';
import type { JobTask, TaskContext } from '../../core/runner.ts';
import {
  ARBITRUM_NODE_INTERFACE, BTC_TRANSFER_VBYTES, CHAINS, NATIVE_TRANSFER_GAS, OP_GAS_PRICE_ORACLE,
  SOLANA_LAMPORTS_PER_SIGNATURE, SOLANA_TRANSFER_COMPUTE_UNITS, TRON_TRANSFER_ENERGY, type ChainDef,
} from './chains.ts';
import {
  NETWORK_FEE_PARSER_VERSION, arbitrumL1GasCalldata, btcHalfHourFee, firstWord, hexToBigInt, opStackL1FeeCalldata,
  rpcResult, solanaMedianPriority, solanaPriorityLamports, toNative, tronEnergyFee,
} from './parse.ts';

export const NETWORK_FEES_JOB_KEY = 'network-fees';

type Ctx = Pick<TaskContext, 'http' | 'signal' | 'now' | 'retry'>;
const ref = (r: HttpResponse) => `${r.sanitizedUrl}#sha256=${r.bodySha256}`;

async function get(ctx: Ctx, req: HttpRequest): Promise<HttpResponse> {
  return ctx.retry(() => ctx.http.request(req, ctx.signal));
}

async function rpc(ctx: Ctx, c: ChainDef, endpoint: string, method: string, params: unknown[]): Promise<{ result: unknown; r: HttpResponse }> {
  const r = await get(ctx, { method: 'POST', url: c.url, endpoint, body: { jsonrpc: '2.0', id: 1, method, params } });
  return { result: rpcResult(r.json, endpoint), r };
}

/** An optional extra part (L1 fee): a failure costs completeness, not the row. Blocks and deadlines still stop. */
async function optional<T>(fn: () => Promise<T>, what: string, warnings: IngestError[]): Promise<T | null> {
  try {
    return await fn();
  } catch (raw) {
    const err = toIngestError(raw);
    if (err.category === 'blocked' || err.category === 'deadline_exceeded') throw err;
    const w = new IngestError(err.category, `${what} unavailable; fee is execution only: ${err.message}`);
    w.attempts = err.attempts;
    warnings.push(w);
    return null;
  }
}

export interface ChainResult {
  rows: NetworkFeeObservation[];
  warnings: IngestError[];
}

export async function collectChain(c: ChainDef, ctx: Ctx): Promise<ChainResult> {
  const observedAt = ctx.now();
  const warnings: IngestError[] = [];
  const base = { providerSlug: c.provider, chain: c.chain, nativeSymbol: c.nativeSymbol, observedAt, parserVersion: NETWORK_FEE_PARSER_VERSION };
  const row = (kind: NetworkFeeObservation['transferKind'], fee: bigint, x: Pick<NetworkFeeObservation, 'unitPrice' | 'unitPriceUnit' | 'unitsUsed' | 'isComplete' | 'method' | 'sourceRef'>): NetworkFeeObservation => {
    if (fee <= 0n) throw new IngestError('invalid_payload', `${c.chain}: fee is not positive`);
    return { ...base, transferKind: kind, feeBaseUnits: fee.toString(), feeNative: toNative(fee, c.decimals), ...x };
  };

  if (c.kind === 'evm') {
    const gp = await rpc(ctx, c, `rpc_${c.chain}_gas_price`, 'eth_gasPrice', []);
    const gasPrice = hexToBigInt(gp.result, `rpc_${c.chain}_gas_price`);
    let gas = BigInt(c.gasUnits!);
    let extra = 0n;
    let complete = true;
    let method = `eth_gasPrice × ${c.gasUnits} gas`;
    const refs = [ref(gp.r)];

    if (c.arbitrumL1Gas) {
      const l1 = await optional(async () => {
        const x = await rpc(ctx, c, `rpc_${c.chain}_l1_gas`, 'eth_call', [{ to: ARBITRUM_NODE_INTERFACE, data: arbitrumL1GasCalldata() }, 'latest']);
        return { gas: firstWord(x.result, `rpc_${c.chain}_l1_gas`), r: x.r };
      }, 'Arbitrum L1 gas', warnings);
      if (l1) {
        gas += l1.gas;
        method += ` + ${l1.gas} L1 gas (NodeInterface.gasEstimateL1Component)`;
        refs.push(ref(l1.r));
      } else complete = false;
    }
    if (c.opStackL1Fee) {
      const l1 = await optional(async () => {
        const x = await rpc(ctx, c, `rpc_${c.chain}_l1_fee`, 'eth_call', [{ to: OP_GAS_PRICE_ORACLE, data: opStackL1FeeCalldata() }, 'latest']);
        return { fee: hexToBigInt(x.result, `rpc_${c.chain}_l1_fee`), r: x.r };
      }, 'OP-stack L1 data fee', warnings);
      if (l1) {
        extra = l1.fee;
        method += ` + ${l1.fee} wei L1 data fee (GasPriceOracle.getL1Fee)`;
        refs.push(ref(l1.r));
      } else complete = false;
    }

    const common = { unitPrice: gasPrice.toString(), unitPriceUnit: 'wei/gas', sourceRef: refs.join(' + ') };
    const rows = [row('token_transfer', gasPrice * gas + extra, { ...common, unitsUsed: gas.toString(), isComplete: complete, method })];
    if (c.chain === 'ethereum') {
      rows.push(row('native_transfer', gasPrice * BigInt(NATIVE_TRANSFER_GAS), {
        ...common, unitsUsed: String(NATIVE_TRANSFER_GAS), isComplete: true, method: `eth_gasPrice × ${NATIVE_TRANSFER_GAS} gas (plain ETH transfer)`,
      }));
    }
    return { rows, warnings };
  }

  if (c.kind === 'solana') {
    const ep = `rpc_${c.chain}_priority_fees`;
    const x = await rpc(ctx, c, ep, 'getRecentPrioritizationFees', [[]]);
    const micro = solanaMedianPriority(x.result, ep);
    const lamports = BigInt(SOLANA_LAMPORTS_PER_SIGNATURE) + solanaPriorityLamports(micro, SOLANA_TRANSFER_COMPUTE_UNITS);
    return {
      rows: [row('token_transfer', lamports, {
        unitPrice: micro.toString(), unitPriceUnit: 'microLamports/CU', unitsUsed: String(SOLANA_TRANSFER_COMPUTE_UNITS), isComplete: true,
        method: `${SOLANA_LAMPORTS_PER_SIGNATURE} lamports base + median priority fee (${micro} µL/CU × ${SOLANA_TRANSFER_COMPUTE_UNITS} CU, rounded up)`,
        sourceRef: ref(x.r),
      })],
      warnings,
    };
  }

  if (c.kind === 'tron') {
    const ep = 'trongrid_chain_parameters';
    const r = await get(ctx, { method: 'GET', url: c.url, endpoint: ep });
    const energyFee = tronEnergyFee(r.json, ep);
    return {
      rows: [row('token_transfer', energyFee * BigInt(TRON_TRANSFER_ENERGY), {
        unitPrice: energyFee.toString(), unitPriceUnit: 'sun/energy', unitsUsed: String(TRON_TRANSFER_ENERGY), isComplete: true,
        method: `${TRON_TRANSFER_ENERGY} energy × getEnergyFee (TRC-20 transfer to an existing holder, energy burned)`,
        sourceRef: ref(r),
      })],
      warnings,
    };
  }

  // bitcoin
  const ep = 'mempool_fees';
  const r = await get(ctx, { method: 'GET', url: c.url, endpoint: ep });
  const rate = btcHalfHourFee(r.json, ep);
  const sats = BigInt(rate.mul(BTC_TRANSFER_VBYTES).toDecimalPlaces(0, Decimal.ROUND_UP).toFixed(0));
  return {
    rows: [row('native_transfer', sats, {
      unitPrice: rate.toString(), unitPriceUnit: 'sat/vB', unitsUsed: String(BTC_TRANSFER_VBYTES), isComplete: true,
      method: `halfHourFee × ${BTC_TRANSFER_VBYTES} vB (1-in 2-out SegWit), rounded up`,
      sourceRef: ref(r),
    })],
    warnings,
  };
}

export function networkFeeTasks(chains: readonly ChainDef[] = CHAINS): JobTask[] {
  return chains.map((c) => ({
    label: `network-fee ${c.chain}`,
    group: c.provider,
    providerSlug: c.provider,
    requestKey: jobRequestKey('network-fee', c.chain),
    async run(ctx) {
      const { rows, warnings } = await collectChain(c, ctx);
      // Look up the ID first: a second connection inside the transaction deadlocks on PGlite.
      const providerId = await ctx.repo.lookupProviderId(c.provider);
      const stored = await ctx.write((tx) => ctx.repo.insertNetworkFees(tx, { runId: ctx.runId, providerId, dataOrigin: ctx.dataOrigin }, rows));
      return { stored, accepted: rows.length, rejected: 0, warnings };
    },
  }));
}
