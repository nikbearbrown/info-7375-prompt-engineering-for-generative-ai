/**
 * The approval's validity, as four inputs feeding one hash.
 *
 * This is the piece that has to make CONTRACT 6 legible without a paragraph
 * of explanation: a person approved a specific fingerprint, something
 * underneath it moved, and the signature cannot transfer. Showing the hash
 * alone would prove nothing — two different strings are just two different
 * strings. Showing the four inputs beside it shows *which one* moved, and
 * that the gate located it without being told where to look.
 *
 * It polls, because every event it reports happens at a terminal rather than
 * in this browser (C-014).
 */

import { Check, Lock, ShieldAlert, ShieldCheck, X } from "lucide-react";
import type { FingerprintInput, GatePayload } from "../lib/types";
import { countdown, shortHash } from "../lib/format";
import { Badge, cx } from "./ui";

export function FingerprintStrip({ gate }: { gate: GatePayload }) {
  if (gate.state === "no_proposal") {
    return (
      <div className="border-line bg-surface flex items-center gap-3 border-t px-6 py-3">
        <Lock className="text-fg-faint h-3.5 w-3.5" />
        <span className="text-fg-faint text-[12px]">
          No proposal was built for this run, so there is no fingerprint and nothing to approve.
        </span>
      </div>
    );
  }

  const invalid = gate.state === "invalid";
  // The inputs matching is a statement about the INPUTS. It is not a
  // statement about whether the approval can be used, and conflating the two
  // was safe only for as long as no spent approval ever had a matching
  // fingerprint. One does now: the evidence was restored on 2026-12-18 and
  // ap-0001 stayed dead. "VALID" on its own would be read as "ready to
  // release", which is the opposite of the truth here.
  const spent = Boolean(gate.approval?.spent);
  const headline = invalid
    ? "INVALID — approval no longer applies"
    : spent
      ? "INPUTS UNCHANGED — but the approval is spent"
      : "VALID — inputs unchanged";

  return (
    <div
      className={cx(
        "bg-surface border-t-2 transition-colors duration-[400ms] ease-[var(--ease-out)]",
        invalid ? "border-t-refused" : spent ? "border-t-spent" : "border-t-verified",
      )}
    >
      <div className="flex flex-wrap items-center gap-x-7 gap-y-2 px-6 py-2">
        <div className="flex items-center gap-2">
          {invalid ? (
            <ShieldAlert className="text-refused h-4 w-4 shrink-0" />
          ) : spent ? (
            <Lock className="text-spent h-4 w-4 shrink-0" />
          ) : (
            <ShieldCheck className="text-verified h-4 w-4 shrink-0" />
          )}
          <span
            className={cx(
              "text-[12.5px] font-medium whitespace-nowrap",
              invalid ? "text-refused" : spent ? "text-spent" : "text-verified",
            )}
          >
            {headline}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          {gate.inputs.map((input) => (
            <InputPill key={input.name} input={input} />
          ))}
        </div>

        <div className="flex items-center gap-x-5">
          <HashRow label="approved" value={gate.approved_fingerprint} tone="neutral" />
          <HashRow
            label="live"
            value={gate.live_fingerprint}
            tone={invalid ? "refused" : spent ? "spent" : "verified"}
          />
        </div>

        <WindowPill gate={gate} />

        <code className="mono text-fg-faint ml-auto hidden text-[10.5px] 2xl:block">
          {gate.formula}
        </code>
      </div>

      {invalid ? <WhyFresh gate={gate} /> : null}
    </div>
  );
}

function InputPill({ input }: { input: FingerprintInput }) {
  return (
    <div
      className="flex items-center gap-1.5"
      title={
        input.changed
          ? `${input.name} differs from the approved value`
          : `${input.name} is byte-identical to the approved value`
      }
    >
      {input.changed ? (
        <X className="text-mismatch h-3 w-3" strokeWidth={3} />
      ) : (
        <Check className="text-verified h-3 w-3" strokeWidth={3} />
      )}
      <span
        className={cx(
          "mono text-[11.5px]",
          input.changed ? "text-mismatch font-medium" : "text-fg-faint",
        )}
      >
        {input.name}
      </span>
    </div>
  );
}

function HashRow({
  label,
  value,
  tone,
}: {
  label: string;
  value: string | null;
  tone: "neutral" | "verified" | "refused" | "spent";
}) {
  const colour =
    tone === "refused"
      ? "text-refused"
      : tone === "verified"
        ? "text-verified"
        : tone === "spent"
          ? "text-spent"
          : "text-fg-muted";
  return (
    <div className="flex items-baseline gap-2">
      <span className="eyebrow w-[68px] shrink-0 text-right">{label}</span>
      <code className={cx("mono text-[12.5px] tracking-tight", colour)} title={value ?? undefined}>
        {shortHash(value)}
        <span className="text-fg-faint">…</span>
      </code>
    </div>
  );
}

function WindowPill({ gate }: { gate: GatePayload }) {
  const { window: w, approval } = gate;
  if (w.state === "unknown") return null;
  const open = w.state === "open";
  return (
    <div className="flex items-center gap-2">
      <Badge tone={open ? "accent" : "faint"} mono>
        {open ? `window ${countdown(w.seconds_left)}` : "window expired"}
      </Badge>
      <span className="text-fg-faint text-[10.5px] whitespace-nowrap">
        {approval ? `${approval.approval_id} · ${approval.approver}` : `from ${w.basis}`}
      </span>
    </div>
  );
}

/**
 * Built from the run's own values rather than written as prose, so it cannot
 * drift from what the gate actually did.
 */
function WhyFresh({ gate }: { gate: GatePayload }) {
  return (
    <div className="border-line bg-refused-bg/40 flex flex-wrap items-baseline gap-x-3 gap-y-1 border-t px-6 py-2">
      <span className="eyebrow text-refused shrink-0">fresh review required</span>
      <p className="text-fg-muted min-w-0 flex-1 text-[12px] leading-relaxed">
        Signed against <code className="mono text-fg">{shortHash(gate.approved_fingerprint)}</code>;
        live state hashes to{" "}
        <code className="mono text-refused">{shortHash(gate.live_fingerprint)}</code> because{" "}
        <code className="mono text-mismatch">{gate.changed.join(", ")}</code> changed. A signature
        is bound to the fingerprint it was given and cannot transfer to another.
        <span
          className="text-fg-faint"
          title="CONTRACT 2.4: release recomputes the fingerprint from live state and refuses on any difference, for any reason. The gate makes no attempt to classify a change as benign; being unable to explain a difference is not a reason to let it through."
        >
          {" "}
          CONTRACT 2.4 — <em>for any reason</em>.
        </span>
        {gate.gate_refusal ? (
          <span className="mono text-fg-faint"> · checker: {gate.gate_refusal.message}</span>
        ) : null}
      </p>
    </div>
  );
}
