// Pure parsing of Wise responses (ported from Money Map src/adapters/wise.ts,
// with decimal strings, NULL-not-zero fees and explicit rejections).

import type { NormalizedQuote, PayInCategory, PayOutCategory, QuoteTask, Rejection } from '../../core/contracts.ts';
import { Decimal, requireDecimalString, toDecimalString } from '../../core/decimal.ts';
import { IngestError } from '../../core/errors.ts';
import { variantKey } from '../../core/keys.ts';

export const WISE_PARSER_VERSION = 'wise-1.0.0';

/** Pay-in rails a typical US sender uses. Card sub-codes and business cards are dropped. */
export const WISE_PAY_IN_KEEP: ReadonlySet<string> = new Set([
  'DIRECT_DEBIT', 'BANK_TRANSFER', 'DEBIT', 'CREDIT', 'APPLE_PAY', 'GOOGLE_PAY', 'BALANCE', 'PISP', 'SWIFT',
]);

const PAY_IN_CATEGORY: Record<string, PayInCategory> = {
  DIRECT_DEBIT: 'bank_account', BANK_TRANSFER: 'bank_account', PISP: 'bank_account', SWIFT: 'bank_account',
  DEBIT: 'debit_card', CREDIT: 'credit_card', BALANCE: 'wallet', APPLE_PAY: 'wallet', GOOGLE_PAY: 'wallet',
};
const PAY_OUT_CATEGORY: Record<string, PayOutCategory> = {
  BANK_TRANSFER: 'bank_deposit', SWIFT: 'bank_deposit', BALANCE: 'mobile_wallet',
};

export interface Evidence {
  sourceRef: string;
}

// ─── v3 quotes ──────────────────────────────────────────────────────────────

export function buildV3Body(task: QuoteTask) {
  return {
    sourceCurrency: task.corridor.sourceCurrency,
    targetCurrency: task.corridor.destinationCurrency,
    sourceAmount: Number(task.amount),
    profileCountry: task.corridor.sourceCountry,
    preferredPayIn: 'BANK_TRANSFER',
  };
}

export interface V3Parsed {
  quotes: NormalizedQuote[];
  rejections: Rejection[];
}

export function parseV3(json: unknown, task: QuoteTask, observedAt: Date, ev: Evidence): V3Parsed {
  const root = obj(json, 'v3 response');
  const rate = toDecimalStringOr(root.rate, 'rate');
  const options = root.paymentOptions;
  if (!Array.isArray(options)) throw new IngestError('invalid_payload', 'wise_v3: paymentOptions is not an array');

  const providerCreatedAt = optDate(root.createdTime);
  const expiresAt = optDate(root.rateExpirationTime) ?? optDate(root.expirationTime);
  const quotes: NormalizedQuote[] = [];
  const rejections: Rejection[] = [];

  for (const raw of options) {
    const o = obj(raw, 'payment option');
    const payIn = str(o.payIn, 'payIn');
    const payOut = str(o.payOut, 'payOut');
    if (!WISE_PAY_IN_KEEP.has(payIn)) continue; // not a rail we track: drop silently
    const vKey = variantKey('wise_v3', `${payIn}>${payOut}`);

    if (o.disabled === true) {
      const reason = isObj(o.disabledReason) && typeof o.disabledReason.message === 'string' ? o.disabledReason.message : 'no reason given';
      rejections.push({ variantKey: vKey, reason: `method disabled: ${reason}` });
      continue;
    }

    const fee = isObj(o.fee) ? o.fee : null;
    const deliveryMin = minutesUntil(o.estimatedDelivery, observedAt);
    quotes.push({
      sourceEndpoint: 'wise_v3',
      variantKey: vKey,
      amountBasis: 'sender_total',
      requestedAmount: task.amount,
      sendCurrency: str(o.sourceCurrency, 'sourceCurrency'),
      receiveCurrency: str(o.targetCurrency, 'targetCurrency'),
      senderTotal: toDecimalStringOr(o.sourceAmount, 'sourceAmount'),
      principal: null, // Wise does not report it; we do not derive it as fact
      recipientAmount: requireDecimalStringOr(o.targetAmount, 'targetAmount'),
      rate,
      feeAmount: fee ? toDecimalStringOr(fee.total, 'fee.total') : null,
      feeCurrency: fee && fee.total !== undefined && fee.total !== null ? str(o.sourceCurrency, 'sourceCurrency') : null,
      feeProvider: fee ? toDecimalStringOr(fee.transferwise, 'fee.transferwise') : null,
      feePayIn: fee ? toDecimalStringOr(fee.payIn, 'fee.payIn') : null,
      feeDiscount: fee ? toDecimalStringOr(fee.discount, 'fee.discount') : null,
      feeInclusion: 'included_in_sender_total',
      payInCode: payIn,
      payInCategory: PAY_IN_CATEGORY[payIn] ?? 'other',
      payOutCode: payOut,
      payOutCategory: PAY_OUT_CATEGORY[payOut] ?? 'other',
      payoutService: null,
      deliveryMinMinutes: deliveryMin,
      deliveryMaxMinutes: deliveryMin,
      speedLabel: typeof o.formattedEstimatedDelivery === 'string' ? stripTags(o.formattedEstimatedDelivery) : null,
      quoteType: 'indicative',
      observedAt,
      providerCreatedAt,
      expiresAt,
      sourceRef: ev.sourceRef,
    });
  }
  return { quotes, rejections };
}

// ─── v4 comparisons (the only source of the US ACH rail) ─────────────────────

export function buildV4Url(task: QuoteTask, payInMethod: 'DIRECT_DEBIT' | 'BANK_TRANSFER'): string {
  const q = new URLSearchParams({
    sendAmount: task.amount,
    sourceCurrency: task.corridor.sourceCurrency,
    targetCurrency: task.corridor.destinationCurrency,
    sourceCountry: task.corridor.sourceCountry,
    filter: 'POPULAR',
    includeWise: 'true',
    numberOfProviders: '3',
    payInMethod,
  });
  return `https://wise.com/gateway/v4/comparisons?${q.toString()}`;
}

export interface V4Quote {
  fee: string;
  rate: string;
  receivedAmount: string;
  deliveryMinMinutes: number | null;
  deliveryMaxMinutes: number | null;
}

export function parseV4(json: unknown): V4Quote {
  const root = obj(json, 'v4 response');
  if (!Array.isArray(root.providers)) throw new IngestError('invalid_payload', 'wise_v4: providers is not an array');
  const wise = root.providers.find(
    (p): p is Record<string, unknown> => isObj(p) && /wise/i.test(String(p.alias ?? p.name ?? '')),
  );
  const quote = wise && Array.isArray(wise.quotes) && isObj(wise.quotes[0]) ? wise.quotes[0] : null;
  if (!quote) throw new IngestError('invalid_payload', 'wise_v4: no Wise quote in the comparison');
  const duration = isObj(quote.deliveryEstimation) && isObj(quote.deliveryEstimation.duration) ? quote.deliveryEstimation.duration : {};
  return {
    fee: requireDecimalStringOr(quote.fee, 'fee'),
    rate: requireDecimalStringOr(quote.rate, 'rate'),
    receivedAmount: requireDecimalStringOr(quote.receivedAmount, 'receivedAmount'),
    deliveryMinMinutes: isoDurationMinutes(duration.min),
    deliveryMaxMinutes: isoDurationMinutes(duration.max),
  };
}

/**
 * v4 silently returns the default price for pay-in values it does not know.
 * Trust its ACH row only if its wire price equals v3's wire price (so v4 is
 * honouring payInMethod for this corridor) and ACH differs from wire.
 */
export function crossCheckAch(v3Wire: NormalizedQuote | undefined, v4Wire: V4Quote, v4Ach: V4Quote): string | null {
  if (!v3Wire || v3Wire.feeAmount === null) return 'no v3 wire fee to compare with';
  if (new Decimal(v4Wire.fee).minus(v3Wire.feeAmount).abs().gte('0.01')) {
    return `v4 wire fee ${v4Wire.fee} ≠ v3 wire fee ${v3Wire.feeAmount}`;
  }
  if (new Decimal(v4Ach.fee).minus(v4Wire.fee).abs().lt('0.01')) {
    return `v4 ACH fee equals the wire fee (${v4Ach.fee}); v4 may be ignoring payInMethod`;
  }
  return null;
}

export function achQuote(task: QuoteTask, ach: V4Quote, observedAt: Date, ev: Evidence): NormalizedQuote {
  return {
    sourceEndpoint: 'wise_v4_comparison',
    variantKey: variantKey('wise_v4_comparison', 'DIRECT_DEBIT>BANK_TRANSFER'),
    amountBasis: 'sender_total',
    requestedAmount: task.amount,
    sendCurrency: task.corridor.sourceCurrency,
    receiveCurrency: task.corridor.destinationCurrency,
    senderTotal: task.amount,
    principal: null,
    recipientAmount: ach.receivedAmount,
    rate: ach.rate,
    feeAmount: ach.fee,
    feeCurrency: task.corridor.sourceCurrency,
    // v4 gives the total only; the split is unknown, not zero.
    feeProvider: null,
    feePayIn: null,
    feeDiscount: null,
    feeInclusion: 'included_in_sender_total',
    payInCode: 'DIRECT_DEBIT',
    payInCategory: 'bank_account',
    payOutCode: 'BANK_TRANSFER',
    payOutCategory: 'bank_deposit',
    payoutService: null,
    deliveryMinMinutes: ach.deliveryMinMinutes,
    deliveryMaxMinutes: ach.deliveryMaxMinutes,
    speedLabel: null,
    quoteType: 'indicative',
    observedAt,
    providerCreatedAt: null,
    expiresAt: null,
    sourceRef: ev.sourceRef,
  };
}

// ─── helpers ────────────────────────────────────────────────────────────────

/** ISO-8601 durations Wise emits (PT1S, PT30M, PT24H, P1D) → whole minutes. */
export function isoDurationMinutes(iso: unknown): number | null {
  if (typeof iso !== 'string') return null;
  const m = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$/.exec(iso.trim());
  if (!m || (!m[1] && !m[2] && !m[3] && !m[4])) return null;
  const seconds = Number(m[1] ?? 0) * 86_400 + Number(m[2] ?? 0) * 3_600 + Number(m[3] ?? 0) * 60 + Number(m[4] ?? 0);
  return Math.ceil(seconds / 60);
}

function minutesUntil(iso: unknown, from: Date): number | null {
  const d = optDate(iso);
  if (!d) return null;
  return Math.max(0, Math.round((d.getTime() - from.getTime()) / 60_000));
}

function optDate(v: unknown): Date | null {
  if (typeof v !== 'string') return null;
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? null : d;
}

function stripTags(s: string): string {
  return s.replace(/<[^>]*>/g, '').trim();
}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);

function obj(v: unknown, what: string): Record<string, unknown> {
  if (!isObj(v)) throw new IngestError('invalid_payload', `wise: ${what} is not an object`);
  return v;
}

function str(v: unknown, field: string): string {
  if (typeof v !== 'string' || v.length === 0) throw new IngestError('invalid_payload', `wise: ${field} is missing`);
  return v;
}

function toDecimalStringOr(v: unknown, field: string): string | null {
  try {
    return toDecimalString(v, field);
  } catch (e) {
    throw new IngestError('invalid_payload', `wise: ${(e as Error).message}`);
  }
}

function requireDecimalStringOr(v: unknown, field: string): string {
  try {
    return requireDecimalString(v, field);
  } catch (e) {
    throw new IngestError('invalid_payload', `wise: ${(e as Error).message}`);
  }
}
