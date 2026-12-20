// Pure parsing of the Western Union price catalog (ported from Money Map
// src/adapters/westernUnion.ts and scripts/build-quotes.ts).
// WU quotes on a principal basis: the fee is added on top of send_amount.

import type { NormalizedQuote, PayInCategory, PayOutCategory, QuoteTask } from '../../core/contracts.ts';
import { requireDecimalString, toDecimalString } from '../../core/decimal.ts';
import { IngestError } from '../../core/errors.ts';
import { variantKey } from '../../core/keys.ts';

export const WU_PARSER_VERSION = 'wu-1.0.0';

/** CC credit, DC debit, AC slow ACH, AR instant ACH. AD duplicates AR; AP/GP price like DC/CC. */
export const WU_FUND_IN_KEEP: ReadonlySet<string> = new Set(['CC', 'DC', 'AC', 'AR']);

const FUND_IN_CATEGORY: Record<string, PayInCategory> = {
  CC: 'credit_card', DC: 'debit_card', AC: 'bank_account', AD: 'bank_account', AR: 'bank_account', AP: 'wallet', GP: 'wallet',
};
const FUND_OUT_CATEGORY: Record<string, PayOutCategory> = {
  MM: 'cash_pickup', DB: 'bank_deposit', MB: 'mobile_wallet', D2: 'debit_card_push',
};

export function buildCatalogBody(task: QuoteTask, senderState: string) {
  return {
    receiver: { curr_iso3: task.corridor.destinationCurrency, cty_iso2_ext: task.corridor.destinationCountry },
    sender: {
      client: 'WUCOM',
      channel: 'WWEB',
      cty_iso2_ext: task.corridor.sourceCountry,
      curr_iso3: task.corridor.sourceCurrency,
      province_state: senderState,
      send_amount: Number(task.amount),
      funds_in: '*',
    },
  };
}

const DAY = 1440;

/**
 * WU speed codes: '0' = minutes; 'N' = up to N business days; 'a-b' = range.
 * Money Map rule: a range that starts at 0 but reaches days is reported as 1–b days.
 * Unknown codes give null (unknown), not 0.
 */
export function parseWuSpeed(raw: string): { min: number | null; max: number | null } {
  if (raw === '0') return { min: 0, max: 0 };
  const single = /^(\d+)$/.exec(raw);
  if (single) {
    const d = Number(single[1]);
    return { min: d * DAY, max: d * DAY };
  }
  const range = /^(\d+)-(\d+)$/.exec(raw);
  if (range) {
    let lo = Number(range[1]);
    let hi = Number(range[2]);
    if (lo > hi) [lo, hi] = [hi, lo];
    if (lo === 0 && hi > 0) lo = 1;
    return { min: lo * DAY, max: hi * DAY };
  }
  return { min: null, max: null };
}

function speedLabel(raw: string): string | null {
  if (raw === '0') return 'Minutes';
  if (/^\d+$/.test(raw)) return `Up to ${raw} days`;
  if (/^\d+-\d+$/.test(raw)) return `${raw} days`;
  return raw || null;
}

/**
 * WU reply codes that mean "this amount is outside what WU allows on this
 * corridor" (seen live: P1017 RECEIVE AMOUNT NOT WITHIN LIMIT FOR THIS CORRIDOR,
 * US-MX 10000). This is a provider rule, not a fault, so the adapter records
 * it as a rejection and the run stays a success.
 */
const WU_AMOUNT_LIMIT_CODES: ReadonlySet<string> = new Set(['P1017']);

export function amountLimitReason(json: unknown): string | null {
  if (!isObj(json) || !isObj(json.response_status)) return null;
  const s = json.response_status;
  const code = String(s.code ?? '');
  if (s.status === 0 || !WU_AMOUNT_LIMIT_CODES.has(code)) return null;
  return `outside provider amount limit: ${code} ${String(s.message ?? '')}`.trim();
}

export function parseCatalog(json: unknown, task: QuoteTask, observedAt: Date, ev: { sourceRef: string }): NormalizedQuote[] {
  const root = obj(json, 'response');
  const status = isObj(root.response_status) ? root.response_status : {};
  const code = typeof status.status === 'number' ? status.status : 0;
  const groups = Array.isArray(root.services_groups) ? root.services_groups : [];

  // 0 = OK; 1 = some options filtered but data may be usable; >1 = error.
  if (code > 1 || (code !== 0 && groups.length === 0)) {
    throw new IngestError('provider_error', `wu_catalog: status ${code} ${String(status.code ?? '')} ${String(status.message ?? '')}`.trim());
  }
  if (!Array.isArray(root.services_groups)) throw new IngestError('invalid_payload', 'wu_catalog: services_groups is missing');

  const quotes: NormalizedQuote[] = [];
  for (const rawSvc of groups) {
    const svc = obj(rawSvc, 'service group');
    const service = str(svc.service, 'service');
    const fundOut = str(svc.fund_out_mnem ?? svc.fund_out, 'fund_out_mnem');
    if (!Array.isArray(svc.pay_groups)) throw new IngestError('invalid_payload', 'wu_catalog: pay_groups is not an array');

    for (const rawPg of svc.pay_groups) {
      const pg = obj(rawPg, 'pay group');
      const fundIn = str(pg.fund_in, 'fund_in');
      if (!WU_FUND_IN_KEEP.has(fundIn)) continue;
      const speedRaw =
        typeof pg.speed_indicator === 'string'
          ? pg.speed_indicator
          : [pg.fund_in_speed, pg.fund_out_speed].filter((x) => typeof x === 'string' && x).join('-');
      const speed = parseWuSpeed(speedRaw);
      const fee = dec(pg.gross_fee, 'gross_fee');

      quotes.push({
        sourceEndpoint: 'wu_catalog',
        variantKey: variantKey('wu_catalog', service, `${fundIn}>${fundOut}`),
        amountBasis: 'send_principal',
        requestedAmount: task.amount,
        sendCurrency: task.corridor.sourceCurrency,
        receiveCurrency: task.corridor.destinationCurrency,
        senderTotal: dec(pg.gross_amount, 'gross_amount'),
        principal: dec(pg.send_amount, 'send_amount'),
        recipientAmount: reqDec(pg.receive_amount, 'receive_amount'),
        rate: dec(pg.fx_rate, 'fx_rate'),
        feeAmount: fee,
        feeCurrency: fee !== null ? task.corridor.sourceCurrency : null,
        feeProvider: null,
        feePayIn: null,
        feeDiscount: null,
        feeInclusion: 'added_on_top',
        payInCode: fundIn,
        payInCategory: FUND_IN_CATEGORY[fundIn] ?? 'other',
        payOutCode: fundOut,
        payOutCategory: FUND_OUT_CATEGORY[fundOut] ?? 'other',
        payoutService: typeof svc.service_name === 'string' ? svc.service_name : null,
        deliveryMinMinutes: speed.min,
        deliveryMaxMinutes: speed.max,
        speedLabel: speedLabel(speedRaw),
        quoteType: 'indicative',
        observedAt,
        providerCreatedAt: null,
        expiresAt: null,
        sourceRef: ev.sourceRef,
      });
    }
  }
  return quotes;
}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v);

function obj(v: unknown, what: string): Record<string, unknown> {
  if (!isObj(v)) throw new IngestError('invalid_payload', `wu_catalog: ${what} is not an object`);
  return v;
}
function str(v: unknown, field: string): string {
  if (typeof v !== 'string' || !v) throw new IngestError('invalid_payload', `wu_catalog: ${field} is missing`);
  return v;
}
function dec(v: unknown, field: string): string | null {
  try {
    return toDecimalString(v, field);
  } catch (e) {
    throw new IngestError('invalid_payload', `wu_catalog: ${(e as Error).message}`);
  }
}
function reqDec(v: unknown, field: string): string {
  try {
    return requireDecimalString(v, field);
  } catch (e) {
    throw new IngestError('invalid_payload', `wu_catalog: ${(e as Error).message}`);
  }
}
