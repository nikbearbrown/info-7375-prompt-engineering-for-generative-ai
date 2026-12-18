/**
 * The investigation, end to end: incident, timeline, tool calls, evidence,
 * diagnosis, citations, action, fingerprint, and the human decision.
 *
 * Layout is three columns over a pinned fingerprint strip. The strip stays
 * visible while you read anything else, because it is the thing that decides
 * whether what you are reading can still be acted on.
 */

import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router";
import { ArrowLeft, FlaskConical, Terminal, UserCheck } from "lucide-react";
import { useControlledFailure, useGate, useRun, useSteps } from "../lib/api";
import { clockTime, seconds, shortHash } from "../lib/format";
import { EvidenceDrawer } from "../components/EvidenceDrawer";
import { FingerprintStrip } from "../components/FingerprintStrip";
import { ProposalBlock } from "../components/ProposalBlock";
import { StepDetail } from "../components/StepDetail";
import { StepTimeline } from "../components/StepTimeline";
import {
  Badge,
  ErrorState,
  Eyebrow,
  Loading,
  StatusBadge,
  cx,
} from "../components/ui";
import {
  outcomeOf,
  SELECTION_DETAIL,
  SELECTION_LABEL,
  SELECTION_TONE,
} from "../lib/outcome";

export function Investigation() {
  const { runId } = useParams<{ runId: string }>();
  const run = useRun(runId);
  const steps = useSteps(runId);
  const gate = useGate(runId);
  const failure = useControlledFailure(runId);

  const [selectedStep, setSelectedStep] = useState<number | null>(null);
  const [selectedEvidence, setSelectedEvidence] = useState<string | null>(null);

  // A selection belongs to one run. Carrying it across navigation would
  // resolve an evidence id against a run that may not have it.
  useEffect(() => {
    setSelectedStep(null);
    setSelectedEvidence(null);
  }, [runId]);

  // Open on the last step: that is where the conclusion is.
  useEffect(() => {
    if (selectedStep === null && steps.data?.steps.length) {
      setSelectedStep(steps.data.steps[steps.data.steps.length - 1]!.step);
    }
  }, [steps.data, selectedStep]);

  const step = useMemo(
    () => steps.data?.steps.find((s) => s.step === selectedStep) ?? null,
    [steps.data, selectedStep],
  );

  if (run.error) {
    return (
      <div className="p-6">
        <BackLink />
        <ErrorState error={run.error} what={`run ${runId}`} />
      </div>
    );
  }
  if (run.isLoading || !run.data) {
    return <Loading what={`run ${runId}`} />;
  }

  const detail = run.data;
  const outcome = outcomeOf(detail);
  const selection = detail.selection?.status ?? "undeclared";

  return (
    <div className="flex h-screen flex-col">
      <header className="border-line bg-bg shrink-0 border-b px-6 py-2.5">
        <BackLink />
        <div className="mt-0.5 flex flex-wrap items-start justify-between gap-x-6 gap-y-1.5">
          <div className="min-w-0">
            <h1 className="text-fg max-w-[80ch] text-[17px] leading-snug font-medium tracking-tight">
              {detail.title ?? detail.scenario_id}
            </h1>
            <div className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1">
              <StatusBadge outcome={outcome} />
              <Badge
                tone={SELECTION_TONE[selection]}
                title={detail.selection?.reason ?? SELECTION_DETAIL[selection]}
              >
                {SELECTION_LABEL[selection]}
              </Badge>
              <code className="mono text-fg-muted text-[12px]">{detail.run_id}</code>
              <Badge
                tone={detail.provenance.live ? "accent" : "neutral"}
                mono
                title={detail.provenance.means}
              >
                {detail.provenance.live ? "live" : detail.provenance.label}
                {detail.provenance.model ? ` · ${detail.provenance.model}` : ""}
              </Badge>
              <Badge tone="faint" mono title={detail.scenario_provenance.note}>
                <FlaskConical className="h-2.5 w-2.5" />
                synthetic fault
              </Badge>
              {detail.split ? (
                <Badge tone="faint" mono>
                  {detail.split}
                </Badge>
              ) : null}
            </div>
          </div>

          <dl className="flex flex-wrap items-start gap-x-6 gap-y-2">
            <HeadStat label="stop reason">{detail.stop_reason ?? "—"}</HeadStat>
            <HeadStat label="exit">{detail.exit_code ?? "—"}</HeadStat>
            <HeadStat label="steps">
              {detail.steps_used}
              <span className="text-fg-faint">/{detail.step_budget}</span>
            </HeadStat>
            <HeadStat label="evidence">{detail.evidence_count}</HeadStat>
            <HeadStat label="wall">{seconds(detail.duration.wall_s)}</HeadStat>
            <HeadStat label="model">
              {detail.duration.telemetry_recorded
                ? seconds(detail.duration.model_s)
                : "not recorded"}
            </HeadStat>
          </dl>
        </div>

        {detail.selection?.status === "excluded" && detail.selection.reason ? (
          <p className="text-fg-muted border-l-line-strong mt-2 max-w-[110ch] border-l-2 pl-2.5 text-[11.5px]">
            <span className="text-fg-faint">Not an evaluation result. </span>
            {detail.selection.reason}
          </p>
        ) : null}
        {detail.scenario_note ? (
          <p className="text-fg-faint mt-2 max-w-[100ch] text-[11.5px]">{detail.scenario_note}</p>
        ) : null}
        {detail.duration.note ? (
          <p className="text-mismatch/80 mt-1 max-w-[100ch] text-[11.5px]">
            {detail.duration.note}
          </p>
        ) : null}
      </header>

      <div className="flex min-h-0 flex-1 flex-col xl:flex-row">
        <div className="border-line w-full shrink-0 overflow-y-auto border-b xl:w-[228px] xl:border-r xl:border-b-0">
          {steps.data ? (
            <StepTimeline
              payload={steps.data}
              selected={selectedStep ?? -1}
              onSelect={setSelectedStep}
            />
          ) : (
            <Loading what="steps" />
          )}
        </div>

        <div className="min-w-0 flex-1 overflow-y-auto">
          <div className="flex flex-col gap-4 p-5">
            {step ? <StepDetail step={step} /> : null}

            {failure.data?.planted ? <PlantBanner data={failure.data} /> : null}

            <ProposalBlock
              run={detail}
              gate={gate.data}
              selectedEvidence={selectedEvidence}
              onSelectEvidence={setSelectedEvidence}
            />

            {gate.data?.approval ? <HumanDecision approval={gate.data.approval} /> : null}
          </div>
        </div>

        <EvidenceDrawer
          runId={detail.run_id}
          evidenceId={selectedEvidence}
          onClose={() => setSelectedEvidence(null)}
        />
      </div>

      <div className="shrink-0">
        {gate.data ? (
          <FingerprintStrip gate={gate.data} />
        ) : (
          <div className="border-line text-fg-faint border-t px-6 py-3 text-[12px]">
            reading gate state…
          </div>
        )}
      </div>
    </div>
  );
}

function BackLink() {
  return (
    <Link
      to="/runs"
      className="text-fg-faint hover:text-fg inline-flex items-center gap-1 text-[11.5px] transition-colors duration-100"
    >
      <ArrowLeft className="h-3 w-3" />
      Investigations
    </Link>
  );
}

function HeadStat({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5">
      <Eyebrow>{label}</Eyebrow>
      <dd className="mono text-fg-muted text-[12.5px]">{children}</dd>
    </div>
  );
}

/**
 * The controlled failure, named precisely, from plant.json rather than from
 * a guess about what probably changed.
 */
function PlantBanner({
  data,
}: {
  data: NonNullable<ReturnType<typeof useControlledFailure>["data"]>;
}) {
  const plant = data.plant!;
  return (
    <div className="border-mismatch/40 bg-mismatch-bg rounded border p-3">
      <div className="flex flex-wrap items-center gap-2">
        <Terminal className="text-mismatch h-3.5 w-3.5" />
        <Eyebrow className="text-mismatch">Controlled failure is live</Eyebrow>
        <span className="mono text-fg-faint ml-auto text-[11px]">{plant.planted_at}</span>
      </div>
      <p className="text-fg-muted mt-2 max-w-[90ch] text-[12px] leading-relaxed">
        A change was planted on purpose in{" "}
        <code className="mono text-fg">{plant.file}</code> — {plant.change}. It affects exactly one
        cited record, <code className="mono text-fg">{plant.target.evidence_id}</code>. The stored
        evidence record was not touched, so the frozen sha256 still says what the bytes used to be.
      </p>
      <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1">
        <span className="mono text-fg-faint text-[11px]">
          file {shortHash(plant.file_sha256_before, 10)}… →{" "}
          <span className="text-mismatch">{shortHash(plant.file_sha256_after, 10)}…</span>
        </span>
        <code className="mono text-fg-faint bg-overlay border-line rounded border px-2 py-[2px] text-[11px]">
          {data.restore_command}
        </code>
      </div>
    </div>
  );
}

/** The one part of this system that is not automatable, shown as such. */
function HumanDecision({
  approval,
}: {
  approval: NonNullable<NonNullable<ReturnType<typeof useGate>["data"]>["approval"]>;
}) {
  return (
    <section className="border-line rounded border">
      <header className="border-line bg-raised/50 flex items-center gap-2 border-b px-3 py-2">
        <UserCheck
          className={cx("h-3.5 w-3.5", approval.spent ? "text-spent" : "text-verified")}
        />
        <Eyebrow>Human decision</Eyebrow>
        {approval.spent ? (
          <span className="text-spent border-spent/30 bg-spent-bg rounded border px-1.5 py-0.5 text-[10.5px] font-medium tracking-wide uppercase">
            spent
          </span>
        ) : null}
        <code className="mono text-fg-faint ml-auto text-[11px]">{approval.approval_id}</code>
      </header>
      {/*
        A spent approval must never read as a live one. This panel used to be
        driven entirely by the fingerprint, which was safe only while every
        spent approval also had a mismatched fingerprint. After the evidence
        was restored on 2026-12-18 that stopped being true: the strip above
        says VALID, the gate's show path has no objection, and release still
        refuses. Without this banner the page would show the run as approved.
      */}
      {approval.spent ? (
        <p className="text-spent border-spent/25 bg-spent-bg border-b px-4 py-2 text-[12px]">
          <strong className="font-medium">This approval is spent and cannot be used.</strong>{" "}
          It was refused at release once, which kills it permanently (C-015). The inputs may
          now match the approved fingerprint again — restoring the evidence does not restore
          the authorization — so release still refuses and a fresh review is required.
          {approval.refusals.length ? (
            <span className="mt-1 block">
              Refused{" "}
              {approval.refusals.map((refusal, index) => (
                <span key={`${refusal.at}-${index}`}>
                  {index ? ", then " : ""}
                  <code className="mono">{refusal.reason}</code>
                  <span className="text-fg-faint"> at {refusal.at}</span>
                </span>
              ))}
              .
            </span>
          ) : null}
        </p>
      ) : null}
      <div className="flex flex-col gap-3 p-4">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-1">
          <Field label="approver" value={approval.approver} />
          <Field label="at" value={clockTime(approval.approved_at)} />
          <Field label="signed against" value={`${shortHash(approval.fingerprint)}…`} />
        </div>
        <blockquote
          className={cx(
            "text-fg border-l-2 pl-3 text-[12.5px] leading-relaxed",
            approval.spent ? "border-spent/50" : "border-verified/40",
          )}
        >
          {approval.statement}
        </blockquote>
        <p className="text-fg-faint text-[11px]">
          Typed at an interactive terminal. The gate refuses a non-tty on purpose, and this
          interface has no approve button for the same reason.
        </p>
      </div>
    </section>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <Eyebrow>{label}</Eyebrow>
      <span className="mono text-fg-muted text-[12px]">{value}</span>
    </div>
  );
}
