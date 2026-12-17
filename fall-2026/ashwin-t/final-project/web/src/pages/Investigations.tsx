/**
 * Every run on disk, including the ones that failed.
 *
 * Four of the six live runs in this project did not reach a proposal. They
 * are preserved on purpose and they are listed here with the rest, because a
 * run history that shows only the successes is a marketing page. The default
 * sort is chronological rather than by outcome for the same reason.
 */

import { useMemo, useState } from "react";
import { Link } from "react-router";
import { ArrowUpDown, Filter } from "lucide-react";
import { useRuns } from "../lib/api";
import type { RunSummary } from "../lib/types";
import { integer, seconds } from "../lib/format";
import { PageHeader } from "../components/Shell";
import { Badge, Dot, ErrorState, SkeletonRows, cx } from "../components/ui";

type SortKey = "started_at" | "steps_used" | "evidence_count" | "duration";

const STOP_TONE: Record<string, "verified" | "mismatch" | "refused" | "neutral"> = {
  supported: "verified",
  insufficient_evidence: "mismatch",
  step_budget: "mismatch",
  time_budget: "mismatch",
  tool_error: "refused",
  refused: "refused",
};

export function Investigations() {
  const { data, isLoading, error } = useRuns();
  const [adapter, setAdapter] = useState<"all" | "live" | "replay">("all");
  const [outcome, setOutcome] = useState<
    "all" | "gate-ready" | "gate-refused" | "no-conclusion"
  >("all");
  const [sort, setSort] = useState<SortKey>("started_at");
  const [descending, setDescending] = useState(true);

  const runs = data?.runs ?? [];

  const shown = useMemo(() => {
    const filtered = runs.filter((run) => {
      if (adapter === "live" && !run.provenance.live) return false;
      if (adapter === "replay" && run.provenance.live !== false) return false;
      if (outcome === "gate-ready" && !run.has_proposal) return false;
      if (outcome === "gate-refused" && !(run.has_draft && !run.has_proposal)) return false;
      if (outcome === "no-conclusion" && run.has_draft) return false;
      return true;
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
      const result = x < y ? -1 : x > y ? 1 : 0;
      return descending ? -result : result;
    });
  }, [runs, adapter, outcome, sort, descending]);

  // Three outcomes, kept apart. A run that concluded and was refused by the
  // gate is not the same as a run that never concluded, and a table that
  // merged them would hide the gate doing its job.
  const concluded = runs.filter((run) => run.has_draft).length;
  const gateReady = runs.filter((run) => run.has_proposal).length;
  const refused = runs.filter((run) => run.has_draft && !run.has_proposal).length;

  return (
    <>
      <PageHeader
        title="Investigations"
        subtitle={
          isLoading
            ? "reading evidence/runs/"
            : `${runs.length} runs on disk · ${concluded} concluded · ${gateReady} gate-ready · ${refused} refused by the gate · ${runs.length - concluded} stopped without a conclusion`
        }
        right={
          <div className="flex items-center gap-2">
            <Select
              value={adapter}
              onChange={(v) => setAdapter(v as typeof adapter)}
              options={[
                ["all", "All adapters"],
                ["live", "Live model"],
                ["replay", "Replay"],
              ]}
            />
            <Select
              value={outcome}
              onChange={(v) => setOutcome(v as typeof outcome)}
              options={[
                ["all", "All outcomes"],
                ["gate-ready", "Gate-ready"],
                ["gate-refused", "Refused by gate"],
                ["no-conclusion", "No conclusion"],
              ]}
            />
          </div>
        }
      />

      <div className="min-w-0 p-6">
        {error ? (
          <ErrorState error={error} what="the run list" />
        ) : isLoading ? (
          <SkeletonRows rows={10} />
        ) : (
          <div className="panel max-w-full overflow-x-auto">
            <table className="w-full min-w-[1060px] border-collapse text-left">
              <thead>
                <tr className="border-line bg-raised/40 border-b">
                  <Th>Scenario</Th>
                  <Th>Run</Th>
                  <Th>Source</Th>
                  <Th
                    sortable
                    active={sort === "steps_used"}
                    onClick={() => toggle("steps_used")}
                  >
                    Steps
                  </Th>
                  <Th
                    sortable
                    active={sort === "evidence_count"}
                    onClick={() => toggle("evidence_count")}
                  >
                    Evidence
                  </Th>
                  <Th
                    sortable
                    active={sort === "duration"}
                    onClick={() => toggle("duration")}
                  >
                    Duration
                  </Th>
                  <Th>Outcome</Th>
                  <Th>Action</Th>
                </tr>
              </thead>
              <tbody>
                {shown.map((run) => (
                  <Row key={run.run_id} run={run} />
                ))}
              </tbody>
            </table>
            {shown.length === 0 ? (
              <div className="text-fg-faint flex items-center gap-2 p-6 text-[12px]">
                <Filter className="h-3.5 w-3.5" />
                No run matches those filters. {runs.length} exist.
              </div>
            ) : null}
          </div>
        )}
      </div>
    </>
  );

  function toggle(key: SortKey) {
    if (sort === key) setDescending((v) => !v);
    else {
      setSort(key);
      setDescending(true);
    }
  }
}

function Row({ run }: { run: RunSummary }) {
  const tone = STOP_TONE[run.stop_reason ?? ""] ?? "neutral";
  return (
    <tr className="border-line hover:bg-raised/60 group border-b transition-colors duration-100 last:border-0">
      <Td>
        <Link to={`/runs/${run.run_id}`} className="block">
          <div className="text-fg group-hover:text-accent max-w-[30ch] truncate font-medium transition-colors">
            {run.title ?? run.scenario_id ?? "—"}
          </div>
          <div className="mono text-fg-faint text-[11px]">
            {run.catalogue_scenario_id ?? run.scenario_id}
            {run.split ? ` · ${run.split}` : ""}
          </div>
        </Link>
      </Td>
      <Td>
        <Link
          to={`/runs/${run.run_id}`}
          className="mono text-fg-muted hover:text-accent text-[11.5px] whitespace-nowrap"
        >
          {run.run_id}
        </Link>
      </Td>
      <Td>
        <Badge tone={run.provenance.live ? "accent" : "neutral"} mono title={run.provenance.means}>
          {run.provenance.live ? "live" : run.provenance.label}
          {run.provenance.model ? ` · ${run.provenance.model}` : ""}
        </Badge>
      </Td>
      <Td>
        <span className="mono text-fg-muted text-[12px]">
          {run.steps_used ?? "—"}
          <span className="text-fg-faint">/{run.step_budget ?? "—"}</span>
        </span>
        {run.repeats_suppressed ? (
          <span
            className="mono text-fg-faint ml-1.5 text-[11px]"
            title={`${run.repeats_suppressed} repeated call(s) suppressed`}
          >
            ⟲{run.repeats_suppressed}
          </span>
        ) : null}
      </Td>
      <Td>
        <span className="mono text-fg-muted text-[12px]">{integer(run.evidence_count)}</span>
      </Td>
      <Td>
        {/* Wall and model never collapse into one figure (C-011). */}
        <div className="mono text-fg-muted text-[12px] whitespace-nowrap">
          {seconds(run.duration.wall_s)}
        </div>
        <div
          className="mono text-fg-faint text-[11px] whitespace-nowrap"
          title={run.duration.note ?? undefined}
        >
          {run.duration.telemetry_recorded
            ? `model ${seconds(run.duration.model_s)}`
            : "model not recorded"}
        </div>
      </Td>
      <Td>
        {/* How the loop stopped, and what the gate then made of it. Two
            different judgements, stacked rather than merged. */}
        <span className="flex items-center gap-1.5 whitespace-nowrap">
          <Badge tone={tone} mono>
            <Dot tone={tone} />
            {run.stop_reason ?? "—"}
          </Badge>
          {run.exit_code != null && run.exit_code !== 0 ? (
            <span className="mono text-fg-faint text-[11px]">exit {run.exit_code}</span>
          ) : null}
        </span>
        <span className="mt-1 block">
          <GateCell run={run} />
        </span>
      </Td>
      <Td>
        {run.action ? (
          <span className="mono text-fg-muted text-[11.5px] whitespace-nowrap">
            {run.action.name}
            <span className="text-fg-faint"> {run.action.target}</span>
          </span>
        ) : (
          <span className="text-fg-faint text-[11.5px]">none proposed</span>
        )}
      </Td>
    </tr>
  );
}

function GateCell({ run }: { run: RunSummary }) {
  if (!run.has_draft) {
    return <span className="text-fg-faint text-[11px]">gate: no conclusion to show</span>;
  }
  if (run.has_proposal) {
    return (
      <Badge tone="verified" mono>
        <Dot tone="verified" />
        gate-ready
      </Badge>
    );
  }
  return (
    <Badge
      tone="refused"
      mono
      title="The agent concluded, and the gate would not accept it. This is the gate working, not the run failing."
    >
      <Dot tone="refused" />
      {run.gate_refusal_reason ?? "refused"}
    </Badge>
  );
}

function Th({
  children,
  sortable,
  active,
  onClick,
}: {
  children: React.ReactNode;
  sortable?: boolean;
  active?: boolean;
  onClick?: () => void;
}) {
  return (
    <th className="eyebrow px-3 py-2 font-medium">
      {sortable ? (
        <button
          type="button"
          onClick={onClick}
          className={cx(
            "hover:text-fg inline-flex items-center gap-1 transition-colors duration-100",
            active && "text-fg-muted",
          )}
        >
          {children}
          <ArrowUpDown className="h-2.5 w-2.5" />
        </button>
      ) : (
        children
      )}
    </th>
  );
}

function Td({ children }: { children: React.ReactNode }) {
  return <td className="px-3 py-2 align-top">{children}</td>;
}

function Select({
  value,
  onChange,
  options,
}: {
  value: string;
  onChange: (value: string) => void;
  options: [string, string][];
}) {
  return (
    <select
      value={value}
      onChange={(event) => onChange(event.target.value)}
      className="bg-surface border-line text-fg-muted hover:border-line-strong focus:border-accent rounded border px-2 py-1 text-[12px] transition-colors duration-100 outline-none"
    >
      {options.map(([key, label]) => (
        <option key={key} value={key} className="bg-overlay">
          {label}
        </option>
      ))}
    </select>
  );
}
