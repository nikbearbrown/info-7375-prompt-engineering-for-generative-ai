// Per-chain models for the cost of ONE transfer (logic and constants from
// Money Map scripts/lib/gas-chains.ts). On-chain gas only; exchange
// withdrawal fees are not modelled here. Tempo (a documented constant, not a
// measurement) is left out.

import type { Chain } from '../../core/contracts.ts';

export interface ChainDef {
  chain: Chain;
  kind: 'evm' | 'solana' | 'tron' | 'bitcoin';
  /** providers.slug and task group: one host = one group. */
  provider: 'publicnode' | 'solana_rpc' | 'trongrid' | 'mempool_space';
  url: string;
  nativeSymbol: string;
  decimals: number;
  /** EVM: gas units of one ERC-20 transfer (mid-range constant, so hourly movement is price, not estimator noise). */
  gasUnits?: number;
  /** OP stack: add the L1 data fee from the GasPriceOracle predeploy. */
  opStackL1Fee?: boolean;
  /** Arbitrum: add the L1 calldata gas from NodeInterface.gasEstimateL1Component. */
  arbitrumL1Gas?: boolean;
}

export const ERC20_TRANSFER_GAS = 65_000;
/** Plain ETH transfer: fixed by the protocol. */
export const NATIVE_TRANSFER_GAS = 21_000;

export const CHAINS: readonly ChainDef[] = [
  { chain: 'ethereum', kind: 'evm', provider: 'publicnode', url: 'https://ethereum-rpc.publicnode.com', nativeSymbol: 'ETH', decimals: 18, gasUnits: ERC20_TRANSFER_GAS },
  { chain: 'base', kind: 'evm', provider: 'publicnode', url: 'https://base-rpc.publicnode.com', nativeSymbol: 'ETH', decimals: 18, gasUnits: 55_000, opStackL1Fee: true },
  { chain: 'polygon', kind: 'evm', provider: 'publicnode', url: 'https://polygon-bor-rpc.publicnode.com', nativeSymbol: 'POL', decimals: 18, gasUnits: ERC20_TRANSFER_GAS },
  { chain: 'arbitrum', kind: 'evm', provider: 'publicnode', url: 'https://arbitrum-one-rpc.publicnode.com', nativeSymbol: 'ETH', decimals: 18, gasUnits: ERC20_TRANSFER_GAS, arbitrumL1Gas: true },
  { chain: 'solana', kind: 'solana', provider: 'solana_rpc', url: 'https://api.mainnet-beta.solana.com', nativeSymbol: 'SOL', decimals: 9 },
  { chain: 'tron', kind: 'tron', provider: 'trongrid', url: 'https://api.trongrid.io/wallet/getchainparameters', nativeSymbol: 'TRX', decimals: 6 },
  { chain: 'bitcoin', kind: 'bitcoin', provider: 'mempool_space', url: 'https://mempool.space/api/v1/fees/recommended', nativeSymbol: 'BTC', decimals: 8 },
];

/** OP-stack GasPriceOracle predeploy (same address on Base / Optimism). */
export const OP_GAS_PRICE_ORACLE = '0x420000000000000000000000000000000000000F';
/** Arbitrum NodeInterface precompile (answers eth_call only). */
export const ARBITRUM_NODE_INTERFACE = '0x00000000000000000000000000000000000000C8';
/** Native USDC on Arbitrum One: the `to` of the transfer being estimated. */
export const ARBITRUM_USDC = '0xaf88d065e77c8cC2239327C5EDb3A432268e5831';
/** Representative calldata for transfer(address,uint256). */
export const ERC20_TRANSFER_CALLDATA =
  '0xa9059cbb' + '000000000000000000000000' + 'dead'.repeat(10) + '0000000000000000000000000000000000000000000000000000000005f5e100';

export const SOLANA_LAMPORTS_PER_SIGNATURE = 5_000;
export const SOLANA_TRANSFER_COMPUTE_UNITS = 40_000;
/** Energy of a TRC-20 transfer to an address that already holds USDT. */
export const TRON_TRANSFER_ENERGY = 32_000;
/** One-input, two-output native SegWit spend. */
export const BTC_TRANSFER_VBYTES = 141;
