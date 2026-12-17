/**
 * The run as a vertical sequence of steps.
 *
 * Two things here are not cosmetic. The latency bar is scaled across the run
 * rather than to a fixed maximum, so the shape of where time went is visible
 * at a glance. And a repeat-suppressed step is drawn, not hidden — it is the
 * mechanism that stops the loop spinning on an identical call, and a timeline
 * that quietly dropped it would make the agent look more decisive than it is.
 */

import { AlertCircle, CheckCircle2, CircleSlash, RotateCcw, Wrench } from "lucide-react";
import type { Step, StepsPayload } from "../lib/types";
import { seconds } from "../lib/format";
import { cx } from "./ui";

export function StepTimeline({
  payload,
  selected,
  onSelect,
}: {
  payload: StepsPayload;
  selected: number;
  onSelect: (step: number) => void;
}) {
  const max = payload.latency_max_s ?? 0;

  return (
    <div className="flex flex-col">
      <div className="eyebrow border-line border-b px-3 py-2">
        Timeline · {payload.steps.length} steps
      </div>
      <ol className="flex flex-col">
        {payload.steps.map((step, index) => (
          <StepRow
            key={step.step}
            step={step}
            gapBefore={payload.step_gaps_s[index] ?? null}
            max={max}
            selected={selected === step.step}
            onSelect={() => onSelect(step.step)}
          />
        ))}
      </ol>
    </div>
  );
}

function iconFor(step: Step) {
  if (step.kind === "repeat_suppressed") return RotateCcw;
  if (step.kind === "noop") return CircleSlash;
  if (step.kind === "conclude") return CheckCircle2;
  if (step.allowed === false) return AlertCircle;
  return Wrench;
}

/** A gap this long between two steps is not the model working. */
const SUSPICIOUS_GAP_S = 120;

function StepRow({
  step,
  gapBefore,
  max,
  selected,
  onSelect,
}: {
  step: Step;
  gapBefore: number | null;
  max: number;
  selected: boolean;
  onSelect: () => void;
}) {
  const Icon = iconFor(step);
  const latency = step.telemetry?.latency_s ?? null;
  const width = latency != null && max > 0 ? Math.max((latency / max) * 100, 2) : 0;
  const suppressed = step.kind === "repeat_suppressed";
  const added = step.evidence_added?.length ?? 0;

  return (
    <li>
      {gapBefore != null && gapBefore > SUSPICIOUS_GAP_S ? (
        <div
          className="text-mismatch/80 mono border-line flex items-center gap-1.5 border-b border-dashed px-3 py-1 text-[10.5px]"
          title="Wall-clock gap between step timestamps. This is not model latency — on this machine it is the process waiting or the machine asleep (C-011)."
        >
          ⌁ {seconds(gapBefore)} wall gap, not model time
        </div>
      ) : null}
      <button
        type="button"
        onClick={onSelect}
        className={cx(
          "border-line flex w-full items-start gap-2.5 border-b px-3 py-2 text-left transition-colors duration-100",
          selected ? "bg-accent-bg" : "hover:bg-raised",
        )}
      >
        <span
          className={cx(
            "mono mt-[1px] w-4 shrink-0 text-right text-[11px]",
            selected ? "text-accent" : "text-fg-faint",
          )}
        >
          {step.step}
        </span>
        <Icon
          className={cx(
            "mt-[2px] h-3.5 w-3.5 shrink-0",
            suppressed ? "text-mismatch" : selected ? "text-accent" : "text-fg-faint",
          )}
        />
        <span className="min-w-0 flex-1">
          <span
            className={cx(
              "mono block truncate text-[12px]",
              suppressed ? "text-mismatch" : selected ? "text-fg" : "text-fg-muted",
            )}
          >
            {step.tool ?? step.kind}
          </span>
          <span className="text-fg-faint flex items-center gap-2 text-[10.5px]">
            {added > 0 ? <span className="mono">+{added} ev</span> : null}
            {latency != null ? <span className="mono">{seconds(latency)}</span> : null}
            {suppressed ? <span>suppressed</span> : null}
          </span>
          {width > 0 ? (
            <span className="bg-raised mt-1 block h-[2px] w-full overflow-hidden rounded-full">
              <span
                className={cx("block h-full rounded-full", selected ? "bg-accent" : "bg-fg-faint/60")}
                style={{ width: `${width}%` }}
              />
            </span>
          ) : null}
        </span>
      </button>
    </li>
  );
}
