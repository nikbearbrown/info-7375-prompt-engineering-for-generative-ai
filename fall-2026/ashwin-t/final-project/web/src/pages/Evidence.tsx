/**
 * Every record the agent collected on a run, cited or not.
 *
 * The uncited ones are the point. On the gate-demonstration run the agent
 * collected 58 records, cited 2, and the single strongest piece of evidence
 * for its own conclusion — a price discrepancy — was among the 56 it never
 * mentioned. A reviewer found that by reading the evidence the agent had and
 * comparing it with the claims the agent made, which is exactly what this
 * page is for. So "uncited" is a first-class filter, not a footnote, and
 * warning-level records are counted separately because a whole level of them
 * went unread.
 */

import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { Quote } from "lucide-react";
import { useEvidence, useRuns } from "../lib/api";
import type { EvidenceRecord } from "../lib/types";
import { EvidenceDrawer } from "../components/EvidenceDrawer";
import { PageHeader } from "../components/Shell";
import {
  Badge,
  Empty,
  ErrorState,
  Loading,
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

type Cited = "all" | "cited" | "uncited";

const LEVEL_TONE: Record<string, Tone> = {
  error: "refused",
  fatal: "refused",
  critical: "refused",
  warn: "mismatch",
  warning: "mismatch",
  info: "faint",
};

export function Evidence() {
  const { runId: routeRun } = useParams<{ runId?: string }>();
  const navigate = useNavigate();
  const runs = useRuns();

  // Default to the run a reviewer is most likely to want: the one with a
  // human decision attached.
  const defaultRun = useMemo(() => {
    const list = runs.data?.runs ?? [];
    const withProposal = list.find((r) => r.has_proposal && r.provenance.live);
    return routeRun ?? withProposal?.run_id ?? list[0]?.run_id;
  }, [runs.data, routeRun]);

  const [query, setQuery] = useState("");
  const [cited, setCited] = useState<Cited>("all");
  const [kind, setKind] = useState<string>("all");
  const [open, setOpen] = useState<string | null>(null);

  const evidence = useEvidence(defaultRun);
  useEffect(() => {
    setQuery("");
    setOpen(null);
  }, [defaultRun]);

  const records = evidence.data?.records ?? [];

  const shown = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return records.filter((record) => {
      if (cited === "cited" && !record.cited) return false;
      if (cited === "uncited" && record.cited) return false;
      if (kind !== "all" && record.kind !== kind) return false;
      if (!needle) return true;
      return (
        record.content.toLowerCase().includes(needle) ||
        record.evidence_id.toLowerCase().includes(needle) ||
        record.source.toLowerCase().includes(needle)
      );
    });
  }, [records, query, cited, kind]);

  if (runs.isLoading) return <Loading what="the run list" />;
  if (!defaultRun) {
    return (
      <>
        <PageHeader title="Evidence" />
        <div className="p-6">
          <Empty title="There are no runs to read evidence from." />
        </div>
      </>
    );
  }

  const byLevel = evidence.data?.by_level ?? {};
  const available = evidence.data?.available;
  const availLevel = available?.by_level ?? {};
  const warnTaken = (byLevel.warn ?? 0) + (byLevel.warning ?? 0);
  const warnThere = (availLevel.warn ?? 0) + (availLevel.warning ?? 0);
  const warnMissed = Math.max(warnThere - warnTaken, 0);

  return (
    <>
      <PageHeader
        title="Evidence"
        subtitle="Every record collected on a run, with the uncited ones in plain view."
        right={
          <select
            value={defaultRun}
            onChange={(event) => navigate(`/evidence/${event.target.value}`)}
            aria-label="Run"
            className="bg-raised border-line text-fg-muted hover:text-fg mono focus:border-accent-line max-w-[320px] rounded border px-2 py-1.5 text-[12px] outline-none transition-colors"
          >
            {(runs.data?.runs ?? []).map((run) => (
              <option key={run.run_id} value={run.run_id}>
                {run.run_id}
              </option>
            ))}
          </select>
        }
      />

      <div className="min-w-0 space-y-5 p-6">
        <section className="panel overflow-hidden" aria-label="Evidence totals">
          <StatRow className="grid-cols-2 sm:grid-cols-4">
            <StatCell>
              <Stat label="records collected" value={evidence.data?.total ?? "—"} />
            </StatCell>
            <StatCell>
              <Stat
                label="cited in a claim"
                value={evidence.data?.cited ?? "—"}
                tone="accent"
              />
            </StatCell>
            <StatCell>
              <Stat
                label="never cited"
                value={evidence.data?.uncited ?? "—"}
                tone={evidence.data?.uncited ? "mismatch" : "faint"}
                note="collected and not used"
              />
            </StatCell>
            <StatCell>
              {/* Taken over available, not a bare count. A console that
                  showed "0 warnings" here would be describing the agent's
                  reading as if it were the world. */}
              <Stat
                label="warning records read"
                value={
                  available ? (
                    <span>
                      {warnTaken}
                      <span className="text-fg-faint text-[15px]"> / {warnThere}</span>
                    </span>
                  ) : (
                    "—"
                  )
                }
                tone={warnMissed > 0 ? "mismatch" : warnThere ? "verified" : "faint"}
                note={
                  warnMissed > 0
                    ? `${warnMissed} never collected`
                    : warnThere
                      ? "all collected"
                      : "none in this run folder"
                }
                title={available?.note}
              />
            </StatCell>
          </StatRow>
        </section>

        {warnMissed > 0 ? (
          <Note tone="mismatch">
            <strong className="text-fg font-medium">
              {warnMissed} of {warnThere} warning-level log lines in this run folder were never
              collected.
            </strong>{" "}
            The agent read {evidence.data?.total ?? 0} records out of {available?.log_lines ?? 0}{" "}
            log lines and took none of the warnings. Whether that mattered depends on what the
            warnings say, which is a question for a person — but a console that reported only
            what was collected would have shown no warnings at all and implied there were none.
          </Note>
        ) : null}

        {evidence.data && evidence.data.uncited > 0 ? (
          <Note tone="mismatch">
            {evidence.data.uncited} of {evidence.data.total} records were collected and never
            cited. An uncited record is not a defect by itself — most evidence is context —
            but the strongest support for a conclusion sometimes sits here rather than in the
            claims, and the only way to find out is to read it.
          </Note>
        ) : null}

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex min-w-[220px] flex-1 basis-[280px]">
            <SearchInput
              value={query}
              onChange={setQuery}
              placeholder="Search record text, id or source…"
            />
          </div>
          <Segmented<Cited>
            label="Citation"
            value={cited}
            onChange={setCited}
            choices={[
              { value: "all", label: "All", count: evidence.data?.total },
              { value: "cited", label: "Cited", count: evidence.data?.cited },
              { value: "uncited", label: "Uncited", count: evidence.data?.uncited },
            ]}
          />
          <Segmented<string>
            label="Kind"
            value={kind}
            onChange={setKind}
            choices={[
              { value: "all", label: "Any kind" },
              ...Object.entries(evidence.data?.by_kind ?? {}).map(([name, count]) => ({
                value: name,
                label: name.replace(/_/g, " "),
                count,
              })),
            ]}
          />
        </div>

        {evidence.error ? <ErrorState error={evidence.error} what="the evidence" /> : null}
        {evidence.isLoading ? <SkeletonRows rows={10} /> : null}

        {!evidence.isLoading && !evidence.error ? (
          shown.length === 0 ? (
            <Empty title="No record matches those filters." />
          ) : (
            <ul className="panel divide-line max-w-full divide-y overflow-hidden">
              {shown.map((record) => (
                <RecordRow
                  key={record.evidence_id}
                  record={record}
                  onOpen={() => setOpen(record.evidence_id)}
                />
              ))}
            </ul>
          )
        ) : null}
      </div>

      <EvidenceDrawer
        runId={defaultRun}
        evidenceId={open}
        onClose={() => setOpen(null)}
      />
    </>
  );
}

function RecordRow({
  record,
  onOpen,
}: {
  record: EvidenceRecord;
  onOpen: () => void;
}) {
  const tone = record.level ? LEVEL_TONE[record.level] ?? "faint" : "faint";
  return (
    <li>
      <button
        type="button"
        onClick={onOpen}
        className="row block w-full px-4 py-2.5 text-left"
      >
        <div className="flex min-w-0 items-start gap-2.5">
          <code
            className={cx(
              "mono mt-[1px] w-[62px] shrink-0 text-[11.5px]",
              record.cited ? "text-accent" : "text-fg-faint",
            )}
          >
            {record.evidence_id}
          </code>
          <div className="min-w-0 flex-1">
            <p className="mono text-fg-muted truncate text-[11.5px]">{record.content}</p>
            <div className="text-fg-faint mono mt-0.5 flex flex-wrap items-center gap-x-2.5 text-[11px]">
              <span>{record.kind.replace(/_/g, " ")}</span>
              <span className="truncate">{record.source}</span>
              <span>{record.observed_at}</span>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            {record.level ? (
              <Badge tone={tone} mono>
                {record.level}
              </Badge>
            ) : null}
            {record.cited ? (
              <Badge tone="accent" title={`Cited by ${record.cited_by.join(", ")}`}>
                <Quote className="h-2.5 w-2.5" />
                cited
              </Badge>
            ) : null}
          </div>
        </div>
      </button>
    </li>
  );
}
