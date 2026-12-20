// The boundary between provider adapters and storage. Adapters turn provider
// JSON into NormalizedQuote; nothing provider-specific passes this line.

import type { IngestError } from './errors.ts';
import type { HttpClient } from './http.ts';

export type AmountBasis = 'sender_total' | 'send_principal';
export type FeeInclusion = 'included_in_sender_total' | 'added_on_top' | 'unknown';
export type QuoteType = 'indicative' | 'firm' | 'unknown';
export type DataOrigin = 'live' | 'fixture';

export type PayInCategory = 'debit_card' | 'credit_card' | 'bank_account' | 'wallet' | 'cash' | 'other';
export type PayOutCategory = 'bank_deposit' | 'cash_pickup' | 'mobile_wallet' | 'debit_card_push' | 'home_delivery' | 'other';

export interface Corridor {
  code: string; // 'US-IN'
  sourceCountry: string;
  destinationCountry: string;
  sourceCurrency: string;
  destinationCurrency: string;
}

export interface QuoteTask {
  corridor: Corridor;
  /** Decimal string in the source currency, e.g. "100". */
  amount: string;
}

/** Money fields are decimal strings. null = unknown, "0" = confirmed zero. */
export interface NormalizedQuote {
  sourceEndpoint: string;
  variantKey: string;
  amountBasis: AmountBasis;
  requestedAmount: string;
  sendCurrency: string;
  receiveCurrency: string;
  senderTotal: string | null;
  principal: string | null;
  recipientAmount: string;
  rate: string | null;
  feeAmount: string | null;
  feeCurrency: string | null;
  feeProvider: string | null;
  feePayIn: string | null;
  feeDiscount: string | null;
  feeInclusion: FeeInclusion;
  payInCode: string;
  payInCategory: PayInCategory;
  payOutCode: string;
  payOutCategory: PayOutCategory;
  payoutService: string | null;
  deliveryMinMinutes: number | null;
  deliveryMaxMinutes: number | null;
  speedLabel: string | null;
  quoteType: QuoteType;
  observedAt: Date;
  providerCreatedAt: Date | null;
  expiresAt: Date | null;
  sourceRef: string;
}

export interface Rejection {
  variantKey: string | null;
  reason: string;
}

export interface CollectResult {
  quotes: NormalizedQuote[];
  /** Variants the adapter dropped on purpose, with a reason (e.g. method disabled). */
  rejections: Rejection[];
  /** Sub-request failures that did not stop the task (e.g. ACH cross-check request failed). */
  warnings: IngestError[];
}

export interface AdapterContext {
  http: HttpClient;
  signal: AbortSignal;
  now: () => Date;
  /** Wraps one HTTP call with bounded retry. */
  retry: <T>(fn: () => Promise<T>) => Promise<T>;
}

export interface RemittanceAdapter {
  readonly providerSlug: 'wise' | 'western_union';
  readonly parserVersion: string;
  /** What the requested amount means for this provider's calculator. */
  readonly amountBasis: AmountBasis;
  collect(task: QuoteTask, ctx: AdapterContext): Promise<CollectResult>;
}

// ---------------------------------------------------------------------------
// FX job (M1 step 6): reference rates and stablecoin off-ramp bids.
// Not remittance quotes; they go to their own tables.

export type StablecoinAsset = 'USDC' | 'USDT';
/** Assets in exchange_bids: the stablecoins, plus ETH (for the ETH/USD price of the Ethereum send fee, M4b). */
export type BidAsset = StablecoinAsset | 'ETH';

/** rate = quoteCurrency units per 1 baseCurrency unit, as a decimal string. */
export interface FxRate {
  quoteCurrency: string;
  rate: string;
}

export interface FxSnapshot {
  providerSlug: 'exchangerate_fun' | 'open_er_api';
  baseCurrency: string;
  rates: FxRate[];
  /** true when the primary source failed and this came from the fallback. */
  isFallback: boolean;
  providerTimestamp: Date | null;
  observedAt: Date;
  sourceRef: string;
  parserVersion: string;
}

/** bestBid = quoteCurrency units per 1 asset. Decimal strings. */
export interface ExchangeBid {
  providerSlug: string;
  asset: BidAsset;
  quoteCurrency: string;
  marketSymbol: string;
  priceType: 'best_bid';
  bestBid: string;
  /** Visible bid depth in asset units; null = unknown. */
  bidDepthBase: string | null;
  bidLevels: number | null;
  providerTimestamp: Date | null;
  observedAt: Date;
  sourceRef: string;
  parserVersion: string;
}

// ---------------------------------------------------------------------------
// network-fees job (M1 step 7): on-chain cost of one transfer, native units only.

export type Chain = 'ethereum' | 'base' | 'polygon' | 'arbitrum' | 'solana' | 'tron' | 'bitcoin';

export interface NetworkFeeObservation {
  providerSlug: string;
  chain: Chain;
  transferKind: 'token_transfer' | 'native_transfer';
  nativeSymbol: string;
  /** Integer string: wei, lamports, sun or sats. */
  feeBaseUnits: string;
  /** Decimal string: feeBaseUnits / 10^decimals. */
  feeNative: string;
  unitPrice: string | null;
  unitPriceUnit: string | null;
  unitsUsed: string | null;
  /** false when an optional part (L1 fee) was missing, so the fee reads low. */
  isComplete: boolean;
  method: string;
  observedAt: Date;
  sourceRef: string;
  parserVersion: string;
}
