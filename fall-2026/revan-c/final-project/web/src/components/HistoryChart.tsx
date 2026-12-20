"use client";
// Track the current top three options over the selected time window.
import { useEffect, useMemo, useRef, useState } from "react";
import type { ApiClient } from "@/lib/api";
import type { CompareResult, Route } from "@/lib/types";
import { formatDecimal, formatMoney, formatUtcDateTime, formatUtcTime } from "@/lib/format";
import {
  hourBuckets,
  HOUR_MS,
  niceTicks,
  picksFrom,
  pointsFrom,
  routePoints,
  RANGE_HOURS,
  segments,
  type Pick,
  type Point,
  type Range,
  type Series,
} from "@/lib/history";
import { ErrorMessage } from "./StatusMessage";
import styles from "./HistoryChart.module.css";

const HEIGHT = 136;
const M = { top: 18, right: 110, bottom: 24, left: 58 };
const MAX_PAGES = 2; // 200 rows each: enough for 7 days of hourly quotes

interface Props {
  client: ApiClient;
  corridor: string;
  amount: string;
  results: (CompareResult | Route)[];
  checkedAt?: string;
}

interface Window { snapshot?: string; series: Series[]; from: number; to: number }
type Loaded = { key: string; data: Window; error?: undefined } | { key: string; data?: undefined; error: unknown };

async function loadSeries(client: ApiClient, corridor: string, amount: string, picks: Pick[], range: Range, checkedAt: string | undefined, signal: AbortSignal) {
  const to = new Date(Math.max(Date.now(), Date.parse(checkedAt ?? "") || 0));
  const from = new Date(to.getTime() - RANGE_HOURS[range] * 3600_000);
  // All calculated lines share one replay request, even for different chains.
  const replay = picks.some(p => "route" in p)
    ? client.routeHistory({ corridor, amount, from: from.toISOString(), to: to.toISOString() }, signal)
        .catch(error => { if (signal.aborted) throw error; return null; })
    : null;
  const series = await Promise.all(
    picks.map(async (p): Promise<Series> => {
      if ("route" in p) {
        const r = p.route;
        const history = await replay;
        if (history) {
          return { id: p.id, name: p.name, estimate: true, points: routePoints(history, r) };
        }
        // Older API versions and temporary outages still allow a current estimate.
        const t = Date.parse(checkedAt ?? "");
        const value = r.recipient_amount;
        const points = t >= from.getTime() && t <= to.getTime() ? [{
          t, value, y: Number(value), sender: r.sender_total,
          sendCurrency: r.legs[0]?.in_currency ?? "USD",
          receiveCurrency: r.legs.at(-1)?.out_currency ?? "",
        }] : [];
        return { id: p.id, name: p.name, estimate: true, currentOnly: true, points };
      }
      const quotes = [];
      let cursor: string | undefined;
      for (let page = 0; page < MAX_PAGES; page++) {
        const res = await client.history(
          { corridor, amount, provider: p.provider, variant: p.variant, from: from.toISOString(), to: to.toISOString(), limit: 200, cursor },
          signal,
        );
        quotes.push(...res.data);
        if (!res.next_cursor) break;
        cursor = res.next_cursor;
      }
      return { id: p.id, name: p.name, points: pointsFrom(quotes) };
    }),
  );
  const cutoff = (await replay)?.to;
  const snapshot = cutoff && Date.parse(cutoff) < to.getTime() ? cutoff : undefined;
  return { series, snapshot, from: from.getTime(), to: to.getTime() } satisfies Window;
}

export function HistoryChart({ client, corridor, amount, results, checkedAt }: Props) {
  const [expanded, setExpanded] = useState(false);
  const [range, setRange] = useState<Range>("24h");
  const [view, setView] = useState("top");
  const hasBoth = results.some(r => "route_id" in r) && results.some(r => "quote" in r);
  const mode = hasBoth ? view : "top";
  const picks = useMemo(() => {
    const direct = results.filter(r => "quote" in r);
    const routes = results.filter(r => "route_id" in r);
    if (mode === "direct") return picksFrom(direct);
    if (mode === "stable") return picksFrom(routes);
    if (mode === "mixed") {
      // Keep the best of each type and the next highest-ranked remaining row.
      const extra = results.find(r => r !== direct[0] && r !== routes[0]);
      return picksFrom(results.filter(r => r === direct[0] || r === routes[0] || r === extra));
    }
    return picksFrom(results);
  }, [results, mode]);
  const key = JSON.stringify([corridor, amount, range, checkedAt, picks.map(p => p.id)]);
  const [loaded, setLoaded] = useState<Loaded | null>(null);

  useEffect(() => {
    if (picks.length === 0) return;
    const ac = new AbortController();
    loadSeries(client, corridor, amount, picks, range, checkedAt, ac.signal).then(
      (data) => setLoaded({ key, data }),
      (error) => { if (!ac.signal.aborted) setLoaded({ key, error }); },
    );
    return () => ac.abort();
    // The key includes the ordered route IDs and snapshot time.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [client, key]);

  if (picks.length === 0) return null;
  const loading = !loaded || loaded.key !== key;
  const error = !loading && loaded.error !== undefined ? loaded.error : null;
  const win = loading ? null : (loaded.data ?? null);

  return (
    <section aria-labelledby="history-title" className={styles.section} data-expanded={expanded}>
      <div className={styles.head}>
        <h2 id="history-title" className={styles.h2}>Payout history</h2>
        <button className={styles.resize} type="button" aria-pressed={expanded} onClick={() => setExpanded(!expanded)}>
          {expanded ? "↙ Compact chart" : "↗ Expand chart"}
        </button>
        <div role="group" aria-label="Time range" className={styles.range}>
          {(["24h", "7d"] as const).map((r) => (
            <button key={r} type="button" aria-pressed={range === r} onClick={() => setRange(r)}>
              {r === "24h" ? "24 hours" : "7 days"}
            </button>
          ))}
        </div>
      </div>
      <div className={styles.scope}>
        <span>{mode === "mixed" ? "Best of each + next best" : `Top ${picks.length} by effective rate`}</span>
        {hasBoth && <select aria-label="Routes on chart" value={mode} onChange={e => setView(e.target.value)}>
          <option value="top">All methods</option>
          <option value="mixed">Mixed</option>
          <option value="direct">Direct only</option>
          <option value="stable">Stablecoins only</option>
        </select>}
      </div>
      {error !== null && <ErrorMessage error={error} />}
      {error === null && !win && <div className={styles.placeholder} role="status" aria-label="Loading history" />}
      {error === null && win && (
        <div className={styles.results}>
          {win.series.every((s) => s.points.length === 0) ? (
            <p className={styles.empty}>No stored quotes or route estimates for this time range.</p>
          ) : (
            <>
              {win.series.some(s => s.currentOnly) && <p className={styles.note}>Stablecoin history unavailable. Dots show current estimates only.</p>}
              {win.series.some(s => s.estimate && !s.currentOnly) && <p className={styles.note}>
                Stablecoins use historical prices and current fee schedules.
                {win.snapshot && ` Snapshot through ${formatUtcDateTime(win.snapshot)}.`}
              </p>}
              <DataStartNote series={win.series.filter(s => !s.currentOnly)} from={win.from} />
              <Chart height={expanded ? 320 : HEIGHT} key={key} series={win.series} t0={win.from} now={win.to} range={range} />
            </>
          )}
        </div>
      )}
    </section>
  );
}

function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number | null] {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState<number | null>(null); // null until measured
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (typeof ResizeObserver === "undefined") {
      // Old browsers and tests: one measurement, from a callback.
      const id = requestAnimationFrame(() => setWidth(Math.max(280, el.clientWidth || 640)));
      return () => cancelAnimationFrame(id);
    }
    const ro = new ResizeObserver(([e]) => e && setWidth(Math.max(280, Math.floor(e.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, width];
}

export function Chart(props: { height: number; series: Series[]; t0: number; now: number; range: Range }) {
  const [wrapRef, width] = useWidth<HTMLDivElement>();
  return (
    <div className={styles.chartWrap} ref={wrapRef}>
      {width === null ? <div style={{ height: HEIGHT + 30 }} /> : <ChartBody {...props} width={width} />}
    </div>
  );
}

function ChartBody({ series, t0, now, range, width, height }: { height: number; series: Series[]; t0: number; now: number; range: Range; width: number }) {
  const [hover, setHover] = useState<number | null>(null); // index into times
  const narrow = width < 620;
  const right = narrow ? 24 : M.right;
  const plotW = width - M.left - right;
  const plotH = height - M.top - M.bottom;

  const all = series.flatMap((s) => s.points);
  const ys = all.map((p) => p.y);
  const lo = Math.min(...ys);
  const hi = Math.max(...ys);
  const pad = (hi - lo) * 0.08 || Math.abs(hi) * 0.005 || 1;
  const ticks = niceTicks(lo - pad, hi + pad, 4);
  const yMin = Math.min(lo - pad, ticks.values[0] ?? lo);
  const yMax = Math.max(hi + pad, ticks.values.at(-1) ?? hi);
  const x = (t: number) => M.left + ((t - t0) / (now - t0)) * plotW;
  // Match the hourly table and crosshair. Replay cutoffs are at hour end,
  // while direct quotes usually arrive in the first few minutes.
  const hourX = (t: number) => x(Math.max(t0, Math.floor(t / HOUR_MS) * HOUR_MS));
  const y = (v: number) => M.top + (1 - (v - yMin) / (yMax - yMin)) * plotH;
  const currency = all[0]?.receiveCurrency ?? "";

  const buckets = hourBuckets(series);
  const times = buckets.hours;
  const xTicks = timeTicks(t0, now, range);
  // Draw later lines with gaps so identical payouts leave earlier colors visible.
  const overlap = series.flatMap((s, i) => series.slice(0, i).flatMap((other, j) => {
    if (s.currentOnly || other.currentOnly || s.points.length < 2) return [];
    const same = times.every(hour => buckets.at(s, hour)?.y === buckets.at(other, hour)?.y);
    return same ? [{ earlier: j, later: i }] : [];
  }));
  const pair = overlap[0];
  const dash = (i: number) => {
    if (overlap.length === 3) return [undefined, "10 8", "4 14"][i];
    return i === (pair?.later ?? 2) ? "5 6" : undefined;
  };
  const hoverT = hover !== null ? times[hover] : undefined;

  const pick = (clientX: number, el: Element) => {
    const box = el.getBoundingClientRect();
    const pointer = clientX - box.left;
    let best = 0;
    times.forEach((tt, i) => { if (Math.abs(hourX(tt) - pointer) < Math.abs(hourX(times[best]!) - pointer)) best = i; });
    setHover(times.length ? best : null);
  };

  // End labels: last point of each series, pushed apart to at least 16 px.
  const ends = series
    .map((s, i) => ({ s, i, p: s.points.at(-1) }))
    .filter((e): e is { s: Series; i: number; p: NonNullable<typeof e.p> } => Boolean(e.p))
    .map((e) => ({ ...e, ly: y(e.p.y) }))
    .sort((a, b) => a.ly - b.ly);
  for (let k = 1; k < ends.length; k++) if (ends[k]!.ly - ends[k - 1]!.ly < 16) ends[k]!.ly = ends[k - 1]!.ly + 16;

  return (
    <>
      <ul className={styles.legend} aria-label="Legend">
        {series.map((s, i) => (
          <li key={s.id}>
            <svg width="18" height="8" aria-hidden="true">{s.currentOnly ?
              <circle cx="9" cy="4" r="4" className={styles[`f${i + 1}`]} /> :
              <line x1="1" y1="4" x2="17" y2="4" className={styles[`s${i + 1}`]} strokeWidth="2" strokeDasharray={dash(i)} strokeLinecap="round" />}</svg>
            <span>{s.name}{!s.points.length && " · No data"}</span>
          </li>
        ))}
      </ul>
      <svg
        width={width}
        height={height}
        role="img"
        aria-label={`Line chart: amount received in ${currency} over the last ${range === "24h" ? "24 hours" : "7 days"}. The table below has the same data.`}
        className={styles.svg}
      >
        {ticks.values.map((v) => (
          <g key={v}>
            <line x1={M.left} x2={M.left + plotW} y1={y(v)} y2={y(v)} className={styles.grid} />
            <text x={M.left - 8} y={y(v)} dy="0.32em" textAnchor="end" className={styles.axis}>
              {formatDecimal(v.toFixed(ticks.decimals), ticks.decimals)}
            </text>
          </g>
        ))}
        <text x={M.left - 8} y={10} textAnchor="end" className={styles.axis}>{currency}</text>
        {xTicks.filter((_,i) => plotW > 325 || range === "24h" || i % 2 === 0).map((t) => (
          <text key={t} x={x(t)} y={height - 8} textAnchor="middle" className={styles.axis}>
            {range === "24h" ? formatUtcTime(new Date(t).toISOString()).replace(" UTC", "") : dayLabel(t)}
          </text>
        ))}
        {series.map((s, i) =>
          segments(s.points, undefined, s.estimate).map((seg, j) =>
            seg.length === 1 ? (
              <circle key={`${s.id}-${j}`} cx={hourX(seg[0]!.t)} cy={y(seg[0]!.y)} r={s.currentOnly ? 4.5 : 3} className={styles[`f${i + 1}`]} />
            ) : (
              <polyline
                key={`${s.id}-${j}`}
                points={seg.map((p) => `${hourX(p.t).toFixed(1)},${y(p.y).toFixed(1)}`).join(" ")}
                className={styles[`s${i + 1}`]}
                fill="none"
                strokeWidth="2"
                strokeDasharray={dash(i)}
                strokeLinejoin="round"
                strokeLinecap="round"
              />
            ),
          ),
        )}
        {!narrow &&
          ends.map((e) => (
            <g key={e.s.id}>
              {Math.abs(e.ly - y(e.p.y)) > 2 && (
                <line x1={hourX(e.p.t) + 3} y1={y(e.p.y)} x2={M.left + plotW + 6} y2={e.ly} className={styles.leader} />
              )}
              <text x={M.left + plotW + 8} y={e.ly} dy="0.32em" className={styles.endLabel}>
                <tspan className={styles.endName}>{e.s.name.split(" · ")[0]}</tspan>
                <tspan x={M.left + plotW + 8} dy="1.1em" className={styles.muted}>{formatDecimal(e.p.value, 2)}</tspan>
              </text>
            </g>
          ))}
        {hoverT !== undefined && (
          <g>
            <line x1={hourX(hoverT)} x2={hourX(hoverT)} y1={M.top} y2={M.top + plotH} className={styles.crosshair} />
            {series.map((s, i) => {
              const p = buckets.at(s, hoverT);
              return p ? <circle key={s.id} cx={hourX(p.t)} cy={y(p.y)} r="4.5" className={`${styles[`f${i + 1}`]} ${styles.ring}`} /> : null;
            })}
          </g>
        )}
        <rect
          x={M.left}
          y={M.top}
          width={Math.max(0, plotW)}
          height={plotH}
          fill="transparent"
          tabIndex={0}
          aria-label="Chart points. Use the left and right arrow keys to move."
          className={styles.hit}
          onPointerMove={(e) => pick(e.clientX, e.currentTarget.ownerSVGElement!)}
          onPointerLeave={() => setHover(null)}
          onFocus={() => setHover((h) => h ?? Math.max(0, times.length - 1))}
          onBlur={() => setHover(null)}
          onKeyDown={(e) => {
            if (e.key === "ArrowLeft") { e.preventDefault(); setHover((h) => Math.max(0, (h ?? times.length) - 1)); }
            if (e.key === "ArrowRight") { e.preventDefault(); setHover((h) => Math.min(times.length - 1, (h ?? -1) + 1)); }
          }}
        />
      </svg>
      {hoverT !== undefined && (
        <div
          className={styles.tooltip}
          style={{ left: Math.min(Math.max(hourX(hoverT) + 12, 0), width - 210), top: M.top }}
          role="status"
        >
          <div className={styles.ttTime}>Hourly check, hour starting {formatUtcDateTime(new Date(hoverT).toISOString())}</div>
          {series.map((s, i) => {
            const p = buckets.at(s, hoverT);
            return (
              <div key={s.id} className={styles.ttRow}>
                <svg width="14" height="8" aria-hidden="true"><line x1="1" y1="4" x2="13" y2="4" className={styles[`s${i + 1}`]} strokeWidth="2" strokeLinecap="round" /></svg>
                <strong>{p ? formatMoney(p.value, p.receiveCurrency) : "no data"}</strong>
                <span className={styles.muted}>
                  {s.name}
                  {p?.sender ? `, for ${formatMoney(p.sender, p.sendCurrency)}` : ""}
                </span>
              </div>
            );
          })}
        </div>
      )}
      {pair && <p className={styles.note}>
        {overlap.length === 3 ? "All three routes" : `Routes ${pair.earlier + 1} and ${pair.later + 1}`} have identical hourly payouts. Their lines overlap.
      </p>}
      <HistoryTable series={series} times={times} at={buckets.at} />
    </>
  );
}

function HistoryTable({ series, times, at }: { series: Series[]; times: number[]; at: (s: Series, hour: number) => Point | undefined }) {
  return (
    <details className={styles.tableBox}>
      <summary>Hourly data · UTC</summary>
      <table className={styles.table}>
        <caption className={styles.sr}>Amount received by hour (UTC)</caption>
        <thead>
          <tr>
            <th scope="col">Hour (UTC)</th>
            {series.map((s) => <th key={s.id} scope="col" className={styles.num}>{s.name}</th>)}
          </tr>
        </thead>
        <tbody>
          {[...times].reverse().map((t) => (
            <tr key={t}>
              <th scope="row">{formatUtcDateTime(new Date(t).toISOString())}</th>
              {series.map((s) => {
                const p = at(s, t);
                return (
                  <td key={s.id} className={styles.num}>
                    {p ? formatMoney(p.value, p.receiveCurrency) : ""}
                    {p?.sender ? <span className={styles.muted}> for {formatMoney(p.sender, p.sendCurrency)}</span> : null}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}

function timeTicks(t0: number, t1: number, range: Range): number[] {
  const step = range === "24h" ? 6 * 3600_000 : 24 * 3600_000;
  const out: number[] = [];
  for (let t = Math.ceil(t0 / step) * step; t <= t1; t += step) out.push(t);
  return out;
}

function dayLabel(t: number): string {
  return new Date(t).toLocaleDateString("en", { month: "short", day: "numeric", timeZone: "UTC" });
}

// Says when the stored data starts, if that is well after the start of the range.
export function DataStartNote({ series, from }: { series: Series[]; from: number }) {
  const first = Math.min(...series.flatMap((s) => s.points.map((p) => p.t)));
  if (!Number.isFinite(first) || first - from < 6 * 3600_000) return null;
  return (
    <p className={styles.note}>History available since {formatUtcDateTime(new Date(first).toISOString())}.</p>
  );
}
