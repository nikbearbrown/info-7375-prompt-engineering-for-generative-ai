"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { createClient, type ApiClient } from "@/lib/api";
import type { CompareResponse, Corridor, DataStatus } from "@/lib/types";
import { amountLabel, countryInSentence, formatMoney } from "@/lib/format";
import { Controls } from "./Controls";
import { DEFAULT_SELECTION, selectionToQuery, useUrlSelection, writeSelection, type Selection } from "@/lib/selection";
import { freshnessOf } from "@/lib/freshness";
import { FreshnessBadge } from "./FreshnessBadge";
import { QuoteTable } from "./QuoteTable";
import { EmptyMessage, ErrorMessage, LoadingRows } from "./StatusMessage";
import { BanksSection, ExcludedSummary, MarketNote, NotesBox, RoutesSection } from "./Estimates";
import styles from "./Dashboard.module.css";

interface Options {
  payIn: string[];
  payOut: string[];
}

function optionsOf(data: CompareResponse): Options {
  const payIn = new Set<string>();
  const payOut = new Set<string>();
  for (const r of data.results) {
    if (r.quote.pay_in?.category) payIn.add(r.quote.pay_in.category);
    if (r.quote.pay_out?.category) payOut.add(r.quote.pay_out.category);
  }
  return { payIn: [...payIn].sort(), payOut: [...payOut].sort() };
}

// One finished request: its key and its data or error.
type Result = { key: string; data: CompareResponse; error?: undefined } | { key: string; data?: undefined; error: unknown };

export function Dashboard({ client: given, onSnapshot, onComparison }: { client?: ApiClient; onSnapshot?: (time: string) => void; onComparison?: (data?: CompareResponse) => void }) {
  const client = useMemo(() => given ?? createClient(), [given]);
  const parsed = useUrlSelection();
  const [corridors, setCorridors] = useState<Corridor[] | null>(null);
  const [corridorError, setCorridorError] = useState<unknown>(null);
  const [status, setStatus] = useState<DataStatus | null>(null);
  const [statusError, setStatusError] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [lastData, setLastData] = useState<CompareResponse | null>(null);
  const [options, setOptions] = useState<Map<string, Options>>(() => new Map());
  const [attempt, setAttempt] = useState(0);
  const [now, setNow] = useState(() => new Date());

  // An unknown corridor (bad link) shows the default corridor.
  const sel: Selection | null =
    parsed && corridors && !corridors.some((c) => c.code === parsed.corridor)
      ? { ...DEFAULT_SELECTION, amount: parsed.amount }
      : parsed;

  // Corridors and data status: on load and on "Try again".
  useEffect(() => {
    const ac = new AbortController();
    client.corridors(ac.signal).then(
      (list) => { setCorridors(list); setCorridorError(null); },
      (e) => { if (!ac.signal.aborted) setCorridorError(e); },
    );
    client.dataStatus(ac.signal).then(
      (s) => { setStatus(s); setStatusError(false); },
      () => { if (!ac.signal.aborted) setStatusError(true); },
    );
    return () => ac.abort();
  }, [client, attempt]);

  const corridor = sel?.corridor;
  const amount = sel?.amount;
  const payIn = sel?.payIn ?? "";
  const payOut = sel?.payOut ?? "";
  const key = sel ? `${selectionToQuery(sel)}#${attempt}` : "";

  // The comparison: on each change of the selection.
  useEffect(() => {
    if (!corridor || !amount) return;
    const ac = new AbortController();
    client
      .compare(
        {
          corridor,
          amount,
          ...(payIn ? { pay_in: [payIn] } : {}),
          ...(payOut ? { pay_out: [payOut] } : {}),
          include_routes: true,
          include_banks: true,
        },
        ac.signal,
      )
      .then(
        (data) => {
          if (!payIn && !payOut) setOptions((m) => new Map(m).set(`${corridor}|${amount}`, optionsOf(data)));
          setResult({ key, data });
          setLastData(data);
        },
        (error) => {
          if (!ac.signal.aborted) setResult({ key, error });
        },
      );
    return () => ac.abort();
  }, [client, corridor, amount, payIn, payOut, key]);

  // Update "N minutes ago" once a minute.
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 60_000);
    return () => clearInterval(t);
  }, []);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  const current = sel ?? DEFAULT_SELECTION;
  const loading = !result || result.key !== key;
  const error = !loading && result.error !== undefined ? result.error : null;
  const shown = loading ? lastData : (result.data ?? null);
  const info = corridors?.find((c) => c.code === current.corridor);
  const destCurrency = info?.destination_currency ?? "";
  const opts =
    options.get(`${current.corridor}|${current.amount}`) ?? (shown ? optionsOf(shown) : { payIn: [], payOut: [] });
  const filtered = Boolean(current.payIn || current.payOut);
  const countryLabel = info ? countryInSentence(info.destination_country) : current.corridor;

  useEffect(() => { onComparison?.(loading || filtered ? undefined : shown ?? undefined); }, [onComparison, loading, filtered, shown]);
  const when = !statusError && status && freshnessOf(status).quotesUpdatedAt;
  useEffect(() => {
    onSnapshot?.(when ? new Date(when).toLocaleString("en-GB", {day:"numeric", month:"short", hour:"2-digit", minute:"2-digit", timeZone:"UTC"}) + " UTC" : "");
  }, [when, onSnapshot]);
  const currency = shown?.results[0]?.quote.receive_currency ?? shown?.routes?.results[0]?.legs.at(-1)?.out_currency ?? destCurrency;

  return (
    <div className={styles.dashboard} id="compare">
      <Controls
        corridors={corridors}
        value={current}
        payInOptions={opts.payIn}
        payOutOptions={opts.payOut}
        onChange={writeSelection}
      />
      {corridorError !== null && <ErrorMessage error={corridorError} onRetry={retry} />}
      {(statusError || (status && freshnessOf(status).level !== "ok")) && <FreshnessBadge status={status} error={statusError} now={now} />}

      <section aria-labelledby="direct-title" aria-busy={loading}>
        <h2 id="direct-title" className="sr">
          Send {amountLabel(current.amount)} to {countryLabel}
        </h2>
        {error !== null && <ErrorMessage error={error} onRetry={retry} />}
        {error === null && !shown && <LoadingRows label="Loading quotes…" />}
        {error === null && shown && (
          <div className={loading ? styles.updating : undefined}>
            {loading && <p className={styles.updatingText} role="status">Updating…</p>}
            {shown.results.length === 0 && (
              <EmptyMessage>
                <p>No direct quotes for this amount{filtered ? " and these methods" : ""}.</p>
                {filtered && <p>Choose &ldquo;Any method&rdquo; to see all quotes.</p>}
              </EmptyMessage>
            )}
            {shown.results.length > 0 && <Summary data={shown}/>}
            {hasMarketGap(shown) && <MarketNote country={countryLabel}/>}
            {filtered && <p>Method filters apply to direct quotes only. Estimates appear separately below.</p>}
            <QuoteTable key={shown.corridor + shown.amount + filtered} data={shown} filtered={filtered} currency={currency} client={client} />
            <h2 id="sources">Sources and assumptions</h2>
            {!statusError && status && freshnessOf(status).level === "ok" && <FreshnessBadge status={status} error={false} now={now}/>}
            <p>Direct quotes come from providers. Calculated payouts use exchange bids and published fees. The bid can change before you sell.
              {shown.reference && <> Reference rate from {shown.reference.source}.</>}
              {shown.corridor === "US-MX" && shown.routes?.results.some(r => r.offramp === "bitso") && <> Bitso estimates assume a free SPEI withdrawal.</>}
            </p>
            <ExcludedSummary items={shown.excluded} noun="quote" />
            <NotesBox title="About these numbers" notes={shown.notes} />
          </div>
        )}
      </section>
      {error === null && shown && (
        <div className={loading ? styles.updating : undefined}>
          {filtered || !shown.routes?.results.length ? <RoutesSection routes={shown.routes} country={countryLabel} /> : <>
            <ExcludedSummary items={shown.routes.excluded} noun="route" />
            <NotesBox title="About these routes" notes={shown.routes.notes} />
          </>}
          <BanksSection banks={shown.banks} currency={currency} />
          <a href="https://github.com/revan1010/reminx">Source code ↗</a>
        </div>
      )}
    </div>
  );
}

// True when a result shows the gap between the official and the market rate.
export function hasMarketGap(d: CompareResponse): boolean {
  const flags = [
    ...d.results.flatMap((r) => r.flags),
    ...(d.routes?.results.flatMap((r) => r.flags) ?? []),
    ...(d.banks?.results.flatMap((b) => b.flags) ?? []),
  ] as string[];
  return flags.includes("negative_cost") || flags.includes("parallel_market");
}

function Summary({ data }: { data: CompareResponse }) {
  const best = data.results[0]!;
  const q = best.quote;
  return (
    <p className="sr">
      Best direct quote: <strong>{q.provider_name}</strong> — they receive{" "}
      <strong>{formatMoney(q.recipient_amount, q.receive_currency)}</strong> when you pay{" "}
      {formatMoney(q.sender_total, q.send_currency)}. {data.results.length} quotes compared.
    </p>
  );
}
