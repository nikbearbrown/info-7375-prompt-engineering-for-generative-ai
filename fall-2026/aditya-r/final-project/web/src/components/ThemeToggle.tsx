import { Moon, Sun } from "lucide-react"
import { useTheme } from "@/lib/theme"

// A toggle button (WAI-ARIA button pattern with aria-pressed): its name stays "Dark theme" and
// the pressed state says whether it is on. Native <button>, so Tab, Enter and Space work.
export function ThemeToggle() {
  const { theme, toggle } = useTheme()
  const dark = theme === "dark"
  const next = dark ? "light" : "dark"
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label="Dark theme"
      aria-pressed={dark}
      title={`Switch to ${next} theme`}
      className="group relative inline-flex size-9 shrink-0 items-center justify-center overflow-hidden rounded-full border border-border bg-card text-foreground shadow-xs transition-colors hover:bg-accent focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
    >
      <Sun aria-hidden strokeWidth={2}
        className={`absolute size-[18px] text-warning-border motion-safe:transition-all motion-safe:duration-300 ${dark ? "scale-50 -rotate-90 opacity-0" : "scale-100 rotate-0 opacity-100"}`} />
      <Moon aria-hidden strokeWidth={2}
        className={`absolute size-[18px] text-info motion-safe:transition-all motion-safe:duration-300 ${dark ? "scale-100 rotate-0 opacity-100" : "scale-50 rotate-90 opacity-0"}`} />
    </button>
  )
}
