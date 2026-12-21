"use client";
// Step 6b: estimated stablecoin routes, bank estimates, excluded items, notes.
// All numbers are API values, only formatted for display.
import type { Bank, Banks, Route, Routes } from "@/lib/types";
import {
  chainName,
  excludedText,
  FEE_KIND_TEXT,
  flagText,
  formatCheckDate,
  formatMoney,
  formatPercent,
  formatRate,
  fundingName,
  NO_BANK_TEXT,
  NO_ROUTE_TEXT,
  venueName,
} from "@/lib/format";
import styles from "./Estimates.module.css";

// "N items not shown" with the count per reason, folded by default.
export function ExcludedSummary({ items, noun }: { items: { reason: string }[]; noun: string }) {
  if (items.length === 0) return null;
  const counts = new Map<string, number>();
  for (const i of items) counts.set(i.reason, (counts.get(i.reason) ?? 0) + 1);
  return (
    <details className={styles.excluded}>
      <summary>
        {items.length} {noun}
        {items.length === 1 ? "" : "s"} not shown
      </summary>
      <ul>
        {[...counts].map(([reason, n]) => (
          <li key={reason}>
            {excludedText(reason)}: {n}
          </li>
        ))}
      </ul>
    </details>
  );
}

export function NotesBox({ title, notes }: { title: string; notes: string[] }) {
  if (notes.length === 0) return null;
  return (
    <details className={styles.notes}>
      <summary>{title}</summary>
      <ul>
        {notes.map((n) => (
          <li key={n}>{n}</li>
        ))}
      </ul>
    </details>
  );
}

// Shown when a result has negative_cost or parallel_market.
export function MarketNote({ country }: { country: string }) {
  return (
    <aside className={styles.marketNote} aria-label="About negative costs">
      <p>
        <strong>Why is the cost below zero?</strong> {country.charAt(0).toUpperCase() + country.slice(1)} has an official exchange rate and a higher market rate.
        Reminx compares with the official rate. A provider that pays near the market rate gives more than the official
        rate, so the cost shows below zero. This is correct, not an error.
      </p>
    </aside>
  );
}

function FlagList({ flags }: { flags: string[] }) {
  const shown = flags.filter((f) => f !== "estimated");
  if (shown.length === 0) return null;
  return (
    <ul className={styles.flagList} aria-label="Limits of this estimate">
      {shown.map((f) => (
        <li key={f}>{flagText(f)}</li>
      ))}
    </ul>
  );
}

function RankLine({ directRank }: { directRank: number }) {
  return <>Would rank #{directRank} among the direct quotes.</>;
}

export function RoutesSection({ routes, country }: { routes: Routes | undefined; country: string }) {
  if (!routes) return null;
  return (
    <section aria-labelledby="routes-title" className={styles.section}>
      <h2 id="routes-title" className={styles.h2}>
        Stablecoin routes <span className={styles.estimated}>Estimated</span>
      </h2>
      <p className={styles.intro}>
        Buy a US dollar stablecoin on Coinbase, send it on a blockchain, and sell it on an exchange in {country}. These
        are estimates from exchange prices and published fees, not prices you can lock in.
      </p>
      {routes.results.length === 0 ? (
        <p className={styles.empty}>
          {(routes.no_route_reason && NO_ROUTE_TEXT[routes.no_route_reason]) ?? "No stablecoin route for this amount."}
        </p>
      ) : (
        <div className={styles.cards}>
          {routes.results.map((r) => (
            <RouteCard key={r.route_id} route={r} />
          ))}
        </div>
      )}
      <ExcludedSummary items={routes.excluded} noun="route" />
      <NotesBox title="About these routes" notes={routes.notes} />
    </section>
  );
}

// Older comparison snapshots include the funding method only.
export function routeTime(route: Route, alternate = false) {
  if (!alternate && route.timing?.summary) return route.timing.summary;
  if (route.funding_method === "ach") return "1–3 days (ACH)";
  return route.timing?.payout ? route.timing.payout + " payout" : "Instant card funding";
}

export function RouteCard({ route: r }: { route: Route }) {
  const [onramp, transfer, offramp] = r.legs;
  const dest = r.legs.at(-1)?.out_currency ?? "";
  return (
    <article className={styles.card} aria-labelledby={`route-${r.route_id}`}>
      <h3 id={`route-${r.route_id}`} className={styles.h3}>
        {r.asset} on {chainName(r.chain)} → {venueName(r.offramp)}
      </h3>
      <p className={styles.method}>Pay by {fundingName(r.funding_method)}</p>
      <p className={styles.meta}>Estimated timing · {routeTime(r)}</p>
      {r.timing && <p className={styles.meta}>
        Funding · {r.timing.funding}
        {r.timing.network && <> · Network · {r.timing.network}</>}
        {r.timing.payout && <> · Payout · {r.timing.payout}</>}
      </p>}
      <p className={styles.big}>
        They receive about <strong>{formatMoney(r.recipient_amount, dest)}</strong>
      </p>
      <p className={styles.meta}>
        You pay {formatMoney(r.sender_total, onramp?.in_currency ?? "USD")} · Cost {formatPercent(r.implied_cost_pct)} ·
        Rate {formatRate(r.effective_rate)}
      </p>
      <p className={styles.meta}>
        <RankLine directRank={r.direct_rank} />
      </p>
      <ol className={styles.legs}>
        {onramp && (
          <li>
            Buy {formatMoney(onramp.out_amount, onramp.out_currency)} on {venueName(onramp.venue)}
            {" "}(fee {formatMoney(onramp.fee, onramp.fee_currency)})
          </li>
        )}
        {transfer && (
          <li>
            Send on {chainName(transfer.chain ?? r.chain)}: {formatMoney(transfer.out_amount, transfer.out_currency)} arrive
            {" "}(fee {formatMoney(transfer.fee, transfer.fee_currency)})
          </li>
        )}
        {offramp && (
          <li>
            Sell on {venueName(offramp.venue)} at {formatRate(offramp.rate)}: {formatMoney(offramp.out_amount, offramp.out_currency)}
            {" "}(fee {formatMoney(offramp.fee, offramp.fee_currency)})
          </li>
        )}
      </ol>
      <FlagList flags={r.flags} />
      {r.fees_checked_on && <p className={styles.small}>Oldest known fee check: {formatCheckDate(r.fees_checked_on)}</p>}
      {r.alternatives.length > 0 && (
        <p className={styles.small}>
          Other chains:{" "}
          {r.alternatives.map((a, i) => (
            <span key={a.route_id}>
              {i > 0 ? ", " : ""}
              {chainName(a.chain)} {formatMoney(a.recipient_amount, dest)}
            </span>
          ))}
        </p>
      )}
    </article>
  );
}

export function BanksSection({ banks, currency }: { banks: Banks | undefined; currency: string }) {
  if (!banks) return null;
  return (
    <section aria-labelledby="banks-title" className={styles.section}>
      <h2 id="banks-title" className={styles.h2}>
        US banks <span className={styles.estimated}>Estimated</span>
      </h2>
      <p className={styles.intro}>
        Estimates from the banks&rsquo; published fee lists. Banks do not publish their exchange-rate markup, so Reminx
        estimates it. The markup is usually the largest part of the cost.
      </p>
      {banks.results.length === 0 ? (
        <p className={styles.empty}>
          {(banks.no_bank_reason && NO_BANK_TEXT[banks.no_bank_reason]) ?? "No bank estimate for this amount."}
        </p>
      ) : (
        <div className={styles.cards}>
          {banks.results.map((b) => (
            <BankCard key={b.bank_id} bank={b} currency={currency} />
          ))}
        </div>
      )}
      <ExcludedSummary items={banks.excluded} noun="bank option" />
      <NotesBox title="About these bank estimates" notes={banks.notes} />
    </section>
  );
}

function sourceLinks(source: string | null): string[] {
  if (!source) return [];
  return source
    .split("·")
    .map((s) => s.trim())
    .filter((s) => /^https:\/\/[^\s<>"]+$/.test(s));
}

function BankCard({ bank: b, currency }: { bank: Bank; currency: string }) {
  const links = sourceLinks(b.source);
  return (
    <article className={styles.card} aria-labelledby={`bank-${b.bank_id}`}>
      <h3 id={`bank-${b.bank_id}`} className={styles.h3}>{b.name}</h3>
      {b.speed && <p className={styles.method}>{b.speed}</p>}
      <p className={styles.big}>
        They receive about <strong>{formatMoney(b.recipient_amount, currency)}</strong>
      </p>
      <p className={styles.meta}>
        Range {formatMoney(b.recipient_min, currency)} – {formatMoney(b.recipient_max, currency)}
      </p>
      <p className={styles.meta}>
        You pay {formatMoney(b.sender_total, "USD")} · Cost {formatPercent(b.implied_cost_pct)} ·{" "}
        <RankLine directRank={b.direct_rank} />
      </p>
      <table className={styles.breakdown}>
        <caption className={styles.sr}>Cost breakdown in USD</caption>
        <thead>
          <tr>
            <th scope="col">Cost</th>
            <th scope="col" className={styles.num}>Typical</th>
            <th scope="col" className={styles.num}>Range</th>
          </tr>
        </thead>
        <tbody>
          {b.breakdown.map((line) => (
            <tr key={line.kind}>
              <th scope="row">{FEE_KIND_TEXT[line.kind] ?? line.kind}</th>
              <td className={styles.num}>{formatMoney(line.cost.typical, "USD")}</td>
              <td className={styles.num}>
                {formatMoney(line.cost.min)} – {formatMoney(line.cost.max)}
              </td>
            </tr>
          ))}
          <tr className={styles.total}>
            <th scope="row">Total</th>
            <td className={styles.num}>{formatMoney(b.total_cost.typical, "USD")}</td>
            <td className={styles.num}>
              {formatMoney(b.total_cost.min)} – {formatMoney(b.total_cost.max)}
            </td>
          </tr>
        </tbody>
      </table>
      <FlagList flags={b.flags} />
      {b.fees_checked_on && <p className={styles.small}>Fees checked: {formatCheckDate(b.fees_checked_on)}</p>}
      {(b.fx_note || links.length > 0) && (
        <details className={styles.more}>
          <summary>Source</summary>
          {b.fx_note && <p>{b.fx_note}</p>}
          {links.length > 0 && (
            <ul>
              {links.map((l) => (
                <li key={l}>
                  <a href={l} rel="noopener noreferrer nofollow" target="_blank">
                    {new URL(l).hostname}
                  </a>
                </li>
              ))}
            </ul>
          )}
        </details>
      )}
    </article>
  );
}
