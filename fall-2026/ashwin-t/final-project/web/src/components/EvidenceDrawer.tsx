/**
 * One evidence record, resolved against the bytes on disk right now.
 *
 * The two hashes are the point. `recorded` was frozen when the record was
 * collected and is never rewritten; `live` is re-read on every request
 * through the same `agent.checker` call the gate uses. When they differ, the
 * citation is stale and the fingerprint has moved — and seeing the two
 * strings side by side is what makes that concrete rather than asserted.
 *
 * For a log line the surrounding lines are shown with the cited one marked,
 * so a citation reads as a pointer into a file rather than as a quotation
 * that might have been paraphrased.
 */

import { ExternalLink, FileText, X } from "lucide-react";
import { useResolvedEvidence } from "../lib/api";
import { maybeJson } from "../lib/format";
import { Badge, CitationBadge, ErrorState, Eyebrow, Loading, cx } from "./ui";

export function EvidenceDrawer({
  runId,
  evidenceId,
  onClose,
}: {
  runId: string;
  evidenceId: string | null;
  onClose: () => void;
}) {
  const { data, isLoading, error } = useResolvedEvidence(runId, evidenceId);

  if (!evidenceId) {
    return (
      <aside className="border-line bg-surface hidden w-[380px] shrink-0 border-l xl:block">
        <div className="eyebrow border-line border-b px-3 py-2">Evidence</div>
        <div className="text-fg-faint flex flex-col items-start gap-2 p-4 text-[12px]">
          <FileText className="h-4 w-4" />
          <p className="max-w-[40ch]">
            Select a citation chip in the proposal, or a step's records, to resolve it against the
            bytes on disk.
          </p>
        </div>
      </aside>
    );
  }

  return (
    <aside className="border-line bg-surface w-full shrink-0 border-l xl:w-[380px]">
      <div className="border-line flex items-center gap-2 border-b px-3 py-2">
        <Eyebrow>Evidence</Eyebrow>
        <code className="mono text-fg text-[12px]">{evidenceId}</code>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close evidence panel"
          className="text-fg-faint hover:text-fg hover:bg-raised ml-auto rounded-sm p-1 transition-colors duration-100"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="flex max-h-[calc(100vh-7rem)] flex-col gap-4 overflow-y-auto p-3">
        {error ? (
          <ErrorState error={error} what="that record" />
        ) : isLoading || !data ? (
          <Loading what={evidenceId} />
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <Badge mono>{data.record.kind}</Badge>
              <span className="mono text-fg-faint text-[11px]">{data.record.source}</span>
              <span className="ml-auto">
                <CitationBadge status={data.status} />
              </span>
            </div>

            <div>
              <Eyebrow>Locator</Eyebrow>
              <pre className="mono text-fg-muted mt-1 text-[11.5px] leading-relaxed">
                {Object.entries(data.record.locator)
                  .map(([key, value]) => `${key}  ${String(value)}`)
                  .join("\n")}
              </pre>
            </div>

            <div className="flex flex-col gap-1">
              <Eyebrow>sha256</Eyebrow>
              <HashLine label="recorded" value={data.recorded_sha256} tone="neutral" />
              <HashLine
                label="live"
                value={data.live_sha256}
                tone={data.status === "verified" ? "verified" : "refused"}
              />
              {data.status !== "verified" ? (
                <p className="text-mismatch mt-1 text-[11.5px] leading-relaxed">
                  The locator still resolves, but not to the bytes recorded at collection time.
                  Any claim citing this is stale, and the fingerprint over it has moved.
                </p>
              ) : null}
            </div>

            {data.record.cited_by.length ? (
              <div>
                <Eyebrow>Cited by</Eyebrow>
                <div className="mono text-fg-muted mt-1 text-[11.5px]">
                  {data.record.cited_by.join(", ")}
                </div>
              </div>
            ) : (
              <div className="border-line rounded border border-dashed px-2 py-1.5">
                <span className="text-fg-faint text-[11.5px]">
                  Collected but cited by no claim.
                </span>
              </div>
            )}

            {data.context ? <LogContext context={data.context} /> : null}

            <div>
              <Eyebrow>
                Resolved bytes{data.resolved_truncated ? " (truncated)" : ""}
              </Eyebrow>
              {data.resolve_error ? (
                <p className="text-refused mt-1 text-[12px]">{data.resolve_error}</p>
              ) : (
                <pre className="mono bg-overlay border-line text-fg-muted mt-1 overflow-x-auto rounded border px-2 py-2 text-[11px] leading-relaxed whitespace-pre-wrap">
                  {maybeJson(data.resolved_text ?? "")}
                </pre>
              )}
            </div>

            <p className="text-fg-faint border-line border-t pt-2 text-[11px] leading-relaxed">
              {data.note}
            </p>
          </>
        )}
      </div>
    </aside>
  );
}

function HashLine({
  label,
  value,
  tone,
}: {
  label: string;
  value: string | null;
  tone: "neutral" | "verified" | "refused";
}) {
  const colour =
    tone === "refused" ? "text-refused" : tone === "verified" ? "text-verified" : "text-fg-muted";
  return (
    <div className="flex items-baseline gap-2">
      <span className="eyebrow w-[62px] shrink-0 text-right">{label}</span>
      <code className={cx("mono text-[11px] break-all", colour)}>{value ?? "does not resolve"}</code>
    </div>
  );
}

function LogContext({
  context,
}: {
  context: NonNullable<
    ReturnType<typeof useResolvedEvidence>["data"]
  >["context"];
}) {
  if (!context) return null;
  return (
    <div>
      <Eyebrow className="flex items-center gap-1">
        <ExternalLink className="h-2.5 w-2.5" />
        {context.file} · line {context.cited_line} of {context.total_lines}
      </Eyebrow>
      <div className="bg-overlay border-line mt-1 overflow-x-auto rounded border">
        {context.lines.map((line) => (
          <div
            key={line.number}
            className={cx(
              "mono flex gap-2 px-2 py-[2px] text-[10.5px] leading-relaxed whitespace-pre",
              line.cited ? "bg-accent-bg text-fg" : "text-fg-faint",
            )}
          >
            <span className={cx("w-6 shrink-0 text-right", line.cited ? "text-accent" : "")}>
              {line.number}
            </span>
            <span>{line.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
