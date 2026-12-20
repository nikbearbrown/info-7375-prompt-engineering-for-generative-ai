/**
 * Cost of a model call from its token counts, in integer micro-USD.
 *
 * Prices are USD per million tokens, which is numerically the same as micro-USD per token, so the
 * arithmetic stays in integers. They are a snapshot (checked 2026-12-10 against Anthropic's published
 * list); update them here, with the date, when prices change. An unknown model throws: a call whose
 * cost cannot be computed must not be charged as zero.
 */

export interface TokenUsage {
  readonly input_tokens: number;
  readonly output_tokens: number;
  readonly cache_creation_input_tokens?: number | null;
  readonly cache_read_input_tokens?: number | null;
}

interface Price {
  readonly input: number;
  readonly output: number;
  /** Cache reads per million tokens. Where unpublished here, reads are charged at the full input price (an overestimate). */
  readonly cacheRead?: number;
}

export const MODEL_PRICES: Readonly<Record<string, Price>> = {
  'claude-fable-5-2': { input: 8, output: 40, cacheRead: 0.2 },
  'claude-opus-5-5': { input: 4, output: 20, cacheRead: 0.2 },
  'claude-sonnet-5-5': { input: 2, output: 10, cacheRead: 0.1 },
  'claude-haiku-5-5': { input: 0.1, output: 0.5 },
};

/** Cache writes (5 minute) are charged at 1.25 times the input price. Overestimating is the safe direction. */
const CACHE_WRITE_FACTOR = 1.25;

export function usageToUsdMicros(model: string, usage: TokenUsage): number {
  const price = MODEL_PRICES[model];
  if (!price) throw new RangeError(`no price known for model "${model}"`);
  const n = (v: number | null | undefined) => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 0);
  const micros =
    n(usage.input_tokens) * price.input +
    n(usage.output_tokens) * price.output +
    n(usage.cache_creation_input_tokens) * price.input * CACHE_WRITE_FACTOR +
    n(usage.cache_read_input_tokens) * (price.cacheRead ?? price.input);
  return Math.ceil(micros - 1e-9);
}
