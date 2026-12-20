import Link from "next/link";

// Waypoint wordmark: a hand-drawn paper plane on a dotted route, plus the name in the handwritten face.
export function PlaneMark({ size = 30 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <path d="M3 25c5-1 7-4 10-6" fill="none" stroke="#a19eb3" strokeWidth="1.6" strokeDasharray="2 3" strokeLinecap="round" />
      <path d="M13 17 29 5l-6 19-5-6-5-1Z" fill="#fff" stroke="#14122b" strokeWidth="1.8" strokeLinejoin="round" />
      <path d="m18 18 11-13" fill="none" stroke="#14122b" strokeWidth="1.5" />
    </svg>
  );
}

export default function Brand() {
  return (
    <Link className="brand" href="/" aria-label="Waypoint home">
      <PlaneMark />
      <span className="brand-word">Waypoint</span>
    </Link>
  );
}
