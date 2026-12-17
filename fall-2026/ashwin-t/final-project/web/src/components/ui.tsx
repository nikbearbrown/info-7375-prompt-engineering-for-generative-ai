/**
 * Primitives. Small, unopinionated, and few.
 *
 * The one with an argument behind it is `Unscored`: it renders no number at
 * all. Two of this project's three numbers are human judgements that have not
 * been made, and the contract is explicit that unscored is not a pass. A
 * component that could be handed a zero would eventually be handed one.
 */

import type { ReactNode } from "react";
import { AlertTriangle, Loader2, ServerCrash } from "lucide-react";
import type { CitationStatus } from "../lib/types";

export function cx(...parts: (string | false | null | undefined)[]): string {
  return parts.filter(Boolean).join(" ");
}

/* -------------------------------------------------------------- surfaces */

export function Panel({
  children,
  className,
  flush,
}: {
  children: ReactNode;
  className?: string;
  flush?: boolean;
}) {
  return (
    <div className={cx("panel", !flush && "p-4", className)}>{children}</div>
  );
}

export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("eyebrow", className)}>{children}</div>;
}

export function Field({
  label,
  children,
  mono = true,
}: {
  label: string;
  children: ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="flex flex-col gap-1">
      <Eyebrow>{label}</Eyebrow>
      <div className={cx("text-fg", mono && "mono text-[12.5px]")}>{children}</div>
    </div>
  );
}

/* ---------------------------------------------------------------- badges */

type Tone = "neutral" | "accent" | "verified" | "mismatch" | "refused" | "faint";

const TONE: Record<Tone, string> = {
  neutral: "bg-raised text-fg-muted border-line",
  faint: "bg-transparent text-fg-faint border-line",
  accent: "bg-accent-bg text-accent border-accent-line",
  verified: "bg-verified-bg text-verified border-verified/25",
  mismatch: "bg-mismatch-bg text-mismatch border-mismatch/25",
  refused: "bg-refused-bg text-refused border-refused/25",
};

export function Badge({
  children,
  tone = "neutral",
  mono,
  title,
}: {
  children: ReactNode;
  tone?: Tone;
  mono?: boolean;
  title?: string;
}) {
  return (
    <span
      title={title}
      className={cx(
        "inline-flex items-center gap-1 rounded-sm border px-1.5 py-[1px] text-[11px] leading-[16px] font-medium whitespace-nowrap",
        mono && "mono",
        TONE[tone],
      )}
    >
      {children}
    </span>
  );
}

export function Dot({ tone }: { tone: Tone }) {
  const colour: Record<Tone, string> = {
    neutral: "bg-fg-muted",
    faint: "bg-fg-faint",
    accent: "bg-accent",
    verified: "bg-verified",
    mismatch: "bg-mismatch",
    refused: "bg-refused",
  };
  return <span className={cx("inline-block h-1.5 w-1.5 shrink-0 rounded-full", colour[tone])} />;
}

const CITATION_TONE: Record<CitationStatus, Tone> = {
  verified: "verified",
  mismatched: "mismatch",
  missing: "refused",
};

export function CitationBadge({ status }: { status: CitationStatus }) {
  return (
    <Badge tone={CITATION_TONE[status]} mono>
      <Dot tone={CITATION_TONE[status]} />
      {status}
    </Badge>
  );
}

/**
 * No number. Ever.
 *
 * The hatch is doing real work here: a reader skimming the page must not be
 * able to mistake "nobody has scored this" for a low score or a pending
 * computation. Grey text alone reads as "loading".
 */
export function Unscored({ label = "unscored", detail }: { label?: string; detail?: string }) {
  return (
    <span
      title={detail ?? "No person has scored this. It is not a pass and not a zero."}
      className="unscored inline-flex items-center rounded-sm border border-line px-2 py-[2px] text-[11px] font-medium tracking-[0.08em] uppercase"
    >
      {label}
    </span>
  );
}

/* ------------------------------------------------------------- bar meter */

export function Meter({
  value,
  max,
  tone = "accent",
  label,
}: {
  value: number | null;
  max: number | null;
  tone?: Tone;
  label?: string;
}) {
  if (value == null || max == null || max <= 0) {
    return <span className="text-fg-faint mono text-[11px]">not measured</span>;
  }
  const pct = Math.min(100, (value / max) * 100);
  const over = value > max;
  const fill: Record<Tone, string> = {
    neutral: "bg-fg-muted",
    faint: "bg-fg-faint",
    accent: "bg-accent",
    verified: "bg-verified",
    mismatch: "bg-mismatch",
    refused: "bg-refused",
  };
  return (
    <div className="flex items-center gap-2">
      <div className="bg-raised border-line h-1.5 w-full overflow-hidden rounded-full border">
        <div
          className={cx("h-full rounded-full transition-[width] duration-300", over ? fill.refused : fill[tone])}
          style={{ width: `${Math.max(pct, 1.5)}%` }}
        />
      </div>
      {label ? <span className="mono text-fg-muted shrink-0 text-[11px]">{label}</span> : null}
    </div>
  );
}

/* ------------------------------------------------------- loading / empty */

export function Loading({ what }: { what: string }) {
  return (
    <div className="text-fg-faint flex items-center gap-2 p-8 text-[12px]">
      <Loader2 className="h-3.5 w-3.5 animate-spin" />
      reading {what}
    </div>
  );
}

export function SkeletonRows({ rows = 6 }: { rows?: number }) {
  return (
    <div className="flex flex-col gap-px" aria-hidden>
      {Array.from({ length: rows }).map((_, index) => (
        <div
          key={index}
          className="bg-raised/60 h-8 animate-pulse rounded-sm"
          style={{ animationDelay: `${index * 60}ms` }}
        />
      ))}
    </div>
  );
}

export function Empty({ title, detail, icon }: { title: string; detail?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="border-line flex flex-col items-start gap-2 rounded border border-dashed p-6">
      <div className="text-fg-muted flex items-center gap-2 text-[12.5px] font-medium">
        {icon ?? <AlertTriangle className="h-3.5 w-3.5" />}
        {title}
      </div>
      {detail ? <div className="text-fg-faint max-w-[60ch] text-[12px]">{detail}</div> : null}
    </div>
  );
}

export function ErrorState({ error, what }: { error: { status: number; detail: string }; what: string }) {
  const unreachable = error.status === 0;
  return (
    <div className="border-refused/30 bg-refused-bg flex flex-col gap-2 rounded border p-4">
      <div className="text-refused flex items-center gap-2 text-[12.5px] font-medium">
        <ServerCrash className="h-3.5 w-3.5" />
        {unreachable ? "The adapter is not responding" : `Could not read ${what}`}
      </div>
      <div className="text-fg-muted text-[12px]">{error.detail}</div>
      {unreachable ? (
        <code className="mono bg-overlay border-line text-fg mt-1 rounded border px-2 py-1 text-[12px]">
          python3 -m api.server
        </code>
      ) : null}
    </div>
  );
}

/* -------------------------------------------------------------- sections */

export function SectionHead({
  title,
  right,
  note,
}: {
  title: string;
  right?: ReactNode;
  note?: ReactNode;
}) {
  return (
    <div className="mb-3 flex items-end justify-between gap-4">
      <div>
        <h2 className="text-fg text-[15px] leading-tight font-medium">{title}</h2>
        {note ? <p className="text-fg-faint mt-0.5 max-w-[70ch] text-[12px]">{note}</p> : null}
      </div>
      {right}
    </div>
  );
}
