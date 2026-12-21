/**
 * The TraceCase mark.
 *
 * Three stacked bars read as a trace waterfall — the shape anyone who has
 * opened a distributed trace recognises. The second bar is cut short and
 * carries a filled dot: one span, singled out, cited. That is the whole
 * product in one glyph — the agent reads a trace and points at one record —
 * and it is drawn rather than borrowed, so it is not another observability
 * tool's logo with the colours changed.
 *
 * Drawn on a 16-unit grid with 1.5-unit strokes so it stays crisp at 16px,
 * which is the only size that really matters here.
 */

export function Logo({ size = 18, className }: { size?: number; className?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 16 16"
      fill="none"
      role="img"
      aria-label="TraceCase"
      className={className}
    >
      {/* the case: a bracket the trace sits inside */}
      <path
        d="M4.1 1.75H2.6A.85.85 0 0 0 1.75 2.6v10.8c0 .47.38.85.85.85h1.5"
        stroke="currentColor"
        strokeOpacity="0.4"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      <path
        d="M11.9 1.75h1.5c.47 0 .85.38.85.85v10.8c0 .47-.38.85-.85.85h-1.5"
        stroke="currentColor"
        strokeOpacity="0.4"
        strokeWidth="1.3"
        strokeLinecap="round"
      />
      {/* the trace: three spans, indented like a waterfall */}
      <path d="M5 4.6h6.2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <path
        d="M6.4 8h2.6"
        stroke="var(--color-accent)"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
      <path d="M7.8 11.4h3.4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      {/* the citation */}
      <circle cx="11.3" cy="8" r="1.15" fill="var(--color-accent)" />
    </svg>
  );
}

/** The mark plus the name, as it appears in the rail and nowhere else. */
export function Wordmark({ collapsed }: { collapsed?: boolean }) {
  return (
    <div className="flex min-w-0 items-center gap-2">
      <Logo size={18} className="text-fg shrink-0" />
      {!collapsed && (
        <div className="flex min-w-0 items-baseline gap-1.5">
          <span className="text-fg text-[13.5px] font-semibold tracking-[-0.015em]">
            TraceCase
          </span>
          <span className="eyebrow truncate !text-[9.5px]">console</span>
        </div>
      )}
    </div>
  );
}
