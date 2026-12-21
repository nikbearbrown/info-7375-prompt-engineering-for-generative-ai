// Chart colours are CSS variables defined per theme in src/index.css (dataviz reference palette:
// slots 1-3, light and dark steps, validated all-pairs). Using var() keeps every chart in step with
// the theme without re-rendering. Colour follows the method, never its rank; every chart also has
// direct value labels and a table with the same numbers.
export const METHOD_COLOR: Record<string, string> = {
  keyword: "var(--series-keyword)", untrained: "var(--series-untrained)", finetuned: "var(--series-finetuned)",
}
export const METHOD_LABEL: Record<string, string> = { keyword: "Keyword (frozen)", untrained: "Untrained (0.5)", finetuned: "Fine-tuned" }
export const METHODS = ["keyword", "untrained", "finetuned"]
export const INK = {
  primary: "var(--chart-ink)", secondary: "var(--chart-ink-2)", grid: "var(--chart-grid)", axis: "var(--chart-axis)", cursor: "var(--chart-cursor)",
}
// Recharts tooltip, styled from the popover tokens.
export const TOOLTIP = {
  contentStyle: { background: "var(--popover)", border: "1px solid var(--border)", borderRadius: 8, color: "var(--popover-foreground)", fontSize: 12, boxShadow: "0 4px 14px rgb(0 0 0 / 0.12)" },
  labelStyle: { color: "var(--popover-foreground)", fontWeight: 600 },
  itemStyle: { color: "var(--popover-foreground)" },
}
