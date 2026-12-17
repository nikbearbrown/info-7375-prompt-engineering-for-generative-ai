/**
 * What the run is asking a person to believe, and to authorise.
 *
 * Citation chips are the primary interaction on this page: a claim's evidence
 * is one click away, and each chip carries the checker's live verdict rather
 * than the status frozen into claims.json. The two can disagree — that
 * disagreement is the controlled failure — and the live one is what release
 * will use.
 *
 * `support_label` is rendered as unscored and never as a number. It is a
 * human judgement against a frozen rubric (CONTRACT 3.3) and the project does
 * not compute it, so neither does this.
 */

import { CornerDownRight, Quote } from "lucide-react";
import type { Claim, GatePayload, RunDetail } from "../lib/types";
import type { CitationStatus } from "../lib/types";
import { Badge, CitationBadge, Eyebrow, Unscored, cx } from "./ui";

export function ProposalBlock({
  run,
  gate,
  selectedEvidence,
  onSelectEvidence,
}: {
  run: RunDetail;
  gate: GatePayload | undefined;
  selectedEvidence: string | null;
  onSelectEvidence: (evidenceId: string) => void;
}) {
  const draft = run.draft ?? run.proposal;
  if (!draft) {
    return (
      <div className="border-line rounded border border-dashed p-4">
        <Eyebrow>Proposal</Eyebrow>
        <p className="text-fg-faint mt-1 max-w-[70ch] text-[12.5px]">
          This run stopped at step {run.steps_used ?? "?"} with{" "}
          <code className="mono text-fg-muted">{run.stop_reason}</code> and never reached a
          proposal. Nothing was proposed, so there is nothing to approve. The run is kept because
          what the agent did before it stopped is evidence too.
        </p>
      </div>
    );
  }

  const live = new Map<string, CitationStatus>(
    (gate?.citations ?? []).map((c) => [c.evidence_id, c.status]),
  );

  return (
    <section
      className={cx(
        "rounded border",
        gate?.state === "invalid" ? "border-refused/40" : "border-accent-line",
      )}
    >
      <header className="border-line bg-raised/50 flex items-center gap-2 border-b px-3 py-2">
        <Quote className="text-accent h-3.5 w-3.5" />
        <Eyebrow className="text-accent">Proposal {draft.proposal_id}</Eyebrow>
        <span className="ml-auto flex items-center gap-2">
          <Eyebrow>claim support</Eyebrow>
          <Unscored detail="Claim support is scored by a person against eval/RUBRIC.md. Nobody has scored this run." />
        </span>
      </header>

      <div className="flex flex-col gap-4 p-4">
        <div>
          <Eyebrow>Diagnosis</Eyebrow>
          <p className="text-fg mt-1 max-w-[80ch] text-[14px] leading-relaxed">
            {draft.diagnosis}
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <Eyebrow>Claims</Eyebrow>
          {run.claims.map((claim) => (
            <ClaimRow
              key={claim.claim_id}
              claim={claim}
              live={live}
              selected={selectedEvidence}
              onSelect={onSelectEvidence}
            />
          ))}
        </div>

        <div className="border-line flex flex-wrap items-center gap-3 border-t pt-3">
          <Eyebrow>Proposed action</Eyebrow>
          <Badge tone="accent" mono>
            {draft.action.name}
          </Badge>
          <code className="mono text-fg text-[12.5px]">{draft.action.target}</code>
          <span className="text-fg-faint text-[11.5px]">
            The gate validates this target against live state before it will show the proposal.
          </span>
        </div>
      </div>
    </section>
  );
}

function ClaimRow({
  claim,
  live,
  selected,
  onSelect,
}: {
  claim: Claim;
  live: Map<string, CitationStatus>;
  selected: string | null;
  onSelect: (evidenceId: string) => void;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-start gap-2">
        <code className="mono text-fg-faint mt-[2px] shrink-0 text-[11px]">{claim.claim_id}</code>
        <p className="text-fg-muted max-w-[80ch] text-[12.5px] leading-relaxed">{claim.text}</p>
      </div>
      <div className="flex flex-wrap items-center gap-1.5 pl-[58px]">
        <CornerDownRight className="text-fg-faint h-3 w-3 shrink-0" />
        {claim.cites.length === 0 ? (
          <span className="text-fg-faint text-[11.5px]">cites nothing</span>
        ) : (
          claim.cites.map((evidenceId) => (
            <CitationChip
              key={evidenceId}
              evidenceId={evidenceId}
              status={live.get(evidenceId)}
              selected={selected === evidenceId}
              onSelect={() => onSelect(evidenceId)}
            />
          ))
        )}
      </div>
    </div>
  );
}

function CitationChip({
  evidenceId,
  status,
  selected,
  onSelect,
}: {
  evidenceId: string;
  status: CitationStatus | undefined;
  selected: boolean;
  onSelect: () => void;
}) {
  const tone =
    status === "verified"
      ? "border-verified/30 bg-verified-bg text-verified"
      : status === "mismatched"
        ? "border-mismatch/40 bg-mismatch-bg text-mismatch"
        : status === "missing"
          ? "border-refused/40 bg-refused-bg text-refused"
          : "border-line bg-raised text-fg-muted";

  return (
    <button
      type="button"
      onClick={onSelect}
      className={cx(
        "mono inline-flex items-center gap-1.5 rounded-sm border px-1.5 py-[1px] text-[11.5px] transition-all duration-100",
        tone,
        selected ? "ring-accent ring-1" : "hover:brightness-125",
      )}
      title={status ? `${evidenceId} — ${status}` : evidenceId}
    >
      {evidenceId}
      {status ? <CitationBadge status={status} /> : null}
    </button>
  );
}
