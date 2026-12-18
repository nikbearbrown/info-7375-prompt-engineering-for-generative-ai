/**
 * Every run on disk, including the ones that failed.
 *
 * Two things this page must not do.
 *
 * It must not show only the successes. Five of the eighteen runs never
 * reached a conclusion and three were refused by the gate; they are
 * preserved on purpose and they are listed here with the rest.
 *
 * And it must not let a reader believe the eighteen rows are the eighteen
 * evaluation scenarios. They are not: eleven runs are named in
 * eval/RUN-MANIFEST.json as evaluation results, seven are preserved
 * development records, and seven catalogue scenarios have no run at all.
 * That is stated in the metrics strip, carried on every row, and filterable,
 * because a reader asked the question once and the page had no answer.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router";
import { ArrowDown, ArrowUp, FlaskConical } from "lucide-react";
import { useOverview, useRuns } from "../lib/api";
import type { RunSummary } from "../lib/types";
import { integer, seconds } from "../lib/format";
import { outcomeOf, SELECTION_DETAIL, SELECTION_LABEL, SELECTION_TONE } from "../lib/outcome";
import { PageHeader } from "../components/Shell";
import {
  Badge,
  ErrorState,
  Note,
  SearchInput,
  Segmented,
  SkeletonRows,
  Stat,
  StatCell,
  StatRow,
  StatusBadge,
  cx,
} from "../components/ui";

type SortKey = "started_at" | "steps_used" | "evidence_count" | "duration";
type Scope = "all" | "selected" | "excluded";
type Result = "all" | "gate_ready" | "gate_refused" | "no_conclusion";

export function Investigations() {
  const { data, isLoading, error } = useRuns();
  const overview = useOverview();
  const [query, setQuery] = useState("");
  const [scope, setScope] = useState<Scope>("all");
  const [result, setResult] = useState<Result>("all");
  const [sort, setSort] = useState<SortKey>("started_at");
  const [descending, setDescending] = useState(true);
  const searchRef = useRef<HTMLDivElement>(null);

  // "/" focuses search, as it does in every tool this console sits beside.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== "/" || event.metaKey || event.ctrlKey) return;
      const target = event.target as HTMLElement | null;
      if (target && /^(INPUT|TEXTAREA)$/.test(target.tagName)) return;
      event.preventDefault();
      searchRef.current?.querySelector("input")?.focus();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const runs = data?.runs ?? [];

  const counts = useMemo(() => {
    const selected = runs.filter((r) => r.selection?.status === "selected").length;
    return {
      total: runs.length,
      selected,
      excluded: runs.length - selected,
      gateReady: runs.filter((r) => r.has_proposal).length,
      gateRefused: runs.filter((r) => r.has_draft && !r.has_proposal).length,
      noConclusion: runs.filter((r) => !r.has_draft).length,
    };
  }, [runs]);

  const shown = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const filtered = runs.filter((run) => {
      if (scope === "selected" && run.selection?.status !== "selected") return false;
      if (scope === "excluded" && run.selection?.status === "selected") return false;
      if (result === "gate_ready" && !run.has_proposal) return false;
      if (result === "gate_refused" && !(run.has_draft && !run.has_proposal)) return false;
      if (result === "no_conclusion" && run.has_draft) return false;
      if (!needle) return true;
      const haystack = [
        run.run_id,
        run.title,
        run.catalogue_scenario_id,
        run.family,
        run.diagnosis,
        run.action?.name,
        run.action?.target,
        run.stop_reason,
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystack.includes(needle);
    });
    const value = (run: RunSummary): number | string => {
      if (sort === "duration") return run.duration.wall_s ?? -1;
      if (sort === "steps_used") return run.steps_used ?? -1;
      if (sort === "evidence_count") return run.evidence_count ?? -1;
      return run.started_at ?? "";
    };
    return [...filtered].sort((a, b) => {
      const x = value(a);
      const y = value(b);
      const r = x < y ? -1 : x > y ? 1 : 0;
      return descending ? -r : r;
    });
  }, [runs, query, scope, result, sort, descending]);

  const selectionNote = overview.data?.selection?.note;

  return (
    <>
      <PageHeader
        title="Investigations"
        subtitle="Every run in evidence/runs/, successes and failures alike."
      />

      <div className="min-w-0 space-y-5 p-6">
        {/* ---- metrics, in place of a sentence --------------------------- */}
        <section className="panel overflow-hidden" aria-label="Run totals">
          <StatRow className="grid-cols-2 sm:grid-cols-3 lg:grid-cols-6">
            <StatCell>
              <Stat
                label="runs on disk"
                value={isLoading ? "—" : counts.total}
                note="folders, not scenarios"
              />
            </StatCell>
            <StatCell>
              <Stat
                label="evaluation runs"
                value={isLoading ? "—" : counts.selected}
                tone="accent"
                note="named in the manifest"
                title={SELECTION_DETAIL.selected}
              />
            </StatCell>
            <StatCell>
              <Stat
                label="development records"
                value={isLoading ? "—" : counts.excluded}
                tone="faint"
                note="excluded, with reasons"
                title={SELECTION_DETAIL.excluded}
              />
            </StatCell>
            <StatCell>
              <Stat
                label="gate-ready"
                value={isLoading ? "—" : counts.gateReady}
                note="proposal built"
              />
            </StatCell>
            <StatCell>
              <Stat
                label="refused by gate"
                value={isLoading ? "—" : counts.gateRefused}
                tone={counts.gateRefused ? "refused" : undefined}
                note="concluded, not accepted"
              />
            </StatCell>
            <StatCell>
              <Stat
                label="no conclusion"
                value={isLoading ? "—" : counts.noConclusion}
                tone={counts.noConclusion ? "mismatch" : undefined}
                note="cut off or abstained"
              />
            </StatCell>
          </StatRow>
        </section>

        {selectionNote ? (
          <Note tone="accent">
            <FlaskConical className="mr-1.5 -mt-0.5 inline h-3.5 w-3.5" />
            {selectionNote}
          </Note>
        ) : null}

        {/* ---- controls -------------------------------------------------- */}
        <div className="flex flex-wrap items-center gap-2">
          <div ref={searchRef} className="flex min-w-[220px] flex-1 basis-[280px]">
            <SearchInput
              value={query}
              onChange={setQuery}
              autoFocusKey="/"
              placeholder="Search run, scenario, diagnosis, action…"
            />
          </div>
          <Segmented<Scope>
            label="Scope"
            value={scope}
            onChange={setScope}
            choices={[
              { value: "all", label: "All", count: counts.total },
              {
                value: "selected",
                label: "Evaluation",
                count: counts.selected,
                title: SELECTION_DETAIL.selected,
              },
              {
                value: "excluded",
                label: "Development",
                count: counts.excluded,
                title: SELECTION_DETAIL.excluded,
              },
            ]}
          />
          <Segmented<Result>
            label="Result"
            value={result}
            onChange={setResult}
            choices={[
              { value: "all", label: "Any" },
              { value: "gate_ready", label: "Gate-ready", count: counts.gateReady },
              { value: "gate_refused", label: "Refused", count: counts.gateRefused },
              { value: "no_conclusion", label: "No conclusion", count: counts.noConclusion },
            ]}
          />
        </div>

        {/* ---- the list --------------------------------------------------- */}
        {error ? <ErrorState error={error} what="the run list" /> : null}
        {isLoading ? <SkeletonRows rows={8} /> : null}

        {!isLoading && !error ? (
          <section className="panel max-w-full overflow-hidden" aria-label="Runs">
            <ListHead
              sort={sort}
              descending={descending}
              onSort={(key) => {
                if (key === sort) setDescending((v) => !v);
                else {
                  setSort(key);
                  setDescending(true);
                }
              }}
            />
            {shown.length === 0 ? (
              <div className="text-fg-muted px-4 py-10 text-center text-[12.5px]">
                No run matches those filters.
                {query ? (
                  <>
                    {" "}
                    <button
                      type="button"
                      onClick={() => setQuery("")}
                      className="text-accent hover:underline"
                    >
                      Clear the search
                    </button>
                    .
                  </>
                ) : null}
              </div>
            ) : (
              <ul className="divide-line divide-y">
                {shown.map((run) => (
                  <RunRow key={run.run_id} run={run} />
                ))}
              </ul>
            )}
          </section>
        ) : null}
      </div>
    </>
  );
}

/* ------------------------------------------------------------------ head */

const SORTS: { key: SortKey; label: string }[] = [
  { key: "started_at", label: "Started" },
  { key: "steps_used", label: "Steps" },
  { key: "evidence_count", label: "Evidence" },
  { key: "duration", label: "Wall" },
];

function ListHead({
  sort,
  descending,
  onSort,
}: {
  sort: SortKey;
  descending: boolean;
  onSort: (key: SortKey) => void;
}) {
  return (
    <div className="border-line bg-raised/50 flex items-center gap-2 border-b px-4 py-2">
      <span className="eyebrow flex-1">Investigation</span>
      <span className="eyebrow hidden sm:block">Sort</span>
      {SORTS.map((option) => {
        const active = option.key === sort;
        return (
          <button
            key={option.key}
            type="button"
            onClick={() => onSort(option.key)}
            className={cx(
              "flex items-center gap-1 rounded-sm px-1.5 py-0.5 text-[11px] transition-colors duration-120",
              active ? "text-fg" : "text-fg-faint hover:text-fg-muted",
            )}
          >
            {option.label}
            {active ? (
              descending ? (
                <ArrowDown className="h-3 w-3" />
              ) : (
                <ArrowUp className="h-3 w-3" />
              )
            ) : null}
          </button>
        );
      })}
    </div>
  );
}

/* ------------------------------------------------------------------- row */

/**
 * One run. Two lines, no horizontal scroll, and the outcome is in the first
 * 200 pixels — the earlier table put it past the right edge, where a reader
 * had to scroll to learn whether the run worked.
 */
function RunRow({ run }: { run: RunSummary }) {
  const outcome = outcomeOf(run);
  const selection = run.selection?.status ?? "undeclared";
  const live = run.provenance.live;

  return (
    <li>
      <Link
        to={`/runs/${run.run_id}`}
        className="row focus-visible:bg-raised block px-4 py-3"
      >
        <div className="flex min-w-0 items-start gap-3">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <StatusBadge outcome={outcome} />
              {/*
                A spent approval beside the outcome, because the outcome alone
                would read as "ready for the gate" on a run whose approval is
                permanently dead. That is the state live-06 reached once the
                evidence was restored: a proposal, a draft, nothing for the
                show path to object to, and release still refusing (C-018).
              */}
              {run.approval_spent ? (
                <Badge
                  tone="spent"
                  title="Approved once, refused at release, permanently dead (C-015). Restoring the evidence does not revive it."
                >
                  Approval spent
                </Badge>
              ) : null}
              <Badge
                tone={SELECTION_TONE[selection]}
                title={run.selection?.reason ?? SELECTION_DETAIL[selection]}
              >
                {SELECTION_LABEL[selection]}
              </Badge>
              {run.catalogue_scenario_id ? (
                <span className="mono text-fg-muted text-[11.5px]">
                  {run.catalogue_scenario_id}
                </span>
              ) : null}
              {run.split ? (
                <Badge tone="faint" mono>
                  {run.split}
                </Badge>
              ) : null}
              {live === false ? (
                <Badge tone="faint" title={run.provenance.means}>
                  replay
                </Badge>
              ) : null}
              {run.any_step_truncated ? (
                <Badge tone="mismatch" title="A prompt was silently truncated in this run.">
                  truncated
                </Badge>
              ) : null}
            </div>

            {/* The scenario title, in full. Earlier it was clipped to a width
                that cut every one of them mid-clause. */}
            <p className="text-fg mt-1.5 text-[13px] leading-snug">
              {run.title ?? (
                <span className="text-fg-faint italic">
                  no catalogue title for {run.scenario_id ?? "this run"}
                </span>
              )}
            </p>

            <div className="text-fg-faint mono mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[11px]">
              <span className="text-fg-muted">{run.run_id}</span>
              <span>{run.started_at ?? "no start time"}</span>
              {run.selection?.status === "excluded" && run.selection.reason ? (
                <span className="max-w-[46ch] truncate" title={run.selection.reason}>
                  excluded: {run.selection.reason}
                </span>
              ) : null}
            </div>
          </div>

          {/* Numbers, right-aligned, tabular, and never the first thing read. */}
          <dl className="hidden shrink-0 grid-cols-3 gap-x-5 text-right sm:grid">
            <Metric label="steps" value={`${integer(run.steps_used)}/${integer(run.step_budget)}`} />
            <Metric label="evidence" value={integer(run.evidence_count)} />
            <Metric
              label="wall"
              value={seconds(run.duration.wall_s)}
              title={run.duration.note ?? undefined}
            />
          </dl>
        </div>
      </Link>
    </li>
  );
}

function Metric({ label, value, title }: { label: string; value: string; title?: string }) {
  return (
    <div title={title}>
      <dd className="mono tnum text-fg text-[12.5px]">{value}</dd>
      <dt className="eyebrow mt-0.5">{label}</dt>
    </div>
  );
}
