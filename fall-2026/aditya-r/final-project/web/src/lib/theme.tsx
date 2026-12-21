// Light/dark theme (Claude, Opus 5.5, 2026-12-18).
// First visit: the operating system's preference. An explicit choice is stored in localStorage
// and wins from then on (refresh, navigation, browser restart, other tabs). The inline script in
// index.html applies the same rule before first paint, so the wrong theme never flashes.
// Switching only changes a class on <html>: no component remounts, so form inputs, displayed
// review snapshots and any in-flight request are untouched, and the backend is never called.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react"

export type Theme = "light" | "dark"
export const THEME_KEY = "daythread-theme"
const QUERY = "(prefers-color-scheme: dark)"

function storedTheme(): Theme | null {
  try {
    const v = window.localStorage.getItem(THEME_KEY)
    return v === "light" || v === "dark" ? v : null
  } catch {
    return null // storage blocked: fall back to the OS preference for this visit
  }
}

function systemTheme(): Theme {
  return window.matchMedia(QUERY).matches ? "dark" : "light"
}

let fadeTimer: number | undefined
function applyTheme(theme: Theme, animate: boolean) {
  const root = document.documentElement
  if (animate) {
    root.classList.add("theme-transition") // CSS ignores it under prefers-reduced-motion
    window.clearTimeout(fadeTimer)
    fadeTimer = window.setTimeout(() => root.classList.remove("theme-transition"), 260)
  }
  root.classList.toggle("dark", theme === "dark")
  root.style.colorScheme = theme
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", theme === "dark" ? "#111419" : "#f8fafc")
}

type Ctx = { theme: Theme; explicit: boolean; setTheme: (t: Theme) => void; toggle: () => void }
const ThemeContext = createContext<Ctx | null>(null)

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setState] = useState<Theme>(() =>
    document.documentElement.classList.contains("dark") ? "dark" : "light")
  const [explicit, setExplicit] = useState(() => storedTheme() !== null)

  const setTheme = useCallback((t: Theme) => {
    try { window.localStorage.setItem(THEME_KEY, t) } catch { /* not persisted; still applied */ }
    setExplicit(true)
    setState(t)
    applyTheme(t, true)
  }, [])

  useEffect(() => {
    const mq = window.matchMedia(QUERY)
    const onSystem = () => { if (storedTheme() === null) { const t = systemTheme(); setState(t); applyTheme(t, true) } }
    const onStorage = (e: StorageEvent) => {
      if (e.key !== THEME_KEY) return
      const t = storedTheme() ?? systemTheme()
      setExplicit(storedTheme() !== null); setState(t); applyTheme(t, true)
    }
    mq.addEventListener("change", onSystem)
    window.addEventListener("storage", onStorage)
    return () => { mq.removeEventListener("change", onSystem); window.removeEventListener("storage", onStorage) }
  }, [])

  const value = useMemo<Ctx>(() => ({ theme, explicit, setTheme, toggle: () => setTheme(theme === "dark" ? "light" : "dark") }),
    [theme, explicit, setTheme])
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useTheme(): Ctx {
  const ctx = useContext(ThemeContext)
  if (!ctx) throw new Error("useTheme outside ThemeProvider")
  return ctx
}
