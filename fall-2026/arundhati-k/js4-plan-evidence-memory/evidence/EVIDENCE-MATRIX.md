# Tool evidence matrix — Job-Search Agent 4

> Provenance: the "claim", "check", "what failure it catches" and "file" columns were written by Claude Code
> (2026-11-26) from `jsagent4/claims.py` and `jsagent4/checks.py`. The **independence** column is mine to decide
> (see SIGNOFF.md driver's seat). Results get filled in from `out/` only after a real run.

| claim the agent makes | check | what failure the check catches | why it fails differently from the generator (Claude's draft — I verify) | independent? **[ARUNDHATI]** | run? result |
|---|---|---|---|---|---|
| quoted evidence (work-auth / sponsorship sentence) | C-QUOTE | quote invented, paraphrased or cut from the wrong posting | searches the raw JSON text from a different HTML parser (`checks.raw_text`), not `collect.html_to_text` | | |
| pay range | C-PAY | min/max mis-parsed, or changed in the summary | recomputes every `$` amount from raw text; claim's min and max must both appear | | |
| remote / location | C-REMOTE | location string says "Remote" but the structured field disagrees | reads Ashby `workplaceType`/`isRemote` or Greenhouse `offices`, not the location string the generator read; Greenhouse with no offices → `unknown` | | |
| still live | C-LIVE | posting in memory/snapshot but gone now ("fresh is not true") | a **new** GET at check time, not the snapshot the claim came from | | |
| new since last run | memory diff (`report.py`) | posting marked new because memory lost a write | compares two versioned `state.json` files, each fact labelled with its source date | | |
| summary numbers | C-SUMMARY | "42 in the trace, 99 in the claim" (planted error: `run.py plant`) | compares tagged numbers against the trace dict, not against the summary's own text | | |

Checks required to **run**: at least three, including the planted error (C-SUMMARY via `run.py plant`).
