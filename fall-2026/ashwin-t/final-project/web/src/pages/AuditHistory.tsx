/**
 * The append-only gate log, shown as it is.
 *
 * Including the entries that are wrong. One entry in this log has a
 * timestamp earlier than the entry before it, because it was written by a
 * machine whose clock had drifted; it is flagged and kept. Deleting a wrong
 * entry from an append-only log is the single most damaging thing anyone
 * could do to this project's argument, so the console has no affordance for
 * it and this page says so.
 */

import { useMemo, useState } from "react";
import { Link } from "react-router";
import { AlertTriangle, History } from "lucide-react";
import { useGateLog } from "../lib/api";
import type { GateLogEntry } from "../lib/types";
import { PageHeader } from "../components/Shell";
import {
  Badge,
  Empty,
  ErrorState,
  Note,
  SearchInput,
  Segmented,
  SkeletonRows,
  Stat,
  StatCell,
  StatRow,
  cx,
} from "../components/ui";
import type { Tone } from "../lib/outcome";

const EVENT_TONE: Record<string, Tone> = {
  show: "neutral",
  approve: "verified",
  release: "accent",
  refused: "refused",
  plant: "mismatch",
  restore: "mismatch",
};

type Filter = "all" | "decisions" | "refusals" | "flagged";

export function AuditHistory() {
  const { data, isLoading, error } = useGateLog();
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Filter>("all");

  const entries = useMemo(() => [...(data?.entries ?? [])].reverse(), [data]);

  // Genuine gate activity is what the counts above the log report. Four
  // entries in this log were written by test runs holding a fixed clock
  // (C-012), three of them refusals, and counting those as gate activity
  // reports the test harness as a reviewer. They stay in the list below --
  // nothing is removed from an append-only log -- but they are counted
  // under their own heading, never inside "refusals".
  const genuine = (e: GateLogEntry) => !e._annotation;

  const counts = useMemo(
    () => ({
      all: entries.length,
      decisions: entries.filter(
        (e) => genuine(e) && (e.event === "approve" || e.event === "release"),
      ).length,
      refusals: entries.filter((e) => genuine(e) && e.event === "refused").length,
      flagged: entries.filter((e) => e._annotation).length,
      refusalsFlagged: entries.filter((e) => !genuine(e) && e.event === "refused").length,
    }),
    [entries],
  );

  const shown = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return entries.filter((entry) => {
      if (
        filter === "decisions" &&
        !(genuine(entry) && (entry.event === "approve" || entry.event === "release"))
      )
        return false;
      if (filter === "refusals" && !(genuine(entry) && entry.event === "refused")) return false;
      if (filter === "flagged" && !entry._annotation) return false;
      if (!needle) return true;
      return JSON.stringify(entry).toLowerCase().includes(needle);
    });
  }, [entries, query, filter]);

  return (
    <>
      <PageHeader
        title="Audit history"
        subtitle="Every gate event, oldest at the bottom. Append-only; nothing is ever removed."
      />

      <div className="min-w-0 space-y-5 p-6">
        <section className="panel overflow-hidden" aria-label="Log totals">
          <StatRow className="grid-cols-2 sm:grid-cols-4">
            <StatCell>
              <Stat
                label="entries on disk"
                value={isLoading ? "—" : counts.all}
                note={
                  counts.flagged
                    ? `${counts.all - counts.flagged} genuine, ${counts.flagged} test-written`
                    : undefined
                }
              />
            </StatCell>
            <StatCell>
              <Stat
                label="approvals and releases"
                value={isLoading ? "—" : counts.decisions}
                tone={counts.decisions ? "verified" : "faint"}
              />
            </StatCell>
            <StatCell>
              <Stat
                label="genuine refusals"
                value={isLoading ? "—" : counts.refusals}
                tone={counts.refusals ? "refused" : "faint"}
                note={
                  counts.refusalsFlagged
                    ? `the gate doing its job; ${counts.refusalsFlagged} further refusals were test-written and are not counted here`
                    : "the gate doing its job"
                }
              />
            </StatCell>
            <StatCell>
              <Stat
                label="flagged, retained"
                value={isLoading ? "—" : counts.flagged}
                tone={counts.flagged ? "mismatch" : "faint"}
                note={
                  counts.refusalsFlagged
                    ? `test-written, kept anyway; ${counts.refusalsFlagged} of them refusals`
                    : "wrong, and kept anyway"
                }
              />
            </StatCell>
          </StatRow>
        </section>

        <Note tone={counts.flagged ? "mismatch" : "faint"}>
          <History className="mr-1.5 -mt-0.5 inline h-3.5 w-3.5" />
          {data?.note ??
            "Append-only. Entries flagged with an annotation are retained, not removed."}
        </Note>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex min-w-[220px] flex-1 basis-[280px]">
            <SearchInput
              value={query}
              onChange={setQuery}
              placeholder="Search events, runs, reasons, fingerprints…"
            />
          </div>
          <Segmented<Filter>
            label="Event"
            value={filter}
            onChange={setFilter}
            choices={[
              { value: "all", label: "All", count: counts.all },
              { value: "decisions", label: "Decisions", count: counts.decisions },
              { value: "refusals", label: "Refusals", count: counts.refusals },
              { value: "flagged", label: "Flagged", count: counts.flagged },
            ]}
          />
        </div>

        {error ? <ErrorState error={error} what="the gate log" /> : null}
        {isLoading ? <SkeletonRows rows={8} /> : null}

        {!isLoading && !error ? (
          shown.length === 0 ? (
            <Empty title="No entry matches those filters." />
          ) : (
            <ol className="panel divide-line max-w-full divide-y overflow-hidden">
              {shown.map((entry, index) => (
                <LogRow key={`${entry.at}-${index}`} entry={entry} />
              ))}
            </ol>
          )
        ) : null}
      </div>
    </>
  );
}

/** Render any log value as one line. Objects become compact JSON. */
function asText(value: unknown): string {
  if (value == null) return "null";
  if (typeof value === "string") return value;
  return JSON.stringify(value);
}

/** Fields shown as the headline; everything else goes in the payload well. */
const HEADLINE = new Set([
  "at",
  "event",
  "step",
  "run_id",
  "_annotation",
  "_out_of_order",
]);

function LogRow({ entry }: { entry: GateLogEntry }) {
  const event = entry.event ?? "unknown";
  const tone: Tone = entry.event === "refused" ? "refused" : EVENT_TONE[event] ?? "neutral";
  const rest = Object.fromEntries(
    Object.entries(entry).filter(([key]) => !HEADLINE.has(key)),
  );

  return (
    <li className={cx("px-4 py-3", entry._annotation && "bg-mismatch-bg/40")}>
      <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
        <Badge tone={tone} mono>
          {event}
          {entry.event === "refused" && entry.step ? `:${entry.step}` : ""}
        </Badge>
        <time className="mono text-fg-muted text-[12px]">{entry.at ?? "no timestamp"}</time>
        {entry.run_id ? (
          <Link
            to={`/runs/${entry.run_id}`}
            className="mono text-accent text-[11.5px] hover:underline"
          >
            {entry.run_id}
          </Link>
        ) : null}
        {entry._out_of_order ? (
          <Badge tone="mismatch" title="This entry is older than the one before it.">
            <AlertTriangle className="h-3 w-3" />
            out of order
          </Badge>
        ) : null}
      </div>

      {entry._annotation ? (
        <div className="border-mismatch/40 mt-2 border-l-2 pl-2.5">
          <Badge tone="mismatch" mono>
            {entry._annotation.kind.replace(/_/g, " ")}
          </Badge>
          <p className="text-fg-muted mt-1 max-w-[95ch] text-[12px] leading-relaxed">
            {entry._annotation.note}
          </p>
          {entry._annotation.see ? (
            <code className="mono text-fg-faint mt-1 block text-[11px]">
              see {entry._annotation.see}
            </code>
          ) : null}
        </div>
      ) : null}

      {Object.keys(rest).length ? (
        <dl className="mono mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5 text-[11.5px]">
          {Object.entries(rest).map(([key, value]) => (
            <div key={key} className="flex min-w-0 gap-1.5">
              <dt className="text-fg-faint">{key}</dt>
              <dd className="text-fg-muted max-w-[60ch] truncate" title={asText(value)}>
                {asText(value)}
              </dd>
            </div>
          ))}
        </dl>
      ) : null}
    </li>
  );
}
