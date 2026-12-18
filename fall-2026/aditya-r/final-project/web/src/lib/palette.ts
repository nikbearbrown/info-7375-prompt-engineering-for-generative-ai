// Categorical slots 1-3 of the dataviz reference palette (validated all-pairs, light mode).
// Colour follows the method, never its rank; every chart also has a table and direct labels.
export const METHOD_COLOR: Record<string, string> = { keyword: "#257de0", untrained: "#f47230", finetuned: "#00b894" }
export const METHOD_LABEL: Record<string, string> = { keyword: "Keyword (frozen)", untrained: "Untrained (0.5)", finetuned: "Fine-tuned" }
export const METHODS = ["keyword", "untrained", "finetuned"]
export const INK = { primary: "#191919", secondary: "#666666", grid: "#e5e5e5" }
