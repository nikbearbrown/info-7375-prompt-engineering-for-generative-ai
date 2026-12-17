/**
 * One step: what the model said, what it called, and what that cost.
 *
 * The telemetry panel is the honest version of a "context usage" widget. It
 * shows prompt characters against the budget and prompt tokens against the
 * ceiling as two separate bars, because they are two separate limits derived
 * differently — the character budget assumes 2.0 chars per token while the
 * measured rate is 2.26, and collapsing them would hide that margin.
 *
 * `truncated` is rendered as three states. `agent.model.was_truncated`
 * genuinely returns `None` when there is no token count to judge, and a
 * collapsed prompt reports a *low* token count, so "not measured" and "no"
 * are different answers and must not look alike.
 */

import type { Step } from "../lib/types";
import { integer, maybeJson, seconds } from "../lib/format";
import { Badge, Eyebrow, Meter, cx } from "./ui";

export function StepDetail({ step }: { step: Step }) {
  const t = step.telemetry ?? null;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="eyebrow">Step {step.step}</span>
        <span className="mono text-fg text-[13px]">{step.tool ?? step.kind}</span>
        {step.kind === "repeat_suppressed" ? (
          <Badge tone="mismatch" mono>
            repeat of step {step.repeat_of_step ?? "?"}
          </Badge>
        ) : null}
        {step.allowed === false ? (
          <Badge tone="refused" mono>
            refused by policy
          </Badge>
        ) : null}
        <span className="mono text-fg-faint ml-auto text-[11px]">{step.at}</span>
      </div>

      {step.thought ? (
        <blockquote className="border-line text-fg-muted border-l-2 pl-3 text-[12.5px] leading-relaxed italic">
          {step.thought}
        </blockquote>
      ) : null}

      {step.kind === "repeat_suppressed" ? (
        <p className="text-mismatch/90 bg-mismatch-bg border-mismatch/20 rounded border px-3 py-2 text-[12px]">
          The model asked for a call it had already made, and the evidence had not changed. The
          loop re-dispatched it, compared the digests, and suppressed the duplicate rather than
          spending a step on it.
        </p>
      ) : null}

      {step.args !== undefined ? (
        <div>
          <Eyebrow>Arguments</Eyebrow>
          <pre className="mono bg-overlay border-line text-fg-muted mt-1 overflow-x-auto rounded border px-3 py-2 text-[11.5px]">
            {JSON.stringify(step.args ?? {}, null, 2)}
          </pre>
        </div>
      ) : null}

      {step.evidence_added?.length ? (
        <div>
          <Eyebrow>Returned {step.evidence_added.length} records</Eyebrow>
          <div className="mono text-fg-faint mt-1 text-[11px]">
            {step.evidence_added.slice(0, 8).join("  ")}
            {step.evidence_added.length > 8 ? `  …+${step.evidence_added.length - 8}` : ""}
          </div>
        </div>
      ) : null}

      {t ? <TelemetryPanel telemetry={t} /> : <NoTelemetry />}
    </div>
  );
}

function NoTelemetry() {
  return (
    <div className="border-line rounded border border-dashed p-3">
      <Eyebrow>Telemetry</Eyebrow>
      <p className="text-fg-faint mt-1 text-[12px]">
        Not recorded for this run. It predates per-step telemetry, so prompt size, token counts,
        latency and truncation are unknown — which is not the same as zero.
      </p>
    </div>
  );
}

function TelemetryPanel({ telemetry: t }: { telemetry: NonNullable<Step["telemetry"]> }) {
  return (
    <div className="panel flex flex-col gap-3 p-3">
      <Eyebrow>Telemetry</Eyebrow>

      <div className="grid gap-3 sm:grid-cols-2">
        <Gauge
          label="prompt"
          value={t.prompt_chars}
          max={t.prompt_char_budget}
          unit="ch"
          tone={t.prompt_over_budget ? "refused" : "accent"}
        />
        <Gauge
          label="input tokens"
          value={t.prompt_tokens}
          max={t.input_token_ceiling}
          unit="tok"
          tone="accent"
        />
      </div>

      <div className="grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-4">
        <Stat label="latency" value={seconds(t.latency_s)} />
        <Stat label="eval" value={seconds(t.eval_duration_s)} />
        <Stat label="prompt eval" value={seconds(t.prompt_eval_duration_s)} />
        <Stat label="completion" value={`${integer(t.completion_tokens)} tok`} />
        <Stat label="served by" value={t.served_by ?? "—"} />
        <Stat label="deadline" value={seconds(t.call_deadline_s)} />
        <Stat
          label="evidence in prompt"
          value={
            t.evidence_total == null
              ? "—"
              : `${t.evidence_included_full ?? 0} full · ${t.evidence_included_ref ?? 0} ref`
          }
        />
        <Stat
          label="omitted"
          value={
            t.evidence_omitted == null
              ? "—"
              : `${t.evidence_omitted} of ${t.evidence_total ?? 0}`
          }
        />
      </div>

      <div className="border-line flex items-center gap-2 border-t pt-2">
        <Eyebrow>truncated</Eyebrow>
        <TruncationBadge value={t.truncated} />
        {t.model_error ? (
          <Badge tone="refused" mono>
            {t.model_error}
          </Badge>
        ) : null}
      </div>
    </div>
  );
}

/** Three states, because the backend has three answers. */
function TruncationBadge({ value }: { value: boolean | null }) {
  if (value === null) {
    return (
      <Badge tone="faint" mono title="No token count was recorded, so this cannot be judged.">
        not measured
      </Badge>
    );
  }
  return (
    <Badge tone={value ? "refused" : "verified"} mono>
      {value ? "yes" : "no"}
    </Badge>
  );
}

function Gauge({
  label,
  value,
  max,
  unit,
  tone,
}: {
  label: string;
  value: number | null;
  max: number | null;
  unit: string;
  tone: "accent" | "refused";
}) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-baseline justify-between">
        <Eyebrow>{label}</Eyebrow>
        <span className="mono text-fg-muted text-[11.5px]">
          {integer(value)}
          <span className="text-fg-faint"> / {integer(max)} {unit}</span>
        </span>
      </div>
      <Meter value={value} max={max} tone={tone} />
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <Eyebrow>{label}</Eyebrow>
      <span className={cx("mono text-fg-muted text-[12px]")}>{value}</span>
    </div>
  );
}

export function PrettyJson({ text }: { text: string }) {
  return (
    <pre className="mono bg-overlay border-line text-fg-muted overflow-x-auto rounded border px-3 py-2 text-[11.5px] leading-relaxed">
      {maybeJson(text)}
    </pre>
  );
}
