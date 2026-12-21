/**
 * Primitives. Small, unopinionated, and few.
 *
 * The one with an argument behind it is `Unscored`: it renders no number at
 * all. Two of this project's three numbers are human judgements that have not
 * been made, and the contract is explicit that unscored is not a pass. A
 * component that could be handed a zero would eventually be handed one.
 */

import type { ReactNode } from "react";
import { AlertTriangle, Loader2, Search, ServerCrash, X } from "lucide-react";
import type { CitationStatus } from "../lib/types";
import type { Outcome, Tone as OutcomeTone } from "../lib/outcome";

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

type Tone = OutcomeTone;

const TONE: Record<Tone, string> = {
  neutral: "bg-raised text-fg-muted border-line-strong",
  faint: "bg-transparent text-fg-faint border-line",
  accent: "bg-accent-bg text-accent border-accent-line",
  verified: "bg-verified-bg text-verified border-verified/25",
  mismatch: "bg-mismatch-bg text-mismatch border-mismatch/25",
  refused: "bg-refused-bg text-refused border-refused/25",
  spent: "bg-spent-bg text-spent border-spent/25",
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
    spent: "bg-spent",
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
    spent: "bg-spent",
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

/* --------------------------------------------------------- status badges */

/**
 * A run's outcome, rendered from the single decision in lib/outcome.ts.
 *
 * The `title` carries the meaning rather than the name, because "Abstained"
 * tells a reader nothing about whether it was the right thing to do.
 */
export function StatusBadge({ outcome, dot = true }: { outcome: Outcome; dot?: boolean }) {
  return (
    <Badge tone={outcome.tone} title={outcome.detail}>
      {dot ? <Dot tone={outcome.tone} /> : null}
      {outcome.label}
    </Badge>
  );
}

/* ---------------------------------------------------------------- stats */

/**
 * One number with a label under it.
 *
 * `value` is a ReactNode and not a number on purpose: the honest answer is
 * sometimes `<Unscored/>` or an em dash, and a component typed to take a
 * number invites a zero.
 */
export function Stat({
  label,
  value,
  note,
  tone,
  title,
}: {
  label: string;
  value: ReactNode;
  note?: ReactNode;
  tone?: Tone;
  title?: string;
}) {
  const colour =
    tone && tone !== "neutral"
      ? {
          accent: "text-accent",
          verified: "text-verified",
          mismatch: "text-mismatch",
          refused: "text-refused",
          spent: "text-spent",
          faint: "text-fg-faint",
          neutral: "",
        }[tone]
      : "";
  return (
    <div className="flex min-w-0 flex-col gap-1" title={title}>
      <div className={cx("stat-value truncate", colour)}>{value}</div>
      {/* Labels wrap rather than truncate. A stat reading "DEVELOPMENT
          RECORD…" tells a reader less than nothing: it looks like a word
          they already know and is in fact a different one. */}
      <div className="eyebrow text-pretty">{label}</div>
      {note ? <div className="text-fg-faint text-[11.5px] leading-snug">{note}</div> : null}
    </div>
  );
}

/** A row of Stats with hairlines between them. */
export function StatRow({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={cx(
        "divide-line grid divide-y sm:divide-x sm:divide-y-0",
        className,
      )}
    >
      {children}
    </div>
  );
}

export function StatCell({ children }: { children: ReactNode }) {
  return <div className="min-w-0 px-4 py-3 first:pl-4">{children}</div>;
}

/* ------------------------------------------------------------- controls */

export function SearchInput({
  value,
  onChange,
  placeholder,
  autoFocusKey,
}: {
  value: string;
  onChange: (next: string) => void;
  placeholder: string;
  /** Pressing this key focuses the field. "/" by convention. */
  autoFocusKey?: string;
}) {
  return (
    <label className="group bg-raised border-line focus-within:border-accent-line relative flex min-w-0 flex-1 items-center gap-2 rounded border px-2.5 py-1.5 transition-colors duration-150">
      <Search className="text-fg-faint group-focus-within:text-accent h-3.5 w-3.5 shrink-0 transition-colors" />
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        spellCheck={false}
        className="text-fg placeholder:text-fg-faint min-w-0 flex-1 bg-transparent text-[12.5px] outline-none"
      />
      {value ? (
        <button
          type="button"
          onClick={() => onChange("")}
          aria-label="Clear search"
          className="text-fg-faint hover:text-fg shrink-0 transition-colors"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      ) : autoFocusKey ? (
        <kbd className="mono border-line text-fg-faint hidden shrink-0 rounded border px-1 text-[10px] sm:block">
          {autoFocusKey}
        </kbd>
      ) : null}
    </label>
  );
}

export interface Choice<T extends string> {
  value: T;
  label: string;
  count?: number;
  title?: string;
}

/** A small segmented control. Used for filters with few, exclusive options. */
export function Segmented<T extends string>({
  value,
  onChange,
  choices,
  label,
}: {
  value: T;
  onChange: (next: T) => void;
  choices: Choice<T>[];
  label: string;
}) {
  return (
    <div
      role="group"
      aria-label={label}
      className="bg-raised border-line flex shrink-0 items-center gap-0.5 rounded border p-0.5"
    >
      {choices.map((choice) => {
        const active = choice.value === value;
        return (
          <button
            key={choice.value}
            type="button"
            title={choice.title}
            onClick={() => onChange(choice.value)}
            className={cx(
              "flex items-center gap-1.5 rounded-sm px-2 py-1 text-[12px] whitespace-nowrap transition-colors duration-120",
              active
                ? "bg-overlay text-fg"
                : "text-fg-faint hover:text-fg-muted",
            )}
          >
            {choice.label}
            {choice.count != null ? (
              <span className={cx("tnum text-[11px]", active ? "text-fg-muted" : "text-fg-faint/70")}>
                {choice.count}
              </span>
            ) : null}
          </button>
        );
      })}
    </div>
  );
}

/** A tiny ghost button for row-level and header-level actions. */
export function GhostButton({
  children,
  onClick,
  title,
  active,
}: {
  children: ReactNode;
  onClick: () => void;
  title?: string;
  active?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={title}
      className={cx(
        "border-line flex items-center gap-1.5 rounded border px-2 py-1 text-[12px] transition-colors duration-120",
        active
          ? "bg-accent-bg border-accent-line text-accent"
          : "bg-raised text-fg-muted hover:text-fg hover:border-line-strong",
      )}
    >
      {children}
    </button>
  );
}

/**
 * A short sentence explaining why a reader is being shown something, in the
 * place they are shown it. Used sparingly — but where it is used it is doing
 * the project's actual work, which is making absence and provenance legible.
 */
export function Note({ children, tone = "faint" }: { children: ReactNode; tone?: Tone }) {
  const accentLine: Record<Tone, string> = {
    neutral: "border-l-line-strong",
    faint: "border-l-line-strong",
    accent: "border-l-accent",
    verified: "border-l-verified",
    mismatch: "border-l-mismatch",
    refused: "border-l-refused",
    spent: "border-l-spent",
  };
  return (
    <p
      className={cx(
        "text-fg-muted max-w-[78ch] border-l-2 pl-3 text-[12px] leading-relaxed",
        accentLine[tone],
      )}
    >
      {children}
    </p>
  );
}
